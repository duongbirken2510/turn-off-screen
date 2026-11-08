# Turn Off Screen — Cross-Platform Laptop 24/7 Server Guard & Display Manager

A lightweight, zero-dependency system utility and taskbar tray application designed for **Linux Mint (Cinnamon / X11)** and **Windows** laptops running 24/7 background servers and automation workflows.

- **🌐 Multi-Language Support:** **English (`en`) by default**, with built-in 1-click switching to **Vietnamese (`vi`)** from the System Tray menu or CLI (`./kem_screen_guard.py lang en|vi`).
- **🖥️ Cross-Platform:** Full native support for **Linux (X11 / Cinnamon)** and **Windows 10/11** (`ctypes.windll` & `powercfg`).

---

## ✨ Key Features

### 1. Dual Screen-Off Modes
- **🌙 Soft Screen Off (`soft-off`):**
  - Turns off the display using X11 DPMS (`xset dpms force off` on Linux) or `WM_SYSCOMMAND / SC_MONITORPOWER` (on Windows) after a 1-second grace delay to avoid accidental wake-up on mouse/key release.
  - **Wake-up behavior:** Instantly wakes when moving the mouse, touching the touchpad, or pressing any key.
- **🔒 Hard Screen Off / Night Lock (`hard-off`):**
  - **On Linux:** Sets the hardware display backlight (`intel_backlight`) directly to `0` via Polkit `csd-backlight-helper` (no `sudo` password prompt required) combined with DPMS power-off, and temporarily disables physical slave pointer devices (Mouse / Touchpad) via `xinput` so accidental desk vibrations never wake the screen at night.
  - **Bot-Friendly X11 Preservation:** Preserves the full `1920x1080` X11 framebuffer and leaves `Virtual core XTEST pointer/keyboard` untouched so headless/GUI browser automation scripts continue operating normally while the physical panel is pitch-black.
  - **On Windows:** Enforces continuous monitor-off lock until a physical keyboard key is pressed.
  - **Wake-up behavior:** Automatically restores hardware brightness, re-enables mouse/touchpad devices, and wakes the display the moment **any key on the physical keyboard** (or the global hotkey) is pressed.

### 2. 24/7 Keep-Awake & Lid-Close Protection (`watchdog`)
- **On Linux:** Runs as a persistent user daemon (`kem-screen-guard.service`) holding a `systemd-inhibit` lock on `sleep:idle:handle-lid-switch` and configures Cinnamon Power Management (`lid-close-ac-action` and `lid-close-battery-action` set to `'nothing'`).
- **On Windows:** Calls Win32 `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)` and configures `powercfg` (`LIDACTION 0`) so closing the laptop lid never suspends the machine.

### 3. Self-Healing Wi-Fi & Service Watchdog
- **Wi-Fi Power-Save Disabler & Infinite Reconnect:** Disables aggressive Wi-Fi power management (`802-11-wireless.powersave = 2`) and sets `connection.autoconnect-retries = 0` (infinite retries) to prevent overnight WPA handshake drops.
- **Automated Network & Service Recovery:** Polls network state and target `systemd --user` services (`deta-ai.service`, `deta-tunnel.service`, and scheduled timers) every 30 seconds. If a Wi-Fi drop or service crash is detected, it automatically restores the network connection and restarts the affected services.

### 4. Triple Control Interface (Taskbar Tray, Global Hotkeys & 1-Click Desktop Icons)
- **System Tray Icon (`XApp.StatusIcon`):** Live shield indicator in the bottom-right Cinnamon system tray displaying real-time health tooltips and a 1-click popup control menu (including instant **English / Vietnamese language toggle**).
- **Pinned Taskbar Launchers:** Direct 1-click buttons pinned to the Cinnamon panel.
- **Global Keyboard Shortcuts:**
  - `Ctrl + Alt + O` — Soft Screen Off (move mouse or press any key to wake)
  - `Ctrl + Alt + K` — Hard Screen Off / Lock (press any physical keyboard key to wake)
  - `Ctrl + Alt + S` — Show instant desktop notification with service, network, and power status
- **Desktop & Application Menu Shortcuts:** `.desktop` launchers (Linux) and `.lnk` shortcuts (Windows) placed directly on the Desktop.

---

## 🛠️ Project Structure

```text
turn-off-screen/
├── kem_screen_guard.py   # Cross-platform CLI controller, X11/Win32 manager, Watchdog & Tray App (EN/VI)
├── install.sh            # Linux automated installer (systemd service, hotkeys & desktop launchers)
├── install_windows.bat   # Windows automated installer (powercfg setup & Desktop shortcut)
├── LICENSE               # MIT License
└── README.md             # Project documentation
```

---

## 🚀 Installation & Usage

### Linux (Linux Mint / Ubuntu / Debian)
```bash
git clone https://github.com/duongbirken2510/turn-off-screen.git
cd turn-off-screen
chmod +x install.sh kem_screen_guard.py
./install.sh
```

### Windows (Windows 10 / 11)
1. Install Python 3.8+ from [python.org](https://www.python.org/).
2. Double-click **`install_windows.bat`** (or run `python kem_screen_guard.py soft-off`).

### Command-Line Usage
```bash
# 1. Soft screen off (wake on mouse move or key press)
./kem_screen_guard.py soft-off

# 2. Hard screen off / toggle (disable mouse + 0% hardware backlight; wake on key press)
./kem_screen_guard.py hard-off

# 3. Force wake screen and restore mouse/touchpad & brightness immediately
./kem_screen_guard.py wake

# 4. Check service, Wi-Fi & power protection status (shows desktop notification)
./kem_screen_guard.py status

# 5. Switch UI language (Default: 'en' English, or 'vi' Vietnamese)
./kem_screen_guard.py lang en
./kem_screen_guard.py lang vi
```

---

## 📄 License
Released under the [MIT License](LICENSE).
