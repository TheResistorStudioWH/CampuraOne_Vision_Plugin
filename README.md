# Campura One · 可选视觉分析插件 / Optional Vision Analysis Plugin

[中文](#中文) · [English](#english)

---

## 中文

**v0.2 / 2026-10-20：从头重做的等候时间试算原型。** 商户自行选择下载、安装和启用，独立目录、独立 Git 仓库。正式产品目标是 Windows 与 macOS。当前交付是需要 Python 的源码试算器，尚未提供普通商户可直接安装的签名安装包。

按商业转型规划，本插件属于暂缓投入方向：仅在商户端与学校试点确有需求时才继续推进。

当前实现：纯计算模块、八个模拟场景、本机界面、订单去重与并行排程、餐饮到店/预订及零售到店区间、匿名时长样本的分位数更新、缺失/过期降级。没有训练模型、模型权重或云端请求；模拟的是未来适配器提供的结构化数据。**本版没有摄像头采集、视频预览、实际视觉识别，也没有真实订单、页面浏览或地图接口。**

原 v0.1 的合成视频与简易计数代码已从当前工作树移除，保留 Git 历史用于恢复。清理前整个仓库约 504 KB，未发现训练权重/检查点；不能把此次清理描述为释放了大型训练模型。商家 Flutter、学生端、PHP 和生产环境未改动。

### 1. 先运行

需要 Python 3.9+；运行仅使用标准库，不下载依赖、模型或视频。在本仓库目录执行：

macOS：

```sh
python3 run.py
```

Windows PowerShell（待 Windows 实机验证）：

```powershell
py -3 run.py
```

默认打开浏览器；也可用 `python3 run.py serve`（Windows 将 `python3` 换成 `py -3`）只启动服务，再打开终端给出的完整地址。`Ctrl+C` 停止。地址含本次进程的短期令牌，只监听 `127.0.0.1`。刷新页面会清除页面内存中的令牌，请从终端地址重新打开。

界面左侧选择场景、修改制作能力和地图路程，右侧分别显示当前人数与三类时间。默认服务时长浮动 ±20%，**这是可改的工程情景假设**。将浮动设为 0，可复现固定时长例题。高级 JSON 可以改已接订单、预订单状态、未来到达率、覆盖区域和匿名样本。

模拟快照也有有效期，界面每 10 秒重新检查，过期后隐藏相关总 ETA。「刷新模拟快照时间」明确模拟一次新观测，保留示例数值；不是重连摄像头。相邻数据的生成时间应尽量一致。截止本版，TTL 内的快照按当前状态近似计算，**不会把重复显示同一份快照当作服务进度事件，也不是逐秒倒计时**。有效期本身不构成准确性保证。

命令行也可试算：

```sh
python3 run.py example dining > /tmp/campura-demo.json
python3 run.py estimate /tmp/campura-demo.json
```

Windows 可用 `py -3 run.py example dining | py -3 run.py estimate -`。纯计算入口：`campura_vision.estimator.estimate(data, now=带时区的datetime)`，可注入时钟做可重复测试。

### 2. 产品口径

| 场景 | 起点 → 终点 | 第一版显示 |
| --- | --- | --- |
| 餐饮现在到店 | 进店 → 排队点单 → 可取餐 | 到店后等待范围 |
| 餐饮按路线到店 | 地图预计到店时刻 → 排队点单 → 可取餐 | 路程单列，只用来预测未来店况 |
| 餐饮预订 | 原线上下单时刻 → 可取餐 | 未确认显示「待确认」；确认后保留原起点，同时显示剩余时间 |
| 自选零售到店 | 进店 → 挑选 → 排队结账完成 | 总范围、分段和拥挤程度 |
| 自选零售预订 | — | 本版不提供 |

「当前排队人数」始终独立展示，不叫预计等候时间。店内总人数可能包含逛店、陪同、候餐的人；不能把它直接与已接单数相加。一个人不必然产生一单，多人也可能合一单。

因此模拟接口另有 `service_queue`：**尚未成为已接订单的点单交易，或尚未结账的零售交易**，包含等待交易数和服务中交易的剩余时间。它与原始 `queue_people` 分开。没有交易单位/进度依据，就保留人数与其他可算分段，停止总 ETA。后续可由人工计数、已校准的分组估计或服务事件提供；当前不声称相机已经能分组。

### 3. 计算方法

专业上，这是「需求预测 + 多服务台排队/排程 + 场景分析」。画面计数、转化率校准和订单制作排程是不同环节。本版计算可解释的有限情景，不使用黑箱模型直接猜分钟数。

#### 3.1 已确认订单与并行制作

令：

- `B`：已接且未完成的订单数，线上/线下统一按稳定订单 ID 去重。
- `d`：每一单的制作时长，单位分钟，商家填写。
- `c`：同时可制作的订单数，即并行工位数。
- `v`：时长浮动比例；情景服务时长为 `d × (1−v)` 或 `d × (1+v)`。

全部积压订单都尚未开始、各单相同、没有插队时，新确认一单的简化检查公式：

```text
W = ceil((B + 1) / c) × d
B = 7 + 9 = 16，d = 1.5，c = 2
W = ceil(17 / 2) × 1.5 = 13.5 分钟
```

这不是「16 单都必须串行做完」。默认 ±20% 时，同一例题的制作情景范围为 10.8–16.2 分钟；到店还可能有点单过程，因此不能把这个数直接当到店总时间。

实际代码用最早空闲工位堆：

```text
已有制作中订单：每个占一个工位，以 remaining_minutes 表示剩余工作
空闲工位：可用时刻为 0
按 accepted_at、订单 ID 稳定排序排入已确认等待订单
对订单 i，选择最早空闲的工位 k：
  start_i  = max(arrival_i, available_k)
  finish_i = start_i + duration_i
  available_k = finish_i
```

事件是插件自有的**模拟状态快照协议**，不是现有 PHP 字段：同 ID 取 `updated_at` 最新记录；同时间相互冲突的状态会阻断订单 ETA。`pending` 未进入制作积压；`ready`/`cancelled` 不计积压；`preparing` 必须有剩余时长且数量不能超过工位数。线上线下重复的同一 ID 只计一次；若外部系统给同一笔交易两个 ID，必须由未来适配器先建立统一 ID，本模块无法凭人数识别重复订单。

实际指定的已确认预订单不再额外插入一单，使用其原队列位置：

```text
预订剩余等待 = 该订单预计可取时刻 − 当前时刻
预订总等待   = 已经过去的下单时间 + 剩余等待
```

未传 `preorder_order_id` 时展示「现在预订并立即确认（试算）」；这不表示真实订单已接单。确认时间不确定的真实 pending 订单没有 ETA。已完成订单仅在提供 `ready_at` 时显示实际总耗时。

#### 3.2 未来到店、路上的新订单与点单队伍

`A` 为地图路程分钟数；`A=0` 是现在到店。未来需求输入分开：

- `online_orders_per_minute`：未来新增、直接确认的线上订单。
- `walk_in_orders_per_minute`：未来进入点单队伍的交易，**未包含在已接订单内**。

每个都有 `[低, 高]` 两个情景。当前它们全是明确填写的模拟值，没有「页面浏览 10 人 = 1 单」之类编造的系数。未来可用已确认订单的完整时间窗记录估计线上到达率，用本店匿名客流与成交的配对统计估计到店转化；浏览人数只在取得本店校准记录后加入。当前不实现该回归模型。

在一个情景内以间隔 `1/λ` 生成交易：第一笔在 `1/λ` 分钟；`λ=0` 表示此情景没有新增。**这是确定性的情景输入，不是泊松采样、概率保证或突发拥挤上界。**

1. 从当前待点单交易/服务进度出发，按点单工位排程。
2. 路程中在 `A` 之前加入的交易先排队，目标顾客在 `A` 入队。
3. 这些点单交易在点单结束后才成为厨房订单，避免与已确认积压重复。
4. 目标点单结束时刻记为 `T`；把 `T` 之前确认的线上订单及更早点单完成的到店交易加入厨房模拟。
5. 目标订单插入后，后来的订单不让它变慢，遵守先确认先制作。

```text
W_arrival(A) = ready_target − A
            = (T − A) + (ready_target − T)
```

路程 `A` 不加入显示的等待。例：16 单积压、两工位、1.5 分钟/单、无新订单、无点单队伍、点单 0.5 分钟，30 分钟后到达时原积压已做完，到店后等待是 2 分钟，而非 32 分钟。

同时刻到达的其他交易在目标前处理；订单 `accepted_at` 相同用 ID 排序。所有情景采用相同的这一规则。点单结束超过 120 分钟时停止总预测，提示超出窗口。

#### 3.3 自选零售：挑选后再看收银队伍

`S` 为挑选时长，`A+S` 是顾客进入收银队伍的预计时刻。当前队伍与未来收银到达交易按收银工位排程：

```text
W_retail(A) = S + checkout_wait_and_service(A + S)
            = checkout_finish_target − A
```

不能把当前队伍完整地加在 `S` 后面：挑选期间队伍可能已经消退，也可能有新顾客先结账。`checkout_arrivals_per_minute` 是其他顾客未来加入收银队伍的交易率，包含已在店内购物的人；**不能再把店内总人数加一遍**。

当前工程初值为 **1–6 分钟**，明确「未按本店校准」。[深圳零售建筑实地研究](https://www.sciencedirect.com/science/article/abs/pii/S0360132321002432)研究的是在店总时长，不能证明纯挑选时长是 1–6 分钟；这里只把它作为待验证的宽初值，不声称代表所有校园小店。

匿名样本更新：

- 输入只接收 `{ minutes, space_occupancy_ratio }`，不需要人脸、顾客 ID 或轨迹。
- 将空间占用比例 `<0.25`、`0.25–<0.60`、`≥0.60` 分为三档；这些是工程展示阈值，非消防容量/拥挤安全判断。
- 只匹配当前拥挤档，最多 500 个样本；样本快照有效期 7 天。调用方负责构造该时间窗数据，本版不持久化样本。
- 匹配样本少于 30：仍用 1–6 分钟。30 个及以上：取线性插值的 P10–P90 范围。
- 本版这些样本也是模拟的，界面不会把它们写成实店验证。P10–P90 是样本描述，不是新顾客等待时间的 80%/90% 保证。
- 拥挤仅用于选择同条件样本；没有证据时不乘任意「拥挤系数」。30 样本/7 天/阈值都需后续实店评估。

样本未来可来自经授权、短时匿名的「进入购物区域 → 加入收银区域」，完成后只保留耗时与拥挤档，删除会话内跟踪 ID；不能从任意一张静态图推得这个耗时。

入口、购物区、收银区任一区域不可见，或画面用途未确认：不输出零售总时间。可见收银区且有交易依据时仍可显示条件性的结账分段；挑选工程初值始终标为假设，不伪装成观察结果。

#### 3.4 区间如何产生，何时失效

餐饮枚举制作时长系数、点单时长系数、线上到达率、到店到达率的端点组合。零售枚举挑选时长端点、收银时长系数、收银到达率端点。对各情景结果取最小/最大值，向外取整至 0.1 分钟。子区间极值可能来自不同情景，**不能简单相加子区间端点来重建总区间**。

这是有限情景包络，未证明覆盖全部中间参数，也未包含突发大单、不同菜品、批次烹饪、缺货、插单、人员变化、弃队等影响。正式店铺展示精度应在真实误差评估后决定；当前小数用于可检查的试算，不表示预测精确到秒。

| 数据 | TTL | 缺失/过期时 |
| --- | --- | --- |
| 视觉汇总、交易队伍 | 30 秒 | 人数标过期；相关到店总 ETA 停止 |
| 订单快照 | 60 秒 | 停止餐饮制作/预订总 ETA；点单段可保留 |
| 未来需求情景 | 60 秒 | 不假设未来需求为零；停止依赖它的总 ETA |
| 聚合页面浏览人数 | 60 秒 | 标过期；当前版本从不用于数值转化 |
| 匿名挑选样本 | 7 天 | 回到明确未校准的工程初值 |
| 地图时间 | 本次输入的 0–120 分钟 | 没有时仅保留「现在到店」；未来接入需另加路线数据有效期 |

时间要求带时区 ISO 8601；未来超过 5 秒的观测提示时钟问题。拒绝 NaN、无穷值、负数、非整数工位、逆序范围等非法输入。已接订单快照必须 `complete=true`，并含全部未完成订单；不能把不完整的接口分页当作完整积压。

### 4. 输入、输出与本机接口

自有输入模式：`schema_version=1, mode=simulation, kind=dining|retail`。完整样例由 `run.py example` 生成，字段与实现见 [samples.py](src/campura_vision/samples.py) / [estimator.py](src/campura_vision/estimator.py)。当前没有接管或新增现有业务 API 合同。

| 输入 | 内容与来源 |
| --- | --- |
| `capacity` | 每单制作时长/并行工位、每次点单或结账时长/工位、情景浮动比例 |
| `orders` | 完整模拟订单状态事件：ID、渠道标签、下单/确认/更新时间、状态、制作剩余时间 |
| `vision` | 模拟画面用途、覆盖区域、人数、可用地面占用比例；未知字段不授予能力 |
| `service_queue` | 模拟待办交易数、不含等待者的当前服务剩余时长数组、ordering/checkout、transactions 单位 |
| `forecast` | 模拟未来到达率范围；线上订单/到店点单/零售收银分别定义，不能重复计入 |
| `page_views` | 模拟的近期聚合活跃浏览人数；只展示，无身份数据 |
| `arrival_minutes` | 模拟地图预计路程；不读取学生定位 |
| `calibration` | 有限匿名耗时样本；当前仅内存计算 |
| `preorder_order_id` | 可选：定位某个已存在的模拟预订单；不填则是假设立即确认的新单 |

输出包括：三种结果卡片、范围、分段、状态、缺失原因、依据、计算时刻、各数据源更新时间、独立人数统计、拥挤程度。无效总 ETA 为 JSON `null`，不是零分钟。

本机开发接口：

- `GET /api/health`：版本、模拟模式、云未启用。
- `GET /api/examples` 与 `GET /api/example?name=dining`：模拟预设。
- `POST /api/estimate`：仅接收上述 JSON，最大 512000 字节。
- 所有 `/api/` 请求必须带 `X-Campura-Token`；仅接受自身 Host/Origin，无跨域授权；不记录请求日志、不持久化输入。

这些是独立原型接口，**尚不是商家端发现/集成协议**。令牌随进程结束失效，URL fragment 加载后从地址栏移除。其他本机高权限进程不在此轻量防护的隔离承诺内。

### 5. 架构与跨平台路线

选择「独立程序 + 同进程本地服务」。当前系统浏览器充当配置/试算界面；未来再打包桌面启动器/托盘与本地服务。主商家端不安装插件也能工作；插件单独下载升级，不写入 Flutter 工程。详见 [架构与输入适配计划](docs/ARCHITECTURE.md)。

云路线仍有采集成本：USB 或需要逐帧上传的 RTSP 源通常仍需本机采集、抽帧/解码。云只转移推理负担，不能保证本机完全不解码。后续优先评测摄像头低分辨率子码流、硬件解码和边缘网关，再确定最低电脑配置；不能将当前的纯计算耗时当作视频处理性能。

| 项目 | Windows 计划 | macOS 计划 | 当前状态 |
| --- | --- | --- | --- |
| 安装 | 独立签名安装器、按用户安装、随包运行时 | 独立签名/公证 `.app`，通过 DMG 分发 | 仅 Python 源码启动 |
| 启停 | 开始菜单/托盘；开机启动另行选用 | 应用/菜单栏；登录启动另行选用 | 终端启动、Ctrl+C 停止 |
| 升级 | 校验签名、停止采集、迁移配置、失败回滚 | 同左，按 CPU 架构发布 | 关闭服务后替换源码；无自动更新 |
| 卸载 | 卸载器删除程序；选择是否删除配置 | 删除应用；明确提供清理设置选项 | 停止进程后删除独立目录；本版不写用户设置 |
| 发现 | 未来注册到当前用户目录的版本/端口描述，先人工配对再健康检查 | 同左 | 商家端尚未连接；无自动发现 |
| 推理 | 未来主路径调用已授权云服务；自建端可评估 ONNX Runtime CPU/DirectML | 云主路径相同；本机备选可评估 ONNX Runtime CPU/Core ML | 不内置推理运行时或权重 |
| 解码 | 评估 Media Foundation / DirectShow / FFmpeg 构建 | 评估 AVFoundation / VideoToolbox / FFmpeg 构建 | 本版无视频解码 |

平台推理/解码条目是评估候选，不是已验证的兼容性承诺。所有安装、升级、卸载和摄像头权限都必须两平台分别实测；Windows 未验证前不宣布构建成功。

### 6. 云模型选择与许可证

当前没有购买、调用或上传画面，不是用本地模型「模拟云训练」。可继承的是数据协议、标注评测和时间统计；供应商间的训练权重/训练历史不能假定通用。

建议后续做小规模对照评测，再选服务：

1. [百度动态人流量统计](https://ai.baidu.com/ai-doc/BODY/wk3cpyyog)：评测连续进出和人数，不能用单张静态计数替代跨帧跟踪。检查机位、帧率、断流重连后的计数语义与持续调用成本。[计费入口](https://ai.baidu.com/ai-doc/BODY/mk3cpyhfe)。本轮文档抓取超时，因此不把旧免费额度/报价写成当前采购承诺。
2. [千问视觉理解](https://help.aliyun.com/zh/model-studio/vision-model/)：适合评测配置阶段的布局、可见区域和场景建议，再由商户确认。支持视频和 JSON 不等于已经验证了连续客流计数、身份一致性或等待时间准确率。
3. [PaddleDetection PP-Tracking](https://github.com/PaddlePaddle/PaddleDetection/blob/release/2.9/configs/mot/README.md)：后续中国内地自建云推理对照方案。代码、检测权重、跟踪权重、训练数据与打包依赖逐项审查；自建也有 GPU、维护、传输和存储成本。

[阿里云北京地域说明](https://help.aliyun.com/en/model-studio/beijing-access-information)区分接入/存储地域与推理部署范围；当前说明中 Beijing 可采用 China Elastic Zone。**不能仅凭北京入口断言推理始终留在中国内地**；选定具体模型/版本后需核实部署范围、保留政策、训练使用、合同和实际路由。上述网页于 2026-10-20 核对，未来采购仍需复核。

成本应按 `每秒请求数 × 每天运行秒数 × 天数` 先算调用量，再按当时阶梯单价、图片 Token、网关/服务器及流量费用估算。低帧率也可能破坏计数，不能为省钱直接假设每分钟一张与连续跟踪等价。

本项目自有代码 MIT。Python 与任何未来视频/推理库遵守各自许可证；API 服务受其服务条款约束。**本仓库开源不意味着第三方模型权重可以按 MIT 再分发。** 当前没有选定/下载任何权重，权重商用与分发许可状态为「待核查」。见 [第三方清单](docs/THIRD_PARTY.md)。

### 7. 验证、分阶段交付与授权

实际验证记录与命令见 [VALIDATION.md](docs/VALIDATION.md)。当前只有 macOS 实际运行证据；Windows 源码路径已提供，尚未在 Windows 环境运行，更没有 Windows 安装器构建成功证据。

| 阶段 | 交付 | Windows / macOS | 仍需条件 |
| --- | --- | --- | --- |
| v0.2 当前计算试算 | 模拟输入、计算与本机 UI、校准统计、测试与文档 | macOS 运行验证；Windows 未验证 | 无摄像头/云账号；不需要训练 |
| 视频采集与云评测 | 文件/USB/RTSP、预览/画线/区域、供应商适配器、人工标注对照 | 两平台分别验证；当前均未完成 | 合法视频、合适机位、明确上传授权及实际推理地域 |
| 独立安装包 | 下载、安装、启停、升级、卸载、权限诊断 | 各平台签名构建与实机验证 | Windows/macOS 测试机、签名/公证条件 |
| 门店试点与集成 | 另行设计订单、页面聚合、地图、本地发现/配对合同 | 两平台真实安装与弱网评测 | 学校、商户、摄像头管理方授权、用途/标识/个人信息保护核对 |

视觉评测要分别记录进出误计/漏计、队伍人数 MAE、拥挤误判、遮挡、断流重连后重复计数、延迟和费用。时间预测需真实「确认/开工/完成」服务事件和独立留出时段，记录绝对误差、区间覆盖率与区间宽度；本版模拟单元测试不是这些准确率的证据。

不连接真实校园监控。默认不做人脸识别、不跨店追踪、不存可识别长期轨迹。防盗仅为远期研究，不能自动认定或指认某个人偷窃。

可选后续无摄像头模式：商家人工维护交易队伍和服务进度，只提供订单及服务事件能支持的时间段；只填总人数时只显示人数。无需为使用主体商家端强制安装或启用插件。

### 8. 项目结构

```text
run.py                           源码启动器
src/campura_vision/estimator.py  纯计算，无视频/网络 I/O
src/campura_vision/samples.py    八个全模拟场景
src/campura_vision/server.py     本机 HTTP 服务
src/campura_vision/ui.html       试算页面
src/campura_vision/app.js        浏览器交互与失效提示
src/campura_vision/style.css     独立界面
src/campura_vision/cli.py        命令行
tests/                           计算与本机接口测试
docs/                            架构、阶段、第三方与验证记录
```

[路线图](docs/ROADMAP.md)保留后续工作边界。作为理论背景，[Little 1961 的 L=λW](https://pubsonline.informs.org/doi/abs/10.1287/opre.9.3.383)描述稳定系统的长期平均关系；本项目不能用某一帧的店内人数除以一个猜测服务率来替代逐单和未来队伍模拟。

---

## English

**v0.2 / 2026-10-20: a wait-time trial calculator rebuilt from scratch.** Merchants choose whether to download, install and enable it; it has its own directory and its own Git repository. The formal product targets Windows and macOS. The current delivery is a source calculator that needs Python, and there is no signed installer that ordinary merchants can install directly.

Under the commercial transition plan this plugin is a deferred investment: it proceeds only when the merchant client and school pilots show real demand.

Current implementation: a pure calculation module, eight simulated scenarios, a local UI, order deduplication and parallel scheduling, dining walk-in/reservation and retail walk-in ranges, quantile updates from anonymous duration samples, and degradation on missing or expired data. There is no trained model, model weights or cloud request; it simulates the structured data a future adapter would provide. **This version has no camera capture, video preview, actual visual recognition, real orders, page views or map interface.**

The original v0.1 synthetic video and simple counting code were removed from the current working tree and remain recoverable from Git history. The whole repository was about 504 KB before cleanup and no training weights/checkpoints were found, so this cleanup must not be described as freeing large trained models. The merchant Flutter app, student app, PHP and production environment are unchanged.

### 1. Run it first

Python 3.9+ is required; running uses only the standard library and downloads no dependencies, models or video. In this repository directory:

macOS:

```sh
python3 run.py
```

Windows PowerShell (not yet verified on a real Windows machine):

```powershell
py -3 run.py
```

It opens a browser by default; you can also run `python3 run.py serve` (use `py -3` on Windows) to only start the service and then open the full address printed in the terminal. `Ctrl+C` stops it. The address contains a short-lived token for this process and listens only on `127.0.0.1`. Refreshing the page clears the in-page token, so reopen it from the terminal address.

The left side of the UI selects a scenario and edits production capacity and map travel time; the right side shows the current headcount and three kinds of time separately. Service duration floats by ±20% by default, and **that is a changeable engineering scenario assumption**. Set the float to 0 to reproduce a fixed-duration example. Advanced JSON can change accepted orders, preorder status, future arrival rates, coverage areas and anonymous samples.

Simulated snapshots also expire; the UI rechecks every 10 seconds and hides the related total ETA once expired. "刷新模拟快照时间" explicitly simulates one new observation while keeping the sample values; it does not reconnect a camera. Adjacent data should have generation times as close as possible. As of this version, a snapshot within its TTL is approximated from the current state; **repeating the same snapshot is not treated as a service progress event, and it is not a per-second countdown**. Validity itself is not an accuracy guarantee.

The command line can trial-compute as well:

```sh
python3 run.py example dining > /tmp/campura-demo.json
python3 run.py estimate /tmp/campura-demo.json
```

On Windows use `py -3 run.py example dining | py -3 run.py estimate -`. The pure calculation entry is `campura_vision.estimator.estimate(data, now=timezone-aware datetime)`, and you can inject a clock for repeatable tests.

### 2. Product definitions

| Scenario | Start → end | First version display |
| --- | --- | --- |
| Dining, walk-in now | Enter → queue to order → ready | Post-arrival wait range |
| Dining, arrival by route | Map ETA → queue to order → ready | Travel listed separately, used only to predict future shop state |
| Dining reservation | Original online order time → ready | "待确认" while unconfirmed; once confirmed keeps the original start and also shows remaining time |
| Self-service retail walk-in | Enter → browse → queue and checkout done | Total range, segments and crowding |
| Self-service retail reservation | — | Not provided in this version |

"Current queue headcount" is always shown separately and is never called an estimated wait. The total in-store headcount may include people browsing, accompanying or waiting for food, and must not be added directly to the accepted order count. One person does not necessarily produce one order, and several people may share one order.

The simulated interface therefore also has `service_queue`: **ordering transactions that have not yet become accepted orders, or retail transactions not yet checked out**, containing the waiting transaction count and the remaining time of transactions in service. It is separate from the raw `queue_people`. Without transaction units or progress evidence, headcount and other computable segments are kept and the total ETA stops. Later this may come from manual counts, calibrated group estimates or service events; no claim is made that a camera can already group people.

### 3. Calculation method

Professionally this is "demand forecasting + multi-server queueing/scheduling + scenario analysis". Frame counting, conversion calibration and order production scheduling are different stages. This version computes explainable bounded scenarios and never uses a black-box model to guess minutes directly.

#### 3.1 Confirmed orders and parallel production

Let:

- `B`: accepted and unfinished order count, deduplicated across online and offline by stable order ID.
- `d`: production duration per order in minutes, entered by the merchant.
- `c`: number of orders producible simultaneously, i.e. parallel stations.
- `v`: duration float ratio; the scenario service duration is `d × (1−v)` or `d × (1+v)`.

When all backlog orders have not started, all orders are identical and there is no queue jumping, the simplified check formula for one newly confirmed order is:

```text
W = ceil((B + 1) / c) × d
B = 7 + 9 = 16, d = 1.5, c = 2
W = ceil(17 / 2) × 1.5 = 13.5 minutes
```

This does not mean "all 16 orders must finish serially". With the default ±20%, the production scenario range for the same example is 10.8–16.2 minutes, and arriving may still involve ordering, so this number cannot be taken as the total post-arrival time.

The actual code uses an earliest-free-station heap:

```text
Orders already in production: each occupies a station, remaining work given by remaining_minutes
Free stations: available time 0
Sort confirmed waiting orders stably by accepted_at then order ID
For order i, pick the earliest free station k:
  start_i  = max(arrival_i, available_k)
  finish_i = start_i + duration_i
  available_k = finish_i
```

Events use the plugin's own **simulated state snapshot protocol**, not existing PHP fields: for the same ID take the record with the latest `updated_at`, and conflicting states at the same time block the order ETA. `pending` does not enter the production backlog; `ready`/`cancelled` do not count; `preparing` must have a remaining duration and its count cannot exceed the station count. The same ID appearing online and offline counts once; if an external system gives one transaction two IDs, a future adapter must first establish a unified ID, because this module cannot identify duplicate orders from headcount.

An actually specified confirmed preorder does not insert an extra order and uses its original queue position:

```text
Reservation remaining wait = that order's predicted ready time − current time
Reservation total wait     = elapsed order time + remaining wait
```

Without `preorder_order_id` the UI shows "order now and confirm immediately (trial)"; this does not mean a real order was accepted. A real pending order with an uncertain confirmation time has no ETA. A completed order shows its actual total duration only when `ready_at` is provided.

#### 3.2 Future arrivals, new orders en route and the ordering queue

`A` is the map travel time in minutes; `A=0` means arriving now. Future demand inputs are separate:

- `online_orders_per_minute`: future new online orders that are confirmed directly.
- `walk_in_orders_per_minute`: future transactions joining the ordering queue, **not included in accepted orders**.

Each has `[low, high]` scenarios. Currently they are all explicitly entered simulation values, with no invented coefficients such as "10 page views = 1 order". Later, the full time-window records of confirmed orders can estimate the online arrival rate, and paired statistics of this store's anonymous footfall and transactions can estimate walk-in conversion; page views join only after this store's calibration records exist. That regression model is not implemented now.

Within one scenario, transactions are generated at intervals of `1/λ`: the first at `1/λ` minutes, and `λ=0` means no new arrivals in this scenario. **This is deterministic scenario input, not Poisson sampling, a probability guarantee or an upper bound on sudden crowding.**

1. Start from the current pending-ordering transactions and service progress, and schedule by ordering stations.
2. Transactions joining before `A` while the target is en route queue first, and the target customer joins the queue at `A`.
3. These ordering transactions become kitchen orders only after ordering finishes, avoiding duplication with the confirmed backlog.
4. Record the target's ordering finish time as `T`; add online orders confirmed before `T` and walk-in transactions whose ordering finished earlier into the kitchen simulation.
5. After the target order is inserted, later orders do not slow it down, respecting first-confirmed-first-produced.

```text
W_arrival(A) = ready_target − A
            = (T − A) + (ready_target − T)
```

Travel `A` is not added to the displayed wait. Example: with a 16-order backlog, two stations, 1.5 minutes per order, no new orders, no ordering queue and 0.5 minute ordering, arriving after 30 minutes means the original backlog is already done and the post-arrival wait is 2 minutes, not 32 minutes.

Other transactions arriving at the same moment are processed before the target; orders with the same `accepted_at` are sorted by ID. All scenarios use this same rule. When ordering finishes more than 120 minutes out, the total prediction stops and reports that the window was exceeded.

#### 3.3 Self-service retail: browse first, then the checkout queue

`S` is the browsing duration, and `A+S` is when the customer is expected to join the checkout queue. The current queue and future checkout arrivals are scheduled by checkout stations:

```text
W_retail(A) = S + checkout_wait_and_service(A + S)
            = checkout_finish_target − A
```

The current queue must not simply be appended after `S`: during browsing the queue may already have shrunk, or new customers may check out first. `checkout_arrivals_per_minute` is the transaction rate at which other customers join the checkout queue in the future, including people already shopping in the store; **the total in-store headcount must not be added again**.

The current engineering initial value is **1–6 minutes**, explicitly "not calibrated for this store". The [Shenzhen retail building field study](https://www.sciencedirect.com/science/article/abs/pii/S0360132321002432) studies total in-store duration and cannot prove that pure browsing lasts 1–6 minutes; it is used only as a wide initial value pending verification and does not claim to represent all campus shops.

Anonymous sample updates:

- Input accepts only `{ minutes, space_occupancy_ratio }`, with no faces, customer IDs or tracks.
- Space occupancy ratios `<0.25`, `0.25–<0.60` and `≥0.60` form three bands; these are engineering display thresholds, not fire capacity or crowd-safety judgements.
- Only the current crowding band is matched, with at most 500 samples and a 7-day sample snapshot validity. The caller constructs that time-window data, and this version does not persist samples.
- Fewer than 30 matching samples: still 1–6 minutes. 30 or more: the linearly interpolated P10–P90 range.
- These samples are also simulated in this version, and the UI never presents them as real-store validation. P10–P90 describes the sample; it is not an 80%/90% guarantee for a new customer's wait.
- Crowding only selects same-condition samples; without evidence no arbitrary "crowding coefficient" is multiplied in. The 30 samples / 7 days / thresholds all need later real-store evaluation.

Samples may later come from authorised, short-lived anonymous "enter shopping area → join checkout area" events, keeping only duration and crowding band afterwards and deleting in-session tracking IDs; this duration cannot be derived from any single static image.

If the entrance, shopping area or checkout area is not visible, or the purpose of the footage is unconfirmed, no retail total time is output. When the checkout area is visible and transaction evidence exists, a conditional checkout segment may still be shown; the browsing engineering initial value is always labelled an assumption and never disguised as an observation.

#### 3.4 How ranges are produced and when they fail

Dining enumerates endpoint combinations of production duration factor, ordering duration factor, online arrival rate and walk-in arrival rate. Retail enumerates browsing duration endpoints, checkout duration factor and checkout arrival rate endpoints. For each scenario take the minimum/maximum and round outward to 0.1 minute. Sub-range extremes may come from different scenarios, so **you cannot simply add sub-range endpoints to rebuild the total range**.

This is a bounded scenario envelope; it is not proven to cover all intermediate parameters and does not include sudden large orders, different dishes, batch cooking, stockouts, order insertion, staffing changes or queue abandonment. The display precision for a real store should be decided after real error evaluation; the current decimals support checkable trial calculations and do not mean predictions are accurate to the second.

| Data | TTL | When missing/expired |
| --- | --- | --- |
| Vision summary, transaction queue | 30 seconds | Headcount marked expired; related post-arrival total ETA stops |
| Order snapshot | 60 seconds | Dining production/reservation total ETA stops; the ordering segment may remain |
| Future demand scenario | 60 seconds | Future demand is not assumed zero; the total ETA depending on it stops |
| Aggregated page views | 60 seconds | Marked expired; the current version never uses it for numeric conversion |
| Anonymous browsing samples | 7 days | Falls back to the explicitly uncalibrated engineering initial value |
| Map time | 0–120 minutes of this input | Without it only "arrive now" remains; a future integration needs its own route-data validity |

Times must be timezone-aware ISO 8601; an observation more than 5 seconds in the future reports a clock problem. NaN, infinities, negatives, non-integer stations and reversed ranges are rejected. An accepted-order snapshot must have `complete=true` and contain all unfinished orders; an incomplete API page must not be treated as the full backlog.

### 4. Inputs, outputs and the local interface

Own input schema: `schema_version=1, mode=simulation, kind=dining|retail`. Complete samples are generated by `run.py example`; fields and implementation are in [samples.py](src/campura_vision/samples.py) / [estimator.py](src/campura_vision/estimator.py). No existing business API contract is taken over or added.

| Input | Content and source |
| --- | --- |
| `capacity` | Production duration per order / parallel stations, ordering or checkout duration / stations, scenario float ratio |
| `orders` | Complete simulated order state events: ID, channel label, order/confirm/update times, status, remaining production time |
| `vision` | Simulated footage purpose, coverage areas, headcount, available floor occupancy ratio; unknown fields grant no capability |
| `service_queue` | Simulated pending transaction count, current remaining service duration array excluding waiters, ordering/checkout, transactions unit |
| `forecast` | Simulated future arrival rate ranges; online orders / walk-in ordering / retail checkout defined separately and never double-counted |
| `page_views` | Simulated recent aggregated active viewers; display only, no identity data |
| `arrival_minutes` | Simulated map travel estimate; student location is never read |
| `calibration` | Limited anonymous duration samples; in-memory calculation only |
| `preorder_order_id` | Optional: locate an existing simulated preorder; without it a new order is assumed confirmed immediately |

Outputs include three result cards, range, segments, status, missing reasons, basis, calculation time, per-source update times, independent headcount statistics and crowding. An invalid total ETA is JSON `null`, not zero minutes.

Local development endpoints:

- `GET /api/health`: version, simulation mode, cloud disabled.
- `GET /api/examples` and `GET /api/example?name=dining`: simulated presets.
- `POST /api/estimate`: accepts only the JSON above, at most 512000 bytes.
- Every `/api/` request must carry `X-Campura-Token`; only its own Host/Origin is accepted, there is no cross-origin authorization, request logs are not recorded and input is not persisted.

These are independent prototype endpoints and **are not yet a merchant-side discovery/integration protocol**. The token expires when the process ends, and the URL fragment is removed from the address bar after loading. Other high-privilege local processes are outside this lightweight protection's isolation promise.

### 5. Architecture and cross-platform roadmap

The choice is "standalone program + in-process local service". The system browser currently acts as the configuration/trial UI; a desktop launcher/tray and local service would be packaged later. The main merchant client works without installing the plugin; the plugin downloads and upgrades separately and is not written into the Flutter project. See the [architecture and input adapter plan](docs/ARCHITECTURE.md).

The cloud route still has capture cost: USB sources and RTSP sources needing per-frame upload usually still require local capture and frame extraction/decoding. The cloud only moves the inference burden and cannot guarantee the local machine never decodes. Later work should first evaluate low-resolution camera sub-streams, hardware decoding and edge gateways before deciding the minimum computer configuration; the current pure-calculation timings must not be treated as video processing performance.

| Item | Windows plan | macOS plan | Current status |
| --- | --- | --- | --- |
| Install | Standalone signed installer, per-user install, bundled runtime | Standalone signed/notarized `.app` distributed via DMG | Python source launch only |
| Start/stop | Start menu/tray; autostart optional | App/menu bar; login start optional | Terminal launch, Ctrl+C to stop |
| Upgrade | Verify signature, stop capture, migrate config, roll back on failure | Same, published per CPU architecture | Replace source after stopping the service; no auto-update |
| Uninstall | Uninstaller removes the program; optionally removes config | Delete the app; offer an explicit cleanup option | Stop the process and delete the directory; this version writes no user settings |
| Discovery | Later register a version/port description in the current user directory, pair manually then health-check | Same | Merchant client not connected; no auto-discovery |
| Inference | Later main path calls an authorised cloud service; self-hosted may evaluate ONNX Runtime CPU/DirectML | Same cloud main path; local fallback may evaluate ONNX Runtime CPU/Core ML | No inference runtime or weights bundled |
| Decoding | Evaluate Media Foundation / DirectShow / FFmpeg builds | Evaluate AVFoundation / VideoToolbox / FFmpeg builds | No video decoding in this version |

The platform inference/decoding entries are evaluation candidates, not verified compatibility promises. Installation, upgrade, uninstall and camera permission must all be tested separately on both platforms; no build success is announced before Windows is verified.

### 6. Cloud model selection and licensing

No footage has been purchased, called or uploaded, and no local model is used to "simulate cloud training". What carries over is the data protocol, annotation evaluation and timing statistics; training weights and training history are not assumed to be portable across vendors.

A small-scale comparative evaluation is recommended before choosing a service:

1. [Baidu dynamic people-counting](https://ai.baidu.com/ai-doc/BODY/wk3cpyyog): evaluate continuous entry/exit and headcount; single-image static counting cannot replace cross-frame tracking. Check camera placement, frame rate, counting semantics after stream reconnection and sustained call cost. [Billing entry](https://ai.baidu.com/ai-doc/BODY/mk3cpyhfe). The documentation fetch timed out this round, so old free quotas/prices are not written as current procurement commitments.
2. [Qwen vision understanding](https://help.aliyun.com/zh/model-studio/vision-model/): suitable for evaluating layout, visible areas and scenario suggestions during configuration, then confirmed by the merchant. Supporting video and JSON does not mean continuous footfall counting, identity consistency or wait-time accuracy have been verified.
3. [PaddleDetection PP-Tracking](https://github.com/PaddlePaddle/PaddleDetection/blob/release/2.9/configs/mot/README.md): a later self-hosted cloud inference comparison inside mainland China. Review code, detection weights, tracking weights, training data and packaging dependencies item by item; self-hosting also has GPU, maintenance, transfer and storage costs.

The [Alibaba Cloud Beijing region note](https://help.aliyun.com/en/model-studio/beijing-access-information) distinguishes access/storage region from inference deployment scope, and currently states that Beijing may use a China Elastic Zone. **You cannot assert that inference always stays in mainland China merely from a Beijing entry point**; after choosing a specific model/version you must verify deployment scope, retention policy, training use, contract and actual routing. The pages above were checked on 2026-10-20 and must be re-verified before any future purchase.

Cost should first be computed as `requests per second × seconds run per day × days`, then estimated with the tiered unit price, image tokens, gateway/server and traffic fees at that time. A low frame rate may also break counting, so you cannot assume one frame per minute is equivalent to continuous tracking just to save money.

This project's own code is MIT. Python and any future video/inference libraries follow their own licenses, and API services are governed by their terms of service. **This repository being open source does not mean third-party model weights can be redistributed under MIT.** No weights are selected or downloaded currently, and the commercial use and redistribution status of weights is "pending verification". See the [third-party list](docs/THIRD_PARTY.md).

### 7. Validation, staged delivery and authorization

Actual validation records and commands are in [VALIDATION.md](docs/VALIDATION.md). There is currently only macOS runtime evidence; the Windows source path is provided but has not been run on Windows, and there is no evidence of a successful Windows installer build.

| Stage | Delivery | Windows / macOS | Still required |
| --- | --- | --- | --- |
| v0.2 current calculation trial | Simulated input, calculation and local UI, calibration statistics, tests and docs | macOS runtime verified; Windows unverified | No camera/cloud account; no training |
| Video capture and cloud evaluation | File/USB/RTSP, preview/line drawing/areas, vendor adapters, manual annotation comparison | Verified per platform; none completed | Legal video, suitable camera placement, explicit upload authorization and actual inference region |
| Standalone installer | Download, install, start/stop, upgrade, uninstall, permission diagnostics | Signed builds and real-device verification per platform | Windows/macOS test machines, signing/notarization conditions |
| Store pilot and integration | Separately design order, page aggregation, map and local discovery/pairing contracts | Real installation and weak-network evaluation on both platforms | School, merchant and camera operator authorization, purpose/labeling/personal-information protection checks |

Vision evaluation must separately record entry/exit miscounts and misses, queue headcount MAE, crowding misjudgement, occlusion, duplicate counts after stream reconnection, latency and cost. Time prediction needs real "confirm/start/finish" service events and an independent held-out period, recording absolute error, range coverage and range width; this version's simulated unit tests are not evidence of those accuracies.

It does not connect to real campus surveillance. By default there is no face recognition, no cross-store tracking and no long-term identifiable trajectory storage. Anti-theft is only a long-term research topic and must never automatically determine or accuse a specific person of theft.

An optional later camera-free mode: merchants manually maintain the transaction queue and service progress, providing only the time segments that orders and service events can support; when only a total headcount is entered, only headcount is shown. The main merchant client need not be forced to install or enable the plugin.

### 8. Project structure

```text
run.py                           source launcher
src/campura_vision/estimator.py  pure calculation, no video/network I/O
src/campura_vision/samples.py    eight fully simulated scenarios
src/campura_vision/server.py     local HTTP service
src/campura_vision/ui.html       trial page
src/campura_vision/app.js        browser interaction and expiry notices
src/campura_vision/style.css     standalone UI
src/campura_vision/cli.py        command line
tests/                           calculation and local endpoint tests
docs/                            architecture, stages, third party and validation records
```

The [roadmap](docs/ROADMAP.md) keeps the boundaries of later work. As theoretical background, [Little's 1961 L=λW](https://pubsonline.informs.org/doi/abs/10.1287/opre.9.3.383) describes the long-run average relation for a stable system; this project cannot replace per-order and future-queue simulation by dividing one frame's in-store headcount by a guessed service rate.
