#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/home/duongbirken/Documents/Turm-0ff-screen"
SCRIPT_PATH="$APP_DIR/kem_screen_guard.py"
DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
APPS_DIR="$HOME/.local/share/applications"
SYSTEMD_USER_DIR="$HOME/.config/systemd/user"

chmod +x "$SCRIPT_PATH"
mkdir -p "$DESKTOP_DIR" "$APPS_DIR" "$SYSTEMD_USER_DIR"

# 1. Tạo systemd user service chạy ngầm chống Sleep + Gập nắp + Tự phục hồi kem-kiemtien + Icon Khay hệ thống
cat > "$SYSTEMD_USER_DIR/kem-screen-guard.service" <<EOF
[Unit]
Description=Kem-KiemTien Keep-Awake, Lid-Close Guard, Watchdog & Taskbar Tray Icon
After=graphical-session.target

[Service]
Type=simple
Environment=DISPLAY=:0
Environment=XAUTHORITY=%h/.Xauthority
Environment=DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/%U/bus
ExecStart=/usr/bin/systemd-inhibit --what=idle:sleep:handle-lid-switch --who="Kem-KiemTien-Guard" --why="Treo du an kem-kiemtien 24/7 khi tat man hinh hoac gap nap" /usr/bin/python3 $SCRIPT_PATH watchdog
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload
systemctl --user enable --now kem-screen-guard.service

# 2. Tạo 3 Icon 1-Click ngoài Desktop và trong Menu ứng dụng
cat > "$DESKTOP_DIR/kem-screen-soft-off.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Tắt Màn Hình (Chạm Chuột Sáng)
Comment=Tắt màn hình तुरंत, giữ kem-kiemtien chạy (di chuột hoặc bấm phím là sáng lại)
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
Name=Khóa Tắt Cứng Màn Hình (Bấm Phím Mới Sáng)
Comment=Tắt đèn nền phần cứng + khóa chuột chống rung làm sáng màn hình ban đêm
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
Name=Trạng Thái Kem-KiemTien & Chống Ngủ
Comment=Kiểm tra nhanh trạng thái dự án kem-kiemtien và chế độ gập nắp máy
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

# 3. Cài đặt Phím tắt toàn cục (Global Hotkeys) trên Linux Mint Cinnamon
BASE_PATH="/org/cinnamon/desktop/keybindings/custom-keybindings"
SCHEMA="org.cinnamon.desktop.keybindings.custom-keybinding"

gsettings set org.cinnamon.desktop.keybindings custom-list "['custom_kem_soft', 'custom_kem_hard', 'custom_kem_status']"

# Ctrl + Alt + O -> Tắt màn hình thường (DPMS)
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_soft/" name "'Kem-KiemTien: Tat Man Hinh Thuong'"
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_soft/" command "'/usr/bin/python3 $SCRIPT_PATH soft-off'"
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_soft/" binding "['<Control><Alt>o']"

# Ctrl + Alt + K -> Khóa tắt cứng màn hình (Chỉ bấm phím mới sáng)
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_hard/" name "'Kem-KiemTien: Khoa Tat Cung Man Hinh'"
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_hard/" command "'/usr/bin/python3 $SCRIPT_PATH hard-off'"
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_hard/" binding "['<Control><Alt>k']"

# Ctrl + Alt + S -> Kiểm tra trạng thái kem-kiemtien
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_status/" name "'Kem-KiemTien: Kiem Tra Trang Thai'"
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_status/" command "'/usr/bin/python3 $SCRIPT_PATH status'"
gsettings set "$SCHEMA:$BASE_PATH/custom_kem_status/" binding "['<Control><Alt>s']"

# 4. Ghim Icon 1-Click lên thanh Taskbar (Cinnamon Grouped Window List)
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

echo "✅ Đã cài đặt thành công bộ công cụ Tắt Màn Hình & Bảo Vệ Kem-KiemTien (kèm Icon trên Taskbar)!"
