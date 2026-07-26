# 算法流程图模板

只表达执行顺序、分支、循环和停止条件。公式推导留在正文，节点只保留决定流程的关键量。

```mermaid
flowchart TD
    S(["开始"])
    I[/"输入：{{真实数据、初值、参数}}"/]
    P["{{预处理 / 初始化}}"]
    C["{{一次核心计算或更新}}"]
    D{"{{终止条件是否满足？}}"}
    U["{{更新状态、搜索区间或迭代计数}}"]
    O[/"输出：{{结果、指标、日志}}"/]
    E(["结束"])

    S --> I --> P --> C --> D
    D -->|"是"| O --> E
    D -->|"否"| U --> C

    classDef terminal fill:#F2F2F2,stroke:#4D4D4D,stroke-width:1px,color:#222;
    classDef io fill:#EAF3F8,stroke:#0072B2,stroke-width:1px,color:#222;
    classDef process fill:#FBEFE9,stroke:#D55E00,stroke-width:1px,color:#222;
    classDef decision fill:#FFF3D9,stroke:#E69F00,stroke-width:1px,color:#222;
    class S,E terminal;
    class I,O io;
    class P,C,U process;
    class D decision;
```

检查规则：

- 判断出口必须就近标“是/否”或具体条件，循环返回明确节点。
- 主阅读方向固定为上→下；回路走外侧，避免穿过节点。
- 嵌套算法用分组框区分外层搜索与内层优化；超过两个回路时拆子流程。
- 节点正文优先 1—3 行，每行约 12 个汉字以内；最终字号不低于 7 pt。

