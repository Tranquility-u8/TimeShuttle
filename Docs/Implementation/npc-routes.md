# 非战斗 NPC 的摆放与任务接入

2026-12-12 · UE 5.6.1 · NPC-001

## 先试玩两段引导

打开 `/Game/Tests/NPC/Map_NPC_Routes`，从 Player Start 点 Play。示例用引擎的 DefaultPawn，鼠标转向，WASD 移动。保持接近地面，飞得太高也会离开引导员的检测范围。

![三类 NPC 的示例关卡](npc-routes/gallery.png)

近处角色坐在地上休息，左边的巡逻员来回走，右边的引导员已经收到任务，等你靠近。跟着他到 A，再走向 B。半路停下，等他走出检测范围，再靠近他。观察他是否继续前往刚才那一个点。到 B 后他应留在原地。

示例关卡位于 Tests。没有改正式关卡、默认启动地图或打包列表。要在主线中使用，只需在目标地图中摆放所需实例，并在目标任务上配置引导步骤。

## 三个可拖入关卡的蓝图

在内容浏览器打开 `/Game/Blueprints/NPC`。三种角色均继承 `BP_NPC_Default`，默认使用项目的 Manny Simple 模型。

| 场景 | 拖入的蓝图 | 实例设置 |
| --- | --- | --- |
| 地面休息 | `BP_NPC_Rest` | 让胶囊底部贴齐地面，绕 Z 轴转向。胶囊半高 48 cm，网格相对 Z 为 −48 cm。 |
| 往返巡逻 | `BP_NPC_Patrol` | 指定一条独立的 `Patrol Route`。在首点附近摆放角色，按需调节 `Walk Speed`。 |
| 任务引导 | `BP_NPC_Guide` | 在 `Guide Routes` 数组中按顺序加入每段路线。父类的单条 `Patrol Route` 留空。任务启动时自动选中对应段。 |

![Manny 地面休息循环的 PIE 截图](npc-routes/seated.png)

休息角色使用单节点播放 `/Game/Animations/NPC/A_NPC_GroundSitIdle`，循环开启，播放倍率 0.55。自动 AI 占有已关闭，默认 AIController 为空。替换成身高或骨架不同的角色时，检查臀部、脚跟和网格相对位置。地面倾斜或凹凸时需要手工校正。

## 画一条可走的路线

1. 确保行走区域被 NavMeshBoundsVolume 覆盖，地板有可行走碰撞。改完导航范围后执行 Build Paths。
2. 拖入 `Routes/BP_NPC_PatrolRoute`，把起点放在可走地面。选中根组件 `PathSpline`，选取末端控制点并按住 Alt 拖出新点，依次设置拐角和终点。每段至少保留两个不同的点。
3. 让所有控制点落在同一条可达的导航区域内。试着从拐角前后各走一次，必要时在门口、沿墙处补点。只调整切线无法要求角色贴着曲线行走。
4. 为每个独立行走的 NPC 分配自己的路线 Actor。相同走廊可以复制一份路线。两个角色共用同一个路线 Actor 会共用索引和方向。
5. 多段引导可把上一段终点与下一段起点摆在同一位置。若两点不重合，下一次启动会先导航到新段首点。重新启动同一段会从首点开始，单纯离开 Box 再回来则保持当前目标。

### 原片与工程的对应关系

参考 Ali Elzoheiry 的 [Smart Enemy AI 第 2 集](https://www.youtube.com/watch?v=WFV5IewGks8)。只沿用路径、行走、无路线待机及停止移动部分。

| 原片位置 | 本工程入口和行为 |
| --- | --- |
| [02:35 路线](https://www.youtube.com/watch?v=WFV5IewGks8&t=155s) · [06:54 换向](https://www.youtube.com/watch?v=WFV5IewGks8&t=414s) | 路线 Actor 保存 `PatrolIndex` 与 `Direction`，初始为 0 和 +1。每次先相加，到末点改为 −1，到 0 改为 +1。三个点按 0 → 1 → 2 → 1 → 0 往返。 |
| [07:47 取点](https://www.youtube.com/watch?v=WFV5IewGks8&t=467s) · [12:11 接口](https://www.youtube.com/watch?v=WFV5IewGks8&t=731s) | 通过 `BPI_NPC_Route.GetPatrolRoute` 取得路线。调用 `GetSplinePointAsWorldPosition` 按索引获取世界坐标，交给原生 AI MoveTo。两点之间由 NavMesh 寻路。 |
| [13:49 移动](https://www.youtube.com/watch?v=WFV5IewGks8&t=829s) · [16:13 刹车](https://www.youtube.com/watch?v=WFV5IewGks8&t=973s) | `BTT_NPC_MoveAlongPatrolRoute` 的到达半径为 10 cm，Stop on Overlap 关闭。保留路径加速度，关闭固定刹车距离。普通巡逻在移动成功或失败后都推进一次索引。 |
| [22:38 步速](https://www.youtube.com/watch?v=WFV5IewGks8&t=1358s) · [25:19 行为树](https://www.youtube.com/watch?v=WFV5IewGks8&t=1519s) | Selector 首选有路的 Sequence，移动后执行 `BTT_NPC_SetWalkSpeed`。没有逐点等待。无路分支 Wait 10 秒。首点前使用 CharacterMovement 的 Max Walk Speed，之后读取 Walk Speed，两者默认均为 100 cm/s。要改变首段速度，可在角色子类同步调整两处。 |
| [37:48 中断](https://www.youtube.com/watch?v=WFV5IewGks8&t=2268s) | Receive Abort AI 立即 Stop Movement。有未返回的移动结果时，由旧回调结束中断，避免快速换段时把旧结果交给新段。 |

## 接入 MissionFlow

![玩家跟随引导员从 A 前往 B](npc-routes/guide.png)

参照 `/Game/Tests/NPC/BP_NPC_DemoMission`。它是现有 `BP_MissionFlow` 的子类，示例中的两个任务使用同一个引导员。

1. 在自己的 MissionFlow 蓝图中添加组件 `AC_Task_GuideNPC`，位置是 `/Game/Blueprints/NPC/Missions`。每个需要启动的路径段使用一个组件。
2. 在关卡里的 MissionFlow 实例上，把 `Roles` 的 `Guide` 指向场景中的引导员。要同时配置多人，给不同 NPC 分配不同的角色名，并在对应组件填入相同的 `Guide Role`。
3. 组件按下表设置。索引从 0 开始。已有剧情里，将前一任务的 Next Step 指向 EscortA 即可。可以在两段之间插入对话、门禁或其他任务。
4. 任务默认在玩家离开检测范围时继续等待。若设置了正数 Timeout Seconds，等待也计入超时。需要失败分支时配置 Failure Step，清理逻辑会释放本任务拥有的请求。

| 组件 | Step Id | Guide Role | Segment Index | Next Step |
| --- | --- | --- | --- | --- |
| EscortA | EscortA | Guide | 0 | EscortB |
| EscortB | EscortB | Guide | 1 | None |

引导员的 `PlayerBox` 半尺寸为 420 × 420 × 150 cm，跟随 NPC 移动和旋转。可在子类或实例上调整 Box Extent。碰撞配置为 Trigger，开启 Generate Overlap Events。检测对象是本地 0 号玩家的 Pawn。隔墙仍可能处于同一 Box，符合仅使用碰撞范围的约定。若要在狭窄走廊跟随更紧，可优先缩小横向半尺寸。

### 从普通蓝图触发

持有 `BP_NPC_Guide` 引用后直接调用 `StartGuidance(SegmentIndex)`。保存返回的 Ticket。返回 0 表示正在执行其他请求、下标越界、路线为空或控制点不足。正数表示本次请求已受理，玩家尚未进入范围时会原地等待。

- `ArrivedId == Ticket` 且 Ticket 为正数时，这一段已成功。当前实现以引导员抵达终点为准，玩家仍在附近即可，无须踩中终点。
- `Guiding` 为真且 `RequestId == Ticket` 表示该段仍在执行。离开时 TravelAllowed 变为假，索引保持原值。
- 调用 `CancelGuidance(Ticket)` 可取消自己的请求。旧 Ticket 不会取消新请求。需要串联步骤、记录失败或重试时优先使用任务组件。

## 扩展入口

| 资产 | 职责 |
| --- | --- |
| `BP_NPC_Default` | Character 公共层，提供路线引用、行走速度、移动权限和移动结果入口。 |
| `BP_NPC_Patrol`、`BP_NPC_Guide` | 配置独立 AIController 和行走动画。引导子类重写 ProcessMove，校验实际到达距离，到终点即停止。 |
| `BP_NPC_AIController`、`BT_NPC`、`BB_NPC` | 占有时启动行为树。CanMove 条件观察两个分支，玩家返回时能立即中断待机。未接入 Enemy、听觉、视觉和攻击逻辑。 |
| `BPI_NPC_Route`、`BTD_NPC_HasPatrolRoute`、两个 BTT | 将路线查询、可用性、移动与速度分开。添加其他移动策略时可覆盖 ProcessMove，保留取点接口。 |
| `ABP_NPC_Locomotion` | 水平速度驱动 MM_Idle 和 MM_Walk_Fwd。提取后忽略根位移，位移由 CharacterMovement 控制。更换骨架时需要兼容的行走动画及坐姿动画。 |
| `AC_Task_GuideNPC` | 只负责解析角色、申请路径、检查结果和清理，复用原有任务系统的取消、超时及后续步骤。 |

需要新的巡逻员外观时，从 Patrol 建子类。需要新引导员时，从 Guide 建子类。要增加另一种移动角色，可从 Default 派生，配置 AIController、Placed in World or Spawned 和动画蓝图，按需要重写 ProcessMove。普通巡逻员、引导员都不应继承项目中的敌人基类。

### 排查顺序

- **完全不动**　检查 NavMesh、路线的点数、角色是否占有、当前实例的 Patrol Route 或 Guide Routes，以及 CanMove。任务引导再检查角色绑定和 Segment Index。
- **走到拐角就停**　检查 PlayerBox 是否随角色转向移出了玩家，检查下一点是否在可达区域。普通巡逻会跳过失败点，引导会向任务报告失败。
- **终点判定**　AI MoveTo 的半径与引导结果的保护阈值职责不同。后者默认要求水平距离不超过 65 cm、高度差不超过 140 cm，用于阻止导航部分路径误报。垂直差包含角色胶囊中心离地高度。需要精确停靠时先检查控制点位置与导航投影。
- **换模型后悬空**　检查胶囊半高、Mesh 相对位置和动画骨架。默认坐姿按平地校准。

## 来源与验证

地面动作取自 Quaternius 的 [Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html)，单条动作由 [KinemIQ 分发](https://kinemiq.app/animations/groundsit-idle-loop/)，标注为 CC0 1.0。归档见 `SourceAssets/NPC/GroundSit/`，含原始 GLB、来源元数据和重定向至项目骨架的 FBX。该许可仅指下载的原动作。导入动作长度 1.333 秒，41 帧，循环按 0.55 倍播放。

2026-12-12 在 UE 5.6.1 中完成编译、定向保存、重新加载与 PIE。[验证汇总](npc-routes/verification.json)列出 31 项检查。示例地图及临时的 GM_FP 场景都验证了两段任务。后者使用 BP_FPCharacter、正常音频和 BP_ReverseSystemManager，另放了一名未指定路线的巡逻员。脚本只为测试移动玩家、触发边界条件并记录数据。两次离开范围后的稳定采样均约 2.93 秒，期间引导员位置和目标索引均不变。补测包括中途取消、立即切换、无效段、不可达目标与单点路线。

一次测试临时禁用了声音且缺少回溯管理器，导致既有玩家与回溯蓝图报空引用。补齐环境后完整复测没有 PIE 报错。主线地图、原有 Enemy 行为树、任务基类和项目配置未改。当前范围是本地单人模式，未验证多人同步、打包、正式场景逐点通行或玩家更换 Pawn 时的引导交接。
