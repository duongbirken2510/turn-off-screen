#!/usr/bin/env python3
"""
Kem-KiemTien Screen Off & Keep-Awake Guard for Linux Mint (Cinnamon / X11)
Hỗ trợ:
  1. Tắt màn hình thường (soft-off): Chạm chuột hoặc bấm phím là sáng lại.
  2. Khóa tắt cứng màn hình (hard-off): Vô hiệu hóa tạm thời chuột/touchpad vật lý
     và tắt đèn nền phần cứng (intel_backlight = 0) + DPMS. Chỉ khi bấm phím
     trên bàn phím vật lý (hoặc phím tắt) mới bật sáng lại.
  3. Chống Sleep / Suspend khi treo lâu và khi gập nắp laptop (Close Lid).
  4. Theo dõi & tự động phục hồi các tiến trình của dự án kem-kiemtien.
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

STATE_FILE = Path("/tmp/kem_screen_guard_state.json")
PID_FILE = Path("/tmp/kem_hard_off_watcher.pid")
BACKLIGHT_HELPER = "/usr/libexec/csd-backlight-helper"
DEFAULT_FALLBACK_BRIGHTNESS = 23529

KEM_SERVICES = [
    ("deta-ai.service", "Web + AI Worker (8080)"),
    ("deta-tunnel.service", "Cloudflare Tunnel HTTPS"),
]

KEM_TIMERS = [
    ("deta-morning-strategy.timer", "Chiến lược 06:00"),
    ("deta-social.timer", "Báo cáo 20:30"),
    ("deta-tsh-reply.timer", "Auto Thần Số Học 10:00"),
]


def run_cmd(cmd: List[str], timeout: float = 5.0) -> Tuple[int, str, str]:
    """Chạy lệnh hệ thống an toàn và trả về (returncode, stdout, stderr)."""
    try:
        env = os.environ.copy()
        if "DISPLAY" not in env:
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
    """Hiển thị thông báo góc màn hình trên Linux Mint Cinnamon."""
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
    Cấu hình Linux Mint Cinnamon không tự động Sleep khi treo máy
    và không Suspend khi gập nắp laptop (Close Lid).
    """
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

    # Tắt tự khóa màn hình của Cinnamon Screensaver để tránh treo bot browser
    run_cmd(["gsettings", "set", "org.cinnamon.desktop.screensaver", "lock-enabled", "false"])
    run_cmd(["gsettings", "set", "org.cinnamon.desktop.screensaver", "idle-activation-enabled", "false"])

    # Tắt tiết kiệm điện Wi-Fi và bật thử lại vô hạn cho mạng Wi-Fi hiện tại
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
    """
    Kiểm tra kết nối Wi-Fi (NetworkManager). Nếu bị rớt mạng hoặc treo ở trạng thái
    disconnected / need-auth thì tự động kết nối lại và khởi động lại Cloudflare Tunnel.
    """
    code, state, _ = run_cmd(["nmcli", "-t", "-f", "STATE", "general"])
    state = state.strip()
    if code == 0 and state.startswith("connected"):
        return True, "📶 Wi-Fi: Đang kết nối ổn định"

    if not auto_reconnect:
        return False, f"⚠️ Wi-Fi: Mất kết nối ({state})"

    run_cmd(["rfkill", "unblock", "wifi"])
    run_cmd(["nmcli", "networking", "on"])
    run_cmd(["nmcli", "radio", "wifi", "on"])

    # Thử kết nối lại vào mạng Wi-Fi ưu tiên ("Binh Duong" hoặc thiết bị wlo1)
    run_cmd(["nmcli", "connection", "up", "Binh Duong"], timeout=15.0)
    run_cmd(["nmcli", "device", "connect", "wlo1"], timeout=15.0)
    time.sleep(2.0)

    code2, state2, _ = run_cmd(["nmcli", "-t", "-f", "STATE", "general"])
    if code2 == 0 and state2.strip().startswith("connected"):
        run_cmd(["systemctl", "--user", "restart", "deta-tunnel.service"], timeout=10.0)
        return True, "🔄 Wi-Fi: Đã tự động kết nối lại thành công"

    return False, f"❌ Wi-Fi: Đang mất sóng ({state2.strip()})"


def check_and_heal_kem_services(auto_restart: bool = True) -> Tuple[bool, str]:
    """
    Kiểm tra trạng thái Wi-Fi, các service & timer của dự án kem-kiemtien.
    Tự động kết nối lại Wi-Fi và khởi động lại nếu service chính bị dừng.
    """
    lines = []
    all_ok = True

    wifi_ok, wifi_line = check_and_heal_wifi(auto_reconnect=auto_restart)
    lines.append(wifi_line)
    if not wifi_ok:
        all_ok = False

    for svc, label in KEM_SERVICES:
        code, out, _ = run_cmd(["systemctl", "--user", "is-active", svc])
        status = out.strip() if code == 0 else "inactive"
        if status != "active" and auto_restart:
            run_cmd(["systemctl", "--user", "restart", svc], timeout=10.0)
            time.sleep(0.5)
            code2, out2, _ = run_cmd(["systemctl", "--user", "is-active", svc])
            if code2 == 0 and out2.strip() == "active":
                lines.append(f"🔄 {label}: Đã tự động bật lại (OK)")
            else:
                all_ok = False
                lines.append(f"❌ {label}: Đang dừng ({status})")
        elif status == "active":
            lines.append(f"✅ {label}: Đang chạy")
        else:
            all_ok = False
            lines.append(f"❌ {label}: {status}")

    active_timers = 0
    for tmr, _ in KEM_TIMERS:
        code, out, _ = run_cmd(["systemctl", "--user", "is-active", tmr])
        if code == 0 and out.strip() == "active":
            active_timers += 1

    lines.append(f"⏱️ Bộ hẹn giờ tự động: {active_timers}/{len(KEM_TIMERS)} đang bật")
    return all_ok, "\n".join(lines)


def get_hw_brightness() -> int:
    """Đọc mức độ sáng đèn nền phần cứng hiện tại."""
    code, out, _ = run_cmd([BACKLIGHT_HELPER, "-b", "raw", "--get-brightness"])
    if code == 0 and out.isdigit():
        return int(out)
    try:
        return int(Path("/sys/class/backlight/intel_backlight/brightness").read_text().strip())
    except Exception:
        return DEFAULT_FALLBACK_BRIGHTNESS


def get_max_hw_brightness() -> int:
    """Đọc mức độ sáng tối đa của đèn nền phần cứng."""
    code, out, _ = run_cmd([BACKLIGHT_HELPER, "-b", "raw", "--get-max-brightness"])
    if code == 0 and out.isdigit():
        return int(out)
    try:
        return int(Path("/sys/class/backlight/intel_backlight/max_brightness").read_text().strip())
    except Exception:
        return 120000


def set_hw_brightness(value: int) -> None:
    """Đặt mức độ sáng đèn nền phần cứng không cần mật khẩu qua polkit csd-backlight-helper."""
    run_cmd(["pkexec", BACKLIGHT_HELPER, "-b", "raw", "--set-brightness", str(max(0, value))])


def get_xinput_devices() -> Tuple[List[int], List[int]]:
    """
    Lấy danh sách ID của:
      - physical_pointers: Chuột / Touchpad vật lý (bỏ qua XTEST để không ảnh hưởng bot).
      - physical_keyboards: Bàn phím vật lý để lắng nghe phím bấm mở lại màn hình.
    """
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
            # Chỉ lấy bàn phím thật, bỏ qua Power Button / Video Bus / WMI hotkeys
            if any(skip in lower_line for skip in ["power button", "video bus", "hotkeys", "sleep button"]):
                continue
            keyboards.append(dev_id)

    return pointers, keyboards


def load_state() -> Dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception:
            pass
    return {}


def save_state(data: Dict) -> None:
    try:
        STATE_FILE.write_text(json.dumps(data, indent=2))
    except Exception:
        pass


def wake_screen(show_notification: bool = True) -> None:
    """Khôi phục lại màn hình, độ sáng phần cứng và chuột/touchpad."""
    state = load_state()

    # Dừng tiến trình watcher nếu đang chạy
    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text().strip())
            if pid != os.getpid():
                os.kill(pid, signal.SIGTERM)
        except Exception:
            pass
        PID_FILE.unlink(missing_ok=True)

    # Bật lại tất cả chuột/touchpad vật lý
    pointers, _ = get_xinput_devices()
    saved_pointers = state.get("disabled_pointers", [])
    for pid_dev in set(pointers + saved_pointers):
        run_cmd(["xinput", "enable", str(pid_dev)])

    # Khôi phục độ sáng đèn nền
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
            "☀️ Đã Bật Lại Màn Hình",
            "Chuột, Touchpad và độ sáng màn hình đã khôi phục.\nDự án kem-kiemtien vẫn đang chạy ngầm ổn định.",
            icon="display",
            timeout_ms=3000,
        )


def soft_screen_off() -> None:
    """
    Chế độ 1: Tắt màn hình thường (DPMS).
    Chạm chuột hoặc bấm phím bất kỳ là màn hình sáng lại.
    """
    # Nếu đang ở chế độ khóa cứng thì mở khóa trước
    state = load_state()
    if state.get("hard_off_active"):
        wake_screen(show_notification=False)
        return

    configure_keep_awake_and_lid()
    _, summary = check_and_heal_kem_services(auto_restart=True)

    notify(
        "🌙 Đang Tắt Màn Hình (Chế Độ Thường)",
        f"{summary}\n💡 Chạm chuột hoặc bấm phím bất kỳ để bật lại.",
        icon="video-display",
        timeout_ms=2000,
    )

    # Chờ 1 giây để người dùng nhả chuột/phím tắt tránh sáng lại ngay
    time.sleep(1.0)
    run_cmd(["xset", "dpms", "force", "off"])


def hard_screen_off() -> None:
    """
    Chế độ 2: Khóa tắt cứng màn hình (Hard Off).
    - Tắt chuột/touchpad vật lý (di chuột không làm sáng màn hình).
    - Tắt hẳn đèn nền phần cứng intel_backlight = 0 + DPMS.
    - Tự động bật sáng lại ngay khi bấm bất kỳ phím nào trên bàn phím vật lý
      hoặc bấm lại phím tắt.
    """
    state = load_state()
    if state.get("hard_off_active") or get_hw_brightness() == 0:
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
        "🔒 Khóa Tắt Cứng Màn Hình (Chống Chuột Rung)",
        f"{summary}\n⌨️ Bấm PHÍM BẤT KỲ trên bàn phím để mở lại màn hình.",
        icon="changes-prevent",
        timeout_ms=2200,
    )

    # Đợi 1.2 giây để người dùng nhả phím tắt / chuột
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
        # 1. Tắt chuột & touchpad vật lý
        for ptr_id in pointers:
            run_cmd(["xinput", "disable", str(ptr_id)])

        # 2. Tắt đèn nền phần cứng về 0 và kích hoạt DPMS off
        set_hw_brightness(0)
        run_cmd(["xset", "dpms", "force", "off"])

        # 3. Lắng nghe bàn phím vật lý: hễ có "key press" là đánh thức màn hình ngay
        kbd_id = keyboards[0] if keyboards else 9
        proc = subprocess.Popen(
            ["xinput", "test", str(kbd_id)],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            env={**os.environ, "DISPLAY": os.environ.get("DISPLAY", ":0")},
        )

        # Bỏ qua sự kiện "key release" của phím tắt vừa bấm
        start_listen = time.time()
        if proc.stdout:
            for line in proc.stdout:
                if "key press" in line and (time.time() - start_listen) > 0.25:
                    break
        proc.terminate()
    finally:
        wake_screen(show_notification=True)


def show_status() -> None:
    """Hiển thị thông báo trạng thái chi tiết của kem-kiemtien và chế độ nguồn."""
    configure_keep_awake_and_lid()
    all_ok, summary = check_and_heal_kem_services(auto_restart=True)

    _, lid_ac, _ = run_cmd(["gsettings", "get", "org.cinnamon.settings-daemon.plugins.power", "lid-close-ac-action"])
    lid_status = "Bật (Gập nắp máy vẫn chạy)" if "blank" in lid_ac or "nothing" in lid_ac else f"Cảnh báo ({lid_ac})"

    code, _, _ = run_cmd(["systemctl", "--user", "is-active", "kem-screen-guard.service"])
    guard_status = "Đang bảo vệ 24/7" if code == 0 else "Chưa bật service ngầm"

    full_msg = (
        f"{summary}\n"
        f"🛡️ Chống Sleep: {guard_status}\n"
        f"💻 Gập nắp Laptop: {lid_status}"
    )
    print(full_msg)
    notify(
        "📊 Trạng Thái Kem-KiemTien & Nguồn Máy",
        full_msg,
        icon="security-high" if all_ok else "dialog-warning",
        timeout_ms=6000,
    )


def run_watchdog() -> None:
    """
    Chạy ngầm liên tục (dưới systemd-inhibit) kèm Icon trên Khay hệ thống (Taskbar):
    - Hiển thị Icon điều khiển trực tiếp ở góc dưới bên phải Taskbar (XApp.StatusIcon).
    - Đảm bảo cài đặt chống ngủ & gập nắp luôn được giữ.
    - Mỗi 30 giây kiểm tra các service của kem-kiemtien, nếu bị ngắt sẽ tự khởi động lại.
    """
    configure_keep_awake_and_lid()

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

        item_header = Gtk.MenuItem(label="🟢 Kem-KiemTien: Đang chạy ổn định")
        item_header.set_sensitive(False)
        menu.append(item_header)

        item_lid = Gtk.MenuItem(label="🛡️ Chống Sleep & Gập Nắp: Đang bật (24/7)")
        item_lid.set_sensitive(False)
        menu.append(item_lid)

        menu.append(Gtk.SeparatorMenuItem())

        item_soft = Gtk.MenuItem(label="🌙 Tắt màn hình thường (Di chuột là sáng)   [Ctrl+Alt+O]")
        item_soft.connect(
            "activate",
            lambda _: subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "soft-off"]),
        )
        menu.append(item_soft)

        item_hard = Gtk.MenuItem(label="🔒 Khóa tắt cứng màn hình (Bấm phím mới sáng)   [Ctrl+Alt+K]")
        item_hard.connect(
            "activate",
            lambda _: subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "hard-off"]),
        )
        menu.append(item_hard)

        menu.append(Gtk.SeparatorMenuItem())

        item_status = Gtk.MenuItem(label="📊 Kiểm tra trạng thái & Hiện thông báo   [Ctrl+Alt+S]")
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
                "🔄 Đã Khởi Động Lại Kem-KiemTien",
                "Toàn bộ dịch vụ Web 8080 và Cloudflare Tunnel đã được làm mới.",
                icon="security-high",
            )

        item_restart = Gtk.MenuItem(label="🔄 Khởi động lại dịch vụ Kem-KiemTien")
        item_restart.connect("activate", on_restart_kem)
        menu.append(item_restart)

        menu.show_all()
        tray.set_primary_menu(menu)
        tray.set_secondary_menu(menu)

        def update_tray_status() -> bool:
            configure_keep_awake_and_lid()
            all_ok, summary = check_and_heal_kem_services(auto_restart=True)
            if all_ok:
                tray.set_icon_name("security-high")
                item_header.set_label("🟢 Kem-KiemTien: Web 8080 + Tunnel Đang Chạy")
            else:
                tray.set_icon_name("dialog-warning")
                item_header.set_label("⚠️ Kem-KiemTien: Có dịch vụ đang dừng!")
            tray.set_tooltip_text(
                f"Kem-KiemTien Guard (24/7)\n{summary}\n💻 Gập nắp Laptop: Máy vẫn chạy\n(Bấm vào icon để mở bảng điều khiển)"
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
    else:
        print("Usage: kem_screen_guard.py [soft-off|hard-off|wake|status|watchdog]")
        sys.exit(1)


if __name__ == "__main__":
    main()
