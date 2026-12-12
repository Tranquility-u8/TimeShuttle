# Lab R17 · 加宽电梯制作源

`art/build_cab.py` 生成轿厢和门框，`art/build_gallery.py` 生成两排连接墙，`decor/build_decor.py` 生成方盆和分类箱。源文件使用 Blender 4.5.3 的 bpy，依赖本仓库 DoorKit、GlassSideLinks 和 TemporalCalibration/NorthExit 建模库。可在副本中将工程根目录作为 `--` 后的参数。单位为厘米，面向走廊为 +Y，轿厢原点在门槛中点。

对应 UE 资产在 `/Game/Environment/LabR17/Lifts`。以本目录下的 FBX 和 materialpaths.json 为准。旧 SM_LiftPortal 保留供回看。沿用旧双扇门和外呼键。按导入材质槽名称挂接，保留法线，合并网格，不自动建材质或碰撞。轿厢碰撞由 BP_LiftDoor 控制。分类箱和盆栽底座分别有 40×39.2×79.42 和 52.3×52.3×48 厘米的简单盒，避免把叶片当实墙。每面墙 16 个碰撞盒覆盖井道之间、两端凹位和门上空间。重新导入时保留已制作的简单碰撞。原走廊墙面的阻挡仍由关卡结构负责。

`art/cab.hlsl` 使用屏幕本地坐标、楼层、行驶方向和亮度。`art/cab-lights.hlsl` 使用轿厢本地坐标、是否选中与目的地方向。传入 Custom 节点的输入依次命名 Pos、Picked、To。后两者由 Portal 的 Custom Primitive Data 0 和 1 驱动。内屏使用单独的 M_LiftCabDisplay，两个数据槽为当前楼层和行驶方向。固定楼层数字做在两端凹位的网格里，只对应这张图的 1、2 层。更换实体楼层时请一并改造固定标识。

详见[操作、配置和验收](../../../../../Docs/Implementation/lab-lifts.md)。
