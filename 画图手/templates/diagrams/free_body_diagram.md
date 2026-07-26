# 单体自由体图模板

用于单个刚体、节点、构件或微元。模板采用 TikZ 占位符以保留可编辑矢量输出；所有 `{{...}}` 必须由已确认的结构/力学信息替换，未确认项不绘制。

```tex
% 需要: \usepackage{tikz}\usetikzlibrary{arrows.meta,angles,quotes}
\begin{tikzpicture}[
  x=1cm,y=1cm,
  body/.style={draw=#1, line width=0.9pt, fill=white},
  force/.style={-{Stealth[length=3.0mm,width=2.2mm]}, line width=1.2pt, color=gray!75!black},
  component/.style={-{Stealth[length=2.6mm,width=1.9mm]}, dashed, line width=0.85pt, color=orange!75!black},
  auxiliary/.style={dashed, line width=0.7pt, color=orange!75!black},
  axis/.style={-{Stealth[length=2.4mm,width=1.8mm]}, line width=0.8pt, color=blue!70!black},
  motion/.style={-{Stealth[length=2.4mm,width=1.8mm]}, line width=0.8pt, color=blue!70!black},
  leader/.style={line width=0.45pt, color=gray!70!black},
  contact/.style={fill=gray!75!black},
  dimension/.style={{Stealth[length=2.2mm]}-{Stealth[length=2.2mm]}, line width=0.7pt},
  label/.style={font=\small, fill=white, inner sep=1.2pt}
]
  % 隔离对象：用已确认的简化轮廓替换
  \draw[body=gray!75!black] {{BODY_PATH}};

  % 质心/铰点/接触点：只保留真实存在且参与方程的点
  \fill ({{REFERENCE_X}},{{REFERENCE_Y}}) circle (1.0pt)
        node[below right,label] {$ {{REFERENCE_SYMBOL}} $};

  % 接触点：使用实心方形，标签用细引线指向，避免 C、N、f 和分量标签重叠
  % \fill[contact] ({{CONTACT_X}},{{CONTACT_Y}}) rectangle ++(0.07,0.07);
  % \draw[leader] ({{CONTACT_LABEL_X}},{{CONTACT_LABEL_Y}}) -- ({{CONTACT_X}},{{CONTACT_Y}});
  % \node[label,anchor={{CONTACT_LABEL_ANCHOR}}] at ({{CONTACT_LABEL_X}},{{CONTACT_LABEL_Y}}) {接触点 $C$};

  % 坐标轴：统一使用蓝色，不与真实外力混同
  \draw[axis]
        ({{ORIGIN_X}},{{ORIGIN_Y}}) -- ++({{X_AXIS_DX}},{{X_AXIS_DY}}) node[right] {$x$};
  \draw[axis]
        ({{ORIGIN_X}},{{ORIGIN_Y}}) -- ++({{Y_AXIS_DX}},{{Y_AXIS_DY}}) node[above] {$y$};

  % 为每个已确认外力复制一行；G=mg、N、f、拉力、约束反力等统一深灰实线；箭尾必须是作用点
  \draw[force]
        ({{APPLICATION_X}},{{APPLICATION_Y}}) -- ++({{FORCE_DX}},{{FORCE_DY}})
        node[pos=0.72,{{LABEL_SIDE}},label] {$ {{FORCE_SYMBOL}} $};

  % 可选：力的分量、投影线或作用线，仅用于方程需要；统一橙色虚线
  % \draw[component] ({{COMPONENT_START_X}},{{COMPONENT_START_Y}}) -- ++({{COMPONENT_DX}},{{COMPONENT_DY}})
  %       node[pos=0.72,{{COMPONENT_LABEL_SIDE}},label] {$ {{COMPONENT_SYMBOL}} $};

  % 可选：力矩。中心必须是已确认的取矩点/转轴
  % \draw[force]
  %       ({{MOMENT_START}}) arc[start angle={{A0}},end angle={{A1}},radius={{R}}]
  %       node[{{LABEL_SIDE}},label] {$ {{MOMENT_SYMBOL}} $};

  % 可选：运动趋势/速度，统一蓝色，不与真实外力共用线型
  % \draw[motion] ({{MOTION_START_X}},{{MOTION_START_Y}}) -- ++({{MOTION_DX}},{{MOTION_DY}})
  %       node[{{MOTION_LABEL_SIDE}},label] {$ {{MOTION_SYMBOL}} $};

  % 可选：投影/分解/尺寸辅助线，仅用于方程或几何定义
  % \draw[auxiliary] {{AUXILIARY_PATH}};
  % \draw[dimension] {{DIMENSION_PATH}} node[midway,label] {$ {{DIMENSION_SYMBOL}} $};
\end{tikzpicture}
```

填写检查：隔离对象唯一；作用点可定位；`N`、`f` 箭尾落在接触点，`G=mg` 从质心出发；`G\sin\theta`、`G\cos\theta` 使用橙色虚线；坐标轴、速度和运动趋势使用蓝色；力符号与方程一致；整体系统不画内部力；箭头长度若不按比例在图注明示。
