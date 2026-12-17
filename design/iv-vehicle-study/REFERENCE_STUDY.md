# Immersive Vehicles 实际模组拆解与原创车型研究

## 已实际下载和读取

2026-12-17从作者Modrinth发布源下载三个Forge 1.20.1文件。检查发布元数据、大小、官方文件哈希及ZIP CRC后读取资源；没有执行JAR程序。

|模组|实际文件|字节数|SHA-256|
|---|---|---:|---|
|Immersive Vehicles核心|Immersive-Vehicles-1.20.1-25.0.0.jar|6856128|8205be492cb27899a72f802f8f402a0296f5c876e6b9b3a3ea350e1c413a9684|
|官方内容包OCP|MTS Official Pack-1.20.1-V30.jar|71293573|aac46a9aa9a30009ab010391faf11e5fc1a5a22456cc01d67b54dd2fb590284f|
|官方汽车扩展OAmP|OAmP-1.20.1-V4.jar|35843729|222bc9e38e3b242c513ee7b5e3ada668cf1c4b999eb19e296c8396c0ed950a3c|

运行记录：https://github.com/g2066203208-beep/voxel-frontier/actions/runs/50029210536

原始研究工件17102069227共113289337字节，SHA256 `5e36982598abdbc3fbcdda8a3c4f3ec76c730d1b73b741bac55c2ba0ab8e3b9d`。下载回读后解包，真实车型PNG、OBJ和JSON已查看。研究工件仅短期留存；作者原始发布渠道见文末。

## 真实模型和车身贴图统计

面数按OBJ各面的n−2计为三角面；官方车辆车身与模块部件分开，不能把车身统计误称为装齐全部轮胎、座椅等部件后的面数。

|实际OBJ样本|顶点数|原多边形面|等效三角面|OBJ对象数|实际车身PNG|
|---|---:|---:|---:|---:|---|
|OCP scout.obj|1264|896|1792|36|256×256|
|OCP fordmustang69.obj|3140|2164|4304|48|512×512|
|OAmP camaro.obj|3325|1998|3809|49|512×512|
|OAmP escargot.obj|4100|2225|4322|51|512×512|
|OAmP stationmerc.obj|3822|2528|4988|58|以实际发布PNG为准|

实际车身PNG位于`assets/<pack>/textures/vehicles/`；`textures/items/`的32×32图标不是车身材质。已特别核对Scout、Mustang、Camaro、Escargot的车身图集，不拿物品图标代替研究对象。

## 学到并用于新车的做法

- 轮廓用少量折面描述，轮胎保留可辨识棱面；细小筋条、灯罩、缝线以像素完成。
- 一张PNG图集含车漆、玻璃、橡胶、仪表和灯罩。换色共用UV布局；参考图集还有污渍/霜层区域，不能误当成车身几何。
- 真实车辆OBJ不是一体封闭盒子：车门、发动机罩、灯、玻璃和控制件按对象命名。车轮、座椅和发动机常由JSON部件槽装配。
- 官方格式为OBJ对象和贴图；不依靠MTL的纯色材质作为游戏颜色。PNG采用幂次尺寸；透明对象与灯对象按模组命名习惯区分。
- 汽车原点位于后差速器附近或稍前方，后轮应在原点之后；不能把几何原点随便设在车头。

## 原创Fieldline S84

森林绿车身、米白硬顶、双门四座、车顶行李架及后挂备胎。已有作者代码生成202个可编辑网格件、15个装配分组、3478个三角面和256×256原创PNG。车身、四个轮心、车门、引擎盖、转向盘、仪表、座椅、踏板、发动机和散热器均有独立几何或分组。

这不是官方Scout改色：网格和图集由本项目独立创建，作者车身OBJ/PNG没有拷入新车。单张图集与低面数语言来自研究，不复制原作具体像素与网格。

最终可编辑模型交付包含Blockbench、Blender、OBJ+MTL、GLB、纹理、源代码和真实Blender渲染。物理参数、碰撞和部件JSON尚须整合后进行游戏内测试；挂点JSON只记录实际几何位置。

## 原始来源与权利

三个项目发布页均标示All Rights Reserved。原始资产作为个人研究资料保留作者来源；原创车型包不包含这些第三方资源。

- https://modrinth.com/mod/immersive-vehicles
- https://modrinth.com/mod/immersive-vehicles-official-content-pack
- https://modrinth.com/mod/immersive-vehicles-official-automobile-pack
- https://github.com/DonBruce64/MinecraftTransportSimulator/wiki/Pack-Making-Models-Model-Requirements
- https://github.com/DonBruce64/MinecraftTransportSimulator/wiki/Pack-Making-Models-Translucency
- https://github.com/DonBruce64/MinecraftTransportSimulator/wiki/Pack-Making-General-File-Structure

研究代码：`inspect_mods.py`；原创建模代码：`build_s84.py`；真实场景导出与渲染：`render_s84.py`。本任务在独立design分支，与CAE论文目录分离。
