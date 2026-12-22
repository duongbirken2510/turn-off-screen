# 🛡️ Turn Off Screen — Cross-Platform Display Manager & 24/7 Laptop Server Guard

<div align="center">
  <img src="./docs/media/turn_off_screen_brand_banner.png" alt="Turn Off Screen — Pitch-Black Display, Hard Mouse Lock & 24/7 Server Guard" width="100%" />
  <br /><br />
  <p>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-Setup-Windows-x64.exe"><img src="https://img.shields.io/badge/Windows_10%2F11-Download_Setup_.EXE-0078D4?style=for-the-badge&logo=windows&logoColor=white" alt="Download Windows Installer" /></a>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-macOS-Installer.zip"><img src="https://img.shields.io/badge/macOS_(M1--M4_%26_Intel)-Download_.ZIP-111827?style=for-the-badge&logo=apple&logoColor=white" alt="Download macOS Installer" /></a>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/turn-off-screen_2.0.0_all.deb"><img src="https://img.shields.io/badge/Linux_(Ubuntu%2FMint%2FDebian)-Download_.DEB-E95420?style=for-the-badge&logo=ubuntu&logoColor=white" alt="Download Linux DEB" /></a>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-Linux-Installer.run"><img src="https://img.shields.io/badge/Linux_(Universal)-Download_.RUN-FCC624?style=for-the-badge&logo=linux&logoColor=black" alt="Download Linux RUN" /></a>
  </p>
  <p>
    <img src="https://img.shields.io/github/v/release/duongbirken2510/turn-off-screen?color=10b981&label=Latest%20Release&style=flat-square" alt="Latest Release" />
    <img src="https://img.shields.io/badge/License-MIT_Open_Source-f59e0b?style=flat-square" alt="MIT License" />
    <img src="https://img.shields.io/badge/Idle_CPU-0.00%25-3b82f6?style=flat-square" alt="0% Idle CPU" />
    <img src="https://img.shields.io/badge/Languages-English_%7C_Vietnamese-8b5cf6?style=flat-square" alt="Languages" />
  </p>
  <p>
    <a href="./info/Introduce_TurnOffScreen.md"><b>📄 Product &amp; Technical Whitepaper</b></a>
    &nbsp;•&nbsp;
    <a href="./docs/USER_GUIDE.md"><b>📖 Step-by-Step User Guide (A–Z)</b></a>
    &nbsp;•&nbsp;
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest"><b>📦 All Official Releases</b></a>
    &nbsp;•&nbsp;
    <a href="#-donate--buy-the-author-a-coffee-paypal--vietqr"><b>☕ Donate (PayPal &amp; VietQR)</b></a>
  </p>
</div>

---

## 🌟 Overview

**Turn Off Screen** is a lightweight, **zero-dependency** cross-platform display power manager, **clamshell lid-close guard**, and 24/7 laptop server utility built for **Windows 10/11**, **macOS (Apple Silicon & Intel)**, and **Linux (X11 / Cinnamon / Ubuntu / Debian)**.

- 💻 **Close Your Laptop Lid Without Sleeping (24/7 Clamshell Server Mode):** Close the physical laptop lid completely to save desk space and eliminate light at night — your Web servers, SSH sessions, Cloudflare tunnels, downloads, and AI agents keep running 24/7 without interruption.
- 🔒 **Pitch-Black Hardware Display Off + Physical Mouse Lock:** Powers off the **physical display hardware (`0W`)** (unlike fake "black wallpaper" apps that burn OLED/IPS backlights) and optionally **ignores accidental mouse vibrations** overnight until you tap any keyboard key.

<div align="center">
  <img src="./docs/media/feature_modes_showcase.png" alt="Turn Off Screen — Dual Display-Off Modes & Live 1-Click System Tray Controller" width="100%" />
</div>

---

## 📥 1-Click Official Installers

| Operating System | Official Download Package | Quick Installation Notes |
| :--- | :--- | :--- |
| **💻 Windows 10 / 11 (x64)** | [**`TurnOffScreen-Setup-Windows-x64.exe`**](https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-Setup-Windows-x64.exe) | **Standalone 1-Click GUI Setup** — *Zero Python required!* Installs System Tray Guard, `Ctrl+Alt+O/K/S` global hotkeys, Desktop/Start Menu shortcuts & Auto-Start. |
| **🍎 macOS (M1–M4 & Intel)** | [**`TurnOffScreen-macOS-Installer.zip`**](https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-macOS-Installer.zip) | Extract and double-click **`Install-TurnOffScreen-macOS.command`** (installs **`Turn Off Screen.app`**, `caffeinate` 24/7 guard & `LaunchAgents` login auto-start). |
| **🐧 Linux (Ubuntu / Mint / Debian)** | [**`turn-off-screen_2.0.0_all.deb`**](https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/turn-off-screen_2.0.0_all.deb) | Native Debian package: `sudo dpkg -i turn-off-screen_2.0.0_all.deb && turn-off-screen-setup`. |
| **🐧 Linux (Universal Any Distro)** | [**`TurnOffScreen-Linux-Installer.run`**](https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-Linux-Installer.run) | Self-extracting installer for Fedora / Arch / Mint / Ubuntu: `chmod +x TurnOffScreen-Linux-Installer.run && ./TurnOffScreen-Linux-Installer.run`. |

---

## ✨ Key Features

### 1. Dual Display-Off Modes (`Soft-Off` vs. `Hard-Off`)
- **🌙 Soft Screen Off (`soft-off` · `Ctrl + Alt + O`):**
  - Powers down the monitor via asynchronous `WM_SYSCOMMAND / SC_MONITORPOWER` (Windows), X11 DPMS `xset dpms force off` (Linux), or `pmset displaysleepnow` (macOS) after a 1-second grace delay.
  - **Wake-up behavior:** Instantly wakes when moving the mouse, touching the trackpad, or pressing any key.
- **🔒 Hard Screen Lock / Overnight Server Mode (`hard-off` · `Ctrl + Alt + K`):**
  - **On Windows:** Installs low-level Win32 input hooks (`WH_MOUSE_LL` + `WH_KEYBOARD_LL`) that swallow physical mouse/touchpad bumps, optical sensor jitter, and clicks while continuously enforcing `SC_MONITORPOWER = 2`.
  - **On Linux:** Sets hardware display backlight (`intel_backlight`) directly to `0` via Polkit `csd-backlight-helper` (zero `sudo` prompts) + DPMS power-off, and disables physical slave pointers via `xinput`.
  - **On macOS:** Continuously enforces `pmset displaysleepnow` while holding `caffeinate -i -s` so CPU and network never suspend.
  - **🤖 Bot & Automation Friendly:** Preserves the full desktop resolution framebuffer and explicitly lets synthetic automation events (`LLMHF_INJECTED` on Windows / `Virtual core XTEST pointer` on Linux) pass through unimpeded while the physical screen remains pitch-black!
  - **Wake-up behavior:** Tap **any physical key** on the keyboard (e.g. `Space` or `Shift`) to immediately unlock mouse pointers and wake the display. The wake keystroke is safely consumed so it never clicks active windows.

### 2. 24/7 Keep-Awake, Clamshell Lid-Close Guard & Auto-Start (`watchdog`)
- **Windows:** Asserts `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_AWAYMODE_REQUIRED)` to defeat Windows Modern Standby, sets `powercfg` (`LIDACTION = Do Nothing`), and includes a 1-click **Launch at Windows Startup** toggle in the System Tray (`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`).
- **Linux:** Runs as a persistent `systemd --user` service holding `systemd-inhibit --what=idle:sleep:handle-lid-switch` and configures Cinnamon Power Management (`lid-close-ac-action = 'nothing'`).
- **macOS:** Runs a persistent `LaunchAgents` daemon maintaining `caffeinate -i -s` across sleep and lid cycles.

### 3. Self-Healing Wi-Fi & Network Watchdog
- Checks live routing (`1.1.1.1` / `8.8.8.8`) every 30 seconds (and immediately upon OS resume events). Automatically reconnects saved Wi-Fi profiles on Windows (`netsh wlan`), Linux (`nmcli`), and macOS (`networksetup`), and auto-restarts monitored `systemd --user` services on Linux.

### 4. Native System Tray, Global Hotkeys & Bilingual UI (`EN` / `VI`)
- **Native System Tray Controller:** Crisp 32-bit procedural emerald/amber shield icon with Windows Explorer restart recovery (`TaskbarCreated`), `<5ms` zero-PowerShell notifications, and instant **English (`EN`) ↔ Vietnamese (`VI`)** switching (**English by default**).
- **Global Keyboard Shortcuts (Windows & Linux):**
  - `Ctrl + Alt + O` — **Soft Screen Off** *(move mouse or press any key to wake)*
  - `Ctrl + Alt + K` — **Hard Screen Lock / Toggle Unlock** *(mouse ignored; press any key to wake)*
  - `Ctrl + Alt + S` — **Check Status** *(instant desktop notification with network & power guard health)*

---

## ⚡ Why Turn Off Screen? (Comparison)

| Capability | "Black Screen" Web / Electron Apps | OS Default Sleep / Lid-Close | **🛡️ Turn Off Screen** |
| :--- | :---: | :---: | :---: |
| **Close Laptop Lid & Keep Running 24/7** | ❌ Suspends OS when lid closes | ❌ Suspends CPU & kills network | ✅ **100% Awake When Lid Closed** |
| **Physical Display Power** | ❌ Backlight stays ON (burns power & OLED) | ✅ 0W Hardware Off | ✅ **0W True Hardware Off** |
| **24/7 Background Servers & Tunnels** | ✅ Running (only while lid open) | ❌ Suspended / Disconnected | ✅ **100% Active 24/7** |
| **Accidental Mouse Vibration at Night** | ❌ Wakes / Moves cursor | ❌ Blinds room at 3:00 AM | ✅ **100% Ignored in `Hard-Off`** |
| **GUI Browser / Desktop Automation Bots** | ❌ Blocked by black overlay window | ❌ Session frozen | ✅ **100% Unobstructed** |
| **Idle RAM / CPU Footprint** | ❌ `180 – 350 MB` RAM · `1–3%` CPU | `0 MB` | ✅ **`~8 – 14 MB` RAM · `0.00%` CPU** |

---

## 💻 Command-Line Usage (Source or Installed Binary)

You can also run Turn Off Screen directly from Python 3.8+ (`zero pip packages required`) or automate it via CLI, SSH, Task Scheduler, or Stream Deck:

```bash
# 1. Soft screen off (wake on mouse movement or key press)
python kem_screen_guard.py soft-off

# 2. Hard screen lock / toggle unlock (ignore physical mouse; wake on any physical key press)
python kem_screen_guard.py hard-off

# 3. Force wake screen and unlock mouse/touchpad immediately (great over SSH / Remote Desktop!)
python kem_screen_guard.py wake

# 4. Check service, Wi-Fi/network, auto-start & power protection status
python kem_screen_guard.py status

# 5. Start 24/7 System Tray Guard & Global Hotkeys (Ctrl+Alt+O / K / S)
pythonw kem_screen_guard.py watchdog

# 6. Switch UI language ('en' = English default, 'vi' = Vietnamese)
python kem_screen_guard.py lang en
python kem_screen_guard.py lang vi

# 7. Enable or disable automatic launch at OS login (Windows & macOS)
python kem_screen_guard.py startup on
python kem_screen_guard.py startup off
```

---

## 📚 Full Documentation & Architecture

- 📄 **[Product & Technical Whitepaper (`info/Introduce_TurnOffScreen.md`)](./info/Introduce_TurnOffScreen.md)** — 10-chapter architectural deep dive into Win32 `WH_MOUSE_LL`/`WH_KEYBOARD_LL` hooks, X11 Polkit/DPMS, macOS `caffeinate`/`pmset`, benchmarks, and roadmap.
- 📖 **[Complete Step-by-Step User Guide (`docs/USER_GUIDE.md`)](./docs/USER_GUIDE.md)** — Detailed setup walkthroughs for Windows, macOS (including 3-way Apple Gatekeeper unlock), and Linux, plus troubleshooting & uninstallation.

---

## ☕ Donate / Buy the Author a Coffee (PayPal & VietQR)

**Turn Off Screen** is crafted with passion as **100% free and open-source software (MIT License)** by **Duong Birken**. If this utility protects your display, saves electricity, and keeps your 24/7 laptop server running peacefully overnight, please consider supporting future open-source development via **PayPal** (Global USD) or **VietQR** (Vietnam):

<div align="center">
  <p>
    <a href="https://www.paypal.com/ncp/payment/8LQLMDKZAMULA"><img src="https://img.shields.io/badge/Donate_via_PayPal-PayPal_%C2%B7_Apple_Pay_%C2%B7_Card-003087?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate via PayPal" /></a>
    &nbsp;&nbsp;
    <a href="https://duongbirken.deta.vn"><img src="https://img.shields.io/badge/Author_Website-duongbirken.deta.vn-10b981?style=for-the-badge&logo=google-chrome&logoColor=white" alt="Official Website" /></a>
  </p>
  <a href="https://www.paypal.com/ncp/payment/8LQLMDKZAMULA">
    <img src="./docs/media/donate_dual_qr_card.png" alt="Donate via PayPal (Global USD) or VietQR MBBank (Vietnam) — Support Duong Birken" width="100%" />
  </a>
</div>

| Channel | Official Payment / Donation Details |
| :--- | :--- |
| **🌎 Global PayPal (USD)** | 👉 **[Donate via PayPal · Apple Pay · Visa / Mastercard](https://www.paypal.com/ncp/payment/8LQLMDKZAMULA)** (`https://www.paypal.com/ncp/payment/8LQLMDKZAMULA`) |
| **🇻🇳 Vietnam Bank (VietQR)** | **Bank:** `MBBank` · **Account No:** `537888686` · **Holder:** `LE THAI BINH DUONG` · **Memo:** `COFFEE TURNOFFSCREEN` |
| **🌐 Author & Support** | **Duong Birken** — [**https://duongbirken.deta.vn**](https://duongbirken.deta.vn) · WhatsApp: [**+84 931 159 428**](https://wa.me/84931159428) |

---

<div align="center">
  <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest">
    <img src="./docs/media/turn_off_screen_cta_banner.png" alt="Download Installers, Star on GitHub & Visit Duong Birken" width="100%" />
  </a>
</div>

## 📄 License
Released under the [MIT License](LICENSE). Copyright © **Duong Birken** ([duongbirken.deta.vn](https://duongbirken.deta.vn)).
