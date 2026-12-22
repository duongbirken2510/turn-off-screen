#!/usr/bin/env python3
"""Build Linux (.deb + .run) and macOS (.app bundle .zip) installers for Turn Off Screen."""

from __future__ import annotations

import base64
import gzip
import io
from pathlib import Path
import struct
import tarfile
import time
import zipfile

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "releases"
VERSION = "2.0.0"


def make_tar_gz(entries: list[tuple[str, bytes, int]]) -> bytes:
    raw = io.BytesIO()
    now = int(time.time())
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.GNU_FORMAT) as tf:
        for arc_path, payload, mode in entries:
            ti = tarfile.TarInfo(name=arc_path)
            ti.mtime = now
            ti.uid = 0
            ti.gid = 0
            ti.uname = "root"
            ti.gname = "root"
            if arc_path.endswith("/"):
                ti.type = tarfile.DIRTYPE
                ti.mode = mode
                tf.addfile(ti)
            else:
                ti.type = tarfile.REGTYPE
                ti.mode = mode
                ti.size = len(payload)
                tf.addfile(ti, io.BytesIO(payload))
    gz = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=gz, mtime=now) as gf:
        gf.write(raw.getvalue())
    return gz.getvalue()


def pack_ar(members: list[tuple[str, bytes]]) -> bytes:
    buf = bytearray(b"!<arch>\n")
    ts = str(int(time.time())).encode("ascii")
    for name, body in members:
        hdr = (
            name.encode("ascii").ljust(16, b" ")
            + ts.ljust(12, b" ")
            + b"0     0     100644  "
            + str(len(body)).encode("ascii").ljust(10, b" ")
            + b"`\n"
        )
        buf.extend(hdr)
        buf.extend(body)
        if len(body) % 2 == 1:
            buf.append(0x0A)
    return bytes(buf)


def build_linux_installers() -> list[Path]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    py_src = (ROOT / "kem_screen_guard.py").read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")
    sh_src = (ROOT / "install.sh").read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")

    cli_bin = b"#!/usr/bin/env bash\nexec /usr/bin/python3 /usr/share/turn-off-screen/kem_screen_guard.py \"$@\"\n"
    setup_bin = b"#!/usr/bin/env bash\nexec /bin/bash /usr/share/turn-off-screen/install.sh \"$@\"\n"
    desktop_soft = (
        "[Desktop Entry]\nVersion=1.0\nType=Application\n"
        "Name=Turn Off Screen (Soft Mode)\n"
        "Comment=Turn off display immediately while keeping server awake\n"
        "Exec=/usr/bin/turn-off-screen soft-off\nIcon=video-display\n"
        "Terminal=false\nCategories=Utility;System;\n"
    ).encode("utf-8")
    desktop_hard = (
        "[Desktop Entry]\nVersion=1.0\nType=Application\n"
        "Name=Hard Screen Lock (Press Key to Wake)\n"
        "Comment=Ignore physical mouse movement until keyboard press\n"
        "Exec=/usr/bin/turn-off-screen hard-off\nIcon=changes-prevent\n"
        "Terminal=false\nCategories=Utility;System;\n"
    ).encode("utf-8")

    data_gz = make_tar_gz([
        ("./", b"", 0o755),
        ("./usr/", b"", 0o755),
        ("./usr/bin/", b"", 0o755),
        ("./usr/bin/turn-off-screen", cli_bin, 0o755),
        ("./usr/bin/turn-off-screen-setup", setup_bin, 0o755),
        ("./usr/share/", b"", 0o755),
        ("./usr/share/turn-off-screen/", b"", 0o755),
        ("./usr/share/turn-off-screen/kem_screen_guard.py", py_src, 0o755),
        ("./usr/share/turn-off-screen/install.sh", sh_src, 0o755),
        ("./usr/share/applications/", b"", 0o755),
        ("./usr/share/applications/turn-off-screen-soft.desktop", desktop_soft, 0o644),
        ("./usr/share/applications/turn-off-screen-hard.desktop", desktop_hard, 0o644),
    ])

    ctrl_txt = (
        f"Package: turn-off-screen\n"
        f"Version: {VERSION}\n"
        f"Section: utils\n"
        f"Priority: optional\n"
        f"Architecture: all\n"
        f"Depends: python3\n"
        f"Maintainer: Duong Birken <https://duongbirken.deta.vn>\n"
        f"Homepage: https://github.com/duongbirken2510/turn-off-screen\n"
        f"Description: Cross-platform display power manager and 24/7 laptop server guard\n"
        f" Turns off physical display panels while keeping background servers active.\n"
    ).encode("utf-8")
    postinst = (
        b"#!/bin/sh\nset -e\n"
        b"echo 'Turn Off Screen installed! Run turn-off-screen-setup as your desktop user to enable 24/7 guard.'\n"
        b"exit 0\n"
    )
    ctrl_gz = make_tar_gz([
        ("./", b"", 0o755),
        ("./control", ctrl_txt, 0o644),
        ("./postinst", postinst, 0o755),
    ])

    deb_out = OUT_DIR / f"turn-off-screen_{VERSION}_all.deb"
    deb_out.write_bytes(pack_ar([
        ("debian-binary", b"2.0\n"),
        ("control.tar.gz", ctrl_gz),
        ("data.tar.gz", data_gz),
    ]))

    # Universal .run installer
    bundle_gz = make_tar_gz([
        ("kem_screen_guard.py", py_src, 0o755),
        ("install.sh", sh_src, 0o755),
    ])
    b64_payload = base64.b64encode(bundle_gz).decode("ascii")
    run_script = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "DEST=\"$HOME/.local/share/turn-off-screen\"\n"
        "BIN_DIR=\"$HOME/.local/bin\"\n"
        "mkdir -p \"$DEST\" \"$BIN_DIR\"\n"
        f"echo '{b64_payload}' | base64 -d | tar -xzf - -C \"$DEST\"\n"
        "chmod +x \"$DEST/kem_screen_guard.py\" \"$DEST/install.sh\"\n"
        "ln -sf \"$DEST/kem_screen_guard.py\" \"$BIN_DIR/turn-off-screen\"\n"
        "\"$DEST/install.sh\"\n"
        "echo 'Turn Off Screen installed to ~/.local/share/turn-off-screen!'\n"
    ).encode("utf-8")
    run_out = OUT_DIR / "TurnOffScreen-Linux-Installer.run"
    run_out.write_bytes(run_script)
    return [deb_out, run_out]


def extract_largest_png_from_ico(ico_path: Path) -> bytes:
    raw = ico_path.read_bytes()
    _, _, count = struct.unpack_from("<HHH", raw, 0)
    best_bytes = b""
    for idx in range(count):
        _, _, _, _, _, _, size, offset = struct.unpack_from("<BBBBHHII", raw, 6 + idx * 16)
        chunk = raw[offset : offset + size]
        if len(chunk) > len(best_bytes):
            best_bytes = chunk
    return best_bytes


def build_icns_from_png(png_data: bytes) -> bytes:
    # ic12 = 64x64 retina / standard PNG icon block supported cleanly on macOS
    block = b"ic12" + struct.pack(">I", 8 + len(png_data)) + png_data
    return b"icns" + struct.pack(">I", 8 + len(block)) + block


def build_macos_installer() -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    import sys
    sys.path.insert(0, str(ROOT))
    import win_guard
    icons = win_guard.ensure_windows_icons(ROOT)
    icns_bytes = build_icns_from_png(extract_largest_png_from_ico(icons["guard_ok"]))

    py_src = (ROOT / "kem_screen_guard.py").read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")

    info_plist = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleDisplayName</key><string>Turn Off Screen</string>
    <key>CFBundleName</key><string>Turn Off Screen</string>
    <key>CFBundleIdentifier</key><string>com.duongbirken.turnoffscreen</string>
    <key>CFBundleVersion</key><string>{VERSION}</string>
    <key>CFBundleShortVersionString</key><string>{VERSION}</string>
    <key>CFBundleExecutable</key><string>TurnOffScreen</string>
    <key>CFBundleIconFile</key><string>AppIcon</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>LSMinimumSystemVersion</key><string>12.0</string>
    <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
""".encode("utf-8")

    app_exec = (
        "#!/usr/bin/env bash\n"
        "DIR=\"$(cd \"$(dirname \"$0\")/../Resources\" && pwd)\"\n"
        "exec /usr/bin/python3 \"$DIR/kem_screen_guard.py\" mac-ui\n"
    ).encode("utf-8")

    install_cmd = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "SRC_DIR=\"$(cd \"$(dirname \"$0\")\" && pwd)\"\n"
        "xattr -cr \"$SRC_DIR\" 2>/dev/null || true\n"
        "TARGET_APP=\"/Applications/Turn Off Screen.app\"\n"
        "if [ ! -w \"/Applications\" ]; then TARGET_APP=\"$HOME/Applications/Turn Off Screen.app\"; mkdir -p \"$HOME/Applications\"; fi\n"
        "rm -rf \"$TARGET_APP\"\n"
        "cp -R \"$SRC_DIR/Turn Off Screen.app\" \"$TARGET_APP\"\n"
        "xattr -cr \"$TARGET_APP\" 2>/dev/null || true\n"
        "chmod +x \"$TARGET_APP/Contents/MacOS/TurnOffScreen\" \"$TARGET_APP/Contents/Resources/kem_screen_guard.py\"\n"
        "mkdir -p \"$HOME/.local/bin\"\n"
        "ln -sf \"$TARGET_APP/Contents/Resources/kem_screen_guard.py\" \"$HOME/.local/bin/turn-off-screen\"\n"
        "/usr/bin/python3 \"$TARGET_APP/Contents/Resources/kem_screen_guard.py\" startup on\n"
        "echo 'Installed Turn Off Screen.app and activated 24/7 macOS Guard!'\n"
        "open \"$TARGET_APP\"\n"
    ).encode("utf-8")

    uninstall_cmd = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "/usr/bin/python3 \"/Applications/Turn Off Screen.app/Contents/Resources/kem_screen_guard.py\" startup off 2>/dev/null || true\n"
        "rm -rf \"/Applications/Turn Off Screen.app\" \"$HOME/Applications/Turn Off Screen.app\" \"$HOME/.local/bin/turn-off-screen\"\n"
        "echo 'Uninstalled Turn Off Screen cleanly.'\n"
    ).encode("utf-8")

    readme_mac = (
        "Turn Off Screen for macOS (Apple Silicon M1-M4 & Intel)\n"
        "=======================================================\n\n"
        "1. Double-click Install-TurnOffScreen-macOS.command\n"
        "2. If macOS Gatekeeper asks for confirmation, run in Terminal:\n"
        "   xattr -cr ~/Downloads/TurnOffScreen-macOS* && chmod +x ~/Downloads/TurnOffScreen-macOS*/*.command\n\n"
        "Author: Duong Birken (https://duongbirken.deta.vn)\n"
    ).encode("utf-8")

    zip_out = OUT_DIR / "TurnOffScreen-macOS-Installer.zip"
    files = [
        ("TurnOffScreen-macOS/Turn Off Screen.app/Contents/Info.plist", info_plist, 0o100644),
        ("TurnOffScreen-macOS/Turn Off Screen.app/Contents/MacOS/TurnOffScreen", app_exec, 0o100755),
        ("TurnOffScreen-macOS/Turn Off Screen.app/Contents/Resources/AppIcon.icns", icns_bytes, 0o100644),
        ("TurnOffScreen-macOS/Turn Off Screen.app/Contents/Resources/kem_screen_guard.py", py_src, 0o100755),
        ("TurnOffScreen-macOS/Install-TurnOffScreen-macOS.command", install_cmd, 0o100755),
        ("TurnOffScreen-macOS/Uninstall-TurnOffScreen-macOS.command", uninstall_cmd, 0o100755),
        ("TurnOffScreen-macOS/README-MACOS.txt", readme_mac, 0o100644),
    ]
    with zipfile.ZipFile(zip_out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for arcname, data, unix_mode in files:
            zi = zipfile.ZipInfo(arcname, time.localtime()[:6])
            zi.create_system = 3  # Unix
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = (unix_mode & 0xFFFF) << 16
            zf.writestr(zi, data)
    return zip_out


if __name__ == "__main__":
    built = build_linux_installers()
    built.append(build_macos_installer())
    for p in built:
        print(f"Built {p.name} ({p.stat().st_size:,} bytes)")
