import json
from sentinel.engine import LinkageEngine

engine = LinkageEngine()
news_specific = "【风口研报】半导体业遭“钨供应危机”，日本六氟化钨核心供应商供应中断。"
news_generic = "芯片代工厂扩产计划启动，GPU 需求持续走强。"

print("Specific Case (WF6):")
print(json.dumps(engine.analyze(news_specific), indent=2, ensure_ascii=False))

print("\nGeneric Case (GPU):")
print(json.dumps(engine.analyze(news_generic), indent=2, ensure_ascii=False))
