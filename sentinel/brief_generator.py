from datetime import datetime
import os

class BriefGenerator:
    def __init__(self, output_dir="g:/project/data/briefs/"):
        self.output_dir = output_dir
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

    def generate(self, target_name, target_pct, peer_avg, reason, analysis):
        """生成 Markdown 格式的逻辑简报"""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        filename = f"brief_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        filepath = os.path.join(self.output_dir, filename)

        md_content = f"""# 🚀 脉冲式异动逻辑简报 ({target_name})

> [!NOTE]
> 生成时间: {now}
> 异动等级: 🔥🔥🔥 (脉冲触发)

## 1. 盘面异动概览
- **标的核心**: {target_name} ({target_pct}%)
- **板块表现**: 算力租赁平均涨幅 ({peer_avg:.2f}%)
- **触发原因**: {reason}

## 2. 题材与联动解析 (Lester 视角)
- **所属题材**: {analysis.get('sector', '算力租赁')}
- **题材分区**: **[{analysis.get('lester_zone', '未知')}]**
- **联动情况**: {", ".join(analysis.get('linkage', []))}

## 3. 核心交易逻辑
{analysis.get('logic', '暂无深度逻辑解析')}

## 4. 行为金融诊断
- **情绪阶段**: {analysis.get('sentiment_phase', '未知')}
- **情绪评分**: {analysis.get('sentiment_score', 'N/A')}/100
- **过度反应**: {analysis.get('overreaction', '未检测')}
- **处置效应**: 注意是否因锚定买入价而忽略当前估值

## 5. 实战行动建议 (Lester 心法)
- **建议方向**: {analysis.get('sentiment', '中性')} -> {analysis.get('action_suggestion', '观察')}
- **风控提示**: 避开"枯竭区"一致性过高的博弈。

> [!WARNING]
> 去偏提醒: 检查是否存在过度自信/锚定效应/确认偏差

---
*此报告由 Open Space 哨兵系统自动生成 (含行为金融分析模块)。*
"""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(md_content)
        
        return filepath, md_content

if __name__ == "__main__":
    # 测试代码
    gen = BriefGenerator()
    gen.generate("东方国信", 3.5, 1.2, "涨幅突破 3%", {"sector": "算力租赁", "lester_zone": "临界", "logic": "测试逻辑"})
