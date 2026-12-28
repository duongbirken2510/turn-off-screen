# 📖 TURN OFF SCREEN — COMPLETE USER GUIDE (A–Z)

<div align="center">
  <img src="./media/turn_off_screen_brand_banner.png" alt="Turn Off Screen — Cross-Platform Display Manager & 24/7 Server Guard" width="100%" />
  <br /><br />
  <p>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-Setup-Windows-x64.exe"><img src="https://img.shields.io/badge/Windows_10%2F11-354_KB_Rust_Setup_.EXE-0078D4?style=for-the-badge&logo=windows&logoColor=white" alt="Windows Installer" /></a>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-macOS-Universal.zip"><img src="https://img.shields.io/badge/macOS_(M1--M4_%26_Intel)-Universal2_.ZIP-111827?style=for-the-badge&logo=apple&logoColor=white" alt="macOS Installer" /></a>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/turn-off-screen_amd64.deb"><img src="https://img.shields.io/badge/Linux_(Ubuntu%2FMint%2FDebian)-Download_.DEB-E95420?style=for-the-badge&logo=ubuntu&logoColor=white" alt="Linux DEB Installer" /></a>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-Linux-x64.run"><img src="https://img.shields.io/badge/Linux_(Universal)-Download_.RUN-FCC624?style=for-the-badge&logo=linux&logoColor=black" alt="Linux Universal Installer" /></a>
  </p>
</div>

> **Author:** **Duong Birken** — [https://duongbirken.deta.vn](https://duongbirken.deta.vn)  
> **All Official Installers:** [GitHub Releases](https://github.com/duongbirken2510/turn-off-screen/releases/latest)  
> **Product & Technical Whitepaper:** [`../info/Introduce_TurnOffScreen.md`](../info/Introduce_TurnOffScreen.md)

---

## 📑 Quick Navigation
1. [Step 1 — Fast Installation on Windows, macOS, and Linux](#step-1--fast-installation-on-windows-macos-and-linux)
2. [Step 2 — First Launch & System Tray Control Menu](#step-2--first-launch--system-tray-control-menu)
3. [Step 3 — Choosing Soft Screen Off vs. Hard Screen Lock](#step-3--choosing-soft-screen-off-vs-hard-screen-lock)
4. [Step 4 — Global Keyboard Shortcuts & CLI Automation](#step-4--global-keyboard-shortcuts--cli-automation)
5. [Step 5 — Auto-Start at Login, Lid-Close Protection & Language Switching](#step-5--auto-start-at-login-lid-close-protection--language-switching)
6. [Step 6 — Troubleshooting, Uninstallation & Support / Donate QR](#step-6--troubleshooting-uninstallation--support--donate-qr)

---

## Step 1 — Fast Installation on Windows, macOS, and Linux

### 💻 A. Windows 10 / 11 (64-bit — Zero Python Required)
1. Download **[`TurnOffScreen-Setup-Windows-x64.exe`](https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-Setup-Windows-x64.exe)** from GitHub Releases.
2. Double-click the downloaded installer in your `Downloads` folder and click **Install Now (1-Click)**:
   - *Note:* If Windows displays an independent publisher confirmation prompt on first launch, click **More info** ➔ **Run anyway** to proceed.
3. Within 3 seconds, the installer automatically:
   - Installs the standalone `TurnOffScreen.exe` binary to `%LOCALAPPDATA%\Programs\TurnOffScreen` (no administrator UAC lock-in).
   - Configures Windows Power Management so closing the laptop lid or turning off the screen never suspends your running apps.
   - Creates **1 clean `Turn Off Screen` shortcut** on your **Desktop** (plus full quick actions in the **Start Menu**), enables **Launch at Windows Startup**, and starts the **emerald shield icon** in your bottom-right System Tray!

---

### 🍎 B. macOS (Apple Silicon M1/M2/M3/M4 & Intel Macs — Universal2 Native Rust)
1. Download **[`TurnOffScreen-macOS-Universal.zip`](https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-macOS-Universal.zip)** and double-click it in Finder to extract the `TurnOffScreen-macOS` folder.
2. Double-click **`Install-TurnOffScreen-macOS.command`** (or drag **`Turn Off Screen.app`** directly into `/Applications`).
3. **Unlocking Apple Gatekeeper on First Launch (3 Easy Methods):**  
   If macOS displays *"Apple could not verify 'Turn Off Screen' is free of malware"*, unlock it once using any of these 3 methods:
   - **Method 1 — Fastest 5-Second Terminal Command (Recommended):** Open **Terminal**, paste this command, and press `Enter`:
     ```bash
     xattr -cr ~/Downloads/TurnOffScreen-macOS* && chmod +x ~/Downloads/TurnOffScreen-macOS*/*.command
     ```
   - **Method 2 — Via System Settings:** Click **Done** on the popup ➔ open **System Settings** ➔ **Privacy & Security** ➔ scroll to the bottom and click **Open Anyway**.
   - **Method 3 — Control-Click:** Hold **`Control`** + right-click **`Install-TurnOffScreen-macOS.command`** (or **`Turn Off Screen.app`**) ➔ select **Open**.

---

### 🐧 C. Linux (Ubuntu, Linux Mint, Debian, Fedora, Arch)
Choose either the `.deb` package (for Debian/Ubuntu/Linux Mint) or the universal `.run` installer:

- **Option 1 — `.deb` Package (Ubuntu / Linux Mint / Debian / Pop!_OS / Zorin):**
  ```bash
  sudo dpkg -i turn-off-screen_amd64.deb
  # Activate 24/7 user service & Cinnamon hotkeys for your desktop user:
  turn-off-screen-setup
  ```
- **Option 2 — Universal `.run` Self-Extracting Native Binary (Any Linux Distro):**
  ```bash
  chmod +x TurnOffScreen-Linux-x64.run
  ./TurnOffScreen-Linux-x64.run
  ```

---

## Step 2 — First Launch & System Tray Control Menu

<div align="center">
  <img src="./media/feature_modes_showcase.png" alt="Turn Off Screen — Dual Modes & Live System Tray Menu" width="100%" />
</div>

Once installed, look at your **System Tray** (near the clock in the bottom-right corner on Windows / Linux Cinnamon, or open **`Turn Off Screen.app`** on macOS):

- **Left-click OR Right-click** the **emerald green shield icon** to open the live control menu:
  - `🟢 Server Guard: Keep-Awake & Network Active` — Live health indicator (turns amber if network drops).
  - `🌙 Soft Screen Off (Move mouse to wake)` — Instant display off for short breaks.
  - `🔒 Hard Screen Off (Press key to wake)` — Night lock mode ignoring accidental mouse movement.
  - `☀️ Wake / Unlock Screen Now` — Immediately wakes display and unlocks mouse pointers.
  - `📊 Check Status & Show Notification` — Pops up a live summary of network, keep-awake, lid-close, and startup status.
  - `🚀 Launch at Windows Startup: ON / OFF` — Toggle automatic startup with a single click.
  - `🌐 Switch Language to Tiếng Việt / English` — Switch all menus and notifications instantly.
  - `❌ Exit 24/7 Tray Guard` — Cleanly release keep-awake locks and close the background daemon.

---

## Step 3 — Choosing Soft Screen Off vs. Hard Screen Lock

Use the right mode depending on your situation:

| Mode | Trigger | Physical Mouse / Touchpad | Physical Keyboard | Best Used For |
| :--- | :--- | :--- | :--- | :--- |
| **🌙 Soft Screen Off** | `Ctrl + Alt + O` or Desktop Icon | **Wakes screen immediately** | **Wakes screen immediately** | Quick coffee breaks, meetings, or daytime power saving. |
| **🔒 Hard Screen Lock** | `Ctrl + Alt + K` or Desktop Icon | **100% Ignored** *(Bots still work!)* | **Press ANY KEY to unlock & wake** | Overnight 24/7 server runs in bedrooms, high-DPI mice, pets, or desk fans. |

> **💡 Pro Tip:** When waking from **Hard Screen Lock**, simply tap **`Space`** or **`Shift`**. Turn Off Screen automatically consumes the wake keystroke so you never accidentally trigger a button or type into an open document!

---

## Step 4 — Global Keyboard Shortcuts & CLI Automation

### Global Keyboard Shortcuts (Windows & Linux)
- **`Ctrl + Alt + O`** — Activate **Soft Screen Off**
- **`Ctrl + Alt + K`** — Activate or Toggle **Hard Screen Lock**
- **`Ctrl + Alt + S`** — Display **System, Network & Power Guard Status**

### Command-Line Interface (Windows `TurnOffScreen.exe` / Linux & macOS `turn-off-screen`)
You can trigger Turn Off Screen from scripts, Task Scheduler, cron jobs, SSH sessions, or Stream Deck buttons:

```bash
# Soft screen off (wake on mouse movement or key press)
turn-off-screen soft-off

# Hard screen lock (ignore physical mouse bumps; press any key to wake)
turn-off-screen hard-off

# Unlock Hard Screen Lock and wake monitor immediately (great over SSH / Remote Desktop!)
turn-off-screen wake

# Print and display system, Wi-Fi & power guard status
turn-off-screen status

# Switch interface language ('en' = English default, 'vi' = Vietnamese)
turn-off-screen lang en
turn-off-screen lang vi

# Enable or disable automatic launch at OS login (Windows & macOS)
turn-off-screen startup on
turn-off-screen startup off

# Schedule Screen Off Now + Auto Sleep or Shutdown in N minutes (60s safety alert included)
turn-off-screen timer sleep 30
turn-off-screen timer shutdown 60
turn-off-screen timer cancel

# Toggle Auto Night-Lock schedule (default 23:30 -> 06:30 in ~/.config/turn-off-screen/settings.json)
turn-off-screen quiet-hours on
turn-off-screen quiet-hours off
```
*(On Windows, substitute `turn-off-screen` with `"%LOCALAPPDATA%\Programs\TurnOffScreen\TurnOffScreen.exe"`.)*

---

## Step 5 — Auto-Start at Login, Lid-Close Protection & Language Switching

- **24/7 Clamshell Lid-Close Operation:**
  - On **Windows**, the installer configures `powercfg` (`LIDACTION = Do Nothing` on AC and Battery) and maintains `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_AWAYMODE_REQUIRED)` so Windows Modern Standby never suspends background servers when the screen turns off.
  - On **Linux**, `kem-screen-guard.service` runs under `systemd-inhibit --what=idle:sleep:handle-lid-switch`.
  - On **macOS**, the background daemon maintains `caffeinate -i -s` so background tasks stay active while `pmset displaysleepnow` powers down the screen.
- **Instant Bilingual Toggle (`EN` ↔ `VI`):**
  - English (`en`) is enabled by default out-of-the-box. Click **`🌐 Switch Language`** in the tray menu at any time to switch between English and Vietnamese without restarting.

---

## Step 6 — Troubleshooting, Uninstallation & Support / Donate QR

### Quick Troubleshooting
1. **Monitor wakes back up 1 second after clicking the icon:**
   - Release your mouse and hands immediately after clicking or pressing `Ctrl+Alt+O`. Turn Off Screen includes a built-in 1-second grace delay; if your desk vibrates heavily, use **`Ctrl+Alt+K` (Hard Screen Lock)** instead.
2. **Global hotkeys (`Ctrl+Alt+O/K/S`) do not respond on Windows:**
   - Check that the **emerald shield icon** is running in your Windows System Tray (click the `^` overflow arrow near your taskbar clock). If you exited it earlier, launch **`Turn Off Screen 24-7 Tray Guard`** from your Desktop or Start Menu.
3. **Clean Uninstallation:**
   - **Windows:** Run `%LOCALAPPDATA%\Programs\TurnOffScreen\Uninstall-TurnOffScreen.exe` (or `uninstall_windows.bat` if installed from source).
   - **macOS:** Run `Uninstall-TurnOffScreen-macOS.command` inside the downloaded archive.
   - **Linux:** Run `sudo apt remove turn-off-screen` (if installed via `.deb`) or `~/.local/share/turn-off-screen/uninstall.sh`.

---

## ☕ Buy the Author a Coffee (PayPal & VietQR)

**Turn Off Screen** is crafted and maintained as **100% free & open-source software** by **Duong Birken**. If this tool helps protect your display and keeps your 24/7 servers humming peacefully, feel free to support future updates via **PayPal** (Global USD) or **VietQR** (Vietnam)!

<div align="center">
  <p>
    <a href="https://www.paypal.com/ncp/payment/8LQLMDKZAMULA"><img src="https://img.shields.io/badge/Donate_via_PayPal-PayPal_%C2%B7_Apple_Pay_%C2%B7_Card-003087?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate via PayPal" /></a>
  </p>
  <a href="https://www.paypal.com/ncp/payment/8LQLMDKZAMULA">
    <img src="./media/donate_dual_qr_card.png" alt="Support Turn Off Screen — PayPal & VietQR Donate Card" width="100%" />
  </a>
</div>

| Official Donation Channel | Information |
| :--- | :--- |
| **🌎 Global PayPal (USD)** | 👉 **[Donate via PayPal · Apple Pay · Visa / Mastercard](https://www.paypal.com/ncp/payment/8LQLMDKZAMULA)** (`https://www.paypal.com/ncp/payment/8LQLMDKZAMULA`) |
| **🇻🇳 Vietnam Bank (VietQR)** | **Bank:** `MBBank` · **Account No:** `537888686` · **Holder:** `LE THAI BINH DUONG` · **Memo:** `COFFEE TURNOFFSCREEN` |
| **🌐 Official Website & Contact** | [**https://duongbirken.deta.vn**](https://duongbirken.deta.vn) · WhatsApp: [**+84 931 159 428**](https://wa.me/84931159428) |

---

<div align="center">
  <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest">
    <img src="./media/turn_off_screen_cta_banner.png" alt="Download Installers, Star on GitHub & Visit Duong Birken" width="100%" />
  </a>
</div>
