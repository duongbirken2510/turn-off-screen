#!/usr/bin/env python3
"""Build standalone Windows 1-Click Setup (.EXE) for Turn Off Screen (zero Python required)."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "releases"
CSC_EXE = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")

INSTALLER_CS = r"""
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("Turn Off Screen Setup")]
[assembly: AssemblyProduct("Turn Off Screen")]
[assembly: AssemblyCompany("Duong Birken")]
[assembly: AssemblyVersion("2.0.0.0")]

namespace TurnOffScreenSetup {
    static class Program {
        static string TargetDir {
            get {
                return Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "Programs",
                    "TurnOffScreen"
                );
            }
        }

        public static void RunInstall(bool showUiDone) {
            foreach (var p in Process.GetProcessesByName("TurnOffScreen")) {
                try { p.Kill(); p.WaitForExit(1500); } catch { }
            }
            Directory.CreateDirectory(TargetDir);
            string zipTmp = Path.Combine(Path.GetTempPath(), "tos_payload_" + Guid.NewGuid().ToString("N") + ".zip");
            using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
            using (FileStream fs = File.Create(zipTmp)) {
                s.CopyTo(fs);
            }
            foreach (string oldFile in Directory.GetFiles(TargetDir, "*", SearchOption.AllDirectories)) {
                try { File.Delete(oldFile); } catch { }
            }
            ZipFile.ExtractToDirectory(zipTmp, TargetDir);
            try { File.Delete(zipTmp); } catch { }

            string uninstPath = Path.Combine(TargetDir, "Uninstall-TurnOffScreen.exe");
            try { File.Copy(Assembly.GetExecutingAssembly().Location, uninstPath, true); } catch { }

            string mainExe = Path.Combine(TargetDir, "TurnOffScreen.exe");
            var psi = new ProcessStartInfo(mainExe, "--setup-install") {
                WorkingDirectory = TargetDir,
                UseShellExecute = false,
                CreateNoWindow = true
            };
            using (var proc = Process.Start(psi)) {
                if (proc != null) proc.WaitForExit(15000);
            }
            if (showUiDone) {
                MessageBox.Show(
                    "Turn Off Screen v2.0.0 has been installed!\n\n" +
                    "• System Tray Guard is now active in the bottom-right corner.\n" +
                    "• Soft Screen Off : Ctrl + Alt + O\n" +
                    "• Hard Screen Lock: Ctrl + Alt + K\n" +
                    "• Check Status    : Ctrl + Alt + S",
                    "Turn Off Screen — Installed",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Information
                );
            }
        }

        public static void RunUninstall() {
            string mainExe = Path.Combine(TargetDir, "TurnOffScreen.exe");
            if (File.Exists(mainExe)) {
                var psi = new ProcessStartInfo(mainExe, "--setup-uninstall") {
                    WorkingDirectory = TargetDir,
                    UseShellExecute = false,
                    CreateNoWindow = true
                };
                using (var proc = Process.Start(psi)) {
                    if (proc != null) proc.WaitForExit(10000);
                }
            }
            foreach (var p in Process.GetProcessesByName("TurnOffScreen")) {
                try { p.Kill(); } catch { }
            }
            MessageBox.Show("Turn Off Screen shortcuts and auto-start were removed cleanly.", "Uninstalled", MessageBoxButtons.OK, MessageBoxIcon.Information);
        }

        [STAThread]
        static void Main(string[] args) {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            string exeName = Path.GetFileName(Assembly.GetExecutingAssembly().Location).ToLowerInvariant();
            if (exeName.Contains("uninstall") || Array.Exists(args, a => a.Equals("/UNINSTALL", StringComparison.OrdinalIgnoreCase))) {
                RunUninstall();
                return;
            }
            if (Array.Exists(args, a => a.Equals("/SILENT", StringComparison.OrdinalIgnoreCase) || a.Equals("--silent", StringComparison.OrdinalIgnoreCase))) {
                RunInstall(false);
                return;
            }

            Form form = new Form {
                Text = "Turn Off Screen v2.0.0 — 1-Click Installer",
                ClientSize = new Size(470, 260),
                FormBorderStyle = FormBorderStyle.FixedDialog,
                MaximizeBox = false,
                StartPosition = FormStartPosition.CenterScreen,
                BackColor = Color.FromArgb(13, 18, 30),
                ForeColor = Color.White
            };
            try { form.Icon = Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location); } catch { }

            Label title = new Label {
                Text = "Turn Off Screen — 24/7 Server Guard",
                Font = new Font("Segoe UI", 14.5f, FontStyle.Bold),
                ForeColor = Color.FromArgb(52, 211, 153),
                Location = new Point(26, 24),
                AutoSize = true
            };
            Label desc = new Label {
                Text = "Pitch-Black Display • Hard Mouse Lock • 24/7 Keep-Awake\n\n" +
                       "Installs standalone Windows Tray Guard, Desktop shortcuts,\n" +
                       "Launch at Startup, and Global Hotkeys (Ctrl+Alt+O / K / S).\n" +
                       "Author: Duong Birken (duongbirken.deta.vn)",
                Font = new Font("Segoe UI", 9.75f, FontStyle.Regular),
                ForeColor = Color.FromArgb(203, 213, 225),
                Location = new Point(28, 66),
                Size = new Size(420, 105)
            };
            Button btn = new Button {
                Text = "Install Now (1-Click)",
                Font = new Font("Segoe UI", 11f, FontStyle.Bold),
                BackColor = Color.FromArgb(16, 185, 129),
                ForeColor = Color.White,
                FlatStyle = FlatStyle.Flat,
                Location = new Point(28, 184),
                Size = new Size(414, 48),
                Cursor = Cursors.Hand
            };
            btn.FlatAppearance.BorderSize = 0;
            btn.Click += (s, e) => {
                btn.Enabled = false;
                btn.Text = "Installing Turn Off Screen...";
                Application.DoEvents();
                try {
                    RunInstall(true);
                    form.Close();
                } catch (Exception ex) {
                    MessageBox.Show("Installation error: " + ex.Message, "Error", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    btn.Enabled = true;
                    btn.Text = "Install Now (1-Click)";
                }
            };
            form.Controls.Add(title);
            form.Controls.Add(desc);
            form.Controls.Add(btn);
            Application.Run(form);
        }
    }
}
"""


def build_windows_installer(pyinstaller_exe: Path) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(ROOT))
    import win_guard
    icons = win_guard.ensure_windows_icons(ROOT)

    with tempfile.TemporaryDirectory(prefix="tos_win_build_") as tmp:
        tmp_path = Path(tmp)
        dist_dir = tmp_path / "dist"
        work_dir = tmp_path / "build"

        subprocess.run([
            str(pyinstaller_exe),
            "--noconfirm",
            "--clean",
            "--noconsole",
            "--onefile",
            "--name", "TurnOffScreen",
            "--icon", str(icons["guard_ok"]),
            "--distpath", str(dist_dir),
            "--workpath", str(work_dir),
            "--specpath", str(tmp_path),
            str(ROOT / "kem_screen_guard.py"),
        ], check=True)

        compiled_exe = dist_dir / "TurnOffScreen.exe"
        payload_zip = tmp_path / "payload.zip"
        with zipfile.ZipFile(payload_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.write(compiled_exe, "TurnOffScreen.exe")
            for ico_file in (ROOT / "assets").glob("*.ico"):
                zf.write(ico_file, f"assets/{ico_file.name}")

        cs_path = tmp_path / "Setup.cs"
        cs_path.write_text("\ufeff" + INSTALLER_CS, encoding="utf-8")

        setup_out = OUT_DIR / "TurnOffScreen-Setup-Windows-x64.exe"
        subprocess.run([
            str(CSC_EXE),
            "/nologo",
            "/target:winexe",
            "/optimize+",
            f"/out:{setup_out}",
            f"/win32icon:{icons['guard_ok']}",
            f"/resource:{payload_zip},payload.zip",
            "/r:System.dll",
            "/r:System.Drawing.dll",
            "/r:System.Windows.Forms.dll",
            "/r:System.IO.Compression.dll",
            "/r:System.IO.Compression.FileSystem.dll",
            str(cs_path),
        ], check=True)

    return setup_out


if __name__ == "__main__":
    pyinst = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("pyinstaller")
    out = build_windows_installer(pyinst)
    print(f"Built {out.name} ({out.stat().st_size:,} bytes)")
