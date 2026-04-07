import json
import os
import re
from typing import Dict, List

# ---------- 预设本地规则库 (做高可用兜底) ----------
SECTOR_RULES = [
    {"pattern": r"六氟化钨|WF6|钨供应|钨资源|电子特气", "sector": "电子特气/半导体材料", "linkage": ["氟化工", "稀有金属", "先进制程"], "logic": "半导体先进制程关键材料，WF6 壁垒极高。海外供应中断强化国产特气龙头刚需属性，左侧逻辑转强。"},
    {"pattern": r"原油|WTI|布油|油价", "sector": "原油/基础化工", "linkage": ["航运", "交通运输", "煤炭"], "logic": "全球能源价格波动，直接影响下游成本和上证能板块。"},
    {"pattern": r"储能|电站|独立储能|抽水蓄能", "sector": "绿色能源/储能", "linkage": ["逆变器", "锂电池", "特高压"], "logic": "新型电力系统建设加速，储能作为灵活性资源正进入爆发期。"},
    {"pattern": r"苹果|iPhone|折叠屏|富士康|OCA", "sector": "消费电子/苹果链", "linkage": ["光学", "柔性屏", "面板"], "logic": "消费电子复苏及折叠屏形态创新带来的上游核心器件需求放量。"},
    {"pattern": r"芯片|存储|闪存|闪迪|半导体|GPU", "sector": "电子元器件/半导体", "linkage": ["存储器", "光刻机", "封测"], "logic": "半导体周期触底回升，AI服务器对存储和算力的长期需求确定性强。"},
    {"pattern": r"核电|上网电量", "sector": "绿色能源/核电", "linkage": ["核级线缆", "关键泵阀"], "logic": "核电作为基荷电源，其利用小时数和建设节奏趋于稳健。"},
    {"pattern": r"无人机|低空|eVTOL|飞行汽车", "sector": "低空经济/通用航空", "linkage": ["碳纤维", "空管系统", "动力电池"], "logic": "低空开放政策红利期，万亿市场规模预期下的产业临界点探析。"},
    {"pattern": r"华为|昇腾|鲲鹏|HarmonyOS", "sector": "数字经济/国产软件", "linkage": ["信创", "数据库", "边缘计算"], "logic": "国产化自主可控大趋势下的核心龙头，具有极强的板块带动性。"},
]

LESTER_PROMPT_TEMPLATE = """
你现在是一位拥有 16 年私募管理经验的交易专家（Lester Studio 风格）。
你的任务是解析最新的 A 股电报资讯，并生成实战层面的联动逻辑。

### Lester 心法约束：
1. **鱼缸理论**：忽略无聊的波动，只识别符合模型的“有效行情”。
2. **S 型路径**：
   - [妄念区]：信息太少，纯属赌博。
   - [临界点]：筹码积累后的初期释放，共识刚刚苏醒。
   - [枯竭区]：共识高度一致，利好出尽。极度确定性 = 风险。
3. **优势定义**：不预测单笔盈亏，只寻找“正期望值”的结构。

### 输入资讯：
{news_content}

回复必须为 JSON 格式：
{{
  "title": "简短标题",
  "sector": "核心题材板块",
  "linkage": ["关联板块1"],
  "lester_zone": "妄念/临界/枯竭",
  "logic": "100字以内的交易层逻辑解析",
  "sentiment": "利好/中性/利空",
  "action_suggestion": "观察/潜伏/离场"
}}
"""

class LinkageEngine:
    def __init__(self):
        self._api_key = os.getenv("GOOGLE_API_KEY")
        self._llm_active = False
        if self._api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self._api_key)
                self.model = genai.GenerativeModel('gemini-1.5-flash')
                self._llm_active = True
                print("[*] 联动引擎已激活 Gemini 1.5 Flash")
            except Exception:
                print("[!] LLM 加载失败，启用本地规则引擎。")

    def _rule_based_fallback(self, news_text: str) -> Dict:
        """本地规则分类兜底"""
        for rule in SECTOR_RULES:
            if re.search(rule["pattern"], news_text, re.I):
                return {
                    "title": "实时题材分析",
                    "sector": rule["sector"],
                    "linkage": rule["linkage"],
                    "lester_zone": "临界",
                    "logic": rule["logic"],
                    "sentiment": "中性/利好",
                    "action_suggestion": "观察"
                }
        
        # 兜底返回默认
        return {
            "title": "常规题材归类",
            "sector": "综合板块/通用市场",
            "linkage": ["沪深300"],
            "lester_zone": "中性",
            "logic": "该消息较为分散，未探测到显著的主流题材共振，需等待量能进一步确认。",
            "sentiment": "中性",
            "action_suggestion": "观望"
        }

    def analyze(self, news_text: str) -> Dict:
        # 1. 尝试 LLM 分析
        if self._llm_active:
            try:
                prompt = LESTER_PROMPT_TEMPLATE.format(news_content=news_text)
                response = self.model.generate_content(prompt)
                # 简单解析 JSON 字符串
                result_text = response.text.strip()
                # 去除可能的 Markdown 格式符
                if result_text.startswith("```json"):
                    result_text = result_text[7:-3].strip()
                return json.loads(result_text)
            except Exception:
                print("[!] LLM 调用出错，使用规则引擎。")

        # 2. 规则引擎分析
        return self._rule_based_fallback(news_text)

if __name__ == "__main__":
    engine = LinkageEngine()
    test_cases = [
        "WTI 原油价格大涨 5%，触发巴拿马运河费率调整预期。",
        "富士康已在试产苹果折叠屏 iPhone 手机。",
        "中国核电第一季度电量公布。"
    ]
    for case in test_cases:
        print(f"\n新闻: {case}")
        print(json.dumps(engine.analyze(case), indent=2, ensure_ascii=False))
