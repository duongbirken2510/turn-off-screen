# 🛡️ Turn Off Screen — Pure Rust Display Manager, 24/7 Clamshell Guard & Smart Power Timer

<div align="center">
  <img src="./docs/media/turn_off_screen_brand_banner.png" alt="Turn Off Screen — Close Lid Without Sleeping, Hard Mouse Lock & 24/7 Server Guard" width="100%" />
  <br /><br />
  <p>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-Setup-Windows-x64.exe"><img src="https://img.shields.io/badge/Windows_10%2F11-Download_Setup_.EXE_(354_KB)-0078D4?style=for-the-badge&logo=windows&logoColor=white" alt="Download Windows Installer" /></a>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-macOS-Universal.zip"><img src="https://img.shields.io/badge/macOS_(M1--M4_%26_Intel)-Universal2_.APP-111827?style=for-the-badge&logo=apple&logoColor=white" alt="Download macOS Universal" /></a>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/turn-off-screen_3.0.0_amd64.deb"><img src="https://img.shields.io/badge/Linux_(Ubuntu%2FMint%2FDebian)-Native_.DEB-E95420?style=for-the-badge&logo=ubuntu&logoColor=white" alt="Download Linux DEB" /></a>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-Linux-x64.run"><img src="https://img.shields.io/badge/Linux_(Universal)-Download_.RUN-FCC624?style=for-the-badge&logo=linux&logoColor=black" alt="Download Linux RUN" /></a>
  </p>
  <p>
    <img src="https://img.shields.io/badge/Built_With-100%25_Pure_Rust-DEA584?style=flat-square&logo=rust&logoColor=white" alt="100% Pure Rust" />
    <img src="https://img.shields.io/badge/Binary_Size-354_KB-10b981?style=flat-square" alt="354 KB Binary" />
    <img src="https://img.shields.io/badge/Private_RAM-~1.8_MB-3b82f6?style=flat-square" alt="1.8 MB RAM" />
    <img src="https://img.shields.io/badge/Idle_CPU-0.00%25-06b6d4?style=flat-square" alt="0% Idle CPU" />
    <img src="https://img.shields.io/badge/License-MIT_Open_Source-f59e0b?style=flat-square" alt="MIT License" />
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

## 🌟 Overview (`v3.0 — 100% Pure Rust Edition 🦀`)

**Turn Off Screen** is an ultra-lightweight (**`354 KB`** single native binary, **`~1.8 MB` RAM**, **`0.00%` idle CPU**) cross-platform display power manager, **clamshell lid-close guard**, and **smart power timer** engineered in **100% Pure Rust** for **Windows 10/11**, **macOS (Apple Silicon & Intel Universal2)**, and **Linux (X11 / Cinnamon / Ubuntu / Debian)**.

- 💻 **Close Your Laptop Lid Without Sleeping (24/7 Clamshell Server Mode):** Close the physical laptop lid completely to save desk space and eliminate room glare — your Web servers, SSH sessions, Cloudflare tunnels, downloads, and AI agents stay 100% active 24/7.
- 🔒 **Pitch-Black Hardware Display Off + Physical Mouse Lock (`<8 ms` response):** Shuts off physical panel power (`0W`) while swallowing accidental mouse bumps and optical sensor vibrations overnight until you tap any keyboard key.
- ⏱️ **Smart Sleep / Shutdown Timers & Auto Night-Lock (`23:30–06:30`):** Turn off the screen right now and schedule an automatic Sleep or Shutdown in `30m / 1h / 2h / 4h` (with a 60-second safety wake warning), or automate overnight Hard Screen Lock during quiet hours.

<div align="center">
  <img src="./docs/media/feature_modes_showcase.png" alt="Turn Off Screen — Dual Display-Off Modes & Live 1-Click System Tray Controller" width="100%" />
</div>

---

## 📥 1-Click Official Native Installers (Zero Runtime Dependencies)

| Operating System | Official Native Package | Quick Installation Notes |
| :--- | :--- | :--- |
| **💻 Windows 10 / 11 (x64 Setup)** | [**`TurnOffScreen-Setup-Windows-x64.exe`**](https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-Setup-Windows-x64.exe) | **`354 KB` Native Rust 1-Click Setup** — Installs Tray Guard, `Ctrl+Alt+O/K/S` hotkeys, Desktop/Start Menu shortcuts, Lid-Close Guard & Auto-Start. |
| **💻 Windows 10 / 11 (Portable)** | [**`TurnOffScreen-Portable-Windows-x64.exe`**](https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-Portable-Windows-x64.exe) | **`354 KB` Single-File Portable Binary** — Run directly from USB or any folder; zero external DLLs or files required. |
| **🍎 macOS (M1–M4 & Intel)** | [**`TurnOffScreen-macOS-Universal.zip`**](https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-macOS-Universal.zip) | Native **Universal2 (`arm64` + `x86_64`)** `.app` bundle + 1-click **`Install-TurnOffScreen-macOS.command`**. |
| **🐧 Linux (Ubuntu / Mint / Debian)** | [**`turn-off-screen_3.0.0_amd64.deb`**](https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/turn-off-screen_3.0.0_amd64.deb) | Native `amd64` Debian package: `sudo dpkg -i turn-off-screen_3.0.0_amd64.deb && turn-off-screen-setup`. |
| **🐧 Linux (Universal Any Distro)** | [**`TurnOffScreen-Linux-x64.run`**](https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-Linux-x64.run) | Self-extracting native Rust binary installer: `chmod +x TurnOffScreen-Linux-x64.run && ./TurnOffScreen-Linux-x64.run`. |

---

## ✨ Key Features

### 1. Dual Display-Off Modes (`Soft-Off` vs. `Hard-Off`)
- **🌙 Soft Screen Off (`soft-off` · `Ctrl + Alt + O`):**
  - Powers down physical display hardware via asynchronous `WM_SYSCOMMAND / SC_MONITORPOWER` (Windows), X11 DPMS `xset dpms force off` (Linux), or `pmset displaysleepnow` (macOS) after a 1-second grace delay.
  - **Wake-up behavior:** Instantly wakes when moving the mouse, touching the trackpad, or pressing any key.
- **🔒 Hard Screen Lock / Overnight Server Mode (`hard-off` · `Ctrl + Alt + K`):**
  - **On Windows:** Single-process in-memory Win32 hooks (`WH_MOUSE_LL` + `WH_KEYBOARD_LL`) engage in `<8 ms`, swallowing physical mouse/touchpad vibrations and clicks while continuously enforcing `SC_MONITORPOWER = 2`.
  - **On Linux:** Sets hardware backlight (`intel_backlight`) directly to `0` via Polkit `csd-backlight-helper` + DPMS power-off, and disables physical slave pointers via `xinput`.
  - **On macOS:** Continuously enforces `pmset displaysleepnow` while holding `caffeinate -i -s`.
  - **🤖 Bot & Automation Friendly:** Preserves full desktop framebuffer resolution and lets synthetic automation events (`LLMHF_INJECTED` on Windows / `Virtual core XTEST pointer` on Linux) pass through unimpeded!
  - **Wake-up behavior:** Tap **any physical key** on the keyboard to immediately unlock mouse pointers and wake the display (non-modifier wake keystrokes are safely consumed).

### 2. 💻 Close Laptop Lid Without Sleeping (24/7 Clamshell Guard)
- **Windows:** Asserts `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_AWAYMODE_REQUIRED)`, configures `powercfg` (`LIDACTION = Do Nothing` on AC & Battery), and offers a 1-click **Launch at Startup** toggle (`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`).
- **Linux:** Persistent `systemd --user` daemon holding `systemd-inhibit --what=idle:sleep:handle-lid-switch` + Cinnamon `gsettings` lid-close protection.
- **macOS:** Persistent `LaunchAgents` daemon maintaining `caffeinate -i -s` plus 1-click **Clamshell Lid-Close No-Sleep** (`pmset -a disablesleep 1/0`) inside `Turn Off Screen.app`.

### 3. ⏱️ Smart Sleep / Shutdown Timers & Auto Night-Lock (`Quiet Hours`)
- **Screen Off Now + Power Timer (`30m · 1h · 2h · 4h`):** Falling asleep to music or waiting for a render/download to finish? One click in the `⏱️ Screen Off + Power Timer` submenu turns off your blinding monitor immediately and schedules a clean **Sleep** or **Shutdown** — complete with a **60-second pre-action wake & safety warning** so you never lose unsaved work!
- **Auto Night-Lock (`23:30 – 06:30` Quiet Hours):** Automatically engages `Hard Screen Lock` overnight so pets or desk vibrations never wake your monitor at 3:00 AM, and unlocks mouse pointers automatically in the morning.

### 4. Self-Healing Wi-Fi Watchdog & Bilingual Native Tray (`EN` / `VI`)
- **Non-Blocking Wi-Fi Recovery:** Background worker thread checks routing (`1.1.1.1` / `8.8.8.8`) every 30s and reconnects dropped Wi-Fi profiles (`netsh wlan` / `nmcli` / `networksetup`) without blocking the UI thread.
- **Global Hotkeys:** `Ctrl + Alt + O` (Soft Off) · `Ctrl + Alt + K` (Hard Lock / Unlock) · `Ctrl + Alt + S` (Status).
- **Multi-Language:** **English (`en`) by default**, with instant 1-click switching to **Vietnamese (`vi`)**.

---

## ⚡ Engineering Benchmarks (Why Pure Rust?)

| Metric | "Black Screen" Electron Apps | Python + PyInstaller Builds | OS Default Sleep / Lid-Close | **🦀 Turn Off Screen v3.0 (Rust)** |
| :--- | :---: | :---: | :---: | :---: |
| **Close Laptop Lid & Run 24/7** | ❌ Suspends OS | ✅ Yes | ❌ Kills servers & network | ✅ **100% Awake When Lid Closed** |
| **Physical Display Power** | ❌ Backlight stays ON | ✅ 0W Hardware Off | ✅ 0W Hardware Off | ✅ **0W True Hardware Off** |
| **Installer / Binary Size** | `85 – 160 MB` | `~7.3 MB` | Built-in | ✅ **`354 KB` Single Native Binary** |
| **24/7 Tray Private RAM** | `180 – 350 MB` | `~14 MB` | `0 MB` | ✅ **`~1.8 MB` Private RAM** |
| **Hook Activation Latency** | N/A | `~170 ms` (`_MEI` unpack) | N/A | ✅ **`< 8 ms` Instant Native IPC** |
| **GUI Bot Compatibility** | ❌ Covered by black window | ✅ Compatible | ❌ Session frozen | ✅ **100% Unobstructed** |

---

## 💻 CLI & Configuration (`~/.config/turn-off-screen/settings.json`)

```bash
# 1. Dual screen-off modes & remote wake
turn-off-screen soft-off
turn-off-screen hard-off
turn-off-screen wake

# 2. Smart Power Countdown Timers (turns off screen now + sleeps/shuts down after N minutes)
turn-off-screen timer sleep 30
turn-off-screen timer shutdown 60
turn-off-screen timer cancel

# 3. Automatic Overnight Hard-Lock Schedule (default 23:30 -> 06:30 in settings.json)
turn-off-screen quiet-hours on
turn-off-screen quiet-hours off

# 4. Status, 24/7 Tray Watchdog, Bilingual UI & Login Auto-Start
turn-off-screen status
turn-off-screen watchdog
turn-off-screen lang en
turn-off-screen lang vi
turn-off-screen startup on
```

### Build from Source (Rust 1.75+)
```bash
git clone https://github.com/duongbirken2510/turn-off-screen.git
cd turn-off-screen
cargo build --release
```

---

## 📚 Full Documentation & Architecture

- 📄 **[Product & Technical Whitepaper (`info/Introduce_TurnOffScreen.md`)](./info/Introduce_TurnOffScreen.md)** — 10-chapter architectural deep dive into Pure Rust Win32 `windows-sys` FFI, `WH_MOUSE_LL`/`WH_KEYBOARD_LL` hooks, X11 Polkit/DPMS, macOS Universal2 `caffeinate`/`pmset`, and benchmarks.
- 📖 **[Complete Step-by-Step User Guide (`docs/USER_GUIDE.md`)](./docs/USER_GUIDE.md)** — Detailed setup walkthroughs for Windows, macOS (3-way Apple Gatekeeper unlock), and Linux, plus timer workflows & FAQ.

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
