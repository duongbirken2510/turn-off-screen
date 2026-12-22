# 🛡️ PRODUCT & TECHNICAL WHITEPAPER: TURN OFF SCREEN

<div align="center">
  <img src="../docs/media/turn_off_screen_brand_banner.png" alt="Turn Off Screen — Cross-Platform Display Manager & 24/7 Server Guard" width="100%" />
  <br /><br />
  <p>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-Setup-Windows-x64.exe"><img src="https://img.shields.io/badge/Download_for_Windows-354_KB_Rust_Setup_.EXE-0078D4?style=for-the-badge&logo=windows&logoColor=white" alt="Download Windows Installer" /></a>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/TurnOffScreen-macOS-Universal.zip"><img src="https://img.shields.io/badge/Download_for_macOS-Universal2_.APP_.ZIP-111827?style=for-the-badge&logo=apple&logoColor=white" alt="Download macOS Installer" /></a>
    <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest/download/turn-off-screen_3.0.0_amd64.deb"><img src="https://img.shields.io/badge/Download_for_Linux-Native_.DEB_%26_.RUN-E95420?style=for-the-badge&logo=linux&logoColor=white" alt="Download Linux Installer" /></a>
  </p>
</div>

> **Tagline:** *"Close Your Laptop Lid Without Sleeping. Pitch-Black Display. 100% Pure Rust (`354 KB`)."*  
> **Supported Platforms:** Windows 10/11 (`354 KB` Native `.EXE`), Linux (`amd64` `.DEB` & `.RUN`), macOS Universal2 (`arm64` + `x86_64` `.APP` Bundle)  
> **License:** 100% Free & Open-Source (MIT License)  
> **Author & Official Website:** **Duong Birken** — [https://duongbirken.deta.vn](https://duongbirken.deta.vn)  
> **Repository & Releases:** [https://github.com/duongbirken2510/turn-off-screen](https://github.com/duongbirken2510/turn-off-screen)  
> **Step-by-Step User Manual:** [`../docs/USER_GUIDE.md`](../docs/USER_GUIDE.md)

---

## 📑 Quick Table of Contents
1. [What is Turn Off Screen?](#1-what-is-turn-off-screen)
2. [Core Capabilities & Feature Matrix](#2-core-capabilities--feature-matrix)
3. [Real-World Pain Points Solved](#3-real-world-pain-points-solved)
4. [A Day in the Life: Typical 24/7 Workflow](#4-a-day-in-the-life-typical-247-workflow)
5. [Deep-Dive Technical Architecture](#5-deep-dive-technical-architecture)
6. [Engineering Benchmarks vs. Traditional Approaches](#6-engineering-benchmarks-vs-traditional-approaches)
7. [Privacy, Security & Zero-Telemetry Guarantee](#7-privacy-security--zero-telemetry-guarantee)
8. [Visual Media & Donate / Support Open-Source](#8-visual-media--donate--support-open-source)
9. [System Requirements & Frequently Asked Questions (FAQ)](#9-system-requirements--frequently-asked-questions-faq)
10. [Product Roadmap & Author Contact](#10-product-roadmap--author-contact)

---

## 1. What is Turn Off Screen?

**Turn Off Screen** is a lightweight, zero-dependency cross-platform display power manager and 24/7 server guard built specifically for laptops and workstations running continuous background workloads — including self-hosted AI agents, Cloudflare tunnels, web servers, rendering pipelines, automated trading/browser bots, and media servers.

### Core Design Philosophy
- **True Hardware Display Off, Not a Fake Black Wallpaper:** Unlike basic "black screen" websites that leave OLED/IPS backlights burning power and heat all night, Turn Off Screen commands the operating system's native display power subsystem (`SC_MONITORPOWER` on Windows, `DPMS + 0% Polkit Hardware Backlight` on Linux, and `pmset displaysleepnow` on macOS) to shut off panel illumination completely.
- **Night-Proof Physical Mouse Isolation (`Hard-Off`):** A tiny desk vibration or optical mouse jitter at 3:00 AM normally wakes a sleeping monitor and lights up the entire room. Turn Off Screen's signature **Hard Screen Lock** swallows physical mouse/touchpad input while preserving synthetic automation events and unlocks instantaneously when **any physical keyboard key** is pressed.
- **Unstoppable 24/7 Clamshell & Network Continuity:** Prevents OS idle sleep, allows running with the laptop lid closed, and automatically heals dropped Wi-Fi connections every 30 seconds.

---

## 2. Core Capabilities & Feature Matrix

| Feature Pillar | End-User Experience & Technical Value |
| :--- | :--- |
| **1. Soft Screen Off (`Ctrl+Alt+O`)** | • Powers down the physical display after a 1-second grace delay so releasing your mouse/hotkey never causes an immediate re-wake.<br>• Wakes instantaneously when you move the mouse, touch the trackpad, or press any key. |
| **2. Hard Screen Lock (`Ctrl+Alt+K`)** | • **Night Lock Mode:** Ignores all physical mouse movements, clicks, scroll wheels, and desk vibrations.<br>• **Bot-Friendly Framebuffer:** Preserves the full desktop resolution and lets synthetic automation input (`LLMHF_INJECTED` / `XTEST`) continue running unimpeded.<br>• **1-Key Instant Wake:** Pressing any physical key on the keyboard immediately restores mouse/touchpad control and wakes the monitor. |
| **3. 24/7 Keep-Awake & Clamshell Lid Guard** | • Prevents OS idle standby (`SetThreadExecutionState` + `powercfg LIDACTION 0` on Windows; `systemd-inhibit` + `gsettings` on Linux; `caffeinate -i -s` on macOS).<br>• Close your laptop lid or turn off the panel without dropping SSH sessions, Docker containers, or live tunnels. |
| **4. Self-Healing Wi-Fi & Service Watchdog** | • Checks live network routing (`1.1.1.1` / `8.8.8.8`) every 30 seconds and upon OS power resume.<br>• Automatically reconnects dropped Wi-Fi profiles (`netsh wlan` on Windows, `nmcli` on Linux, `networksetup` on macOS) and restarts crashed `systemd --user` services. |
| **5. Native System Tray, Global Hotkeys & Bilingual UI** | • Crisp 32-bit shield indicator in the System Tray with Explorer-restart recovery (`TaskbarCreated`).<br>• Global shortcuts (`Ctrl+Alt+O`, `Ctrl+Alt+K`, `Ctrl+Alt+S`), 1-click **Launch at Startup** toggle, and instant **English (`EN`) ↔ Vietnamese (`VI`)** switching. |

---

## 3. Real-World Pain Points Solved

1. **The "3:00 AM Blinding Monitor Wake-Up" Problem:**
   - *Pain Point:* High-DPI optical mice wake the monitor whenever a fan vibrates, a pet walks past the desk, or a truck passes outside.
   - *Turn Off Screen Solution:* `Hard Screen Lock` (`Ctrl+Alt+K`) hooks physical pointer events at the OS level and keeps the display powered off until a real physical keyboard key is pressed.
2. **The "Closed Lid Killed My Server / AI Agent" Problem:**
   - *Pain Point:* Closing a laptop lid or letting the display time out triggers Windows Modern Standby or Linux suspend, disconnecting Cloudflare tunnels, WebSockets, and long-running downloads.
   - *Turn Off Screen Solution:* Separates **Display Power** from **System Execution State** — the screen stays pitch-black and cool while CPU, GPU, and Wi-Fi stay 100% awake 24/7.
3. **The "Headless Browser Automation Breaks When Locked" Problem:**
   - *Pain Point:* Locking the OS lock screen (`Win+L`) freezes or minimizes GUI automation windows and invalidates desktop capture buffers.
   - *Turn Off Screen Solution:* Powers off only the physical monitor panel without locking the desktop session or shrinking the framebuffer, while explicitly allowing injected automation events to pass through.

---

## 4. A Day in the Life: Typical 24/7 Workflow

| Time / Stage | User Situation | How Turn Off Screen Responds |
| :--- | :--- | :--- |
| **09:00 AM — Boot** | You turn on your laptop and sign in. | The 24/7 System Tray Guard starts silently in the background (`0.00%` idle CPU), registers `Ctrl+Alt+O/K/S`, and asserts keep-awake & lid-close protection. |
| **02:30 PM — Quick Coffee Break** | You step away from your desk for 20 minutes while a build runs. | Press **`Ctrl + Alt + O`** (`Soft Screen Off`). Display powers down in 1 second; nudging the mouse when you return wakes it immediately. |
| **11:30 PM — Overnight AI & Tunnel Run** | You leave a local server, tunnel, and browser automation running in your bedroom overnight. | Press **`Ctrl + Alt + K`** (`Hard Screen Lock`). The screen goes pitch-black, physical mouse bumps are ignored all night, and automated bots continue working smoothly. |
| **03:45 AM — Router Reboot** | Your ISP router restarts briefly overnight, dropping Wi-Fi. | The 30-second Watchdog detects the route drop and automatically reconnects your saved Wi-Fi profile without human intervention. |
| **07:00 AM — Morning Wake** | You tap the **`Space`** key on your keyboard. | Thewake keystroke is cleanly consumed (without clicking random buttons), mouse control is restored, and your screen lights right up. |

---

## 5. Deep-Dive Technical Architecture (`v3.0 — 100% Pure Rust`)

Turn Off Screen v3.0 is engineered in **100% Pure Rust** (`opt-level = "z"`, `lto = true`, `strip = true`, `panic = "abort"`), producing a **`354 KB`** single native binary consuming **`~1.8 MB` Private RAM** and **`0.00%` idle CPU**:

- **Zero-Crate Config & Bilingual Engine (`src/config.rs`, `src/i18n.rs`, `src/main.rs`):**
  - Custom zero-dependency JSON parser/serializer managing `~/.config/turn-off-screen/settings.json` (`language`, `quiet_hours_enabled`, `quiet_start`, `quiet_end`, `linux_wifi_ssid`, `linux_services`) without pulling heavy reflection crates.
- **Windows Native `windows-sys` Subsystem (`src/win.rs`):**
  - **Single-Process In-Memory Hooks (`engage_inproc_hard_lock()`):** Installs `WH_MOUSE_LL` and `WH_KEYBOARD_LL` directly inside the Tray Watchdog's Win32 message loop (`< 8 ms` activation). Physical mouse events (`!(flags & LLMHF_INJECTED)`) return `1` immediately and trigger a debounced `SendNotifyMessageW(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, 2)`.
  - **In-Binary Embedded Multi-Size Icons (`include_bytes!`):** Embeds all 4 32-bit `.ico` icons inside the `354 KB` executable alongside built-in 1-click self-installation (`install_to_system()`).
  - **Smart Power Countdown & Quiet Hours (`evaluate_timers_and_schedule()`):** Supports 1-click `Sleep` / `Shutdown` timers (`SetSuspendState` / `shutdown /s /t 0`) with a mandatory 60-second pre-action wake warning, plus automatic overnight `Hard Screen Lock` (`23:30–06:30`).
- **Linux Native Subsystem (`src/linux.rs` + `install.sh`):**
  - Zero C-header dependencies (`std` only); orchestrates `xset dpms force off`, Polkit `csd-backlight-helper`, `xinput` slave pointer isolation (preserving `XTEST` automation pointers), `nmcli` Wi-Fi healing, and scheduled `systemctl suspend|poweroff` timers.
- **macOS Universal2 Subsystem (`src/macos.rs` + `Turn Off Screen.app`):**
  - Compiled natively for both Apple Silicon (`aarch64-apple-darwin`) and Intel (`x86_64-apple-darwin`) via `lipo -create`, pairing `caffeinate -i -s` + `pmset displaysleepnow` + Clamshell `disablesleep` control + `LaunchAgents` login persistence.

---

## 6. Engineering Benchmarks vs. Traditional Approaches

| Benchmark Metric | Generic "Black Screen" Web/Electron Apps | OS Native Sleep / Lock Screen (`Win+L`) | **🦀 Turn Off Screen v3.0 (Pure Rust)** |
| :--- | :--- | :--- | :--- |
| **Close Laptop Lid & Run 24/7** | ❌ Suspends OS | ❌ Suspends CPU & kills servers | **✅ 100% Awake When Lid Closed** |
| **Binary / Installer Size** | `85 MB – 160 MB` | Built-in | **`354 KB` Single Native Binary** |
| **Idle Private RAM** | `150 MB – 380 MB` (Chromium runtime) | `0 MB` | **`~1.8 MB` Private RAM** |
| **Idle CPU / GPU Usage** | `1% – 4%` (compositor active) | `0%` (CPU suspended — servers die!) | **`0.00% CPU / 0% GPU`** |
| **Physical Backlight Power** | Still ON (glowing IPS backlight bleed) | OFF | **100% Hardware Power OFF** (`DPMS` / `SC_MONITORPOWER`) |
| **Accidental Mouse Bump Protection** | None | Wakes screen immediately | **100% Ignored in `Hard-Off` (`<8 ms`)** |
| **GUI Bot / Automation Compatibility** | Blocks screen with black overlay window | Freezes desktop session | **100% Compatible** (Framebuffer & injected input intact) |

---

## 7. Privacy, Security & Zero-Telemetry Guarantee

- **100% Local Execution:** Turn Off Screen runs entirely on your local machine. There are zero analytics SDKs, zero cloud accounts, zero telemetry pings, and zero keystroke logging.
- **Minimal Network Check:** The optional 30-second network watchdog performs only a lightweight TCP socket handshake check (`1.1.1.1:53` / `8.8.8.8:53`) to verify whether local Wi-Fi needs auto-reconnection — zero user data is ever transmitted.
- **No Administrator Lock-In:** Windows startup registration uses per-user `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, Linux uses `systemd --user`, and macOS uses `~/Library/LaunchAgents`, requiring zero kernel drivers.

---

## 8. Visual Media & Donate / Support Open-Source

<div align="center">
  <img src="../docs/media/feature_modes_showcase.png" alt="Turn Off Screen — Dual Display-Off Modes & Live 1-Click System Tray Controller" width="100%" />
</div>

<br />

**Turn Off Screen** is 100% free and open-source under the MIT License. If this utility saves your OLED/IPS display, keeps your home server running smoothly overnight, or helps you sleep in a dark room without 3:00 AM monitor wake-ups, consider buying **Duong Birken** a coffee via **PayPal** (Global USD) or **VietQR** (Vietnam)!

<div align="center">
  <p>
    <a href="https://www.paypal.com/ncp/payment/8LQLMDKZAMULA"><img src="https://img.shields.io/badge/Donate_via_PayPal-PayPal_%C2%B7_Apple_Pay_%C2%B7_Card-003087?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate via PayPal" /></a>
  </p>
  <a href="https://www.paypal.com/ncp/payment/8LQLMDKZAMULA">
    <img src="../docs/media/donate_dual_qr_card.png" alt="Donate via PayPal or VietQR — Buy Duong Birken a Coffee" width="100%" />
  </a>
</div>

| Donation Channel | Official Details |
| :--- | :--- |
| **🌎 Global PayPal (USD)** | 👉 **[Donate via PayPal · Apple Pay · Visa / Mastercard](https://www.paypal.com/ncp/payment/8LQLMDKZAMULA)** (`https://www.paypal.com/ncp/payment/8LQLMDKZAMULA`) |
| **🇻🇳 Vietnam Bank (VietQR)** | **Bank:** `MBBank` · **Account No:** `537888686` · **Holder:** `LE THAI BINH DUONG` · **Memo:** `COFFEE TURNOFFSCREEN` |
| **🌐 Direct Contact** | Website: [**duongbirken.deta.vn**](https://duongbirken.deta.vn) · WhatsApp: [**+84 931 159 428**](https://wa.me/84931159428) |

---

## 9. System Requirements & Frequently Asked Questions (FAQ)

### Minimum System Requirements
- **Windows:** Windows 10 or Windows 11 (64-bit). *No Python installation required when using `TurnOffScreen-Setup-Windows-x64.exe`!*
- **Linux:** Ubuntu 20.04+, Linux Mint 20/21/22 (Cinnamon / X11), Debian 11+, Pop!_OS, Fedora, or Arch with `python3` and X11 (`xset`, `xinput`).
- **macOS:** macOS 12 Monterey or newer (Apple Silicon M1/M2/M3/M4 & Intel Macs).

### Frequently Asked Questions (FAQ)
- **Q: How do I wake the screen if I activated `Hard Screen Lock` (`Ctrl+Alt+K`)?**  
  **A:** Simply press **any physical key** on your keyboard (such as `Space`, `Shift`, or `Enter`). The non-modifier wake keystroke is safely swallowed so it won't accidentally click anything in your active window.
- **Q: Can I unlock `Hard Screen Lock` remotely via SSH or AnyDesk/RustDesk?**  
  **A:** Yes! Run `TurnOffScreen.exe wake` (Windows) or `turn-off-screen wake` (Linux/macOS), or send a keyboard key press.
- **Q: How do I switch the interface between English and Vietnamese?**  
  **A:** Right-click (or left-click) the System Tray shield icon and click **`🌐 Switch Language`**, or run `turn-off-screen lang en` / `turn-off-screen lang vi`.

---

## 10. Product Roadmap & Author Contact

### 🚀 Upcoming Roadmap
- Scheduled Night-Lock Quiet Hours (e.g., auto-engage `Hard-Off` daily at `23:30` and switch back to `Soft-Off` at `07:00`).
- Per-monitor selective dimming/blanking for multi-monitor desktop setups (DDC/CI hardware power control).
- Native Linux Wayland (`wlr-randr` / GNOME Mutter D-Bus) backend alongside X11.

<div align="center">
  <a href="https://github.com/duongbirken2510/turn-off-screen/releases/latest">
    <img src="../docs/media/turn_off_screen_cta_banner.png" alt="Download Turn Off Screen Installers, Star on GitHub & Visit Duong Birken" width="100%" />
  </a>
</div>

### 👨‍💻 Author & Official Links
- **Author:** **Duong Birken** (*Le Thai Binh Duong*)
- **Official Website:** [**https://duongbirken.deta.vn**](https://duongbirken.deta.vn)
- **GitHub Repository:** [**https://github.com/duongbirken2510/turn-off-screen**](https://github.com/duongbirken2510/turn-off-screen)
- **Support (WhatsApp / Zalo):** [**+84 931 159 428**](https://wa.me/84931159428) / [**0931.159.428**](https://zalo.me/0931159428)
