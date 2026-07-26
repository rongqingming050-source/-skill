# 模型结构图模板

用于变量依赖、模块关系、因果层级或网络结构。若内容主要是步骤与循环，改用 `algorithm_flowchart.md`。

```mermaid
flowchart LR
    subgraph I["输入层"]
        I1["{{外生输入 / 原始变量}}"]
        I2["{{约束 / 已知参数}}"]
    end
    subgraph M["模型层"]
        M1["{{中间状态或子模型一}}"]
        M2["{{中间状态或子模型二}}"]
        M3["{{核心目标 / 联合模型}}"]
    end
    subgraph O["输出层"]
        O1["{{评价指标}}"]
        O2["{{决策 / 预测 / 方案}}"]
    end

    I1 -->|"{{数据变换或影响关系}}"| M1
    I2 -->|"{{约束关系}}"| M2
    M1 --> M3
    M2 --> M3
    M3 --> O1
    O1 --> O2

    classDef input fill:#EAF3F8,stroke:#0072B2,stroke-width:1px,color:#222;
    classDef model fill:#FBEFE9,stroke:#D55E00,stroke-width:1px,color:#222;
    classDef output fill:#E9F5F0,stroke:#009E73,stroke-width:1px,color:#222;
    class I1,I2 input;
    class M1,M2,M3 model;
    class O1,O2 output;
```

填写规则：

- 节点写对象或模块，边写“传递、约束、影响、聚合”等关系；不要用箭头代替未定义因果。
- 复杂网络只画模块级结构；需要展开的局部结构另成子图。
- 同一层节点使用同尺寸和同语法，变量定义与单位放邻接表，不塞入节点。
- 模块颜色必须配合分组标题或文字，灰度下仍可按位置和边界辨认。

