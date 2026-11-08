#!/usr/bin/env python3
"""
Turn Off Screen — Cross-Platform (Linux X11/Cinnamon & Windows) Display Manager & 24/7 Server Guard
Default Language: English (en), with built-in Vietnamese (vi) language switching.

Features:
  1. Soft Screen Off (soft-off): Turns off display via DPMS (Linux) or WM_SYSCOMMAND (Windows).
     Wakes up on mouse movement or any key press.
  2. Hard Screen Off (hard-off): Disables physical pointers + sets hardware backlight to 0 (Linux)
     or enforces continuous monitor-off lock (Windows). Wakes up on physical keyboard key press.
  3. 24/7 Keep-Awake & Clamshell Lid-Close Protection (systemd-inhibit / gsettings on Linux;
     SetThreadExecutionState / powercfg on Windows).
  4. Self-Healing Wi-Fi & Background Service Watchdog with System Tray Indicator.
"""

import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

IS_WINDOWS = sys.platform == "win32"
STATE_FILE = Path(os.environ.get("TEMP", "/tmp")) / "kem_screen_guard_state.json"
PID_FILE = Path(os.environ.get("TEMP", "/tmp")) / "kem_hard_off_watcher.pid"
CONFIG_FILE = Path.home() / ".config" / "turn-off-screen" / "settings.json"
BACKLIGHT_HELPER = "/usr/libexec/csd-backlight-helper"
DEFAULT_FALLBACK_BRIGHTNESS = 23529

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
        "wifi_ok": "📶 Wi-Fi: Connected & Stable",
        "wifi_down": "⚠️ Wi-Fi: Disconnected ({state})",
        "wifi_healed": "🔄 Wi-Fi: Auto-reconnected successfully",
        "wifi_lost": "❌ Wi-Fi: Signal lost ({state})",
        "svc_restarted": "🔄 {label}: Auto-restarted (OK)",
        "svc_stopped": "❌ {label}: Stopped ({status})",
        "svc_running": "✅ {label}: Running",
        "timers_status": "⏱️ Automation Timers: {active}/{total} active",
        "wake_title": "☀️ Screen Restored",
        "wake_body": "Mouse, touchpad, and display brightness have been restored.\n24/7 background guard remains active.",
        "soft_title": "🌙 Turning Off Screen (Soft Mode)",
        "soft_hint": "💡 Move mouse or press any key to wake the screen.",
        "hard_title": "🔒 Hard Screen Lock Active (Mouse Ignored)",
        "hard_hint": "⌨️ Press ANY KEY on the keyboard to unlock and wake the screen.",
        "status_title": "📊 System, Network & Power Guard Status",
        "lid_on": "Enabled (Keep running when lid closed)",
        "lid_warn": "Warning ({val})",
        "guard_on": "Active 24/7",
        "guard_off": "Background service inactive",
        "sleep_line": "🛡️ Keep-Awake Guard: {status}",
        "lid_line": "💻 Lid-Close Mode: {status}",
        "tray_header_ok": "🟢 Server Guard: Services & Tunnel Running",
        "tray_header_warn": "⚠️ Server Guard: Attention Required!",
        "tray_lid": "🛡️ Keep-Awake & Lid-Close: Active (24/7)",
        "tray_soft": "🌙 Soft Screen Off (Move mouse to wake)   [Ctrl+Alt+O]",
        "tray_hard": "🔒 Hard Screen Off (Press key to wake)   [Ctrl+Alt+K]",
        "tray_status": "📊 Check Status & Show Notification   [Ctrl+Alt+S]",
        "tray_restart": "🔄 Restart Background Services",
        "tray_lang": "🌐 Switch Language to Tiếng Việt (Vietnamese)",
        "restarted_title": "🔄 Background Services Restarted",
        "restarted_body": "All monitored services and tunnels have been refreshed.",
        "lang_switched_title": "🌐 Language Updated",
        "lang_switched_body": "Default interface language is now set to English.",
        "tooltip_header": "Turn Off Screen — 24/7 Server Guard",
        "tooltip_footer": "💻 Lid-Close Protection: Enabled\n(Click icon to open control menu)",
    },
    "vi": {
        "wifi_ok": "📶 Wi-Fi: Đang kết nối ổn định",
        "wifi_down": "⚠️ Wi-Fi: Mất kết nối ({state})",
        "wifi_healed": "🔄 Wi-Fi: Đã tự động kết nối lại thành công",
        "wifi_lost": "❌ Wi-Fi: Đang mất sóng ({state})",
        "svc_restarted": "🔄 {label}: Đã tự động bật lại (OK)",
        "svc_stopped": "❌ {label}: Đang dừng ({status})",
        "svc_running": "✅ {label}: Đang chạy",
        "timers_status": "⏱️ Bộ hẹn giờ tự động: {active}/{total} đang bật",
        "wake_title": "☀️ Đã Bật Lại Màn Hình",
        "wake_body": "Chuột, Touchpad và độ sáng màn hình đã khôi phục.\nHệ thống bảo vệ treo máy 24/7 vẫn đang chạy ổn định.",
        "soft_title": "🌙 Đang Tắt Màn Hình (Chế Độ Thường)",
        "soft_hint": "💡 Chạm chuột hoặc bấm phím bất kỳ để bật lại.",
        "hard_title": "🔒 Khóa Tắt Cứng Màn Hình (Chống Chuột Rung)",
        "hard_hint": "⌨️ Bấm PHÍM BẤT KỲ trên bàn phím để mở lại màn hình.",
        "status_title": "📊 Trạng Thái Hệ Thống, Mạng & Nguồn Máy",
        "lid_on": "Bật (Gập nắp máy vẫn chạy)",
        "lid_warn": "Cảnh báo ({val})",
        "guard_on": "Đang bảo vệ 24/7",
        "guard_off": "Chưa bật service ngầm",
        "sleep_line": "🛡️ Chống Sleep: {status}",
        "lid_line": "💻 Gập nắp Laptop: {status}",
        "tray_header_ok": "🟢 Hệ thống: Web 8080 + Tunnel Đang Chạy",
        "tray_header_warn": "⚠️ Hệ thống: Có dịch vụ đang dừng!",
        "tray_lid": "🛡️ Chống Sleep & Gập Nắp: Đang bật (24/7)",
        "tray_soft": "🌙 Tắt màn hình thường (Di chuột là sáng)   [Ctrl+Alt+O]",
        "tray_hard": "🔒 Khóa tắt cứng màn hình (Bấm phím mới sáng)   [Ctrl+Alt+K]",
        "tray_status": "📊 Kiểm tra trạng thái & Hiện thông báo   [Ctrl+Alt+S]",
        "tray_restart": "🔄 Khởi động lại các dịch vụ",
        "tray_lang": "🌐 Switch Language to English (Tiếng Anh)",
        "restarted_title": "🔄 Đã Khởi Động Lại Dịch Vụ",
        "restarted_body": "Toàn bộ dịch vụ Web và Cloudflare Tunnel đã được làm mới.",
        "lang_switched_title": "🌐 Đã Đổi Ngôn Ngữ",
        "lang_switched_body": "Ngôn ngữ hiển thị đã được chuyển sang Tiếng Việt.",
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
    """Execute a system command safely and return (returncode, stdout, stderr)."""
    try:
        env = os.environ.copy()
        if not IS_WINDOWS and "DISPLAY" not in env:
            env["DISPLAY"] = ":0"
        res = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            env=env,
        )
        return res.returncode, res.stdout.strip(), res.stderr.strip()
    except Exception as exc:
        return 1, "", str(exc)


def notify(title: str, body: str, icon: str = "preferences-system-power", urgency: str = "normal", timeout_ms: int = 3500) -> None:
    """Display desktop notification on Linux or Windows."""
    if IS_WINDOWS:
        ps_script = (
            f"[reflection.assembly]::loadwithpartialname('System.Windows.Forms') | Out-Null; "
            f"$n = New-Object System.Windows.Forms.NotifyIcon; "
            f"$n.Icon = [System.Drawing.SystemIcons]::Information; "
            f"$n.Visible = $true; "
            f"$n.ShowBalloonTip({timeout_ms}, {json.dumps(title)}, {json.dumps(body)}, [System.Windows.Forms.ToolTipIcon]::Info); "
            f"Start-Sleep -Milliseconds {min(timeout_ms, 2500)}; $n.Dispose()"
        )
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_script])
        return

    run_cmd([
        "notify-send",
        "-i", icon,
        "-u", urgency,
        "-t", str(timeout_ms),
        title,
        body,
    ])


def configure_keep_awake_and_lid() -> None:
    """
    Configure OS power management to prevent idle sleep and allow lid-close operation
    on both Linux Mint Cinnamon and Windows laptops.
    """
    if IS_WINDOWS:
        try:
            import ctypes
            # ES_CONTINUOUS (0x80000000) | ES_SYSTEM_REQUIRED (0x00000001)
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
        except Exception:
            pass
        # Configure Windows lid-close action to "Do Nothing" (0) on AC and Battery
        run_cmd(["powercfg", "/setacvalueindex", "SCHEME_CURRENT", "SUB_BUTTONS", "LIDACTION", "0"])
        run_cmd(["powercfg", "/setdcvalueindex", "SCHEME_CURRENT", "SUB_BUTTONS", "LIDACTION", "0"])
        run_cmd(["powercfg", "/change", "standby-timeout-ac", "0"])
        run_cmd(["powercfg", "/change", "standby-timeout-dc", "0"])
        run_cmd(["powercfg", "/setactive", "SCHEME_CURRENT"])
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


def check_and_heal_wifi(auto_reconnect: bool = True) -> Tuple[bool, str]:
    """Check Wi-Fi connectivity and auto-reconnect if dropped."""
    if IS_WINDOWS:
        code, out, _ = run_cmd(["netsh", "wlan", "show", "interfaces"])
        if code == 0 and "State" in out and "connected" in out.lower() and "disconnected" not in out.lower():
            return True, tr("wifi_ok")
        return False, tr("wifi_down", state="disconnected")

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

    if IS_WINDOWS:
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
    if IS_WINDOWS:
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
    if IS_WINDOWS:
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
    if IS_WINDOWS:
        return
    run_cmd(["pkexec", BACKLIGHT_HELPER, "-b", "raw", "--set-brightness", str(max(0, value))])


def get_xinput_devices() -> Tuple[List[int], List[int]]:
    """Return lists of (physical_pointer_ids, physical_keyboard_ids) on X11."""
    if IS_WINDOWS:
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
    try:
        import ctypes
        # Keep system awake while turning display off: WM_SYSCOMMAND (0x0112), SC_MONITORPOWER (0xF170), 2 (Off)
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
        ctypes.windll.user32.SendMessageW(0xFFFF, 0x0112, 0xF170, 2)
    except Exception:
        pass


def windows_monitor_on() -> None:
    """Wake monitor on Windows."""
    try:
        import ctypes
        ctypes.windll.user32.SendMessageW(0xFFFF, 0x0112, 0xF170, -1)
        ctypes.windll.user32.mouse_event(0x0001, 1, 0, 0, 0)
    except Exception:
        pass


def wake_screen(show_notification: bool = True) -> None:
    """Restore display, hardware backlight, and physical pointer devices."""
    state = load_state()

    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text().strip())
            if pid != os.getpid():
                os.kill(pid, signal.SIGTERM)
        except Exception:
            pass
        PID_FILE.unlink(missing_ok=True)

    if IS_WINDOWS:
        windows_monitor_on()
    else:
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
    state = load_state()
    if state.get("hard_off_active"):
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
    else:
        run_cmd(["xset", "dpms", "force", "off"])


def hard_screen_off() -> None:
    """
    Mode 2: Hard Screen Off / Lock (disable physical pointers + 0% hardware backlight).
    Wakes automatically when any physical keyboard key is pressed.
    """
    state = load_state()
    if state.get("hard_off_active") or (not IS_WINDOWS and get_hw_brightness() == 0):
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

    time.sleep(1.2)

    save_state({
        "hard_off_active": True,
        "saved_brightness": current_b,
        "disabled_pointers": pointers,
        "timestamp": time.time(),
    })
    PID_FILE.write_text(str(os.getpid()))

    def cleanup_handler(signum, frame):
        wake_screen(show_notification=True)
        sys.exit(0)

    signal.signal(signal.SIGTERM, cleanup_handler)
    signal.signal(signal.SIGINT, cleanup_handler)

    try:
        if IS_WINDOWS:
            import msvcrt
            while not msvcrt.kbhit():
                windows_monitor_off()
                time.sleep(1.5)
            msvcrt.getch()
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
                    if "key press" in line and (time.time() - start_listen) > 0.25:
                        break
            proc.terminate()
    finally:
        wake_screen(show_notification=True)


def show_status() -> None:
    """Display comprehensive status notification."""
    configure_keep_awake_and_lid()
    all_ok, summary = check_and_heal_kem_services(auto_restart=True)

    if IS_WINDOWS:
        lid_status = tr("lid_on")
        guard_status = tr("guard_on")
    else:
        _, lid_ac, _ = run_cmd(["gsettings", "get", "org.cinnamon.settings-daemon.plugins.power", "lid-close-ac-action"])
        lid_status = tr("lid_on") if "blank" in lid_ac or "nothing" in lid_ac else tr("lid_warn", val=lid_ac)

        code, _, _ = run_cmd(["systemctl", "--user", "is-active", "kem-screen-guard.service"])
        guard_status = tr("guard_on") if code == 0 else tr("guard_off")

    full_msg = (
        f"{summary}\n"
        f"{tr('sleep_line', status=guard_status)}\n"
        f"{tr('lid_line', status=lid_status)}"
    )
    print(full_msg)
    notify(
        tr("status_title"),
        full_msg,
        icon="security-high" if all_ok else "dialog-warning",
        timeout_ms=6000,
    )


def run_watchdog() -> None:
    """Run persistent 24/7 background watchdog and System Tray indicator."""
    configure_keep_awake_and_lid()

    if IS_WINDOWS:
        while True:
            configure_keep_awake_and_lid()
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
    cmd = sys.argv[1] if len(sys.argv) > 1 else "soft-off"
    if cmd == "soft-off":
        soft_screen_off()
    elif cmd == "hard-off":
        hard_screen_off()
    elif cmd == "wake":
        wake_screen(show_notification=True)
    elif cmd == "status":
        show_status()
    elif cmd == "watchdog":
        run_watchdog()
    elif cmd == "lang" and len(sys.argv) > 2:
        set_lang(sys.argv[2])
        notify(tr("lang_switched_title"), tr("lang_switched_body"), icon="preferences-desktop-locale")
        print(tr("lang_switched_body"))
    else:
        print("Usage: kem_screen_guard.py [soft-off|hard-off|wake|status|watchdog|lang en|lang vi]")
        sys.exit(1)


if __name__ == "__main__":
    main()
