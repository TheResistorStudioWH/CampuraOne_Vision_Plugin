"""Presentation language for local CLI and browser requests."""
from contextlib import contextmanager
from contextvars import ContextVar
import re

_language = ContextVar("ui_language", default="zh-CN")


def request_language(header):
    preferences = []
    for part in header.split(","):
        match = re.fullmatch(r"(?i)(en|zh)(?:-[a-z0-9]+)*(?:;\s*q=(0(?:\.\d{0,3})?|1(?:\.0{0,3})?))?", part.strip())
        if match:
            preferences.append((float(match[2] or 1), match[1].lower()))
    eligible = [item for item in preferences if item[0] > 0]
    selected = max(eligible, key=lambda item: item[0], default=(1, "en"))[1]
    return "zh-CN" if selected == "zh" else "en"


@contextmanager
def interface_language(language):
    token = _language.set(language)
    try:
        yield
    finally:
        _language.reset(token)


def current_language():
    return _language.get()


def tr(source):
    return _EN.get(source, source) if current_language() == "en" else source


_EN = {
    " 下限不能大于上限": " lower bound must be at most the upper bound",
    " 必须是对象": " must be an object",
    " 必须是数字": " must be a number",
    " 必须是整数": " must be an integer",
    " 必须是长度不超过 %d 的数组": " must be an array with at most %d items",
    " 需要 [下限, 上限]": " requires [lower, upper]",
    "% · 情景假设": "% · scenario assumption",
    "%s 必须在 %s–%s 范围内": "%s must be between %s and %s",
    "Campura One · 等候时间试算": "Campura One · Wait time simulator",
    "Campura One 独立插件 · 本地模拟试算": "Campura One standalone wait time simulator",
    "Campura One 独立试算器（仅模拟数据）\n": "Campura One wait time simulator (demo data only)\n",
    "JSON 或请求长度无效": "Invalid JSON or request length",
    "accepted_at 必须位于下单与更新时间之间": "accepted_at must fall between the order and update times",
    "kind 必须为 dining 或 retail": "The kind must be dining or retail",
    "ready_at 时间顺序错误": "ready_at is out of sequence",
    "一次待办交易视为一单，需独立提供交易队伍，不能从原始人数直接相加。": "The calculation counts each waiting transaction as one order. Enter the transaction queue separately.",
    "不含已服务中的交易": "excludes transactions already in service",
    "不存在的路径": "Path not found",
    "不接受其他网页来源": "The request must come from the local app.",
    "不支持分块请求": "Chunked requests are unsupported",
    "交易队伍": "Transaction queue",
    "仅接受本机 Host": "Local host required",
    "仅支持 schema_version=1、mode=simulation": "Use schema_version=1 and mode=simulation",
    "从原下单时刻到可取餐；无关顾客是否到店": "From placing the original order to pickup readiness, regardless of arrival time",
    "使用这份 JSON 试算": "Calculate from JSON",
    "全部为模拟数据": "Simulated data only",
    "分钟": "minutes",
    "分钟；单独显示": "minutes, shown separately",
    "刷新模拟快照时间": "Refresh sample timestamps",
    "加载场景": "Load scenario",
    "单机位未覆盖：": "Camera coverage missing: ",
    "可改订单事件、未来需求范围、机位覆盖和匿名时长样本。输入只保留在当前页面内存中。": "Edit order events, future demand, camera coverage, and anonymous timing samples. Input is kept in this page’s memory.",
    "可选视觉插件 · 独立原型": "Optional Vision plugin · Standalone prototype",
    "各数据源更新时间": "Source timestamps",
    "同一订单的同时间事件互相冲突": "Conflicting events share the same order ID and time",
    "同拥挤档样本不足 30 个；使用 1–6 分钟工程初值，未按本店校准": "Fewer than 30 samples at this crowding level. Using the default range of 1–6 minutes.",
    "同时制作单数": "Orders prepared in parallel",
    "启动仅限本机的试算界面": "Start the local simulation interface",
    "地图预计路程": "Estimated travel time",
    "场景预设": "Scenario",
    "完整模拟输入": "Full simulation input",
    "已可取餐，缺少实际可取时间": "Ready for pickup. Actual readiness time is missing.",
    "已确认订单必须提供 accepted_at": "Confirmed orders require accepted_at",
    "已过期（有效期 %s 秒）": " has expired (%s s validity)",
    "应用参数并试算": "Calculate with these inputs",
    "当前待办交易数": "Transactions waiting",
    "待商家确认；尚不输出订单 ETA": "Waiting for merchant confirmation. An estimate will appear after confirmation.",
    "快照会真实过期。此按钮只刷新模拟时间，不会读取摄像头。": "Snapshots expire. This refreshes the simulated timestamps.",
    "所有输入均为模拟数据；区间是情景包络，不是统计置信区间。": "All inputs are simulated. The range reflects the scenario assumptions.",
    "打开系统浏览器": "Open the default browser",
    "拥挤只用于匹配样本，未编造固定拥挤倍数": "Crowding is used to match timing samples.",
    "指定订单不在完整快照中": "The requested order is not in the complete snapshot",
    "按 Ctrl+C 停止；会话令牌随进程结束失效。": "Press Ctrl+C to stop. The session token expires when the process ends.",
    "挑选时长样本": "Browsing time samples",
    "推演挑选结束时的队伍；当前队伍不会原封不动叠加到未来": "The model estimates the queue at the end of browsing.",
    "无法试算：": "Could not calculate: ",
    "时间在未来，需核对时钟": " has a future timestamp. Check the clock.",
    "时间必须是带时区的 ISO 8601 字符串": "Use an ISO 8601 timestamp with a time zone",
    "最近同拥挤档匿名模拟样本 P10–P90；不是实店准确率或置信区间": "P10–P90 of recent anonymized demo samples at this crowding level",
    "服务时长上下浮动": "Service time variation",
    "未下单的试算假设立即确认；实际未确认订单只显示待确认": "The new-order scenario assumes immediate confirmation. An unconfirmed order stays pending.",
    "未来线上订单与点单队伍分开模拟；目标确认后到达的订单不插队": "Future online orders and the walk-in queue are simulated separately. Later confirmations stay behind the target order.",
    "未来需求情景": "Future demand scenario",
    "未知画面类型": "Unknown camera view type",
    "未知示例": "Unknown scenario",
    "未知覆盖区域": "Unknown coverage area",
    "未知订单状态": "Unknown order status",
    "未连接摄像头、订单系统或学生端。这里展示计算规则，不代表真实门店预测。": "This prototype demonstrates the calculation with sample data. It has no camera, order system, or student app connection.",
    "本机会话已失效；请从启动地址重新打开": "This local session has expired. Reopen the launch address.",
    "本机运行 · 0 云端请求": "Runs locally",
    "本次推演": "Simulation results",
    "查看完整计算结果": "View full result",
    "模拟可用地面占用比例；阈值未按本店校准，与人数和 ETA 分开": "Simulated floor occupancy using default thresholds, shown separately from the wait estimate",
    "正在制作的订单缺少剩余制作时间": "An order in progress is missing its remaining preparation time",
    "正在制作订单数超过并行工位数": "Orders being prepared exceed the available preparation stations",
    "此版本的未来需求必须明确标记 basis=simulation": "Use basis=simulation for future demand",
    "每单制作时长": "Preparation time per order",
    "每次点单时长 · 分钟": "Time to place an order · min",
    "点单 / 收银工位数": "Order or checkout stations",
    "点单区域不可见或画面用途未确认": "The order area is not visible or its camera coverage is unconfirmed",
    "点单结束超出 120 分钟预测窗口": "Ordering ends beyond the 120-minute horizon",
    "独立仓库 · Windows / macOS 为目标平台 · 当前平台验证见 README": "Standalone project · See the README for platform support",
    "现在到店后等待": "Wait if arriving now",
    "现在进店至结账完成": "Visit duration if entering now",
    "现在预订并立即确认（试算）": "Preorder now with immediate confirmation (simulation)",
    "画面用途未确认": "Camera coverage is unconfirmed",
    "看清现在的队伍，推演到店后的等待。": "Explore how the queue could change before a customer arrives.",
    "第一版不提供零售预订时间": "Retail preorder timing is unavailable in this version",
    "等候时间试算": "Wait time simulator",
    "等待输入": "Waiting for input",
    "统一先确认先制作；已在制作订单使用剩余时长": "First confirmed, first prepared. Orders in progress use their remaining times.",
    "缺失": " is missing",
    "缺少制作能力": "Missing preparation capacity",
    "缺少地图路程时间": "Missing travel time",
    "缺少更新时间": " has no update time",
    "缺少未来进入收银队伍的需求情景": "Missing the future checkout queue scenario",
    "缺少点单或收银处理能力": "Missing order or checkout capacity",
    "缺少点单或收银工位当前服务进度": "Missing current order or checkout progress",
    "缺少线上或到店新增需求情景": "Missing the future online or walk-in demand scenario",
    "范围表示输入假设下的情景包络，不是统计置信区间。没有可靠依据时不显示总 ETA。": "Ranges reflect the scenario assumptions. The total wait appears when the inputs support an estimate.",
    "视觉汇总": "Vision snapshot",
    "计算实验室 / 02": "Simulation",
    "计算时钟必须带时区": "The calculation clock must include a time zone",
    "订单 id 必须是 1–100 字符的字符串": "Order ID must be a string of 1–100 characters",
    "订单事件时间顺序错误，或晚于快照": "Order event times are out of sequence or newer than the snapshot",
    "订单已取消": "Order cancelled",
    "订单快照": "Order snapshot",
    "订单快照不完整，无法确认所有积压订单": "The order snapshot is incomplete. The backlog cannot be determined.",
    "订单记录缺少状态": "An order record is missing its status",
    "请求需要为 1–512000 字节": "Request body must be 1–512000 bytes",
    "读取模拟 JSON 文件并试算；- 表示标准输入": "Estimate from a simulated JSON file. Use - for standard input.",
    "走到收银台的时刻超出 120 分钟预测窗口": "Arrival at checkout falls beyond the 120-minute horizon",
    "路程只改变到达时店况，不计入到店后等待": "Travel time affects the estimated conditions at arrival and is excluded from the wait.",
    "输入超过 512 KB": "Input exceeds 512 KB",
    "输出带当前时间的模拟 JSON": "Output a simulated JSON input with current timestamps",
    "这是独立的模拟交易队伍，不是把摄像头人数当成订单。": "Enter the simulated transaction queue separately from the people count.",
    "这次计算依据": "Calculation details",
    "选择试算场景": "Simulation setup",
    "零售 · 匿名模拟样本校准": "Retail · Anonymous demo timing samples",
    "零售 · 挑选期间队伍消退": "Retail · Queue clears during browsing",
    "零售 · 新顾客陆续结账": "Retail · Customers join the checkout queue",
    "零售 · 机位覆盖不足": "Retail · Limited camera coverage",
    "零售线上预订": "Retail preorder",
    "需要 application/json": "Content-Type must be application/json",
    "需要单独的待办交易队伍；不能将画面人数直接当作订单": "Enter the waiting transaction queue. A camera person count does not provide the queue.",
    "页面浏览人数": "Page viewers",
    "页面浏览人数、店内人数未直接折算订单；没有本店转化记录。": "Page views and store occupancy are reported separately from order estimates.",
    "预计到店后等待": "Wait after expected arrival",
    "预计进店至结账完成": "Visit duration after expected arrival",
    "餐饮 · 7 单线上 + 9 单线下": "Dining · 7 online and 9 walk-in orders",
    "餐饮 · 断流与数据过期": "Dining · Disconnected and stale data",
    "餐饮 · 正在制作与重复订单事件": "Dining · Orders in progress and duplicate events",
    "餐饮 · 预订单待确认": "Dining · Preorder pending confirmation",
    "餐饮预订": "Dining preorder",
    "高级输入 · 查看或修改完整模拟 JSON": "Advanced · Edit full simulation JSON",
    "；使用 1–6 分钟工程初值，未按本店校准": ". Using the default range of 1–6 minutes",
    "；未用于数值计算": ". Excluded from the estimate"
}
