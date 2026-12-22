# 🦀 Turn Off Screen v3.0.0 — 100% Pure Rust Edition (`354 KB` · `~1.8 MB RAM` · Smart Power Timers)

<div align="center">
  <img src="https://raw.githubusercontent.com/duongbirken2510/turn-off-screen/main/docs/media/turn_off_screen_brand_banner.png" alt="Turn Off Screen v3.0 Pure Rust Banner" width="100%" />
</div>

## 📥 1-Click Official Native Installers (Zero Runtime Dependencies)

- 💻 **Windows 10 / 11 (x64 Native 1-Click Setup — `354 KB`):**  
  👉 **[`TurnOffScreen-Setup-Windows-x64.exe`](https://github.com/duongbirken2510/turn-off-screen/releases/download/v3.0.0/TurnOffScreen-Setup-Windows-x64.exe)**
- 💻 **Windows 10 / 11 (x64 Single-File Portable — `354 KB`):**  
  👉 **[`TurnOffScreen-Portable-Windows-x64.exe`](https://github.com/duongbirken2510/turn-off-screen/releases/download/v3.0.0/TurnOffScreen-Portable-Windows-x64.exe)**
- 🍎 **macOS Universal2 (Apple Silicon M1–M4 + Intel `lipo` Native `.APP` Bundle):**  
  👉 **[`TurnOffScreen-macOS-Universal.zip`](https://github.com/duongbirken2510/turn-off-screen/releases/download/v3.0.0/TurnOffScreen-macOS-Universal.zip)**
- 🐧 **Linux — Debian / Ubuntu / Linux Mint / Pop!_OS (`amd64` Native `.deb`):**  
  👉 **[`turn-off-screen_3.0.0_amd64.deb`](https://github.com/duongbirken2510/turn-off-screen/releases/download/v3.0.0/turn-off-screen_3.0.0_amd64.deb)**
- 🐧 **Linux — Universal Self-Extracting Native Binary (`.run`):**  
  👉 **[`TurnOffScreen-Linux-x64.run`](https://github.com/duongbirken2510/turn-off-screen/releases/download/v3.0.0/TurnOffScreen-Linux-x64.run)**

---

## ✨ Highlights in v3.0.0 (Pure Rust Rewrite)

1. **🦀 Re-Engineered from Scratch in 100% Pure Rust (`src/`):**
   - **20.5× Smaller Binary:** Shrunk from `7.26 MB` (PyInstaller) down to **`354 KB`** single native executable with all 4 multi-size `.ico` icons embedded in-binary (`0` external DLLs, `0` `%TEMP%\_MEI` extraction, `0` Antivirus false-positives).
   - **7× Lower Memory & 21× Faster Response:** Consumes just **`~1.8 MB` Private RAM** (`0.00%` idle CPU) and engages `WH_MOUSE_LL` / `WH_KEYBOARD_LL` in-process within **`< 8 ms`**.
2. **⏱️ New Smart Sleep / Shutdown Timers (`30m · 1h · 2h · 4h`) + 60s Safety Warning:**
   - Dedicated `⏱️ Screen Off + Power Timer` submenu in the System Tray (plus `turn-off-screen timer sleep|shutdown <min>` CLI) powers down the screen immediately and schedules a clean OS Sleep or Shutdown, waking the display **60 seconds prior** with a 1-click cancel alert.
3. **🛡️ New Auto Night-Lock Schedule (`Quiet Hours 23:30 – 06:30`):**
   - Optional 1-click schedule automatically locks out overnight mouse vibrations at `23:30` while keeping 24/7 servers awake, and restores mouse pointers at `06:30`.
4. **💻 Enhanced 24/7 Clamshell Lid-Close Mode Across Windows, macOS & Linux:**
   - Close your laptop lid completely while keeping background servers, tunnels, and bots running 24/7.

---

## ☕ Support Open-Source / Buy Duong Birken a Coffee (PayPal & VietQR)

<div align="center">
  <p>
    <a href="https://www.paypal.com/ncp/payment/8LQLMDKZAMULA"><img src="https://img.shields.io/badge/Donate_via_PayPal-PayPal_%C2%B7_Apple_Pay_%C2%B7_Card-003087?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate via PayPal" /></a>
  </p>
  <a href="https://www.paypal.com/ncp/payment/8LQLMDKZAMULA">
    <img src="https://raw.githubusercontent.com/duongbirken2510/turn-off-screen/main/docs/media/donate_dual_qr_card.png" alt="Buy Duong Birken a Coffee — PayPal & VietQR Donate Card" width="100%" />
  </a>
</div>

- **Author:** **Duong Birken** — [https://duongbirken.deta.vn](https://duongbirken.deta.vn)
- **🌎 Global PayPal (USD):** [https://www.paypal.com/ncp/payment/8LQLMDKZAMULA](https://www.paypal.com/ncp/payment/8LQLMDKZAMULA)
- **🇻🇳 Vietnam Bank (VietQR):** `MBBank` · Account: `537888686` · Holder: `LE THAI BINH DUONG` · Memo: `COFFEE TURNOFFSCREEN`
