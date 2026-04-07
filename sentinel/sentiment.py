"""
行为金融 — 复合情绪评分引擎
来源: Open Space behavioral-finance skill
"""
import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SentimentReport:
    """情绪诊断报告"""
    date: str
    score: int  # 0-100
    phase: str  # 情绪周期阶段
    level: str  # 极恐/悲观/中性/乐观/极贪

    # 子维度原始值
    turnover_pct: float = 0.0       # 全A换手率 %
    margin_growth: float = 0.0      # 融资余额月增速 %
    limit_up_count: int = 0
    limit_down_count: int = 0

    # 逆向信号
    contrarian_buy: bool = False
    contrarian_sell: bool = False
    buy_triggers: list = field(default_factory=list)
    sell_triggers: list = field(default_factory=list)

    def summary(self) -> str:
        icon = {"极恐": "🥶", "悲观": "😟", "中性": "😐", "乐观": "😊", "极贪": "🤑"}.get(self.level, "")
        lines = [
            f"=== 市场情绪诊断 ===",
            f"日期: {self.date}",
            f"情绪评分: {self.score}/100 {icon} ({self.level})",
            f"情绪阶段: {self.phase}",
            f"换手率: {self.turnover_pct:.2f}% | 涨停数: {self.limit_up_count} | 跌停数: {self.limit_down_count}",
        ]
        if self.contrarian_buy:
            lines.append(f"🟢 逆向买入信号触发! 满足条件: {', '.join(self.buy_triggers)}")
        if self.contrarian_sell:
            lines.append(f"🔴 逆向卖出信号触发! 满足条件: {', '.join(self.sell_triggers)}")
        return "\n".join(lines)


# ---------- 情绪周期映射 ----------
PHASE_MAP = [
    (0, 15, "恐惧", "极恐", "底部区域"),
    (15, 30, "谨慎", "悲观", "复苏初期"),
    (30, 45, "中性偏弱", "中性", "震荡区间"),
    (45, 55, "中性", "中性", "震荡区间"),
    (55, 70, "乐观", "乐观", "上升中段"),
    (70, 85, "兴奋", "乐观", "接近顶部"),
    (85, 100, "狂热", "极贪", "顶部区域"),
]


def _score_to_phase(score: int):
    for lo, hi, phase, level, zone in PHASE_MAP:
        if lo <= score < hi:
            return phase, level, zone
    return "狂热", "极贪", "顶部区域"


def _percentile_normalize(value: float, series: pd.Series) -> float:
    """将当前值映射到历史分位数 0-100"""
    if series.empty or series.std() == 0:
        return 50.0
    rank = (series < value).sum() / len(series) * 100
    return min(max(rank, 0), 100)


class SentimentEngine:
    """复合情绪评分引擎"""

    WEIGHTS = {
        "turnover": 0.25,
        "margin": 0.25,
        "new_high": 0.20,
        "limit_up": 0.15,
        "rsi": 0.15,
    }

    def __init__(self):
        self._cache = {}

    # ------ 数据获取 (静默失败) ------

    def _fetch_all_a_turnover(self) -> Optional[float]:
        """全A日换手率"""
        try:
            df = ak.stock_zh_a_spot_em()
            if df is not None and not df.empty:
                total_vol = df["成交量"].sum()
                total_float = df["流通市值"].sum()
                if total_float > 0:
                    return (total_vol * 100 / total_float) * 100  # 近似换手率
        except Exception:
            pass
        return None

    def _fetch_limit_counts(self) -> tuple:
        """涨停/跌停数量"""
        up, down = 0, 0
        try:
            df_up = ak.stock_zt_pool_em(date=datetime.now().strftime("%Y%m%d"))
            up = len(df_up) if df_up is not None else 0
        except Exception:
            pass
        try:
            df_down = ak.stock_zt_pool_dtgc_em(date=datetime.now().strftime("%Y%m%d"))
            down = len(df_down) if df_down is not None else 0
        except Exception:
            pass
        return up, down

    def _fetch_sh_rsi(self, period=5) -> Optional[float]:
        """上证指数 RSI"""
        try:
            df = ak.stock_zh_index_daily(symbol="sh000001")
            if df is not None and len(df) > period:
                close = df["close"].astype(float).tail(period + 1)
                delta = close.diff().dropna()
                gain = delta.clip(lower=0).mean()
                loss = -delta.clip(upper=0).mean()
                if loss == 0:
                    return 100.0
                rs = gain / loss
                return 100 - (100 / (1 + rs))
        except Exception:
            pass
        return None

    # ------ 核心计算 ------

    def diagnose(self) -> SentimentReport:
        """执行一次完整情绪诊断"""
        today = datetime.now().strftime("%Y-%m-%d")
        scores = {}

        # 1) 全A换手率
        turnover = self._fetch_all_a_turnover()
        turnover_val = turnover if turnover else 1.0
        # 简化分位: 用固定阈值代替历史分位（避免大量历史数据拉取）
        # <0.5% 极冷=10, 0.5-1%=30, 1-2%=50, 2-3%=70, >3%=90
        if turnover_val < 0.5:
            scores["turnover"] = 10
        elif turnover_val < 1.0:
            scores["turnover"] = 30
        elif turnover_val < 2.0:
            scores["turnover"] = 50
        elif turnover_val < 3.0:
            scores["turnover"] = 70
        else:
            scores["turnover"] = 90

        # 2) 融资余额月增速 (简化: 用涨停数替代，因融资数据延迟T+1)
        scores["margin"] = 50  # 默认中性

        # 3) 创新高比例 (用涨幅>5%个股占比近似)
        try:
            df_spot = ak.stock_zh_a_spot_em()
            if df_spot is not None and not df_spot.empty:
                pct_col = "涨跌幅"
                total = len(df_spot)
                strong = len(df_spot[df_spot[pct_col] > 5]) if pct_col in df_spot.columns else 0
                ratio = strong / total * 100 if total > 0 else 0
                if ratio < 1:
                    scores["new_high"] = 15
                elif ratio < 3:
                    scores["new_high"] = 35
                elif ratio < 6:
                    scores["new_high"] = 55
                elif ratio < 10:
                    scores["new_high"] = 75
                else:
                    scores["new_high"] = 92
            else:
                scores["new_high"] = 50
        except Exception:
            scores["new_high"] = 50

        # 4) 涨停数量
        limit_up, limit_down = self._fetch_limit_counts()
        if limit_up < 10:
            scores["limit_up"] = 10
        elif limit_up < 30:
            scores["limit_up"] = 30
        elif limit_up < 60:
            scores["limit_up"] = 50
        elif limit_up < 100:
            scores["limit_up"] = 70
        elif limit_up < 150:
            scores["limit_up"] = 85
        else:
            scores["limit_up"] = 95

        # 5) RSI
        rsi = self._fetch_sh_rsi()
        if rsi is not None:
            scores["rsi"] = min(max(rsi, 0), 100)
        else:
            scores["rsi"] = 50

        # 加权求和
        total_score = int(sum(scores[k] * self.WEIGHTS[k] for k in self.WEIGHTS))
        total_score = min(max(total_score, 0), 100)

        phase, level, zone = _score_to_phase(total_score)

        # ------ 逆向信号检测 ------
        buy_triggers = []
        sell_triggers = []

        if rsi is not None and rsi < 15:
            buy_triggers.append(f"RSI(5)={rsi:.1f}<15")
        if rsi is not None and rsi > 90:
            sell_triggers.append(f"RSI(5)={rsi:.1f}>90")

        if turnover_val < 0.5:
            buy_triggers.append(f"换手率{turnover_val:.2f}%<0.5%")
        if turnover_val > 3.0:
            sell_triggers.append(f"换手率{turnover_val:.2f}%>3%")

        if limit_up < 10 and limit_down > 50:
            buy_triggers.append(f"涨停{limit_up}<10且跌停{limit_down}>50")
        if limit_up > 150:
            sell_triggers.append(f"涨停数{limit_up}>150")

        return SentimentReport(
            date=today,
            score=total_score,
            phase=phase,
            level=level,
            turnover_pct=turnover_val,
            limit_up_count=limit_up,
            limit_down_count=limit_down,
            contrarian_buy=len(buy_triggers) >= 3,
            contrarian_sell=len(sell_triggers) >= 3,
            buy_triggers=buy_triggers,
            sell_triggers=sell_triggers,
        )


if __name__ == "__main__":
    engine = SentimentEngine()
    report = engine.diagnose()
    print(report.summary())
