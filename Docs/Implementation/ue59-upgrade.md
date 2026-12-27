# UE 5.9 工程维护

`ue5.9-upgrade` 从 `708a5501` 升级。使用 5.9 打开本分支的 `TimeShuttle.uproject`。5.6 工作树保留原有引擎和资源，不要把 5.9 保存过的二进制资源复制回去。回退时在独立工作树检出升级前的提交即可。

## 首次构建

Windows 需要 Git LFS、UE 5.9 和 Visual Studio 的 C++ 游戏开发工具。以下 PowerShell 命令在当前分支仓库根目录执行。将 `UE59_ROOT` 设为本机包含 `Engine` 目录的 UE 5.9 安装位置。

```powershell
$project = (Resolve-Path -LiteralPath .\TimeShuttle.uproject).Path
$engine = Join-Path $env:UE59_ROOT 'Engine'
if ((Get-Content -Raw $project | ConvertFrom-Json).EngineAssociation -ne '5.9') { throw 'Wrong project' }
$version = Get-Content -Raw (Join-Path $engine 'Build\Build.version') | ConvertFrom-Json
if ($version.MajorVersion -ne 5 -or $version.MinorVersion -ne 9) { throw 'Wrong engine' }
git lfs pull
if ($LASTEXITCODE -ne 0) { throw 'Git LFS pull failed' }
& "$engine\Build\BatchFiles\Build.bat" UnrealEditor Win64 Development "-Project=$project" -WaitMutex -NoEngineChanges
if ($LASTEXITCODE -ne 0) { throw 'Editor build failed' }
& "$engine\Binaries\Win64\UnrealEditor.exe" $project
```

要使用可选编辑器工具 `LabAuthoring`，构建和启动编辑器时均追加 `-EnablePlugins=LabAuthoring`。常规游戏流程不依赖此工具。

## 升级涉及的资源

- Blueprint Assist 更新枚举格式化、引擎委托和包保存状态接口。GetTheMeaning 使用新的材质输入迭代器。Blockout Tools 更新版本与颜色常量。LabAuthoring 显式转换 JSON 键名。SceneBridge 与 AssetBridge 在 5.9 内置 Python 中加载。
- `ApexDestruction` 和 `XRBase` 仅在编辑器中启用，用于资源包示例。旧破坏示例用有效的蒙皮网格接口设置模型，调试编号改用引擎文字。它仍是旧 APEX 示例，未移植为 Chaos 破坏系统。Ultimate Fire 示例使用旧输入映射，主角沿用 Enhanced Input。
- `BP_TinyFire`、`BP_SmallFire`、`BP_MediumFire`、`BP_LargeFire` 在 BeginPlay 确认场景有风源后再读取风速。构造图的随机材质编号从 1 到数组长度，手动选择沿用原编号。
- `BP_AIController` 清除失效的 `PawnActionsComponent` 序列化引用。刷新玩家和敌人共 56 个 Manny、Quinn 姿势。重定向 `CR_Mannequin_FootPlant` 的预览网格和骨架。
- 保留体积火焰，清理三张虚拟贴图被忽略的缩放值，保留尺寸上限。`08_-_Default` 材质实例启用 Nanite。Epic 和电影级阴影每像素最多处理 32 盏灯，需额外瞬时显存。
- 第一章与训练室使用 5.9 重建静态导航。修改导航区域后执行 Build Paths，保存并重新打开关卡验证。编辑器后台自动重建可能掩盖未保存的导航数据。

## 回归入口

| 入口 | 检查内容 |
| --- | --- |
| `Map_MainMenu` → New Game | 菜单 Kairos 行走，进入 `Map_LabV39` 主线，开场对白和火焰可见。 |
| `Map_LabV39` 直接 PIE | 自由测试模式，`GM_FP` 生成 `BP_FPCharacter`。检查移动、瞄准、射击、换弹、时停恢复及工作人员寻路。 |
| `Map_TrainingRoom` | 教程提示、玩家和导航路径正常。 |
| `UltimateFirePackVol1_DemoGym` | 第三人称角色可跳跃。无风源时保留火焰原始配置，有风源时计算风向，随机材质不越界。 |
| Win64 Development | 按 `DefaultGame.ini` 的三张地图打包，验证菜单进入主线和训练室单独启动。 |

`ABP_FP_ArmsProcedural` 的两个 `DefaultSlot` 分属瞄准和非瞄准路径，自动武器与霰弹枪会动态使用同名插槽。5.9 运行时仍提示重复注册。调整此图前需在两种瞄准状态下回归武器动作。
