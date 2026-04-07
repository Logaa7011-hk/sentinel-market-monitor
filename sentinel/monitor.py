import time
import threading
import requests
from datetime import datetime

# ---------- 新闻重要性关键词 ----------
# A股题材/政策/产业链相关关键词，命中即视为重要新闻
MARKET_KEYWORDS = [
    # 宏观政策
    "央行", "降准", "降息", "LPR", "MLF", "国常会", "政治局", "财政部",
    "发改委", "证监会", "深改委", "国务院", "两会", "经济工作会议",
    # 产业题材
    "芯片", "半导体", "光刻", "AI", "人工智能", "算力", "大模型", "GPU",
    "机器人", "无人机", "低空", "eVTOL", "商业航天", "卫星",
    "新能源", "光伏", "锂电", "储能", "氢能", "核电", "充电桩",
    "华为", "鸿蒙", "昇腾", "特斯拉", "苹果", "英伟达", "台积电",
    "军工", "国防", "航母", "导弹", "雷达",
    "生物医药", "创新药", "CXO", "中药",
    "数据要素", "数字经济", "信创", "国产替代", "自主可控",
    "碳中和", "碳交易", "环保",
    # 市场信号
    "涨停", "跌停", "涨幅", "暴涨", "暴跌", "大涨", "大跌",
    "北向资金", "外资", "融资", "融券", "IPO", "注册制", "退市",
    "A股", "沪指", "深成指", "创业板", "科创板", "北交所",
    "中东", "关税", "制裁", "出口管制", "贸易战",
    "原油", "黄金", "铜", "稀土", "锂矿",
    # 龙头战法关键词
    "龙头", "妖股", "连板", "板块异动", "资金流入", "主力",
    "游资", "席位", "机构", "量能", "放量", "缩量",
]

def is_important_news(title: str, content: str = "") -> bool:
    """关键词命中 → 重要新闻"""
    text = (title + content).lower()
    return any(kw in text for kw in MARKET_KEYWORDS)


class SentinelMonitor:
    def __init__(self, interval=30):
        self.interval = interval
        self.seen_messages = set()
        self._engine = None  # 延迟加载

    def _get_engine(self):
        if self._engine is None:
            try:
                from engine import LinkageEngine
                self._engine = LinkageEngine()
            except Exception:
                pass
        return self._engine

    def fetch_news_direct(self):
        try:
            resp = requests.get(
                "https://www.cls.cn/nodeapi/telegraphList?rn=20",
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=10,
            )
            if resp.status_code == 200:
                return resp.json().get("data", {}).get("roll_data", [])
        except:
            pass
        return []

    def run(self):
        print("[*] 🚀 哨兵系统已启动 (新闻甄别 + 题材联动 + 行为金融)")
        print("-" * 50)

        # 后台线程跑 scanner，绝不阻塞主循环
        t = threading.Thread(target=self._scanner_loop, daemon=True)
        t.start()

        # 后台线程跑行为金融情绪诊断
        t2 = threading.Thread(target=self._sentiment_loop, daemon=True)
        t2.start()

        while True:
            news_items = self.fetch_news_direct()
            for item in reversed(news_items):
                msg_id = str(item["id"])
                if msg_id not in self.seen_messages:
                    title = item.get("title", "")
                    content = item.get("content", "")
                    ts = datetime.fromtimestamp(item["ctime"]).strftime("%H:%M:%S")

                    if not title.strip():
                        self.seen_messages.add(msg_id)
                        continue  # 跳过空标题

                    if is_important_news(title, content):
                        # 🔥 重要新闻：标记 + 联动分析
                        print(f"\n[🔥 {ts}] {title}")
                        engine = self._get_engine()
                        if engine:
                            try:
                                analysis = engine.analyze(title)
                                sector = analysis.get("sector", "")
                                linkage = ", ".join(analysis.get("linkage", []))
                                zone = analysis.get("lester_zone", "")
                                action = analysis.get("action_suggestion", "")
                                print(f"  ├─ 题材: {sector} | 联动: {linkage}")
                                print(f"  ├─ Lester分区: [{zone}] | 建议: {action}")
                                print(f"  └─ {analysis.get('logic', '')}")
                            except Exception:
                                pass
                    else:
                        print(f"\n[NEWS {ts}] {title}")

                    self.seen_messages.add(msg_id)
            time.sleep(self.interval)

    def _scanner_loop(self):
        """独立线程：后台静默监控 300166，绝不干扰主线程"""
        try:
            from scanner import MarketScanner
            from engine import LinkageEngine
            from brief_generator import BriefGenerator
            scanner = MarketScanner("g:/project/sentinel/peers.json")
            engine = LinkageEngine()
            generator = BriefGenerator()
        except:
            return  # 加载失败直接退出线程

        last_pulse_ts = 0
        while True:
            try:
                snapshot = scanner.get_snapshot()
                pulse = scanner.detect_pulse(snapshot)
                if pulse.get("triggered"):
                    now_ts = time.time()
                    if now_ts - last_pulse_ts > 600:
                        print(f"\n[🚨 ALERT] 东方国信 (300166) 脉冲异动: {pulse['reason']}")
                        analysis = engine.analyze(f"300166 脉冲上涨 {pulse['target_pct']}%")
                        fp, _ = generator.generate(
                            "东方国信", pulse["target_pct"], pulse["peer_avg"], pulse["reason"], analysis
                        )
                        print(f"[*] 简报已生成: {fp}")
                        last_pulse_ts = now_ts
            except:
                pass
            time.sleep(60)

    def _sentiment_loop(self):
        """独立线程：后台行为金融情绪诊断，每15分钟一次"""
        try:
            from sentiment import SentimentEngine
            from behavioral import BehavioralAnalyzer
            sentiment_engine = SentimentEngine()
            behavioral_analyzer = BehavioralAnalyzer()
        except Exception:
            return

        # 启动后等60秒再开始，避免和 scanner 抢连接
        time.sleep(60)

        while True:
            now = datetime.now()
            h, m = now.hour, now.minute
            # 仅在交易时段运行: 9:15 ~ 15:05 (含集合竞价和尾盘缓冲)
            in_session = (h == 9 and m >= 15) or (10 <= h <= 14) or (h == 15 and m <= 5)
            weekday = now.weekday()  # 0=周一 ... 6=周日

            if not in_session or weekday >= 5:
                time.sleep(300)  # 非交易时段每5分钟检查一次
                continue

            try:
                s_report = sentiment_engine.diagnose()
                print(f"\n{'='*50}")
                print(s_report.summary())

                b_report = behavioral_analyzer.analyze()
                print(b_report.summary())
                print(f"{'='*50}\n")
            except Exception:
                pass
            time.sleep(900)  # 15分钟

if __name__ == "__main__":
    SentinelMonitor().run()
