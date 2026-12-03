#!/usr/bin/env python3
"""读取 ATK A9 Ultra Max 三模（Compx 8K 接收器 373B:11FE）的电量。

协议来自 hub.atk.pro 3.2.16 的 wZt 类，并被 HaloBattery providers/compx.py
交叉验证：Report ID 0x08 + 16 字节 payload。

    [0]     commandId        0x04 = GetBatteryLevel
    [1]     commandStatus    0 = 成功，1 = 错误
    [2..3]  eepromAddress    大端（电量响应中为 0）
    [4]     dataValidLen     有效数据长度；0xFF/0 表示无效
    [5]     batteryLevel     0..100
    [6]     batteryCharge    0 = 未充电，非 0 = 充电中
    [7..8]  batteryVoltage   大端 mV
    [15]    checkSum         0x55 - (0x08 + sum(payload[0..14]))

注意：
- 发送时必须把 Report ID 0x08 放在第一字节，即 write 17 字节。
- macOS hidapi 的 read() 返回 17 字节（含 Report ID）。
- 只检查 commandId 会把接收器的无效帧解析成 255%/0%，所以下面的
  parse_battery() 同时校验 commandStatus、dataValidLen、checksum 和范围。

依赖：
    python3 -m venv .venv
    .venv/bin/pip install -i https://mirrors.aliyun.com/pypi/simple hidapi
    .venv/bin/python doc/read_battery.py
"""

from __future__ import annotations

import argparse
import time

import hid

VID = 0x373B
PID = 0x11FE
REPORT_ID = 0x08
CMD_GET_BATTERY = 0x04
CMD_GET_ONLINE = 0x03
CMD_GET_MOUSE_CIDMID = 0x10
CMD_GET_MOUSE_VERSION = 0x12
CMD_GET_DONGLE_VERSION = 0x1D


def hexs(data) -> str:
    return " ".join(f"{b:02x}" for b in data)


def checksum(payload16) -> int:
    return (0x55 - (REPORT_ID + sum(payload16[:15]))) & 0xFF


def make_frame(command: int) -> bytes:
    payload = bytearray(16)
    payload[0] = command
    payload[15] = checksum(payload)
    return bytes([REPORT_ID]) + bytes(payload)


def parse_battery(frame) -> tuple[int, bool, int, int] | None:
    """Return (level, charging, millivolts, charge_raw) for a valid reply."""
    if not frame or len(frame) < 17:
        return None
    frame = bytes(frame[:17])
    if frame[0] != REPORT_ID or frame[1] != CMD_GET_BATTERY:
        return None
    if frame[2] != 0x00:              # commandStatus
        return None
    if frame[5] < 2:                  # dataValidLen: level + charge
        return None
    if frame[16] != checksum(frame[1:17]):
        return None
    level = frame[6]
    if not 0 <= level <= 100:
        return None
    charge_raw = frame[7]
    millivolts = (frame[8] << 8) | frame[9]
    return level, charge_raw != 0, millivolts, charge_raw


def find_interface():
    infos = hid.enumerate(VID, PID)
    if not infos:
        return None
    for info in infos:
        if info.get("usage_page") == 0xFF05:
            return info
    for info in infos:
        if info.get("usage_page", 0) >= 0xFF00:
            return info
    return None


def read_once(device, timeout=1.0):
    """Send one query and return all reports received within timeout."""
    device.write(make_frame(CMD_GET_BATTERY))
    end = time.time() + timeout
    reports = []
    while time.time() < end:
        data = device.read(64, 100)
        if data:
            reports.append(bytes(data))
    return reports


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat", type=int, default=1, help="连续查询次数")
    parser.add_argument("--interval", type=float, default=1.0, help="查询间隔（秒）")
    parser.add_argument("--raw", action="store_true", help="打印每次查询收到的原始帧")
    parser.add_argument("--device-info", action="store_true", help="读取 CID/MID、鼠标/接收器版本、在线状态")
    parser.add_argument("--watch", action="store_true", help="持续轮询，直到 100%% 且看到 charge=2，或超时")
    parser.add_argument("--sleep-test", action="store_true", help="等待首个有效帧，然后测量到首个无有效帧的空闲时长")
    parser.add_argument("--max-minutes", type=float, default=30.0, help="--watch / --sleep-test 的最长运行时间（分钟）")
    parser.add_argument("--full-samples", type=int, default=6, help="100%% 后继续观察的样本数")
    args = parser.parse_args()

    info = find_interface()
    if not info:
        print("未找到 373B:11FE 的接收器；请确认已插入 2.4G dongle。")
        return 1

    print(f"接口: UsagePage=0x{info['usage_page']:04X} Usage=0x{info['usage']:04X} "
          f"interface={info.get('interface_number')} product={info.get('product_string')!r}")

    device = hid.device()
    device.open_path(info["path"])
    device.set_nonblocking(True)
    try:
        if args.device_info:
            for command, label in (
                (CMD_GET_MOUSE_CIDMID, "GetMouseCIDMID"),
                (CMD_GET_MOUSE_VERSION, "GetMouseVersion"),
                (CMD_GET_DONGLE_VERSION, "GetDongleVersion"),
                (CMD_GET_ONLINE, "GetWirelessMouseOnline"),
            ):
                device.write(make_frame(command))
                time.sleep(0.15)
                got = []
                end = time.time() + 0.5
                while time.time() < end:
                    data = device.read(64, 50)
                    if data:
                        got.append(bytes(data))
                for data in got:
                    print(f"{label}: {hexs(data)}")
            print()

        if args.sleep_test:
            print("等待鼠标唤醒：请移动/点击鼠标。捕获到首个有效帧后开始计时，"
                  f"最长等待 {args.max_minutes:g} 分钟。")
            deadline = time.time() + args.max_minutes * 60
            armed_at = None
            last_valid = None
            while time.time() < deadline:
                reports = read_once(device)
                parsed = next((p for p in (parse_battery(r) for r in reports) if p), None)
                now = time.time()
                stamp = time.strftime("%H:%M:%S")
                if parsed:
                    level, charging, millivolts, charge_raw = parsed
                    if armed_at is None:
                        armed_at = now
                        print(f"[{stamp}] 已捕获有效帧，开始计时：{level}% charge={charge_raw} "
                              f"{millivolts} mV；现在请停止移动鼠标，不要触碰它。", flush=True)
                    last_valid = now
                    print(f"[{stamp}] 有效 {level}% charge={charge_raw} {millivolts} mV",
                          flush=True)
                elif armed_at is not None and last_valid is not None:
                    idle = now - last_valid
                    print(f"[{stamp}] 首个无有效帧；距上次有效帧约 {idle:.1f}s（含 1s 读取窗口）",
                          flush=True)
                    break
                else:
                    print(f"[{stamp}] 等待唤醒...", flush=True)
                time.sleep(args.interval)
            else:
                print("超时：未捕获到“有效帧 → 无有效帧”的完整过程。", flush=True)
        elif args.watch:
            deadline = time.time() + args.max_minutes * 60
            full_samples = 0
            sample = 0
            print(f"开始观察：每 {args.interval:g}s 查询，最长 {args.max_minutes:g} 分钟；"
                  f"100% 后继续看 {args.full_samples} 个样本")
            while time.time() < deadline:
                sample += 1
                reports = read_once(device)
                if args.raw:
                    for data in reports:
                        print(f"  raw: {hexs(data)}")
                parsed = next((p for p in (parse_battery(r) for r in reports) if p), None)
                stamp = time.strftime("%H:%M:%S")
                if parsed:
                    level, charging, millivolts, charge_raw = parsed
                    print(f"[{stamp}] #{sample} {level}%  charge={charge_raw}  "
                          f"{millivolts} mV  {'充电中' if charging else '未充电'}", flush=True)
                    if level >= 100:
                        full_samples += 1
                        if charge_raw == 2:
                            print(f"[{stamp}] 观察到 100% 且 charge=2，停止观察。", flush=True)
                            break
                        if full_samples >= args.full_samples:
                            print(f"[{stamp}] 100% 已观察 {full_samples} 次，charge 仍为 {charge_raw}，停止观察。",
                                  flush=True)
                            break
                else:
                    print(f"[{stamp}] #{sample} 无有效电量帧（收到 {len(reports)} 个报告）", flush=True)
                time.sleep(args.interval)
            else:
                print("观察超时，未看到 100% + charge=2。", flush=True)
        else:
            for index in range(args.repeat):
                reports = read_once(device)
                if args.raw:
                    for data in reports:
                        print(f"  raw: {hexs(data)}")
                parsed = next((p for p in (parse_battery(r) for r in reports) if p), None)
                if parsed:
                    level, charging, millivolts, charge_raw = parsed
                    print(f"[{index + 1}] {level}%  charge={charge_raw}  "
                          f"{'充电中' if charging else '未充电'}  {millivolts} mV")
                else:
                    print(f"[{index + 1}] 无有效电量帧（收到 {len(reports)} 个报告）")
                if index + 1 < args.repeat:
                    time.sleep(args.interval)
    finally:
        device.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
