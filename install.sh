#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
APPS_DIR="$HOME/.local/share/applications"
BIN_DIR="$HOME/.local/bin"
SYSTEMD_USER_DIR="$HOME/.config/systemd/user"

mkdir -p "$DESKTOP_DIR" "$APPS_DIR" "$BIN_DIR" "$SYSTEMD_USER_DIR"

# Resolve or build native Rust binary
if [ -x "/usr/bin/turn-off-screen" ]; then
    BIN_PATH="/usr/bin/turn-off-screen"
elif [ -x "$APP_DIR/turn-off-screen" ]; then
    cp -f "$APP_DIR/turn-off-screen" "$BIN_DIR/turn-off-screen"
    chmod +x "$BIN_DIR/turn-off-screen"
    BIN_PATH="$BIN_DIR/turn-off-screen"
elif [ -f "$APP_DIR/Cargo.toml" ] && command -v cargo >/dev/null 2>&1; then
    echo "🦀 Compiling Turn Off Screen (Pure Rust Release)..."
    (cd "$APP_DIR" && cargo build --release)
    cp -f "$APP_DIR/target/release/turn-off-screen" "$BIN_DIR/turn-off-screen"
    chmod +x "$BIN_DIR/turn-off-screen"
    BIN_PATH="$BIN_DIR/turn-off-screen"
else
    echo "❌ Could not find prebuilt turn-off-screen binary or cargo toolchain."
    exit 1
fi

# 1. Create systemd user service for 24/7 Keep-Awake, Lid-Close Guard & Smart Timers
cat > "$SYSTEMD_USER_DIR/kem-screen-guard.service" <<EOF
[Unit]
Description=Turn Off Screen v3.0 (Pure Rust) — 24/7 Clamshell Keep-Awake, Watchdog & Smart Timers
After=graphical-session.target

[Service]
Type=simple
Environment=DISPLAY=:0
Environment=XAUTHORITY=%h/.Xauthority
Environment=DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/%U/bus
ExecStart=/usr/bin/systemd-inhibit --what=idle:sleep:handle-lid-switch --who="Turn-Off-Screen-Rust" --why="Keep laptop awake 24/7 when screen is off or lid is closed" $BIN_PATH watchdog
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload || true
systemctl --user enable --now kem-screen-guard.service || true

# 2. Create 1-Click Desktop & App Menu Shortcuts
cat > "$DESKTOP_DIR/kem-screen-soft-off.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Turn Off Screen (Soft Mode)
Name[vi]=Tắt Màn Hình (Chạm Chuột Sáng)
Comment=Turn off display immediately while keeping laptop running (move mouse or press key to wake)
Exec=$BIN_PATH soft-off
Icon=video-display
Terminal=false
Categories=Utility;System;
StartupNotify=false
EOF

cat > "$DESKTOP_DIR/kem-screen-hard-off.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Hard Screen Lock (Press Key to Wake)
Name[vi]=Khóa Tắt Cứng Màn Hình (Bấm Phím Mới Sáng)
Comment=Turn off hardware backlight + lock mouse to prevent accidental wake-ups at night
Exec=$BIN_PATH hard-off
Icon=changes-prevent
Terminal=false
Categories=Utility;System;
StartupNotify=false
EOF

cat > "$DESKTOP_DIR/kem-screen-status.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Server & Power Guard Status
Name[vi]=Trạng Thái Hệ Thống & Chống Ngủ
Comment=Check background services, Wi-Fi status, and lid-close protection
Exec=$BIN_PATH status
Icon=security-high
Terminal=false
Categories=Utility;System;
StartupNotify=false
EOF

for f in "$DESKTOP_DIR"/kem-screen-*.desktop; do
    chmod +x "$f"
    cp -f "$f" "$APPS_DIR/"
    gio set "$f" metadata::trusted true 2>/dev/null || true
done

# 3. Configure Global Keyboard Shortcuts on Linux Mint Cinnamon (if gsettings present)
if command -v gsettings >/dev/null 2>&1; then
    BASE_PATH="/org/cinnamon/desktop/keybindings/custom-keybindings"
    SCHEMA="org.cinnamon.desktop.keybindings.custom-keybinding"

    gsettings set org.cinnamon.desktop.keybindings custom-list "['custom_kem_soft', 'custom_kem_hard', 'custom_kem_status']" 2>/dev/null || true

    gsettings set "$SCHEMA:$BASE_PATH/custom_kem_soft/" name "'Turn Off Screen: Soft Mode'" 2>/dev/null || true
    gsettings set "$SCHEMA:$BASE_PATH/custom_kem_soft/" command "'$BIN_PATH soft-off'" 2>/dev/null || true
    gsettings set "$SCHEMA:$BASE_PATH/custom_kem_soft/" binding "['<Control><Alt>o']" 2>/dev/null || true

    gsettings set "$SCHEMA:$BASE_PATH/custom_kem_hard/" name "'Turn Off Screen: Hard Lock Mode'" 2>/dev/null || true
    gsettings set "$SCHEMA:$BASE_PATH/custom_kem_hard/" command "'$BIN_PATH hard-off'" 2>/dev/null || true
    gsettings set "$SCHEMA:$BASE_PATH/custom_kem_hard/" binding "['<Control><Alt>k']" 2>/dev/null || true

    gsettings set "$SCHEMA:$BASE_PATH/custom_kem_status/" name "'Turn Off Screen: Check Status'" 2>/dev/null || true
    gsettings set "$SCHEMA:$BASE_PATH/custom_kem_status/" command "'$BIN_PATH status'" 2>/dev/null || true
    gsettings set "$SCHEMA:$BASE_PATH/custom_kem_status/" binding "['<Control><Alt>s']" 2>/dev/null || true
fi

echo "✅ Installed Turn Off Screen v3.0 (Pure Rust Edition) -> $BIN_PATH"
