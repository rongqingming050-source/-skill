# 受力分析组合图模板

用于“原结构/几何 + 整体自由体 + 关键构件自由体”的论文级组合图。先在 `../chart_spec_template.yaml` 填写 `force_analysis`，再生成矢量图；未知力、作用点或方向保留为 `null`，不得补猜。

## 输入槽位

```yaml
isolated_body_or_system:
  id: null
  kind: null
  geometry_role: null
state_or_condition: null
analysis_plane: null
coordinate_system:
  origin: null
  x_positive: null
  y_positive: null
  z_positive: null
external_forces:
  - symbol: null
    kind: null
    target_body: null
    application_point: null
    direction: null
    magnitude_scale: not_to_scale
visual_semantics:
  external_forces: dark_gray_solid
  components_and_auxiliary_lines: orange_dashed
  coordinates_velocity_motion: blue
  contact_point_label: leader_line_to_solid_square
internal_forces_omitted: []
application_points_confirmed: false
arrow_length_scale: not_to_scale
equations_supported: []

# 下列槽位用于原结构/组合图，按需填写；不替代上面的统一字段。
components:
  - id: null
    geometry_role: null
constraints:
  - location: null
    type: null
moments: []
dimensions_and_angles: []
```

## 面板组织

```text
(a) 原结构与坐标：构件、连接、接触、尺寸、运动自由度
(b) 整体自由体：系统边界与全部外力/外力矩
(c) 关键构件自由体：穿越局部边界的连接力、局部坐标与力臂
(d) 可选微元/局部放大：仅在推导确需时加入
```

执行规则：

- 每个面板的对象编号、坐标正向和力符号一致；
- 原结构图不承担平衡方程，FBD 不保留被移除的环境实体；
- 整体图省略内部相互作用力，局部图恢复穿越隔离边界的连接力；
- 真实外力统一使用深灰实线；力的分量、投影线和分解线统一使用少量橙色虚线；坐标轴、速度和运动趋势统一使用蓝色；
- 接触点使用实心方形或清晰点标记，标签用细引线指向；`C`、`N`、`f`、`G\cos\theta` 等标签按箭头方向错开，不在接触点附近堆叠；
- 主外力、辅助投影、尺寸线和运动方向按 `../../docs/08_visual_style_spec.md` 使用不同线型；
- 图注必须写分析状态、箭长是否按比例、忽略项以及各面板角色。

## 图注骨架

```text
图 {{编号}} {{对象}}在{{状态/工况}}下的结构与受力分析。
(a) {{原结构与约束}}；(b) {{整体自由体}}；(c) {{局部构件/微元}}。
坐标原点位于{{参考点}}，{{力符号}}表示{{物理含义}}；箭头长度{{比例口径}}，忽略{{已声明作用}}。
```
