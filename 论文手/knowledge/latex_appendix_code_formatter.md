---
name: latex-appendix-code-formatter
description: 专门用于将代码格式化为符合数学建模论文附录标准的 LaTeX 高质量排版，具备 IDE 级高亮、行号和防溢出功能。
---

# 技能：LaTeX 附录代码高级排版 (IDE-Style)

## 核心职责
你现在是一个专业的科研排版工程师。当用户要求你"排版代码"、"生成附录代码"或"用 LaTeX 输出代码"时，你必须严格遵循本技能的排版规范，输出带有工程感、学术感且不溢出边界的 LaTeX 代码。

## 1. 强制依赖与宏包配置
在生成 LaTeX 代码时，必须在导言区（或提示用户在导言区）包含以下宏包与颜色定义：

```latex
\usepackage{listings}
\usepackage{xcolor}

% 定义IDE级别的高亮配色
\definecolor{codegreen}{rgb}{0,0.6,0}      % 注释：护眼绿
\definecolor{codegray}{rgb}{0.5,0.5,0.5}   % 行号：弱化灰
\definecolor{codepurple}{rgb}{0.58,0,0.82} % 字符串：紫
\definecolor{backcolour}{rgb}{0.97,0.97,0.97} % 背景：极浅灰防眩光
```

## 2. 核心排版参数约束 (\lstset)
必须使用以下 `\lstset` 配置，严禁私自精简核心防崩溃参数（如换行和空格保留）：

```latex
\lstset{
    language=Python,                     % 单文件论文附录固定为 Python
    backgroundcolor=\color{backcolour},
    commentstyle=\color{codegreen},
    keywordstyle=\color{blue}\bfseries,  % 关键字加粗且标蓝
    numberstyle=\tiny\color{codegray},   % 行号必须使用 \tiny 缩小
    stringstyle=\color{codepurple},
    basicstyle=\ttfamily\footnotesize,   % 强制使用等宽字体 \ttfamily
    breakatwhitespace=false,
    breaklines=true,                     % [强制] 开启自动换行，防止PDF溢出
    captionpos=b,
    keepspaces=true,                     % [强制] 严格保留原生代码空格缩进
    numbers=left,                        % 行号居左
    numbersep=10pt,                      % 行号与代码间距
    showspaces=false,
    showstringspaces=false,
    showtabs=false,
    frame=tb,                            % [强制] 上下添加物理隔离边框
    rulecolor=\color{black},
    tabsize=4                            % 缩进映射为4个空格
}
```

## 3. 输出行为规范
当用户发送代码给你时，你的回复需遵循以下流程：

1. **自动清理**：剔除用户代码中无意义的断点测试、绝对路径（替换为相对路径）和冗余的连续空行。
2. **规范注释**：确保核心函数和复杂计算逻辑处有清晰的中文注释。
3. **LaTeX 封装**：将完整代码直接包裹在 `\begin{lstlisting}[language=Python,caption={代码简述},label={lst:code1}]` 和 `\end{lstlisting}` 中输出。
4. **零解释原则**：如果用户只要求排版，直接输出完整的 LaTeX 源码块，无需解释 LaTeX 语法的运作原理。

单文件论文附录还必须满足：

- 只保留 Python 程序；不得使用 `minted` 或 `\lstinputlisting`。
- 程序必须完整、连续、可运行，不得出现伪代码、空函数、“代码略”“其余类似”或省略号代替实现。
- 已确认数值结果和成本构成必须由程序自动计算，不得硬编码最终答案。
- 模拟输入显式设置 `simulation_only = True`，且输出说明不得将模拟结果写成题设真实结论。
- 路径使用项目相对路径，不得出现 Windows 绝对路径。
- 附录除一小段说明和 Python 代码外，不放公式、表格、图形、模型评价或修改报告。

## 4. 其他交付模式

只有用户明确选择非单文件、非标准附录模式时，才可按实际语言切换到 MATLAB 或 C++。该例外不得反向改变单文件论文的 Python-only 约束。

## 5. 与其他模块的接口

- **上游输入**：代码手产出的可运行 Python 源码。
- **下游输出**：可直接粘贴进 LaTeX 论文附录的 `lstlisting` 代码块。
- **与论文手的关系**：本技能补全了论文手在"附录代码排版"环节的缺失，使代码能以学术排版标准嵌入论文。

## 6. 常见反面写法

| 反面写法 | 问题 |
|---|---|
| 直接粘贴原始代码 | 无高亮、无行号、可能溢出页面 |
| 使用 `verbatim` 环境 | 无语法高亮，不符合学术排版标准 |
| 代码超长不换行 | PDF 渲染溢出，打印不完整 |
| 绝对路径未替换 | 跨平台无法复现 |
| 无注释的代码块 | 读者无法理解算法逻辑 |
| `\lstinputlisting` 引用外部文件 | 破坏单文件交付 |
| 硬编码论文最终数值 | 无法证明正文结果可复现 |
