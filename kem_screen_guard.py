#!/usr/bin/env python3
"""
Turn Off Screen — Cross-Platform (Windows, Linux X11/Cinnamon & macOS) Display Manager & 24/7 Server Guard
Version: 2.0.0
Author: Duong Birken (https://duongbirken.deta.vn)
Default Language: English (en), with built-in Vietnamese (vi) language switching.

Features:
  1. Soft Screen Off (soft-off): Turns off display via WM_SYSCOMMAND (Windows), DPMS (Linux),
     or pmset displaysleepnow (macOS). Wakes up on mouse movement or any key press.
  2. Hard Screen Off (hard-off):
     - Windows: Win32 Low-Level Hooks (WH_MOUSE_LL + WH_KEYBOARD_LL) swallow physical mouse bumps
       while preserving bot/injected input. Wakes up on physical keyboard press.
     - Linux: Disables physical xinput pointers + sets 0% hardware backlight. Wakes on key press.
     - macOS: Enforces continuous display sleep lock while keeping CPU/network awake via caffeinate.
  3. 24/7 Keep-Awake, Clamshell Lid-Close Protection & Auto-Start (Windows Registry HKCU Run,
     Linux systemd user service, macOS LaunchAgents + caffeinate).
  4. Self-Healing Wi-Fi / Network & Background Service Watchdog with Native System Tray & Hotkeys.
"""

import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

APP_VERSION = "2.0.0"
IS_FROZEN = bool(getattr(sys, "frozen", False))
APP_DIR = Path(sys.executable).resolve().parent if IS_FROZEN else Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

IS_WINDOWS = sys.platform == "win32"
IS_MACOS = sys.platform == "darwin"
IS_LINUX = not IS_WINDOWS and not IS_MACOS

CREATE_NO_WINDOW = 0x08000000 if IS_WINDOWS else 0
TMP_DIR = Path(os.environ.get("TEMP", "/tmp"))
STATE_FILE = TMP_DIR / "kem_screen_guard_state.json"
PID_FILE = TMP_DIR / "kem_hard_off_watcher.pid"
MAC_CAFFEINATE_PID = TMP_DIR / "kem_mac_caffeinate.pid"
MAC_LAUNCH_AGENT = Path.home() / "Library" / "LaunchAgents" / "com.duongbirken.turnoffscreen.plist"
CONFIG_FILE = Path.home() / ".config" / "turn-off-screen" / "settings.json"
BACKLIGHT_HELPER = "/usr/libexec/csd-backlight-helper"
DEFAULT_FALLBACK_BRIGHTNESS = 23529

if IS_WINDOWS:
    import win_guard

_LAST_POWERCFG_SYNC = 0.0

KEM_SERVICES = [
    ("deta-ai.service", "Web + AI Worker (8080)"),
    ("deta-tunnel.service", "Cloudflare Tunnel HTTPS"),
]

KEM_TIMERS = [
    ("deta-morning-strategy.timer", "Morning Strategy 06:00"),
    ("deta-social.timer", "Daily Report 20:30"),
    ("deta-tsh-reply.timer", "Auto Bot 10:00"),
]

I18N: Dict[str, Dict[str, str]] = {
    "en": {
        "wifi_ok": "📶 Network / Wi-Fi: Connected & Stable",
        "wifi_down": "⚠️ Network / Wi-Fi: Disconnected ({state})",
        "wifi_healed": "🔄 Wi-Fi: Auto-reconnected successfully",
        "wifi_lost": "❌ Wi-Fi: Signal lost ({state})",
        "svc_restarted": "🔄 {label}: Auto-restarted (OK)",
        "svc_stopped": "❌ {label}: Stopped ({status})",
        "svc_running": "✅ {label}: Running",
        "timers_status": "⏱️ Automation Timers: {active}/{total} active",
        "wake_title": "☀️ Screen Restored",
        "wake_body": "Mouse, touchpad, and display have been restored.\n24/7 background guard remains active.",
        "soft_title": "🌙 Turning Off Screen (Soft Mode)",
        "soft_hint": "💡 Move mouse or press any key to wake the screen.",
        "hard_title": "🔒 Hard Screen Lock Active (Mouse Ignored)",
        "hard_hint": "⌨️ Press ANY KEY on the keyboard to unlock and wake the screen.",
        "status_title": "📊 System, Network & Power Guard Status",
        "lid_on": "Enabled (Keep running when lid closed / display off)",
        "lid_warn": "Warning ({val})",
        "guard_on": "Active 24/7 (Tray & Global Hotkeys)",
        "guard_off": "Background guard inactive",
        "sleep_line": "🛡️ Keep-Awake Guard: {status}",
        "lid_line": "💻 Lid / Display-Off Mode: {status}",
        "startup_line": "🚀 Launch at Startup: {status}",
        "startup_yes": "Enabled",
        "startup_no": "Disabled",
        "tray_header_ok": "🟢 Server Guard: Services & Tunnel Running",
        "tray_header_warn": "⚠️ Server Guard: Attention Required!",
        "win_tray_header_ok": "🟢 Server Guard: Keep-Awake & Network Active",
        "win_tray_header_warn": "⚠️ Server Guard: Network Disconnected!",
        "tray_lid": "🛡️ Keep-Awake & Lid-Close: Active (24/7)",
        "tray_soft": "🌙 Soft Screen Off (Move mouse to wake)\tCtrl+Alt+O",
        "tray_hard": "🔒 Hard Screen Off (Press key to wake)\tCtrl+Alt+K",
        "tray_wake": "☀️ Wake / Unlock Screen Now",
        "tray_status": "📊 Check Status & Show Notification\tCtrl+Alt+S",
        "tray_restart": "🔄 Restart Background Services",
        "tray_startup_on": "🚀 Launch at Windows Startup: ON",
        "tray_startup_off": "🚀 Launch at Windows Startup: OFF",
        "tray_lang": "🌐 Switch Language to Tiếng Việt (Vietnamese)",
        "tray_exit": "❌ Exit 24/7 Tray Guard",
        "restarted_title": "🔄 Background Services Restarted",
        "restarted_body": "All monitored services and tunnels have been refreshed.",
        "lang_switched_title": "🌐 Language Updated",
        "lang_switched_body": "Default interface language is now set to English.",
        "startup_on_title": "🚀 Auto-Start Enabled",
        "startup_on_body": "Turn Off Screen 24/7 Guard will start automatically when you sign in.",
        "startup_off_title": "🚀 Auto-Start Disabled",
        "startup_off_body": "Turn Off Screen will no longer launch automatically at system startup.",
        "tray_started_title": "🛡️ Turn Off Screen 24/7 Guard Active",
        "tray_started_body": "System Tray icon & Global Hotkeys (Ctrl+Alt+O / K / S) are now running.",
        "tooltip_header": "Turn Off Screen — 24/7 Server Guard",
        "tooltip_footer": "💻 Lid-Close Protection: Enabled\n(Click icon to open control menu)",
    },
    "vi": {
        "wifi_ok": "📶 Mạng / Wi-Fi: Đang kết nối ổn định",
        "wifi_down": "⚠️ Mạng / Wi-Fi: Mất kết nối ({state})",
        "wifi_healed": "🔄 Wi-Fi: Đã tự động kết nối lại thành công",
        "wifi_lost": "❌ Wi-Fi: Đang mất sóng ({state})",
        "svc_restarted": "🔄 {label}: Đã tự động bật lại (OK)",
        "svc_stopped": "❌ {label}: Đang dừng ({status})",
        "svc_running": "✅ {label}: Đang chạy",
        "timers_status": "⏱️ Bộ hẹn giờ tự động: {active}/{total} đang bật",
        "wake_title": "☀️ Đã Bật Lại Màn Hình",
        "wake_body": "Chuột, Touchpad và màn hình đã khôi phục.\nHệ thống bảo vệ treo máy 24/7 vẫn đang chạy ổn định.",
        "soft_title": "🌙 Đang Tắt Màn Hình (Chế Độ Thường)",
        "soft_hint": "💡 Chạm chuột hoặc bấm phím bất kỳ để bật lại.",
        "hard_title": "🔒 Khóa Tắt Cứng Màn Hình (Chống Chuột Rung)",
        "hard_hint": "⌨️ Bấm PHÍM BẤT KỲ trên bàn phím để mở lại màn hình.",
        "status_title": "📊 Trạng Thái Hệ Thống, Mạng & Nguồn Máy",
        "lid_on": "Bật (Tắt màn hình / Gập nắp máy vẫn chạy)",
        "lid_warn": "Cảnh báo ({val})",
        "guard_on": "Đang bảo vệ 24/7 (Khay hệ thống & Phím tắt)",
        "guard_off": "Chưa bật bảo vệ ngầm",
        "sleep_line": "🛡️ Chống Sleep: {status}",
        "lid_line": "💻 Chế độ gập nắp / tắt màn: {status}",
        "startup_line": "🚀 Tự khởi động cùng máy: {status}",
        "startup_yes": "Đang bật",
        "startup_no": "Đang tắt",
        "tray_header_ok": "🟢 Hệ thống: Web 8080 + Tunnel Đang Chạy",
        "tray_header_warn": "⚠️ Hệ thống: Có dịch vụ đang dừng!",
        "win_tray_header_ok": "🟢 Hệ thống: Chống Ngủ & Kết Nối Ổn Định",
        "win_tray_header_warn": "⚠️ Hệ thống: Đang mất kết nối mạng!",
        "tray_lid": "🛡️ Chống Sleep & Gập Nắp: Đang bật (24/7)",
        "tray_soft": "🌙 Tắt màn hình thường (Di chuột là sáng)\tCtrl+Alt+O",
        "tray_hard": "🔒 Khóa tắt cứng màn hình (Bấm phím mới sáng)\tCtrl+Alt+K",
        "tray_wake": "☀️ Mở khóa & Bật sáng màn hình ngay",
        "tray_status": "📊 Kiểm tra trạng thái & Hiện thông báo\tCtrl+Alt+S",
        "tray_restart": "🔄 Khởi động lại các dịch vụ",
        "tray_startup_on": "🚀 Khởi động cùng Windows: ĐANG BẬT",
        "tray_startup_off": "🚀 Khởi động cùng Windows: ĐANG TẮT",
        "tray_lang": "🌐 Switch Language to English (Tiếng Anh)",
        "tray_exit": "❌ Thoát Khay Bảo Vệ Ngầm",
        "restarted_title": "🔄 Đã Khởi Động Lại Dịch Vụ",
        "restarted_body": "Toàn bộ dịch vụ Web và Cloudflare Tunnel đã được làm mới.",
        "lang_switched_title": "🌐 Đã Đổi Ngôn Ngữ",
        "lang_switched_body": "Ngôn ngữ hiển thị đã được chuyển sang Tiếng Việt.",
        "startup_on_title": "🚀 Đã Bật Tự Khởi Động",
        "startup_on_body": "Turn Off Screen 24/7 sẽ tự động chạy ngay khi bạn đăng nhập máy.",
        "startup_off_title": "🚀 Đã Tắt Tự Khởi Động",
        "startup_off_body": "Turn Off Screen sẽ không tự động chạy khi mở máy nữa.",
        "tray_started_title": "🛡️ Khay Bảo Vệ Turn Off Screen Đã Bật",
        "tray_started_body": "Biểu tượng khay hệ thống và phím tắt (Ctrl+Alt+O / K / S) đã sẵn sàng.",
        "tooltip_header": "Turn Off Screen — Bảo Vệ Treo Máy 24/7",
        "tooltip_footer": "💻 Gập nắp Laptop: Máy vẫn chạy\n(Bấm vào icon để mở bảng điều khiển)",
    },
}


def get_lang() -> str:
    """Return active language code ('en' by default, or 'vi')."""
    env_lang = os.environ.get("TURN_OFF_SCREEN_LANG", "").strip().lower()
    if env_lang in ("en", "vi"):
        return env_lang
    if CONFIG_FILE.exists():
        try:
            cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            lang = cfg.get("language", "en")
            if lang in ("en", "vi"):
                return lang
        except Exception:
            pass
    return "en"


def set_lang(lang: str) -> None:
    """Persist language preference ('en' or 'vi')."""
    lang = "vi" if lang.lower() == "vi" else "en"
    try:
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        cfg = {}
        if CONFIG_FILE.exists():
            try:
                cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            except Exception:
                pass
        cfg["language"] = lang
        CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    except Exception:
        pass


def tr(key: str, **kwargs) -> str:
    """Translate key using active language (default: English)."""
    lang = get_lang()
    template = I18N.get(lang, I18N["en"]).get(key, I18N["en"].get(key, key))
    return template.format(**kwargs) if kwargs else template


def run_cmd(cmd: List[str], timeout: float = 5.0) -> Tuple[int, str, str]:
    """Execute a system command safely without flashing console windows on Windows."""
    try:
        env = os.environ.copy()
        if IS_LINUX and "DISPLAY" not in env:
            env["DISPLAY"] = ":0"
        res = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            env=env,
            creationflags=CREATE_NO_WINDOW,
        )
        return res.returncode, res.stdout.strip(), res.stderr.strip()
    except Exception as exc:
        return 1, "", str(exc)


def _pid_is_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def ensure_macos_caffeinate() -> bool:
    """Ensure a background 'caffeinate -i -s' process is running on macOS."""
    if not IS_MACOS:
        return False
    if MAC_CAFFEINATE_PID.exists():
        try:
            pid = int(MAC_CAFFEINATE_PID.read_text().strip())
            if _pid_is_alive(pid):
                return True
        except Exception:
            pass
    try:
        proc = subprocess.Popen(
            ["/usr/bin/caffeinate", "-i", "-s"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        MAC_CAFFEINATE_PID.write_text(str(proc.pid), encoding="utf-8")
        return True
    except Exception:
        return False


def is_macos_startup_enabled() -> bool:
    return IS_MACOS and MAC_LAUNCH_AGENT.exists()


def set_macos_startup_enabled(enable: bool) -> bool:
    if not IS_MACOS:
        return False
    try:
        if enable:
            MAC_LAUNCH_AGENT.parent.mkdir(parents=True, exist_ok=True)
            script_target = str(Path(__file__).resolve())
            py_bin = sys.executable or "/usr/bin/python3"
            plist_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.duongbirken.turnoffscreen</string>
    <key>ProgramArguments</key>
    <array>
        <string>{py_bin}</string>
        <string>{script_target}</string>
        <string>watchdog</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
</dict>
</plist>
"""
            MAC_LAUNCH_AGENT.write_text(plist_xml, encoding="utf-8")
            run_cmd(["/bin/launchctl", "unload", str(MAC_LAUNCH_AGENT)])
            run_cmd(["/bin/launchctl", "load", "-w", str(MAC_LAUNCH_AGENT)])
        else:
            if MAC_LAUNCH_AGENT.exists():
                run_cmd(["/bin/launchctl", "unload", str(MAC_LAUNCH_AGENT)])
                MAC_LAUNCH_AGENT.unlink(missing_ok=True)
        return True
    except Exception:
        return False


def notify(
    title: str,
    body: str,
    icon: str = "preferences-system-power",
    urgency: str = "normal",
    timeout_ms: int = 3500,
) -> None:
    """Display desktop notification on Windows, macOS, or Linux."""
    if IS_WINDOWS:
        win_guard.send_windows_notification(
            title=title,
            body=body,
            urgency=urgency,
            timeout_ms=timeout_ms,
            script_path=Path(__file__).resolve(),
        )
        return

    if IS_MACOS:
        run_cmd([
            "/usr/bin/osascript",
            "-e", "on run argv",
            "-e", "display notification (item 2 of argv) with title (item 1 of argv)",
            "-e", "end run",
            "--",
            title,
            body.replace("\n", " • "),
        ])
        return

    run_cmd([
        "notify-send",
        "-i", icon,
        "-u", urgency,
        "-t", str(timeout_ms),
        title,
        body,
    ])


def configure_keep_awake_and_lid(force_powercfg: bool = False) -> None:
    """
    Configure OS power management to prevent idle sleep and allow lid-close / display-off
    operation across Windows, macOS, and Linux Mint Cinnamon.
    """
    global _LAST_POWERCFG_SYNC
    if IS_WINDOWS:
        win_guard.assert_keep_awake()
        now_wall = time.time()
        st = load_state()
        last_sync = float(st.get("last_powercfg_sync", 0.0) or 0.0)
        if force_powercfg or (_LAST_POWERCFG_SYNC == 0.0 and (now_wall - last_sync) >= 900.0):
            _LAST_POWERCFG_SYNC = time.monotonic()
            st["last_powercfg_sync"] = now_wall
            save_state(st)
            run_cmd(["powercfg", "/setacvalueindex", "SCHEME_CURRENT", "SUB_BUTTONS", "LIDACTION", "0"])
            run_cmd(["powercfg", "/setdcvalueindex", "SCHEME_CURRENT", "SUB_BUTTONS", "LIDACTION", "0"])
            run_cmd(["powercfg", "/change", "standby-timeout-ac", "0"])
            run_cmd(["powercfg", "/change", "standby-timeout-dc", "0"])
            run_cmd(["powercfg", "/setactive", "SCHEME_CURRENT"])
        return

    if IS_MACOS:
        ensure_macos_caffeinate()
        return

    schema = "org.cinnamon.settings-daemon.plugins.power"
    settings = [
        ("sleep-inactive-ac-timeout", "0"),
        ("sleep-inactive-battery-timeout", "0"),
        ("lid-close-ac-action", "'nothing'"),
        ("lid-close-battery-action", "'nothing'"),
        ("lid-close-suspend-with-external-monitor", "false"),
        ("idle-dim-ac", "false"),
        ("lock-on-suspend", "false"),
    ]
    for key, val in settings:
        run_cmd(["gsettings", "set", schema, key, val])

    run_cmd(["gsettings", "set", "org.cinnamon.desktop.screensaver", "lock-enabled", "false"])
    run_cmd(["gsettings", "set", "org.cinnamon.desktop.screensaver", "idle-activation-enabled", "false"])

    _, active_conns, _ = run_cmd(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show", "--active"])
    for line in active_conns.splitlines():
        if ":802-11-wireless" in line:
            conn_name = line.split(":802-11-wireless")[0]
            run_cmd([
                "nmcli", "connection", "modify", conn_name,
                "802-11-wireless.powersave", "2",
                "connection.autoconnect-retries", "0",
            ])


def _has_socket_route() -> bool:
    for host, port in (("1.1.1.1", 53), ("8.8.8.8", 53)):
        try:
            with socket.create_connection((host, port), timeout=1.5):
                return True
        except OSError:
            continue
    return False


def check_and_heal_wifi(auto_reconnect: bool = True) -> Tuple[bool, str]:
    """Check Wi-Fi / Network connectivity and auto-reconnect if dropped."""
    if IS_WINDOWS:
        return win_guard.check_and_heal_windows_network(auto_reconnect=auto_reconnect, tr_fn=tr)

    if IS_MACOS:
        if _has_socket_route():
            return True, tr("wifi_ok")
        if auto_reconnect:
            _, ports_out, _ = run_cmd(["/usr/sbin/networksetup", "-listallhardwareports"])
            wifi_dev = "en0"
            lines = ports_out.splitlines()
            for idx, ln in enumerate(lines):
                if "Wi-Fi" in ln or "AirPort" in ln:
                    for sub in lines[idx : idx + 3]:
                        if "Device:" in sub:
                            wifi_dev = sub.split("Device:", 1)[1].strip()
                            break
            run_cmd(["/usr/sbin/networksetup", "-setairportpower", wifi_dev, "off"])
            time.sleep(1.0)
            run_cmd(["/usr/sbin/networksetup", "-setairportpower", wifi_dev, "on"])
            time.sleep(2.5)
            if _has_socket_route():
                return True, tr("wifi_healed")
        return False, tr("wifi_down", state="offline")

    code, state, _ = run_cmd(["nmcli", "-t", "-f", "STATE", "general"])
    state = state.strip()
    if code == 0 and state.startswith("connected"):
        return True, tr("wifi_ok")

    if not auto_reconnect:
        return False, tr("wifi_down", state=state)

    run_cmd(["rfkill", "unblock", "wifi"])
    run_cmd(["nmcli", "networking", "on"])
    run_cmd(["nmcli", "radio", "wifi", "on"])

    run_cmd(["nmcli", "connection", "up", "Binh Duong"], timeout=15.0)
    run_cmd(["nmcli", "device", "connect", "wlo1"], timeout=15.0)
    time.sleep(2.0)

    code2, state2, _ = run_cmd(["nmcli", "-t", "-f", "STATE", "general"])
    if code2 == 0 and state2.strip().startswith("connected"):
        run_cmd(["systemctl", "--user", "restart", "deta-tunnel.service"], timeout=10.0)
        return True, tr("wifi_healed")

    return False, tr("wifi_lost", state=state2.strip())


def check_and_heal_kem_services(auto_restart: bool = True) -> Tuple[bool, str]:
    """Check Wi-Fi and monitored systemd user services; auto-heal if stopped."""
    lines = []
    all_ok = True

    wifi_ok, wifi_line = check_and_heal_wifi(auto_reconnect=auto_restart)
    lines.append(wifi_line)
    if not wifi_ok:
        all_ok = False

    if IS_WINDOWS or IS_MACOS:
        return all_ok, "\n".join(lines)

    for svc, label in KEM_SERVICES:
        code, out, _ = run_cmd(["systemctl", "--user", "is-active", svc])
        status = out.strip() if code == 0 else "inactive"
        if status != "active" and auto_restart:
            run_cmd(["systemctl", "--user", "restart", svc], timeout=10.0)
            time.sleep(0.5)
            code2, out2, _ = run_cmd(["systemctl", "--user", "is-active", svc])
            if code2 == 0 and out2.strip() == "active":
                lines.append(tr("svc_restarted", label=label))
            else:
                all_ok = False
                lines.append(tr("svc_stopped", label=label, status=status))
        elif status == "active":
            lines.append(tr("svc_running", label=label))
        else:
            all_ok = False
            lines.append(tr("svc_stopped", label=label, status=status))

    active_timers = 0
    for tmr, _ in KEM_TIMERS:
        code, out, _ = run_cmd(["systemctl", "--user", "is-active", tmr])
        if code == 0 and out.strip() == "active":
            active_timers += 1

    lines.append(tr("timers_status", active=active_timers, total=len(KEM_TIMERS)))
    return all_ok, "\n".join(lines)


def get_hw_brightness() -> int:
    """Read current hardware backlight brightness on Linux."""
    if not IS_LINUX:
        return 100
    code, out, _ = run_cmd([BACKLIGHT_HELPER, "-b", "raw", "--get-brightness"])
    if code == 0 and out.isdigit():
        return int(out)
    try:
        return int(Path("/sys/class/backlight/intel_backlight/brightness").read_text().strip())
    except Exception:
        return DEFAULT_FALLBACK_BRIGHTNESS


def get_max_hw_brightness() -> int:
    """Read maximum hardware backlight brightness on Linux."""
    if not IS_LINUX:
        return 100
    code, out, _ = run_cmd([BACKLIGHT_HELPER, "-b", "raw", "--get-max-brightness"])
    if code == 0 and out.isdigit():
        return int(out)
    try:
        return int(Path("/sys/class/backlight/intel_backlight/max_brightness").read_text().strip())
    except Exception:
        return 120000


def set_hw_brightness(value: int) -> None:
    """Set hardware backlight level via Polkit helper without password prompt."""
    if not IS_LINUX:
        return
    run_cmd(["pkexec", BACKLIGHT_HELPER, "-b", "raw", "--set-brightness", str(max(0, value))])


def get_xinput_devices() -> Tuple[List[int], List[int]]:
    """Return lists of (physical_pointer_ids, physical_keyboard_ids) on X11."""
    if not IS_LINUX:
        return [], []
    code, out, _ = run_cmd(["xinput", "list"])
    pointers: List[int] = []
    keyboards: List[int] = []
    if code != 0:
        return pointers, keyboards

    for line in out.splitlines():
        m = re.search(r"id=(\d+)\s+\[slave\s+(pointer|keyboard)", line)
        if not m:
            continue
        dev_id = int(m.group(1))
        dev_type = m.group(2)
        lower_line = line.lower()

        if "xtest" in lower_line:
            continue

        if dev_type == "pointer":
            pointers.append(dev_id)
        elif dev_type == "keyboard":
            if any(skip in lower_line for skip in ["power button", "video bus", "hotkeys", "sleep button"]):
                continue
            keyboards.append(dev_id)

    return pointers, keyboards


def load_state() -> Dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_state(data: Dict) -> None:
    try:
        STATE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception:
        pass


def windows_monitor_off() -> None:
    """Turn off monitor on Windows while keeping system awake."""
    if IS_WINDOWS:
        win_guard.monitor_power_off_async()


def windows_monitor_on() -> None:
    """Wake monitor on Windows."""
    if IS_WINDOWS:
        win_guard.monitor_power_on_async()


def wake_screen(show_notification: bool = True) -> None:
    """Restore display, hardware backlight, and physical pointer devices."""
    state = load_state()

    if IS_WINDOWS:
        if win_guard.request_hard_lock_unlock():
            return
        PID_FILE.unlink(missing_ok=True)
        windows_monitor_on()
    elif IS_MACOS:
        if PID_FILE.exists():
            try:
                pid = int(PID_FILE.read_text().strip())
                if pid != os.getpid():
                    os.kill(pid, signal.SIGTERM)
            except Exception:
                pass
            PID_FILE.unlink(missing_ok=True)
        subprocess.Popen(
            ["/usr/bin/caffeinate", "-u", "-t", "2"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        if PID_FILE.exists():
            try:
                pid = int(PID_FILE.read_text().strip())
                if pid != os.getpid():
                    os.kill(pid, signal.SIGTERM)
            except Exception:
                pass
            PID_FILE.unlink(missing_ok=True)

        pointers, _ = get_xinput_devices()
        saved_pointers = state.get("disabled_pointers", [])
        for pid_dev in set(pointers + saved_pointers):
            run_cmd(["xinput", "enable", str(pid_dev)])

        saved_brightness = state.get("saved_brightness", DEFAULT_FALLBACK_BRIGHTNESS)
        max_b = get_max_hw_brightness()
        if saved_brightness <= int(max_b * 0.02):
            saved_brightness = max(DEFAULT_FALLBACK_BRIGHTNESS, int(max_b * 0.2))

        if get_hw_brightness() == 0:
            set_hw_brightness(saved_brightness)

        run_cmd(["xrandr", "--output", "eDP-1", "--brightness", "1.0"])
        run_cmd(["xset", "dpms", "force", "on"])
        run_cmd(["xset", "s", "reset"])

    state["hard_off_active"] = False
    save_state(state)

    if show_notification:
        notify(
            tr("wake_title"),
            tr("wake_body"),
            icon="display",
            timeout_ms=3000,
        )


def soft_screen_off() -> None:
    """Mode 1: Soft Screen Off (move mouse or press any key to wake)."""
    if IS_WINDOWS and win_guard.is_hard_lock_running():
        win_guard.request_hard_lock_unlock()
        return

    state = load_state()
    if not IS_WINDOWS and state.get("hard_off_active"):
        wake_screen(show_notification=False)
        return

    configure_keep_awake_and_lid()
    _, summary = check_and_heal_kem_services(auto_restart=True)

    notify(
        tr("soft_title"),
        f"{summary}\n{tr('soft_hint')}",
        icon="video-display",
        timeout_ms=2000,
    )

    time.sleep(1.0)
    if IS_WINDOWS:
        windows_monitor_off()
    elif IS_MACOS:
        run_cmd(["/usr/bin/pmset", "displaysleepnow"])
    else:
        run_cmd(["xset", "dpms", "force", "off"])


def hard_screen_off(max_seconds: float = 0.0) -> None:
    """
    Mode 2: Hard Screen Off / Lock:
      - Windows: installs Win32 WH_MOUSE_LL + WH_KEYBOARD_LL hooks to swallow physical
        mouse bumps while keeping monitor powered off.
      - Linux: disables physical xinput pointers + sets 0% hardware backlight.
      - macOS: enforces continuous display sleep lock while keeping CPU awake via caffeinate.
    """
    if IS_WINDOWS:
        if win_guard.request_hard_lock_unlock():
            return
    else:
        state = load_state()
        if state.get("hard_off_active") or (IS_LINUX and get_hw_brightness() == 0):
            wake_screen(show_notification=True)
            return

    configure_keep_awake_and_lid()
    _, summary = check_and_heal_kem_services(auto_restart=True)

    current_b = get_hw_brightness()
    max_b = get_max_hw_brightness()
    if current_b <= int(max_b * 0.02):
        current_b = max(DEFAULT_FALLBACK_BRIGHTNESS, int(max_b * 0.2))

    pointers, keyboards = get_xinput_devices()

    notify(
        tr("hard_title"),
        f"{summary}\n{tr('hard_hint')}",
        icon="changes-prevent",
        timeout_ms=2200,
    )

    if not IS_WINDOWS:
        time.sleep(1.0)

    st_before = load_state()
    st_before.update({
        "hard_off_active": True,
        "saved_brightness": current_b,
        "disabled_pointers": pointers,
        "timestamp": time.time(),
    })
    save_state(st_before)
    PID_FILE.write_text(str(os.getpid()))

    stop_flag = {"done": False}

    def cleanup_handler(signum, frame):
        if IS_WINDOWS:
            win_guard.request_hard_lock_unlock()
            sys.exit(0)
        stop_flag["done"] = True

    signal.signal(signal.SIGTERM, cleanup_handler)
    signal.signal(signal.SIGINT, cleanup_handler)

    try:
        if IS_WINDOWS:
            win_guard.run_windows_hard_lock(max_seconds=max_seconds, initial_delay_ms=750)
        elif IS_MACOS:
            start_t = time.monotonic()
            has_tty = sys.stdin is not None and sys.stdin.isatty()
            old_term = None
            if has_tty:
                try:
                    import select
                    import termios
                    import tty
                    old_term = termios.tcgetattr(sys.stdin.fileno())
                    tty.setcbreak(sys.stdin.fileno())
                except Exception:
                    has_tty = False
            try:
                while not stop_flag["done"]:
                    run_cmd(["/usr/bin/pmset", "displaysleepnow"])
                    if max_seconds > 0 and (time.monotonic() - start_t) >= max_seconds:
                        break
                    if has_tty:
                        import select
                        rlist, _, _ = select.select([sys.stdin], [], [], 1.2)
                        if rlist:
                            sys.stdin.read(1)
                            break
                    else:
                        time.sleep(1.2)
            finally:
                if old_term is not None:
                    import termios
                    termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, old_term)
        else:
            for ptr_id in pointers:
                run_cmd(["xinput", "disable", str(ptr_id)])

            set_hw_brightness(0)
            run_cmd(["xset", "dpms", "force", "off"])

            kbd_id = keyboards[0] if keyboards else 9
            proc = subprocess.Popen(
                ["xinput", "test", str(kbd_id)],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                env={**os.environ, "DISPLAY": os.environ.get("DISPLAY", ":0")},
            )

            start_listen = time.time()
            if proc.stdout:
                for line in proc.stdout:
                    if stop_flag["done"]:
                        break
                    if "key press" in line and (time.time() - start_listen) > 0.25:
                        break
                    if max_seconds > 0 and (time.time() - start_listen) >= max_seconds:
                        break
            proc.terminate()
    finally:
        PID_FILE.unlink(missing_ok=True)
        st = load_state()
        st["hard_off_active"] = False
        save_state(st)
        if IS_WINDOWS:
            windows_monitor_on()
            notify(tr("wake_title"), tr("wake_body"), icon="display", timeout_ms=3000)
        else:
            wake_screen(show_notification=True)


def safe_console_print(text: str) -> None:
    """Print UTF-8 text safely even in windowless pythonw/PyInstaller or cp1252 consoles."""
    if sys.stdout is None:
        return
    try:
        print(text)
    except UnicodeEncodeError:
        try:
            sys.stdout.buffer.write((text + "\n").encode("utf-8", errors="replace"))
            sys.stdout.buffer.flush()
        except Exception:
            pass
    except Exception:
        pass


def show_status() -> None:
    """Display comprehensive status notification."""
    configure_keep_awake_and_lid(force_powercfg=True)
    all_ok, summary = check_and_heal_kem_services(auto_restart=True)

    extra_lines: List[str] = []
    if IS_WINDOWS:
        lid_status = tr("lid_on")
        guard_status = tr("guard_on") if win_guard.is_watchdog_running() else tr("guard_off")
        startup_val = tr("startup_yes") if win_guard.is_startup_enabled() else tr("startup_no")
        extra_lines.append(tr("startup_line", status=startup_val))
    elif IS_MACOS:
        lid_status = tr("lid_on")
        caff_ok = MAC_CAFFEINATE_PID.exists() and _pid_is_alive(
            int(MAC_CAFFEINATE_PID.read_text().strip() or "0")
        )
        guard_status = tr("guard_on") if caff_ok else tr("guard_off")
        startup_val = tr("startup_yes") if is_macos_startup_enabled() else tr("startup_no")
        extra_lines.append(tr("startup_line", status=startup_val))
    else:
        _, lid_ac, _ = run_cmd(["gsettings", "get", "org.cinnamon.settings-daemon.plugins.power", "lid-close-ac-action"])
        lid_status = tr("lid_on") if "blank" in lid_ac or "nothing" in lid_ac else tr("lid_warn", val=lid_ac)

        code, _, _ = run_cmd(["systemctl", "--user", "is-active", "kem-screen-guard.service"])
        guard_status = tr("guard_on") if code == 0 else tr("guard_off")

    msg_lines = [
        summary,
        tr("sleep_line", status=guard_status),
        tr("lid_line", status=lid_status),
        *extra_lines,
    ]
    full_msg = "\n".join(msg_lines)
    safe_console_print(full_msg)
    notify(
        tr("status_title"),
        full_msg,
        icon="security-high" if all_ok else "dialog-warning",
        urgency="normal" if all_ok else "warning",
        timeout_ms=6000,
    )


def run_macos_interactive_dialog() -> None:
    """Present native macOS Cocoa Quick-Action dialog when launched from Turn Off Screen.app."""
    script = """
    set choiceList to {"🌙 Soft Screen Off (Move mouse to wake)", "🔒 Hard Screen Lock (Continuous off)", "☀️ Wake / Unlock Screen Now", "💻 Enable Clamshell Lid-Close No-Sleep (Admin)", "🔓 Restore Default macOS Lid-Close Sleep", "📊 Check System & Network Status", "🚀 Toggle Launch at macOS Login", "🌐 Switch Language (EN / VI)"}
    set picked to choose from list choiceList with title "Turn Off Screen — 24/7 Server Guard" with prompt "Choose an action (CPU & network remain active 24/7):" default items {"🌙 Soft Screen Off (Move mouse to wake)"}
    if picked is false then return ""
    return item 1 of picked
    """
    code, out, _ = run_cmd(["/usr/bin/osascript", "-e", script], timeout=60.0)
    if code != 0 or not out:
        return
    if "Soft Screen Off" in out:
        soft_screen_off()
    elif "Hard Screen Lock" in out:
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "hard-off"], start_new_session=True)
    elif "Wake" in out:
        wake_screen(show_notification=True)
    elif "Enable Clamshell" in out:
        run_cmd([
            "/usr/bin/osascript",
            "-e",
            'do shell script "/usr/bin/pmset -a disablesleep 1" with administrator privileges',
        ], timeout=60.0)
        notify("💻 Clamshell Lid-Close Enabled", "MacBook will now stay awake 24/7 even when the lid is closed.")
    elif "Restore Default macOS Lid" in out:
        run_cmd([
            "/usr/bin/osascript",
            "-e",
            'do shell script "/usr/bin/pmset -a disablesleep 0" with administrator privileges',
        ], timeout=60.0)
        notify("🔓 Default Lid-Close Restored", "Standard macOS lid-close sleep behavior has been restored.")
    elif "Check System" in out:
        show_status()
    elif "Toggle Launch" in out:
        new_st = not is_macos_startup_enabled()
        set_macos_startup_enabled(new_st)
        notify(
            tr("startup_on_title") if new_st else tr("startup_off_title"),
            tr("startup_on_body") if new_st else tr("startup_off_body"),
        )
    elif "Switch Language" in out:
        set_lang("vi" if get_lang() == "en" else "en")
        notify(tr("lang_switched_title"), tr("lang_switched_body"))


def run_watchdog() -> None:
    """Run persistent 24/7 background watchdog, Global Hotkeys, and System Tray indicator."""
    configure_keep_awake_and_lid(force_powercfg=True)

    if IS_WINDOWS:
        win_guard.run_windows_tray_watchdog(
            script_path=Path(__file__).resolve(),
            tr_fn=tr,
            get_lang_fn=get_lang,
            set_lang_fn=set_lang,
            configure_power_fn=configure_keep_awake_and_lid,
            health_check_fn=check_and_heal_kem_services,
            replace_existing=True,
        )
        return

    if IS_MACOS:
        while True:
            ensure_macos_caffeinate()
            check_and_heal_kem_services(auto_restart=True)
            time.sleep(30)

    try:
        import gi
        gi.require_version("Gtk", "3.0")
        gi.require_version("XApp", "1.0")
        from gi.repository import GLib, Gtk, XApp

        tray = XApp.StatusIcon()
        tray.set_name("kem-screen-guard")
        tray.set_icon_name("security-high")
        tray.set_visible(True)

        menu = Gtk.Menu()

        item_header = Gtk.MenuItem(label=tr("tray_header_ok"))
        item_header.set_sensitive(False)
        menu.append(item_header)

        item_lid = Gtk.MenuItem(label=tr("tray_lid"))
        item_lid.set_sensitive(False)
        menu.append(item_lid)

        menu.append(Gtk.SeparatorMenuItem())

        item_soft = Gtk.MenuItem(label=tr("tray_soft"))
        item_soft.connect(
            "activate",
            lambda _: subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "soft-off"]),
        )
        menu.append(item_soft)

        item_hard = Gtk.MenuItem(label=tr("tray_hard"))
        item_hard.connect(
            "activate",
            lambda _: subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "hard-off"]),
        )
        menu.append(item_hard)

        menu.append(Gtk.SeparatorMenuItem())

        item_status = Gtk.MenuItem(label=tr("tray_status"))
        item_status.connect(
            "activate",
            lambda _: subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "status"]),
        )
        menu.append(item_status)

        def on_restart_kem(_widget):
            for svc, _ in KEM_SERVICES:
                run_cmd(["systemctl", "--user", "restart", svc], timeout=10.0)
            update_tray_status()
            notify(
                tr("restarted_title"),
                tr("restarted_body"),
                icon="security-high",
            )

        item_restart = Gtk.MenuItem(label=tr("tray_restart"))
        item_restart.connect("activate", on_restart_kem)
        menu.append(item_restart)

        def on_toggle_lang(_widget):
            new_lang = "vi" if get_lang() == "en" else "en"
            set_lang(new_lang)
            refresh_menu_labels()
            update_tray_status()
            notify(tr("lang_switched_title"), tr("lang_switched_body"), icon="preferences-desktop-locale")

        item_lang = Gtk.MenuItem(label=tr("tray_lang"))
        item_lang.connect("activate", on_toggle_lang)
        menu.append(item_lang)

        def refresh_menu_labels():
            item_lid.set_label(tr("tray_lid"))
            item_soft.set_label(tr("tray_soft"))
            item_hard.set_label(tr("tray_hard"))
            item_status.set_label(tr("tray_status"))
            item_restart.set_label(tr("tray_restart"))
            item_lang.set_label(tr("tray_lang"))

        menu.show_all()
        tray.set_primary_menu(menu)
        tray.set_secondary_menu(menu)

        def update_tray_status() -> bool:
            configure_keep_awake_and_lid()
            all_ok, summary = check_and_heal_kem_services(auto_restart=True)
            refresh_menu_labels()
            if all_ok:
                tray.set_icon_name("security-high")
                item_header.set_label(tr("tray_header_ok"))
            else:
                tray.set_icon_name("dialog-warning")
                item_header.set_label(tr("tray_header_warn"))
            tray.set_tooltip_text(
                f"{tr('tooltip_header')}\n{summary}\n{tr('tooltip_footer')}"
            )
            return True

        update_tray_status()
        GLib.timeout_add_seconds(30, update_tray_status)
        Gtk.main()
    except Exception:
        while True:
            check_and_heal_kem_services(auto_restart=True)
            time.sleep(60)


def main() -> None:
    if len(sys.argv) <= 1:
        # When double-clicking standalone Windows TurnOffScreen.exe with no args:
        # If Tray Guard is not running yet, launch Tray Guard + notify; otherwise run soft-off.
        if IS_WINDOWS and IS_FROZEN and not win_guard.is_watchdog_running():
            win_guard.spawn_detached_command(Path(__file__).resolve(), "watchdog")
            time.sleep(0.6)
            notify(tr("tray_started_title"), tr("tray_started_body"))
            return
        cmd = "soft-off"
    else:
        cmd = sys.argv[1]

    if cmd == "soft-off":
        soft_screen_off()
    elif cmd == "hard-off":
        max_sec = 0.0
        if "--max-seconds" in sys.argv:
            idx = sys.argv.index("--max-seconds")
            if idx + 1 < len(sys.argv):
                try:
                    max_sec = float(sys.argv[idx + 1])
                except ValueError:
                    max_sec = 0.0
        hard_screen_off(max_seconds=max_sec)
    elif cmd == "wake":
        wake_screen(show_notification=True)
    elif cmd == "status":
        show_status()
    elif cmd == "watchdog":
        run_watchdog()
    elif cmd == "mac-ui" and IS_MACOS:
        run_macos_interactive_dialog()
    elif cmd == "lang" and len(sys.argv) > 2:
        set_lang(sys.argv[2])
        if IS_WINDOWS:
            win_guard.notify_tray_refresh()
        notify(tr("lang_switched_title"), tr("lang_switched_body"), icon="preferences-desktop-locale")
        safe_console_print(tr("lang_switched_body"))
    elif cmd == "startup" and (IS_WINDOWS or IS_MACOS):
        action = sys.argv[2].lower() if len(sys.argv) > 2 else "status"
        if action in ("on", "enable", "1", "true"):
            if IS_WINDOWS:
                win_guard.set_startup_enabled(True, Path(__file__).resolve())
                win_guard.notify_tray_refresh()
            else:
                set_macos_startup_enabled(True)
            notify(tr("startup_on_title"), tr("startup_on_body"))
            safe_console_print(tr("startup_on_body"))
        elif action in ("off", "disable", "0", "false"):
            if IS_WINDOWS:
                win_guard.set_startup_enabled(False, Path(__file__).resolve())
                win_guard.notify_tray_refresh()
            else:
                set_macos_startup_enabled(False)
            notify(tr("startup_off_title"), tr("startup_off_body"))
            safe_console_print(tr("startup_off_body"))
        else:
            enabled = win_guard.is_startup_enabled() if IS_WINDOWS else is_macos_startup_enabled()
            safe_console_print(tr("startup_line", status=tr("startup_yes") if enabled else tr("startup_no")))
    elif cmd == "icons" and IS_WINDOWS:
        paths = win_guard.ensure_windows_icons(APP_DIR)
        for name, p in paths.items():
            safe_console_print(f"{name}: {p}")
    elif cmd == "--win-balloon" and IS_WINDOWS and len(sys.argv) >= 4:
        b_title = sys.argv[2]
        b_body = sys.argv[3]
        b_urg = sys.argv[4] if len(sys.argv) > 4 else "normal"
        b_ms = int(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[5].isdigit() else 3000
        win_guard.run_standalone_balloon(b_title, b_body, b_urg, b_ms)
    elif cmd == "--setup-install" and IS_WINDOWS:
        icons = win_guard.ensure_windows_icons(APP_DIR)
        configure_keep_awake_and_lid(force_powercfg=True)
        win_guard.set_startup_enabled(True, Path(__file__).resolve())
        exe_target = str(Path(sys.executable).resolve()) if IS_FROZEN else win_guard.get_pythonw_executable()
        arg_prefix = "" if IS_FROZEN else f'"{Path(__file__).resolve()}" '
        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            "$desk = [Environment]::GetFolderPath('Desktop'); "
            "$sm = Join-Path ([Environment]::GetFolderPath('Programs')) 'Turn Off Screen'; "
            "New-Item -ItemType Directory -Force -Path $sm | Out-Null; "
            f"$items = @("
            f"@{{N='Turn Off Screen (Soft Mode).lnk';A='{arg_prefix}soft-off';I='{icons['soft_off']}'}},"
            f"@{{N='Hard Screen Lock (Press Key to Wake).lnk';A='{arg_prefix}hard-off';I='{icons['hard_off']}'}},"
            f"@{{N='Turn Off Screen 24-7 Tray Guard.lnk';A='{arg_prefix}watchdog';I='{icons['guard_ok']}'}}"
            f"); "
            "foreach ($it in $items) { foreach ($d in @($desk, $sm)) { "
            "$s = $ws.CreateShortcut((Join-Path $d $it.N)); "
            f"$s.TargetPath = '{exe_target}'; "
            "$s.Arguments = $it.A; "
            f"$s.WorkingDirectory = '{APP_DIR}'; "
            "$s.IconLocation = $it.I; $s.Save() } }"
        )
        run_cmd(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps], timeout=15.0)
        win_guard.spawn_detached_command(Path(__file__).resolve(), "watchdog")
    elif cmd == "--setup-uninstall" and IS_WINDOWS:
        win_guard.request_hard_lock_unlock()
        tray_h = win_guard.user32.FindWindowW(win_guard.TRAY_WATCHDOG_CLASS, None)
        if tray_h:
            win_guard.user32.PostMessageW(tray_h, win_guard.WM_CLOSE, 0, 0)
        win_guard.set_startup_enabled(False, Path(__file__).resolve())
        ps = (
            "$desk = [Environment]::GetFolderPath('Desktop'); "
            "$sm = Join-Path ([Environment]::GetFolderPath('Programs')) 'Turn Off Screen'; "
            "foreach ($n in @('Turn Off Screen.lnk','Turn Off Screen (Soft Mode).lnk',"
            "'Hard Screen Lock (Press Key to Wake).lnk','Turn Off Screen 24-7 Tray Guard.lnk')) { "
            "Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $desk $n) }; "
            "Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $sm"
        )
        run_cmd(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps], timeout=15.0)
    elif cmd in ("--version", "-v"):
        safe_console_print(f"Turn Off Screen v{APP_VERSION}")
    else:
        safe_console_print(
            "Usage: turn-off-screen "
            "[soft-off|hard-off|wake|status|watchdog|lang en|lang vi|startup on|startup off]"
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
