# ATK A9 Ultra Max三模 电量

让 macOS 电池小组件和 [AirBattery](https://github.com/lihaoyun6/AirBattery) 显示 ATK A9 Ultra Max三模 的 2.4G 模式电量。

程序直接读取 ATK A9 Ultra Max三模 的 2.4G 接收器（Compx `Wireless mouse 8k NANO dongle-L`）的私有 HID 电量报告，每 5 秒更新一次电量和充电状态；鼠标空闲约 8–10 秒会休眠，读取失败时保留上一次有效读数。菜单栏图标是一个电量环：外圈从左下角到右下角按当前电量着色（充电时绿色，40% 及以下为土黄，20% 及以下为橙红，其余为随系统明暗自动切换的黑/暖白），中心是鼠标，底部开口处是百分比数字，充电时环顶显示绿色闪电。点击图标弹出悬浮面板，查看电量环、连接状态、输入监控授权、开机启动和 AirBattery 同步状态，并可立即刷新、打开日志文件夹、查看关于页面或退出；右键图标则打开系统风格的快捷菜单。它不会修改 AirBattery，也不会写入 AirBattery 的容器目录。

![macOS 电池小组件显示 ATK A9 Ultra Max三模 电量](assets/macos-battery-widgets.png)

## 下载与启动

1. 从 Releases 下载 `MouseBatteryBridge-<版本号>.dmg`（或 `MouseBatteryBridge.app.zip`），打开后把应用拖到“应用程序”。自行打包 DMG 见下文“从源码构建”。
2. 本项目没有 Apple Developer ID 签名和公证。若 macOS 提示应用已损坏或无法验证开发者，只移除本应用的下载隔离属性：

   ```bash
   sudo xattr -dr com.apple.quarantine /Applications/MouseBatteryBridge.app
   ```

3. 启动应用，点击菜单栏鼠标图标打开面板，在“输入监控”一行点击“去授权”（右键菜单中也有“输入监控授权…”），再到“系统设置 → 隐私与安全性 → 输入监控”允许“MouseBatteryBridge for ATK A9 Ultra Max三模”。授权后重新启动应用。

不要使用 `spctl --master-disable` 全局关闭 Gatekeeper。

## AirBattery Nearcast

AirBattery 不是必需的；macOS 电池小组件可由本程序独立更新。需要同步到 AirBattery 时：

1. 在 AirBattery 设置中开启 Nearcast。
2. 在终端运行一次下面的命令，把 AirBattery 的 Nearcast 群组 ID 写入本程序自己的偏好设置（Bundle ID 以 `Info.plist` 的 `CFBundleIdentifier` = `local.atka9.MouseBatteryBridge` 为准）：

   ```bash
   defaults write local.atka9.MouseBatteryBridge nearcastGroupID \
     "$(defaults read com.lihaoyun6.AirBattery ncGroupID)"
   ```

3. 重新启动 `MouseBatteryBridge.app`，并在 macOS 询问时允许其访问本地网络。

群组 ID 不会写入应用包或上传到网络。AirBattery 重置群组 ID、重新安装或换 Mac 后，需要重新执行上述命令。

## 注意事项

- 仅适配 ATK A9 Ultra Max三模 的 2.4G 接收器 `VID 0x373B / PID 0x11FE`，不适用于蓝牙模式或其他型号。
- 鼠标必须已与接收器配对；网页驱动运行时可能占用 HID 接口，测试前请关闭相关页面。
- 应用需要“输入监控”权限读取 HID 报告；Nearcast 还需要“本地网络”权限。
- 应用启动时立即查询一次，5 秒后若仍无读数再查一次，之后每 5 秒查询。读取失败时保留上一次有效电量，不会发布假 `0%`。
- 鼠标空闲约 8–10 秒会进入休眠；应用每 5 秒查询一次，休眠时保留上一次有效读数，移动鼠标后恢复。
- 充电标志 `0` = 未充电，非 `0` = 充电中；本鼠标在 100% 时可能是 `0` 或 `1`，不使用 `2` 表示充满。
- 应用退出后，macOS 电源项会消失；AirBattery 会收到离线状态，但其界面或小组件可能要等下一次时间线刷新才消失。
- 系统电池小组件的刷新由 macOS 调度，显示可能比真实电量晚一个刷新周期。
- 系统电源项使用 macOS 的非公开 IOKit 接口，未来系统版本可能改变行为。
- 仅支持 Apple Silicon（arm64），不支持 Intel Mac。

## 从源码构建

需要 macOS 13 或更高版本及 Xcode Command Line Tools：

```bash
./build.sh
open dist/MouseBatteryBridge.app
```

需要安装包时运行 `./dmg.sh`，它会先执行 `build.sh`，再生成 `dist/MouseBatteryBridge-<版本号>.dmg`（版本号取自 `Info.plist`，内含应用和“应用程序”快捷方式）。

无硬件的协议断言可用 `./test.sh` 单独运行（编译 codec、电量服务、面板状态模型、菜单栏图标与按钮规则，不编译窗口和系统发布器）。

构建脚本默认使用 ad-hoc 签名，不需要开发者证书。产物位于 `dist/MouseBatteryBridge.app`。如果本机有开发证书，建议用稳定身份构建，避免每次重新编译后都要重新授予输入监控权限：

```bash
CODE_SIGN_IDENTITY="Apple Development: 你的证书名称" ./build.sh
CODE_SIGN_IDENTITY="Apple Development: 你的证书名称" ./dmg.sh
```

## 发布

版本号保存在 `Info.plist` 的 `CFBundleShortVersionString`（版本）和 `CFBundleVersion`（构建号）。发版步骤：

1. 修改 `Info.plist` 的两个版本字段，并在 `CHANGELOG.md` 中加入同版本小节；
2. 提交后打标签并推送：

   ```bash
   git tag -a v2.1.2 -m "MouseBatteryBridge 2.1.2 (build 9)"
   git push origin v2.1.2
   ```

推送 `v` 开头的标签会触发 `.github/workflows/release.yml`：在 `xcode-27` 镜像（macOS 27，arm64）上运行 `./test.sh` 和 `./dmg.sh`，校验产物为纯 arm64，再把 `MouseBatteryBridge-<版本号>.dmg` 与 `MouseBatteryBridge.app.zip` 上传到对应的 GitHub Release。Release 说明取自 `CHANGELOG.md` 的同版本小节；标签与 `Info.plist` 版本不一致时工作流会直接失败。

也可以在 Actions 页面手动运行该工作流并填写 tag 重新发布，已存在的 Release 只覆盖上传产物。

## 代码结构

```
Sources/
  Battery/    # 电量值对象、设备身份、Provider 协议、轮询服务
  HID/        # VID/PID/Usage 匹配、IOKit 打开/发送/等待
  Devices/    # 每只鼠标一个 Provider（ATK A9 用 CompxCodec 解析私有协议）
  Publishers/ # 系统电源项（IOPS）与 AirBattery Nearcast
  UI/         # 菜单栏电量环、悬浮面板（SwiftUI）、关于窗口、状态模型
  App/        # 生命周期、定时器（后台查询）、权限与开机启动动作、接线
Tests/        # 无硬件的 CompxCodec 断言
```

## 适配其他鼠标

加一只同类鼠标只需新增 Provider，不必改菜单栏、电源项和 Nearcast：

1. 新建 `Sources/Devices/<Vendor>/<Name>Provider.swift`，实现 `BatteryProvider`。
2. 若协议是 Compx 同类（Output `0x08` + 16 字节 command、`0x55 - sum` 校验和、`FF02:0002` 命令集合），复用 `CompxCodec`，只换 `HIDMatch` 和 `DeviceIdentity`；解析前要校验 checksum、commandStatus、dataValidLen 和电量 0..100。
3. 若只是字节布局不同但仍是 Output + Input Report，新建 `*Codec.swift`，继续用 `HIDSession`。
4. 若改为 Feature Report / 广播 / BLE，不要改 `HIDSession`，在 Provider 内自己取电。
5. 在 `DeviceCatalog.makeProviders()` 追加实例。数组顺序 = 匹配优先级；同一时间只服务第一只匹配成功的鼠标。
6. `./test.sh`（有 codec 测试时）和 `./build.sh`。

> ATK 还有两种不同协议：V75X 键盘（`320F:5088/5055`、`FF1C:0092`、命令 `0x1A`）和 BITMOUSE 接收器（如 `373B:1216`、`FF05:0001`、`0x72` 标记、命令 7/15）。它们不能复用 `CompxCodec`；协议细节见 `doc/技术文档.md` 第 5 节。

最小骨架：

```swift
final class OtherMouseProvider: BatteryProvider {
    let identity = DeviceIdentity(
        displayName: "...",
        appName: "MouseBatteryBridge",
        accessoryIdentifier: "...",
        deviceType: "Mouse",
        receiverVendorID: 0x0000,
        accessoryProductID: 0x0000
    )
    let queryInterval: TimeInterval = 5
    let timeout: TimeInterval = 3

    func readBattery() throws -> BatteryReading {
        try HIDSession.withDevice(match, displayName: identity.displayName) { connection in
            try connection.sendOutput(reportID: ..., bytes: ...)
            return try connection.awaitInput(timeout: timeout) { reportID, bytes in
                // parse → BatteryReading?
                nil
            }
        }
    }
}
```

然后：`DeviceCatalog.makeProviders() -> [ATKA9Provider(), OtherMouseProvider()]`。

### 从网页驱动快速抓 HID 报文

HAR 不会记录 WebHID 的 USB 收发内容，只会保存网页、接口请求和 JavaScript 文件。HAR 适合搜索协议实现；要拿到真实报文，最快的方法是在 Chrome/Edge 的网页驱动页面打开开发者工具，在 Console 运行下面的拦截代码，然后点击网页里的“连接”或“刷新设备”：

```javascript
const toBytes = data => data instanceof ArrayBuffer
  ? new Uint8Array(data)
  : new Uint8Array(data.buffer, data.byteOffset, data.byteLength);

const hex = data => [...toBytes(data)]
  .map(value => value.toString(16).padStart(2, "0"))
  .join(" ");

const originalSendReport = HIDDevice.prototype.sendReport;
HIDDevice.prototype.sendReport = function (reportId, data) {
  console.log("HID OUT", this.productName, `reportId=0x${reportId.toString(16)}`, hex(data));
  return originalSendReport.call(this, reportId, data);
};

const originalSendFeature = HIDDevice.prototype.sendFeatureReport;
HIDDevice.prototype.sendFeatureReport = function (reportId, data) {
  console.log("HID FEATURE OUT", this.productName, `reportId=0x${reportId.toString(16)}`, hex(data));
  return originalSendFeature.call(this, reportId, data);
};

const originalReceiveFeature = HIDDevice.prototype.receiveFeatureReport;
HIDDevice.prototype.receiveFeatureReport = async function (reportId) {
  const data = await originalReceiveFeature.call(this, reportId);
  console.log("HID FEATURE IN", this.productName, `reportId=0x${reportId.toString(16)}`, hex(data));
  return data;
};

for (const device of await navigator.hid.getDevices()) {
  console.log("HID DEVICE", {
    productName: device.productName,
    vendorId: `0x${device.vendorId.toString(16)}`,
    productId: `0x${device.productId.toString(16)}`,
    collections: device.collections
  });

  device.addEventListener("inputreport", event => {
    console.log(
      "HID IN",
      device.productName,
      `reportId=0x${event.reportId.toString(16)}`,
      hex(event.data)
    );
  });
}
```

先在网页中授权一次设备，再执行代码。如果网页在执行拦截代码之前已经缓存了 `sendReport` 函数，可在 DevTools 的 Sources 中搜索这些关键词并打断点：

```text
navigator.hid
requestDevice
sendReport
sendFeatureReport
receiveFeatureReport
inputreport
battery
charge
power
isCharging
```

每次操作至少记录以下内容：

- 接收器的 VID/PID、产品名。
- `device.collections` 中的 Usage Page、Usage。
- Output/Feature Report ID、Payload 长度和完整查询字节。
- Input Report ID、Payload 长度和完整响应字节。
- 网页解析电量和充电状态的代码。

WebHID 的 `event.reportId` 是单独参数，`event.data` 通常不包含 Report ID；IOKit 某些设备会把 Report ID 同时放在缓冲区第 0 字节。`CompxCodec.parseBattery` 兼容这两种输入布局。

### 快速找到电量字节和充电位

不要只抓一份回包。保持电量基本不变，分别采集“未插线”和“正在充电”的响应；再采集两个不同电量百分比的响应。把已经去掉 Report ID 的十六进制 Payload 粘贴到下面的脚本：

```python
before = bytes.fromhex("06 00 ...")
after  = bytes.fromhex("06 00 ...")

if len(before) != len(after):
    raise SystemExit(f"长度不同：{len(before)} != {len(after)}")

for offset, (old, new) in enumerate(zip(before, after)):
    if old != new:
        print(
            f"byte[{offset}] 0x{old:02X} -> 0x{new:02X} "
            f"xor=0x{old ^ new:02X}"
        )
```

判断方法：

- 插线前后只有某一位稳定翻转，这一位通常是充电状态。比如 XOR 为 `0x80`，说明最高位可能是充电位。
- 随电量变化而变化、数值接近 `0–100` 的低位通常是电量。
- 每次查询都变化的字段可能是序号、时间或校验值，不要直接当成电量。
- 最后一个变化字节经常是校验和。先在网页脚本里搜索求和、XOR、CRC 等计算。
- 至少重复三轮插线/拔线，避免把配置档位、回报率变化误认为充电状态。

（历史模板）京东京造 JZM5 的结果是：

```text
payload[19] & 0x7F       = 电量百分比
(payload[19] & 0x80) != 0 = 正在充电
```

也就是同一个字节的低 7 位保存电量，最高位保存充电状态。ATK A9 的对应布局见 `CompxCodec.parseBattery`：去 Report ID 的 16 字节 payload 中 `payload[5]` 是电量、`payload[6]` 是充电标志；17 字节 IOKit 帧整体偏移 +1。

### 确认 macOS 的 HID 接口

网页看到的 Collection 不一定等于 macOS 枚举出的主 Usage。先用十进制 VID/PID 查看候选接口（例：历史模板 JZM5 `VID 0x362D / PID 0xD107`）：

```bash
hidutil list --matching '{"VendorID":13869,"ProductID":53511}'
```

十六进制转十进制可用：

```bash
printf '%d\n' 0x373B
printf '%d\n' 0x11FE
```

把枚举出的 `PrimaryUsagePage` 和 `PrimaryUsage` 写入 `HIDMatch`。如果存在多个接口，优先测试厂商自定义 Usage Page，不要向普通鼠标移动或键盘输入接口发送私有命令。

### 填入适配区并验证

1. 新建 `Sources/Devices/<Vendor>/<Name>Provider.swift`，填入 VID/PID、Usage、Report ID 与 `DeviceIdentity`。
2. 在 codec 的组包函数中复刻网页发送的完整报告。注意 IOKit 对部分设备要求缓冲区第 0 字节包含 Report ID。
3. 在解析函数中先验证响应类型和命令字，再解析电量及充电位。
4. 关闭网页驱动，避免浏览器同时占用接口。
5. 执行 `./build.sh`，运行 `dist/MouseBatteryBridge.app`。
6. 分别测试未充电、充电中和电量变化，确认系统组件与 AirBattery 一致。

如果新设备使用 Feature Report、加密会话、动态校验或主动广播而不是“Output + Interrupt-IN”，需要在 Provider 内自己实现取电；这些行为无法只靠更换字节偏移完成。

### 本地调试脚本

- `doc/read_battery.py`：hidapi 读取电量，支持 `--raw`、`--repeat N`、`--watch`（观察充满状态）和 `--sleep-test`（测量休眠窗口）。
- `doc/iokit_battery.py`：IOKit ctypes 诊断脚本，验证 `0xFF05:0x00` 接口上的 Report ID 8 收发。
- `doc/cdp_battery.py`：Chrome CDP + WebHID 备用方案；原生 IOKit 可用时不需要。

```bash
python3 -m venv .venv
.venv/bin/pip install -i https://mirrors.aliyun.com/pypi/simple hidapi
.venv/bin/python doc/read_battery.py --repeat 3 --interval 5 --raw
.venv/bin/python doc/read_battery.py --watch --interval 15 --max-minutes 30
.venv/bin/python doc/read_battery.py --sleep-test --interval 1 --max-minutes 2
```

## 工作原理

ATK A9 Ultra Max三模 的 2.4G 接收器（`373B:11FE`，产品名 `Wireless mouse 8k NANO dongle-L`）在厂商接口上使用 Compx 私有协议。macOS 枚举到的接口是 `PrimaryUsagePage 0xFF05 / Usage 0x00`，实际承载电量命令的集合是 `FF02:0002`：

- **发送**：Output Report ID `0x08`，16 字节 payload；首字节命令 `0x04`（GetBatteryLevel），末字节校验和 `0x55 - (ReportID + sum(payload[0..14])) & 0xFF`。
- **接收**：Input Report ID `0x08`；去掉 Report ID 后的 16 字节 payload 中，`[1]` = commandStatus（0 成功）、`[4]` = dataValidLen（≥2）、`[5]` = 电量、`[6]` = 充电标志、`[7..8]` = 毫伏（大端）、`[15]` = 校验和。IOKit 回调的 17 字节缓冲区整体偏移 +1。
- **校验**：checksum、commandStatus、dataValidLen 和电量 0..100 全部通过才发布；无效帧不会显示成 255% / 0%。
- **充电**：`0` = 未充电，非 `0` = 充电中；100% 时可能是 `0` 或 `1`，本鼠标不使用 `2` 表示充满。
- **休眠**：鼠标空闲约 8–10 秒进入休眠，休眠后 1 秒窗口内 0 个报告；应用每 5 秒查询，失败时保留上一次读数，移动鼠标后恢复。

随后将结果发布为 macOS Accessory Power Source，并可选通过 AirBattery Nearcast 在本机同步。

## Contributors

- LANMIN-X
- HaloBattery：Compx report-8 协议交叉验证
- OpenAI Codex：协助协议分析、macOS 桥接实现与文档整理

## 许可证

本项目采用 [MIT License](LICENSE)。
