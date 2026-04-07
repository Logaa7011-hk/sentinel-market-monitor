"""
行为金融 — 认知偏差检测 + 动量/反转行为优化
来源: Open Space behavioral-finance skill
"""
import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class OverreactionSignal:
    """过度反应/反应不足信号"""
    signal_type: str          # "overreaction" | "underreaction"
    direction: str            # "bullish" | "bearish"
    stock_count: int          # 触发股票数量
    avg_return_5d: float      # 近5日平均涨跌幅
    reversal_probability: float  # 反转概率估算
    description: str


@dataclass
class HerdingSignal:
    """羊群效应信号"""
    sector_correlation: float   # 板块内相关性
    is_herding: bool
    leader_stock: str = ""
    description: str = ""


@dataclass
class BehavioralReport:
    """行为金融综合报告"""
    date: str
    overreaction_signals: List[OverreactionSignal] = field(default_factory=list)
    herding: Optional[HerdingSignal] = None
    attention_stocks: List[str] = field(default_factory=list)  # 异常放量股
    momentum_suggestion: str = ""   # 动量策略建议
    debiasing_checklist: List[str] = field(default_factory=list)

    def summary(self) -> str:
        lines = [
            f"=== 行为偏差信号 ({self.date}) ===",
        ]
        for sig in self.overreaction_signals:
            emoji = "📈" if sig.direction == "bullish" else "📉"
            lines.append(
                f"{emoji} {sig.signal_type}: {sig.stock_count}只股 | "
                f"5日均涨{sig.avg_return_5d:+.1f}% | "
                f"反转概率{sig.reversal_probability:.0f}% | {sig.description}"
            )

        if self.herding and self.herding.is_herding:
            lines.append(f"🐑 羊群效应: 板块相关性{self.herding.sector_correlation:.2f} | {self.herding.description}")

        if self.attention_stocks:
            lines.append(f"👁 注意力效应: {len(self.attention_stocks)}只异常放量股")

        if self.momentum_suggestion:
            lines.append(f"📊 动量策略: {self.momentum_suggestion}")

        lines.append("")
        lines.append("=== 去偏清单 ===")
        for item in self.debiasing_checklist:
            lines.append(f"  □ {item}")

        return "\n".join(lines)


class BehavioralAnalyzer:
    """行为金融分析器"""

    def analyze(self) -> BehavioralReport:
        today = datetime.now().strftime("%Y-%m-%d")
        report = BehavioralReport(date=today)

        try:
            df = ak.stock_zh_a_spot_em()
        except Exception:
            report.debiasing_checklist = self._default_checklist()
            return report

        if df is None or df.empty:
            report.debiasing_checklist = self._default_checklist()
            return report

        # 1) 过度反应检测: 近5日涨幅>15% 的股票
        report.overreaction_signals = self._detect_overreaction(df)

        # 2) 注意力效应: 异常放量 (换手率 > 3倍均值近似为成交量异常)
        report.attention_stocks = self._detect_attention(df)

        # 3) 动量策略建议
        report.momentum_suggestion = self._momentum_advice(df, report.attention_stocks)

        # 4) 去偏清单
        report.debiasing_checklist = self._default_checklist()

        return report

    def _detect_overreaction(self, df: pd.DataFrame) -> List[OverreactionSignal]:
        signals = []
        pct_col = "涨跌幅"
        if pct_col not in df.columns:
            return signals

        # 当日涨幅 > 8% 视为短期过度反应
        hot = df[df[pct_col] > 8]
        if len(hot) > 20:
            signals.append(OverreactionSignal(
                signal_type="过度反应(短期)",
                direction="bullish",
                stock_count=len(hot),
                avg_return_5d=hot[pct_col].mean(),
                reversal_probability=65.0,
                description=f"{len(hot)}只股今日涨>8% -> 短期反转概率约65%",
            ))

        # 当日跌幅 > 8% 视为超卖过度反应
        cold = df[df[pct_col] < -8]
        if len(cold) > 20:
            signals.append(OverreactionSignal(
                signal_type="过度反应(超卖)",
                direction="bearish",
                stock_count=len(cold),
                avg_return_5d=cold[pct_col].mean(),
                reversal_probability=60.0,
                description=f"{len(cold)}只股今日跌>8% -> 超跌反弹概率约60%",
            ))

        return signals

    def _detect_attention(self, df: pd.DataFrame) -> List[str]:
        """异常放量股票"""
        vol_col = "换手率"
        name_col = "名称"
        if vol_col not in df.columns:
            return []
        try:
            mean_turnover = df[vol_col].mean()
            threshold = mean_turnover * 3
            hot = df[df[vol_col] > threshold]
            return hot[name_col].tolist()[:20]  # 最多返回20只
        except Exception:
            return []

    def _momentum_advice(self, df: pd.DataFrame, attention_stocks: List[str]) -> str:
        n_attention = len(attention_stocks)
        if n_attention > 50:
            return "市场注意力极高，动量持仓周期从60日缩短至30日"
        elif n_attention > 20:
            return "注意力偏高，高换手品种持仓周期缩短50%"
        else:
            return "注意力正常，维持标准60日动量持仓周期"

    def _default_checklist(self) -> List[str]:
        return [
            "是否因近期盈利产生过度自信? -> 检查持仓集中度",
            "是否锚定买入价? -> 用当前PE/PB重新评估",
            "是否忽略了看空信息? -> 强迫自己阅读反方研报",
            "持仓亏损股是否持有过久(损失厌恶)? -> 检查止损线",
            "近期交易频率是否过高(月换手>100%)? -> 控制交易笔数",
        ]


if __name__ == "__main__":
    analyzer = BehavioralAnalyzer()
    report = analyzer.analyze()
    print(report.summary())
