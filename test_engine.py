import json
from sentinel.engine import LinkageEngine

engine = LinkageEngine()
news = "【风口研报·洞察】半导体业遭“钨供应危机”，日本六氟化钨核心供应商原材料供应出现中断，韩国供应商将产品 大幅上调两倍以上，分析师看好行业需求有望向国内转移；左侧 布局机会已现"
print(json.dumps(engine.analyze(news), indent=2, ensure_ascii=False))
