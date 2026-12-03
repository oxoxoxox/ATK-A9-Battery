import Foundation
import IOKit

// Compx 私有协议编解码（来自 hub.atk.pro 3.2.16 逆向）：
// Output Report 0x08 携带 16 字节命令，Input Report 0x08 返回响应。
// 校验和公式：checkSum = 85 - (sum([reportID, ...payload[0..14]]) & 255)
// 纯协议代码，禁止 NSLog；日志放在 Provider / HIDSession。
enum CompxCodec {
    static let outputReportID: CFIndex = 0x08
    static let inputReportID: UInt32 = 0x08
    static let reportLength = 16  // payload 长度（不含 Report ID）
    static let cmdGetBattery: UInt8 = 0x04
    static let cmdGetMouseVersion: UInt8 = 0x12
    static let cmdGetDongleVersion: UInt8 = 0x1D
    static let calChecksumWithReportID = true

    static func calcChecksum(reportID: UInt8, data: [UInt8]) -> UInt8 {
        var total = data.prefix(15).reduce(0) { $0 + UInt32($1) }
        if calChecksumWithReportID {
            total += UInt32(reportID)
        }
        // 先做 & 0xFF，再转 UInt8；否则 85 - low 为负数时 Swift 会 trap。
        return UInt8((85 - Int(total & 255)) & 0xFF)
    }

    static func makeCommandReport(commandId: UInt8) -> [UInt8] {
        var payload = [UInt8](repeating: 0, count: reportLength)
        payload[0] = commandId
        payload[15] = calcChecksum(reportID: UInt8(outputReportID), data: payload)

        var report = [UInt8](repeating: 0, count: reportLength + 1)
        report[0] = UInt8(outputReportID)
        report[1...] = payload[0...]
        return report
    }

    static func stripReportIDIfNeeded(_ bytes: [UInt8]) -> [UInt8] {
        // IOKit 的回调缓冲区带 Report ID（17 字节）；WebHID/hidapi 的
        // 16 字节 payload 不带。只有在长度确实是 17 且首字节为 0x08 时才剥离，
        // 避免把 16 字节 payload 的命令 0x08 误当 Report ID。
        if bytes.count >= reportLength + 1, bytes.first == UInt8(inputReportID) {
            return Array(bytes.dropFirst())
        }
        return bytes
    }

    // Compx 协议: GetBatteryLevel=0x04, 响应 commandId 回显 0x04。
    // payload[1]=commandStatus(0 成功), payload[4]=dataValidLen(>=2),
    // payload[5]=batteryLevel, payload[6]=batteryCharge,
    // payload[7..8]=millivolts（大端）, payload[15]=checksum。
    // 必须校验，否则接收器的无效帧会被解析成 255%/0%。
    static func parseBattery(reportID: UInt32, bytes: [UInt8]) -> BatteryReading? {
        guard reportID == inputReportID else { return nil }
        let payload = stripReportIDIfNeeded(bytes)
        guard payload.count >= reportLength else { return nil }
        guard payload[0] == cmdGetBattery else { return nil }
        guard payload[1] == 0 else { return nil }
        guard payload[4] >= 2 else { return nil }
        guard payload[15] == calcChecksum(reportID: UInt8(inputReportID), data: payload) else { return nil }

        let percent = Int(payload[5])
        guard (0...100).contains(percent) else { return nil }
        let isCharging = payload[6] != 0
        return BatteryReading(percent: percent, isCharging: isCharging)
    }

    // 解析版本响应（GetMouseVersion=0x12 / GetDongleVersion=0x1D）
    // 版本格式：payload[5]=主版本, payload[6]=次版本 → "X.YY" (hex)
    static func parseVersion(reportID: UInt32, bytes: [UInt8]) -> (commandId: UInt8, version: String)? {
        guard reportID == inputReportID else { return nil }
        let payload = stripReportIDIfNeeded(bytes)
        guard payload.count >= reportLength else { return nil }
        guard payload[0] == cmdGetMouseVersion || payload[0] == cmdGetDongleVersion else { return nil }
        guard payload[1] == 0, payload[4] >= 2 else { return nil }
        guard payload[15] == calcChecksum(reportID: UInt8(inputReportID), data: payload) else { return nil }
        return (payload[0], String(format: "%X.%02X", payload[5], payload[6]))
    }
}
