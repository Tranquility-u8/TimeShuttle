# Kairos 主角母版

从 [Kairos.blend](Kairos.blend) 改模型。T22 的头发、白大褂、双手、眼镜与身体都在这份文件里。菜单和第一章各用一份 UE 网格，共用 [SKM_Kairos.fbx](SKM_Kairos.fbx) 和 `SK_Kairos` 骨架。日常改外形只需重新导出网格。

## 在 Blender 改细节

1. 用 Blender 5.3.1 打开母版。默认显示绑定姿势。选择网格 `SK_Kairos`，激活形态键 `Basis`，在编辑模式下先取消全选，再从顶点组选择部件。
2. 头发用 `Edit.Hair`，手用 `Edit.Hands` 或 `Edit.Palm.L`、`Edit.Palm.R`。其他分组为 `Edit.Face`、`Edit.Glasses`、`Edit.Coat`、`Edit.Cuffs`、`Edit.Armband`、`Edit.Vest`、`Edit.Legs`。这些是选区，导出时自动排除。蒙皮仍由同名骨骼组控制。
3. 改局部轮廓时保留骨架层级和绑定姿势。检查两侧 `Blink` 和六个 `Sleeve` 形态键。改动带形态键的区域后，注意检查形变差值，避免关节或眨眼时弹回旧轮廓。大幅改拓扑、裙摆开衩或骨架比例时，需要另行复查权重、布料映射和武器姿势。
4. 查看菜单步态时，在骨架数据中切换到 **Pose Position**，播放 1–121 帧。骨架动作 `K04_MenuWalk` 与形态键动作 `Morph_K04_MenuWalk` 配对。交付文件保留 11 张内嵌贴图，外部贴图在 [Textures](Textures/)。
5. 保存母版。保留 67 根骨骼及六个材质槽的顺序 `Head / Trousers / Hair / Coat / Trim / Lenses`。普通改模无需替换 [A_Kairos_MenuWalk.fbx](A_Kairos_MenuWalk.fbx)。

## 导出和重导

在包含 `TimeShuttle.uproject` 的仓库根目录运行 PowerShell。若 Blender 未加入 PATH，把第一行换成本机 `blender.exe` 路径。

```powershell
$blender = 'blender'
$stage = Join-Path $PWD ('Saved\KairosExport\' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
& $blender -b --factory-startup --disable-autoexec --python-exit-code 5 -P .\SourceAssets\Characters\Kairos\export_kairos.py -- $stage
```

[导出脚本](export_kairos.py) 在独立进程中读取同目录的母版，检查蒙皮权重总和、手臂和十指的变形骨骼，再转换为厘米单位并以绑定姿势导出。只生成暂存的 `SKM_Kairos.fbx`，不会保存改动到 Blender。先确认终端出现 `Kairos mesh exported` 并检查暂存结果。

1. 保留改动前的母版、FBX 和两个 UE 网格。确认结果后用暂存文件更新本目录同名 FBX。若改过贴图，同步更新 `Textures` 和 UE 对应纹理。
2. 在 UE 5.6 内容浏览器的 `/Game/Characters/Kairos` 中，分别对 `SKM_Kairos` 和 `SKM_KairosPlayer` 执行 **Reimport**。沿用原导入设置、骨架、材质和形态键。若 UE 提示修改骨架层级或替换参考姿势，先取消并检查源文件。不要从菜单网格重新复制覆盖玩家网格，布料绑定保存在玩家网格里。
3. 等待网格编译完成，停止 PIE。在启用了 Python Editor Script Plugin 和 Editor Scripting Utilities 的 UE 编辑器中，从 Output Log 的 **Cmd** 执行下面的命令。将 `<项目根目录>` 替换为包含 `TimeShuttle.uproject` 的绝对路径。

```text
py "<项目根目录>/SourceAssets/Characters/Kairos/check_kairos.py" --refresh-cloth
```

[检查脚本](check_kairos.py) 核对两份网格的来源、骨架、手指、形态键、材质和玩家布料。如果 UE 重导后保留了布料资源但渲染分区失效，`--refresh-cloth` 用原构建参数刷新玩家网格 LOD 0。省略参数只检查。脚本不自动保存。看到 `Checks passed` 后再跑下方验收，定向保存网格。若衣身或滚边数据丢失，先恢复原玩家网格，检查材质分区和拓扑，勿把缺失绑定的版本存为基线。

## UE 入口与验收

| 要修改的部分 | 入口 |
| --- | --- |
| 第一章玩家 | `Map_LabV39 → GM_KairosChapter1 → BP_KairosPlayer → KairosBody`。继承 `GM_FP` 与 `BP_FPCharacter` |
| 相机、武器、手部 | 隐藏的 `CharacterMesh0` 持续运行原动画，保留相机和 `ik_hand_gun`。玩家蓝图的视角事件仅操作 `KairosBody.head` |
| 动画重定向 | `/Game/Animations/Kairos/ABP_KairosChapter1` 使用 `RTG_MannyToKairos`。30 个手指关节跟随原动画，手腕按 Kairos 的掌宽和掌长定位 |
| 白大褂 | 玩家网格 LOD 0 的分区 3 与 4 分别对应衣身和滚边。两者共用布料专用的 `PHYS_KairosCoat` |
| 主菜单 | `Map_MainMenu` 中的 `R01_Kairos` 独立播放 `A_Kairos_MenuWalk` |

### 改手臂时从哪里调

- 手指和肘窝表面形变在 Blender 调权重。若要调整袖长或腕围，连同翻边、内衬和缝线一起改。检查臂带和硬质徽章，保留两者的不同变形方式。
- 持枪时先看 `IK_KairosChapter1` 的手部目标、`lowerarm_l/r` 设置和重定向器的 `Retarget IK Goals`。它们控制手肘和肩部姿势。相机、枪械插槽及动画时序仍由原玩家控制。
- 重定向器中 `Track finger joints and palm anchors` 将 30 个指节对齐到原动画，并用左右中指根部定位两只手。`Fit left palm` 和 `Fit right palm` 调整掌心角度及腕部偏移。最后的 `Follow wrist positions` 和 `Restore forearm offsets` 将前臂扭转骨移到手腕后方，控制袖口。脚本检查这五项的名称、顺序、启用状态和绑定数量。调整骨长时一起复查这些偏移。

### 改衣长或靴子时从哪里调

在 `PHYS_KairosCoat` 中检查骨盆、双侧大腿、小腿和靴子的七个胶囊体。脚部胶囊沿脚跟延伸到前掌，蹲走和抬脚时托开衣摆。`root` 上还有一个随角色移动的薄箱体，顶面位于根骨下方 0.5 厘米，近似脚下的平地。它仅参与衣摆模拟，不承担角色移动或武器命中检测。改动腿长、鞋底或根骨位置后，复查箱体与鞋底的间距。在台阶、坡面和悬空时另看衣摆，箱体不会自动贴合地形。

### 验收

从菜单点击新游戏，检查开场、低头和镜头切换。外部视角检查头发、眼镜、走动和蹲起时的衣摆。从 `Map_LabV39` 出生点直接 PIE 的自由测试模式中装备武器，复查持枪、瞄准、余弹换弹、空仓换弹和换弹后开火。重点观察霰弹枪后坐及低头瞄准时右肘内侧的折叠。主线开场沿用原有武器限制。
