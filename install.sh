#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
SCRIPT_PATH="$APP_DIR/kem_screen_guard.py"
DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
APPS_DIR="$HOME/.local/share/applications"
SYSTEMD_USER_DIR="$HOME/.config/systemd/user"

chmod +x "$SCRIPT_PATH"
mkdir -p "$DESKTOP_DIR" "$APPS_DIR" "$SYSTEMD_USER_DIR"

# 1. Create systemd user service for 24/7 Keep-Awake, Lid-Close Guard, Watchdog & Taskbar Tray Icon
cat > "$SYSTEMD_USER_DIR/kem-screen-guard.service" <<EOF
[Unit]
Description=Turn Off Screen — 24/7 Keep-Awake, Lid-Close Guard, Watchdog & Taskbar Tray Icon
After=graphical-session.target

[Service]
Type=simple
Environment=DISPLAY=:0
Environment=XAUTHORITY=%h/.Xauthority
Environment=DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/%U/bus
ExecStart=/usr/bin/systemd-inhibit --what=idle:sleep:handle-lid-switch --who="Turn-Off-Screen-Guard" --why="Keep laptop awake 24/7 when screen is off or lid is closed" /usr/bin/python3 $SCRIPT_PATH watchdog
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload
systemctl --user enable --now kem-screen-guard.service

# 2. Create 3 1-Click Desktop Shortcuts (Default: English)
cat > "$DESKTOP_DIR/kem-screen-soft-off.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Turn Off Screen (Soft Mode)
Name[vi]=Tắt Màn Hình (Chạm Chuột Sáng)
Comment=Turn off display immediately while keeping laptop running (move mouse or press key to wake)
Exec=/usr/bin/python3 $SCRIPT_PATH soft-off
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
Exec=/usr/bin/python3 $SCRIPT_PATH hard-off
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
Exec=/usr/bin/python3 $SCRIPT_PATH status
Icon=security-high
Terminal=false
Categories=Utility;System;
StartupNotify=false
EOF

for f in "$DESKTOP_DIR"/kem-screen-*.desktop; do
    chmod +x "$f"
    cp "$f" "$APPS_DIR/"
    gio set "$f" metadata::trusted true 2>/dev/null || true
done

# 3. Configure Global Keyboard Shortcuts on Linux Mint Cinnamon
BASE_PATH="/org/cinnamon/desktop/keybindings/custom-keybindings"
SCHEMA="org.cinnamon.desktop.keybindings.custom-keybinding"

gsettings set org.cinnamon.desktop.keybindings custom-list "['custom_kem_soft', 'custom_kem_hard', 'custom_kem_status']"

# Ctrl + Alt + O -> Soft Screen Off (DPMS)
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_soft/" name "'Turn Off Screen: Soft Mode'"
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_soft/" command "'/usr/bin/python3 $SCRIPT_PATH soft-off'"
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_soft/" binding "['<Control><Alt>o']"

# Ctrl + Alt + K -> Hard Screen Off (Press Key to Wake)
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_hard/" name "'Turn Off Screen: Hard Lock Mode'"
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_hard/" command "'/usr/bin/python3 $SCRIPT_PATH hard-off'"
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_hard/" binding "['<Control><Alt>k']"

# Ctrl + Alt + S -> Check Status
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_status/" name "'Turn Off Screen: Check Status'"
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_status/" command "'/usr/bin/python3 $SCRIPT_PATH status'"
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_status/" binding "['<Control><Alt>s']"

# 4. Pin 1-Click Launchers to Cinnamon Taskbar
GWL_JSON="$HOME/.config/cinnamon/spices/grouped-window-list@cinnamon.org/2.json"
if [ -f "$GWL_JSON" ]; then
    python3 - "$GWL_JSON" <<'PYEOF'
import json, sys
p = sys.argv[1]
try:
    data = json.load(open(p, "r", encoding="utf-8"))
    pinned = data.get("pinned-apps", {}).get("value", [])
    for app in ["kem-screen-soft-off.desktop", "kem-screen-hard-off.desktop"]:
        if app not in pinned:
            pinned.append(app)
    data["pinned-apps"]["value"] = pinned
    json.dump(data, open(p, "w", encoding="utf-8"), indent=4, ensure_ascii=False)
except Exception:
    pass
PYEOF
fi

echo "✅ Successfully installed Turn Off Screen & 24/7 Server Guard (Default Language: English)!"
