# Turn Off Screen — Linux Laptop 24/7 Server Guard & Display Manager

A lightweight, zero-dependency system utility and taskbar tray application designed for **Linux Mint (Cinnamon / X11)** laptops running 24/7 background servers and automation workflows.

It enables turning off the laptop display on demand (via standard **DPMS Soft-Off** or **Hardware Backlight + Physical Pointer Lock Hard-Off**) while keeping the system, X11 session, network interfaces, and background services awake—even when the laptop lid is closed.

---

## ✨ Key Features

### 1. Dual Screen-Off Modes
- **🌙 Soft Screen Off (`soft-off`):**
  - Turns off the display using X11 DPMS (`xset dpms force off`) after a 1-second grace delay to avoid accidental wake-up on mouse/key release.
  - **Wake-up behavior:** Instantly wakes when moving the mouse, touching the touchpad, or pressing any key.
- **🔒 Hard Screen Off / Night Lock (`hard-off`):**
  - Sets the hardware display backlight (`intel_backlight`) directly to `0` via Polkit `csd-backlight-helper` (no `sudo` password prompt required) combined with DPMS power-off.
  - Temporarily disables physical slave pointer devices (Mouse / Touchpad) via `xinput` so accidental desk vibrations or mouse movements never wake the screen at night.
  - **Bot-Friendly X11 Preservation:** Preserves the full `1920x1080` X11 framebuffer and leaves `Virtual core XTEST pointer/keyboard` untouched so headless/GUI browser automation scripts continue operating normally while the physical panel is pitch-black.
  - **Wake-up behavior:** Automatically restores hardware brightness, re-enables mouse/touchpad devices, and wakes the display the moment **any key on the physical keyboard** (or the global hotkey) is pressed.

### 2. 24/7 Keep-Awake & Lid-Close Protection (`watchdog`)
- **Systemd Inhibitor Lock:** Runs as a persistent user daemon (`kem-screen-guard.service`) holding a `systemd-inhibit` lock on `sleep:idle:handle-lid-switch`.
- **Clamshell / Lid-Close Server Mode:** Automatically configures Cinnamon Power Management (`lid-close-ac-action` and `lid-close-battery-action` set to `'nothing'`) and disables screensaver locking so closing the laptop lid never suspends the machine or freezes X11 browser bots.

### 3. Self-Healing Wi-Fi & Service Watchdog
- **Wi-Fi Power-Save Disabler & Infinite Reconnect:** Disables aggressive Wi-Fi power management (`802-11-wireless.powersave = 2`) and sets `connection.autoconnect-retries = 0` (infinite retries) to prevent overnight WPA handshake drops.
- **Automated Network & Service Recovery:** Polls network state and target `systemd --user` services (`deta-ai.service`, `deta-tunnel.service`, and scheduled timers) every 30 seconds. If a Wi-Fi drop or service crash is detected, it automatically restores the network connection and restarts the affected services.

### 4. Triple Control Interface (Taskbar Tray, Global Hotkeys & 1-Click Desktop Icons)
- **System Tray Icon (`XApp.StatusIcon`):** Live shield indicator in the bottom-right Cinnamon system tray displaying real-time health tooltips and a 1-click popup control menu.
- **Pinned Taskbar Launchers:** Direct 1-click buttons pinned to the Cinnamon panel.
- **Global Keyboard Shortcuts:**
  - `Ctrl + Alt + O` — Soft Screen Off (move mouse or press any key to wake)
  - `Ctrl + Alt + K` — Hard Screen Off / Lock (press any physical keyboard key to wake)
  - `Ctrl + Alt + S` — Show instant desktop notification with service, network, and power status
- **Desktop & Application Menu Shortcuts:** `.desktop` launchers placed directly on the Desktop and system application menu.

---

## 🛠️ Architecture & Project Structure

```text
turn-off-screen/
├── kem_screen_guard.py   # Core CLI controller, X11/Backlight manager, Watchdog & GTK3/XApp Tray App
├── install.sh            # Automated installer for systemd user service, hotkeys & desktop launchers
└── README.md             # Project documentation (English & Vietnamese)
```

### System Requirements
- **OS:** Linux Mint 21/22+ (Cinnamon Desktop Environment on X11) or Ubuntu/Debian with X11
- **Python:** Python 3.8+ (uses standard library + pre-installed `python3-gi`, `gir1.2-xapp-1.0`, `gir1.2-gtk-3.0`)
- **System Utilities:** `xset`, `xinput`, `xrandr`, `gsettings`, `nmcli`, `systemd-inhibit`, `notify-send`

---

## 🚀 Installation & Usage

### Quick Install
Clone the repository and run the installer script:

```bash
git clone https://github.com/duongbirken2510/turn-off-screen.git
cd turn-off-screen
chmod +x install.sh kem_screen_guard.py
./install.sh
```

### Command-Line Usage
You can also invoke `kem_screen_guard.py` directly from any terminal or script:

```bash
# 1. Soft screen off (wake on mouse move or key press)
./kem_screen_guard.py soft-off

# 2. Hard screen off / toggle (disable mouse + 0% hardware backlight; wake on key press)
./kem_screen_guard.py hard-off

# 3. Force wake screen and restore mouse/touchpad & brightness immediately
./kem_screen_guard.py wake

# 4. Check service, Wi-Fi & power protection status (shows desktop notification)
./kem_screen_guard.py status

# 5. Run the background watchdog & taskbar system tray icon
./kem_screen_guard.py watchdog
```

---

## 🇻🇳 Hướng Dẫn Nhanh (Tiếng Việt)

| Tổ hợp phím / Công cụ | Chức năng | Cơ chế bật sáng lại |
| :--- | :--- | :--- |
| **`Ctrl + Alt + O`** | **🌙 Tắt màn hình thường** | Di chuột hoặc bấm phím bất kỳ |
| **`Ctrl + Alt + K`** | **🔒 Khóa tắt cứng màn hình** *(chống chuột rung ban đêm)* | Chỉ khi **bấm phím bất kỳ trên bàn phím** |
| **`Ctrl + Alt + S`** | **📊 Kiểm tra trạng thái dự án, Wi-Fi & Chống ngủ** | Hiện thông báo góc màn hình |
| **Icon Khiên Xanh (Góc phải Taskbar)** | Mở bảng điều khiển nhanh trên thanh Taskbar | Click chuột trái hoặc chuột phải |

---

## 📄 License
Released under the [MIT License](LICENSE).
