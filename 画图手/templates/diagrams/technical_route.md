# 技术路线图模板

先在 `../chart_spec_template.yaml` 中确认总体问题、输入、各问关系和最终输出，再替换下列占位符。每个问题模块只保留“目标—方法—输出”。

```mermaid
flowchart LR
    D["{{真实数据与题目条件}}"] --> P["{{预处理与变量定义}}"]
    P --> Q1["问题一<br/>{{目标}}<br/>{{方法}}<br/>{{输出}}"]
    Q1 --> Q2["问题二<br/>{{目标}}<br/>{{方法}}<br/>{{输出}}"]
    Q2 --> Q3["问题三<br/>{{目标}}<br/>{{方法}}<br/>{{输出}}"]
    Q3 --> V["{{验证 / 敏感性 / 稳健性}}"]
    V --> O["{{最终决策与论文输出}}"]

    classDef input fill:#EAF3F8,stroke:#0072B2,stroke-width:1px,color:#222;
    classDef model fill:#FBEFE9,stroke:#D55E00,stroke-width:1px,color:#222;
    classDef verify fill:#E9F5F0,stroke:#009E73,stroke-width:1px,color:#222;
    classDef output fill:#F2F2F2,stroke:#4D4D4D,stroke-width:1px,color:#222;
    class D,P input;
    class Q1,Q2,Q3 model;
    class V verify;
    class O output;
```

参数约束：

- 主阅读方向固定为左→右；超过 6 个主节点时改上下两行或按问题分组。
- 节点宽 30—46 mm、高 10—16 mm，层间距 9—18 mm，节点边线约 0.9 pt。
- 箭头表示依赖/流向；并行任务必须从同一上游分叉，并在共享验证处汇合。
- 删除无信息图标、渐变和大面积装饰底图。

