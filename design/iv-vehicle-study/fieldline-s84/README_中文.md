# 山行 S84 / Fieldline S84

这是一辆原创、Immersive Vehicles 风格的双门四座越野车。不是官方车辆的改色或换标：网格、UV与256×256像素图集由本项目独立生成。

## 文件

- `fieldline_s84.bbmodel`：Blockbench可编辑工程，部件分组和单张PNG内嵌。
- `fieldline_s84.blend`：实际Blender场景，包括车门/车轮/引擎盖枢轴与摄影灯光。
- `fieldline_s84.glb`：带贴图的通用三维预览模型。
- `fieldline_s84.obj`及`.mtl`：整车网格，带UV、法线、对象名。
- `fieldline_s84_body.obj`：不含四个行走车轮的车身，后部备胎保留。
- `fieldline_s84_wheel.obj`：原点位于轮心的独立车轮。
- `textures/fieldline_s84.png`：唯一原始像素图集，256×256；使用Nearest/Closest过滤。
- `iv_mount_points.json`：轮心、座位、引擎安装点及开合枢轴的几何记录。
- `model_source.json`：可重建完整模型的几何、UV、零件和枢轴数据。
- `previews/`：实际网格在Blender渲染的四个视图，不是AI概念图。

## 建模内容

方正绿色车身、米白硬顶、双门、4个独立车轮、后挂备胎、轮拱开口、格栅、方灯、转向灯、保险杠、拖车钩、后视镜、雨刷、车顶架与行李；内部有前排座椅、后排座椅、仪表盘、方向盘、换挡杆和踏板。引擎盖下有独立发动机/散热器/电池几何。零件按用途分组，不是一个封死的车壳。

## 编辑与坐标

OBJ和建模数据：X横向，Y向上，Z向车头；1单位按1个Minecraft方块。原点位于后轴稍前方、轮心高度，前轮Z=2.55，后轮Z=-0.12。Blockbench使用16单位/方块，Blender工程已进行轴向转换。

在Blender中旋转`door_left`、`door_right`组的Z轴即可开门；`hood`组X轴控制引擎盖。四个wheel组可独立转动。当前GLB导出为闭合静态姿态，不包含游戏运行逻辑。

## 与Immersive Vehicles的关系

参考实际下载的Forge 1.20.1 IV核心、OCP和OAmP文件结构。按官方OBJ对象、单PNG、幂次分辨率、前向和车轮原点要求准备几何。模型不是可直接丢进mods目录运行的完整车辆包：发动机/轮胎/座椅part定义、碰撞、动画及车辆物理JSON需接入后进行游戏实测。`iv_mount_points.json`是明确的几何接口，不冒充已通过游戏验证的车辆定义。

## 原作与参考分离

参考模组的OBJ、PNG和定义仅用于个人研究，没有加入本原创资产。参考作者权利保留。本文件夹中的新网格和新图集可供本项目编辑与开发。模组与Minecraft名称仅用于说明兼容目标。

## 最终导出检查

`fieldline_s84_iv_body.obj`与`fieldline_s84_iv_wheel.obj`为减少静态对象数量的IV接入版本；保留玻璃、灯和活动部件命名。完整OBJ和Blockbench工程保留细分编辑零件。Blockbench版使用Blender校正后的面顺序和UV，大于四边的凸面拆为三角面。实际官方网页版打开检查见`blockbench_import_receipt.json`及预览截图。

`build_receipt.json`和`render_receipt.json`记录各生成阶段的文件身份，最终交付文件身份以`SHA256_manifest.json`为准。
