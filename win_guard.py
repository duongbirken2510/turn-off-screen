#!/usr/bin/env python3
"""
Windows Native Subsystem for Turn Off Screen (Zero External Dependencies).

Provides:
  1. Procedural Multi-Size 32-bit RGBA .ICO Generator (Crisp Shield, Moon & Lock icons).
  2. Windows Registry Auto-Start Manager (HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run).
  3. True Hardware-Safe Hard Screen Off via Win32 Low-Level Hooks (WH_MOUSE_LL + WH_KEYBOARD_LL):
     - Swallows physical mouse/touchpad movement & clicks while letting bot/injected input pass.
     - Asynchronously enforces SC_MONITORPOWER=2 without blocking hung windows.
     - Unlocks instantaneously on any physical keyboard key press anywhere in Windows.
  4. Native Win32 System Tray App (Shell_NotifyIconW) + Global Hotkeys (Ctrl+Alt+O / K / S)
     + Bilingual (EN/VI) Popup Menu + Explorer Restart Recovery (TaskbarCreated).
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
import math
import os
import socket
import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

if sys.platform != "win32":
    raise ImportError("win_guard is only intended for Windows (win32).")

import winreg

# ---------------------------------------------------------------------------
# Win32 Constants & 64-Bit Safe ctypes Signatures
# ---------------------------------------------------------------------------
LRESULT = ctypes.c_ssize_t
ULONG_PTR = ctypes.c_size_t
HCURSOR = wintypes.HANDLE

WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_QUERYENDSESSION = 0x0011
WM_ENDSESSION = 0x0016
WM_KEYDOWN = 0x0100
WM_SYSKEYDOWN = 0x0104
WM_COMMAND = 0x0111
WM_SYSCOMMAND = 0x0112
WM_TIMER = 0x0113
WM_POWERBROADCAST = 0x0218
WM_HOTKEY = 0x0312
WM_LBUTTONUP = 0x0202
WM_RBUTTONUP = 0x0205
WM_CONTEXTMENU = 0x007B
WM_APP = 0x8000

WM_TRAYICON = WM_APP + 1
WM_APP_REOFF = WM_APP + 10
WM_APP_NOTIFY = WM_APP + 50
WM_APP_REFRESH = WM_APP + 51

PBT_APMRESUMEAUTOMATIC = 0x0012
PBT_APMRESUMESUSPEND = 0x0007

SC_MONITORPOWER = 0xF170
HWND_BROADCAST = wintypes.HWND(0xFFFF)

WH_KEYBOARD_LL = 13
WH_MOUSE_LL = 14
LLMHF_INJECTED = 0x00000001
LLKHF_INJECTED = 0x00000010

ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002
ES_AWAYMODE_REQUIRED = 0x00000040
ES_CONTINUOUS = 0x80000000

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_NOREPEAT = 0x4000

HOTKEY_ID_SOFT = 101
HOTKEY_ID_HARD = 102
HOTKEY_ID_STATUS = 103

NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002

NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
NIF_INFO = 0x00000010

NIIF_INFO = 0x00000001
NIIF_WARNING = 0x00000002

IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
LR_DEFAULTSIZE = 0x00000040

MF_STRING = 0x00000000
MF_GRAYED = 0x00000001
MF_DISABLED = 0x00000002
MF_CHECKED = 0x00000008
MF_SEPARATOR = 0x00000800

TPM_RIGHTBUTTON = 0x0002
TPM_BOTTOMALIGN = 0x0020
TPM_RETURNCMD = 0x0100
TPM_NONOTIFY = 0x0080

CREATE_NO_WINDOW = 0x08000000

MENU_ID_SOFT = 2001
MENU_ID_HARD = 2002
MENU_ID_WAKE = 2003
MENU_ID_STATUS = 2004
MENU_ID_STARTUP = 2005
MENU_ID_LANG = 2006
MENU_ID_EXIT = 2099

HARD_LOCK_CLASS = "KemHardLockWindow"
TRAY_WATCHDOG_CLASS = "KemTrayWatchdogWindow"
STARTUP_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_REG_NAME = "TurnOffScreenGuard"
TRAY_NOTIFY_FILE = Path(os.environ.get("TEMP", ".")) / "kem_tray_notify.json"
LAST_WAKE_FILE = Path(os.environ.get("TEMP", ".")) / "kem_last_wake.txt"

WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", HCURSOR),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uTimeoutOrVersion", wintypes.UINT),
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", GUID),
        ("hBalloonIcon", wintypes.HICON),
    ]


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", wintypes.POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
shell32 = ctypes.windll.shell32

user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LRESULT

user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
user32.RegisterClassExW.restype = wintypes.ATOM

user32.UnregisterClassW.argtypes = [wintypes.LPCWSTR, wintypes.HINSTANCE]
user32.UnregisterClassW.restype = wintypes.BOOL

user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
]
user32.CreateWindowExW.restype = wintypes.HWND

user32.DestroyWindow.argtypes = [wintypes.HWND]
user32.DestroyWindow.restype = wintypes.BOOL

user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.FindWindowW.restype = wintypes.HWND

user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostMessageW.restype = wintypes.BOOL

user32.SendNotifyMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.SendNotifyMessageW.restype = wintypes.BOOL

user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.GetMessageW.restype = wintypes.BOOL

user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.TranslateMessage.restype = wintypes.BOOL

user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.DispatchMessageW.restype = LRESULT

user32.PostQuitMessage.argtypes = [ctypes.c_int]
user32.PostQuitMessage.restype = None

user32.SetTimer.argtypes = [wintypes.HWND, ULONG_PTR, wintypes.UINT, wintypes.LPVOID]
user32.SetTimer.restype = ULONG_PTR

user32.KillTimer.argtypes = [wintypes.HWND, ULONG_PTR]
user32.KillTimer.restype = wintypes.BOOL

user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK

user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
user32.UnhookWindowsHookEx.restype = wintypes.BOOL

user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = LRESULT

user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype = wintypes.BOOL

user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype = wintypes.BOOL

user32.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
user32.RegisterWindowMessageW.restype = wintypes.UINT

user32.CreatePopupMenu.argtypes = []
user32.CreatePopupMenu.restype = wintypes.HMENU

user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ULONG_PTR, wintypes.LPCWSTR]
user32.AppendMenuW.restype = wintypes.BOOL

user32.TrackPopupMenu.argtypes = [
    wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
    ctypes.c_int, wintypes.HWND, wintypes.LPVOID,
]
user32.TrackPopupMenu.restype = wintypes.UINT

user32.DestroyMenu.argtypes = [wintypes.HMENU]
user32.DestroyMenu.restype = wintypes.BOOL

user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.SetForegroundWindow.restype = wintypes.BOOL

user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
user32.GetCursorPos.restype = wintypes.BOOL

user32.LoadImageW.argtypes = [
    wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
    ctypes.c_int, ctypes.c_int, wintypes.UINT,
]
user32.LoadImageW.restype = wintypes.HANDLE

user32.LoadIconW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR]
user32.LoadIconW.restype = wintypes.HICON

user32.DestroyIcon.argtypes = [wintypes.HICON]
user32.DestroyIcon.restype = wintypes.BOOL

user32.mouse_event.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ULONG_PTR]
user32.mouse_event.restype = None

kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE

kernel32.SetThreadExecutionState.argtypes = [wintypes.DWORD]
kernel32.SetThreadExecutionState.restype = wintypes.DWORD

shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
shell32.Shell_NotifyIconW.restype = wintypes.BOOL


# ---------------------------------------------------------------------------
# Helpers: Windowless Python Launcher & Monitor Power
# ---------------------------------------------------------------------------
IS_FROZEN = bool(getattr(sys, "frozen", False))


def get_app_base_dir(script_path: Optional[Path] = None) -> Path:
    """Return persistent directory containing the executable or script."""
    if IS_FROZEN:
        return Path(sys.executable).resolve().parent
    if script_path is not None:
        return script_path.resolve().parent
    return Path(__file__).resolve().parent


def get_pythonw_executable() -> str:
    """Resolve pythonw.exe (or frozen TurnOffScreen.exe) so background tasks open zero consoles."""
    exe = Path(sys.executable).resolve()
    if IS_FROZEN:
        return str(exe)
    pyw = exe.with_name("pythonw.exe")
    if pyw.exists():
        return str(pyw)
    return str(exe)


def build_self_command(script_path: Path, *args: str) -> List[str]:
    """Build argv list to re-invoke this app in both frozen .exe and .py modes."""
    if IS_FROZEN:
        return [str(Path(sys.executable).resolve()), *args]
    return [get_pythonw_executable(), str(script_path.resolve()), *args]


def spawn_detached_command(script_path: Path, *args: str) -> None:
    """Launch a kem_screen_guard subcommand silently with zero console flash."""
    cmd = build_self_command(script_path, *args)
    subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=CREATE_NO_WINDOW | 0x00000200,
        close_fds=True,
    )


def assert_keep_awake() -> None:
    """Prevent Windows idle sleep & enable Away Mode so background servers stay active 24/7."""
    kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_AWAYMODE_REQUIRED)


def release_keep_awake() -> None:
    """Release continuous execution state lock on explicit exit."""
    kernel32.SetThreadExecutionState(ES_CONTINUOUS)


def monitor_power_off_async() -> None:
    """Turn off monitor asynchronously without blocking on hung third-party windows."""
    assert_keep_awake()
    user32.SendNotifyMessageW(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, 2)


def monitor_power_on_async() -> None:
    """Wake Windows display immediately."""
    user32.SendNotifyMessageW(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, -1)
    user32.mouse_event(0x0001, 1, 0, 0, 0)
    user32.mouse_event(0x0001, 0xFFFFFFFF, 0, 0, 0)


# ---------------------------------------------------------------------------
# 1. Procedural Multi-Size 32-Bit RGBA .ICO Generator (Zero Dependencies)
# ---------------------------------------------------------------------------
def _encode_png_rgba(width: int, height: int, rgba_bytes: bytes) -> bytes:
    """Encode raw RGBA bytes into a standard PNG image buffer."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw_rows = bytearray()
    stride = width * 4
    for y in range(height):
        raw_rows.append(0)  # Filter type 0 (None)
        raw_rows.extend(rgba_bytes[y * stride : (y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def _build_ico_from_renderer(render_pixel: Callable[[float, float], Tuple[int, int, int, int]]) -> bytes:
    """Render anti-aliased 64x64, 32x32, and 16x16 PNG frames and pack into a Windows .ICO."""
    sizes = [64, 32, 16]
    png_frames: List[bytes] = []

    for sz in sizes:
        buf = bytearray(sz * sz * 4)
        idx = 0
        for py in range(sz):
            ny = (py + 0.5) / sz  # Normalized 0.0 -> 1.0
            for px in range(sz):
                nx = (px + 0.5) / sz
                r, g, b, a = render_pixel(nx, ny)
                buf[idx] = max(0, min(255, r))
                buf[idx + 1] = max(0, min(255, g))
                buf[idx + 2] = max(0, min(255, b))
                buf[idx + 3] = max(0, min(255, a))
                idx += 4
        png_frames.append(_encode_png_rgba(sz, sz, bytes(buf)))

    header = struct.pack("<HHH", 0, 1, len(sizes))
    entries = bytearray()
    offset = 6 + 16 * len(sizes)
    for sz, frame in zip(sizes, png_frames):
        dim_byte = 0 if sz >= 256 else sz
        entries.extend(struct.pack("<BBBBHHII", dim_byte, dim_byte, 0, 0, 1, 32, len(frame), offset))
        offset += len(frame)

    return header + bytes(entries) + b"".join(png_frames)


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge0 == edge1:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _sd_rounded_box(nx: float, ny: float, cx: float, cy: float, hw: float, hh: float, r: float) -> float:
    dx = abs(nx - cx) - hw + r
    dy = abs(ny - cy) - hh + r
    return math.hypot(max(dx, 0.0), max(dy, 0.0)) + min(max(dx, dy), 0.0) - r


def _sd_segment(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    pax, pay = px - ax, py - ay
    bax, bay = bx - ax, by - ay
    denom = bax * bax + bay * bay
    h = 0.0 if denom == 0 else max(0.0, min(1.0, (pax * bax + pay * bay) / denom))
    return math.hypot(pax - bax * h, pay - bay * h)


def _render_shield_icon(primary_top: Tuple[int, int, int], primary_bot: Tuple[int, int, int], warn: bool):
    def pixel(nx: float, ny: float) -> Tuple[int, int, int, int]:
        # Classic security shield silhouette
        dx = abs(nx - 0.5)
        if ny < 0.10 or ny > 0.92:
            return (0, 0, 0, 0)
        if ny <= 0.48:
            max_w = 0.38 - 0.04 * ((0.48 - ny) / 0.38)
        else:
            t_low = (ny - 0.48) / 0.44
            max_w = 0.38 * (1.0 - t_low * t_low * 0.96)
        edge_dist = max_w - dx
        top_dist = ny - 0.11 - 0.04 * (dx / 0.38)
        sd = min(edge_dist, top_dist, 0.91 - ny)
        alpha = _smoothstep(-0.02, 0.02, sd)
        if alpha <= 0.0:
            return (0, 0, 0, 0)

        t = max(0.0, min(1.0, (ny - 0.10) / 0.80))
        r = int(primary_top[0] * (1 - t) + primary_bot[0] * t)
        g = int(primary_top[1] * (1 - t) + primary_bot[1] * t)
        b = int(primary_top[2] * (1 - t) + primary_bot[2] * t)

        # Subtle inner border highlight
        if 0.0 < sd < 0.045:
            r = min(255, r + 35)
            g = min(255, g + 35)
            b = min(255, b + 35)

        # Foreground glyph: Checkmark (OK) or Exclamation (Warn)
        if not warn:
            d1 = _sd_segment(nx, ny, 0.34, 0.52, 0.46, 0.64)
            d2 = _sd_segment(nx, ny, 0.46, 0.64, 0.68, 0.38)
            glyph = 1.0 - _smoothstep(0.042, 0.068, min(d1, d2))
        else:
            d_bar = _sd_segment(nx, ny, 0.50, 0.30, 0.50, 0.56)
            d_dot = math.hypot(nx - 0.50, ny - 0.70)
            glyph = 1.0 - _smoothstep(0.045, 0.070, min(d_bar, d_dot - 0.01))

        if glyph > 0.0:
            r = int(r * (1 - glyph) + 255 * glyph)
            g = int(g * (1 - glyph) + 255 * glyph)
            b = int(b * (1 - glyph) + 255 * glyph)

        return (r, g, b, int(alpha * 255))

    return pixel


def _render_soft_moon_icon(nx: float, ny: float) -> Tuple[int, int, int, int]:
    sd = _sd_rounded_box(nx, ny, 0.5, 0.5, 0.42, 0.42, 0.18)
    alpha = 1.0 - _smoothstep(-0.015, 0.02, sd)
    if alpha <= 0.0:
        return (0, 0, 0, 0)

    t = max(0.0, min(1.0, (nx + ny) * 0.5))
    r = int(30 * (1 - t) + 55 * t)
    g = int(27 * (1 - t) + 48 * t)
    b = int(75 * (1 - t) + 163 * t)

    # Golden crescent moon
    d_outer = math.hypot(nx - 0.48, ny - 0.52) - 0.23
    d_cut = math.hypot(nx - 0.59, ny - 0.42) - 0.20
    moon_sd = max(d_outer, -d_cut)
    moon = 1.0 - _smoothstep(-0.015, 0.02, moon_sd)
    if moon > 0.0:
        r = int(r * (1 - moon) + 251 * moon)
        g = int(g * (1 - moon) + 191 * moon)
        b = int(b * (1 - moon) + 36 * moon)

    return (r, g, b, int(alpha * 255))


def _render_hard_lock_icon(nx: float, ny: float) -> Tuple[int, int, int, int]:
    sd = _sd_rounded_box(nx, ny, 0.5, 0.5, 0.42, 0.42, 0.18)
    alpha = 1.0 - _smoothstep(-0.015, 0.02, sd)
    if alpha <= 0.0:
        return (0, 0, 0, 0)

    t = max(0.0, min(1.0, ny))
    r = int(136 * (1 - t) + 76 * t)
    g = int(19 * (1 - t) + 5 * t)
    b = int(55 * (1 - t) + 25 * t)

    # Padlock body + shackle ring
    body_sd = _sd_rounded_box(nx, ny, 0.50, 0.61, 0.20, 0.16, 0.05)
    ring_dist = abs(math.hypot(nx - 0.50, min(ny, 0.46) - 0.40) - 0.12)
    shackle_sd = ring_dist - 0.035 if ny <= 0.48 else 1.0
    lock = 1.0 - _smoothstep(-0.012, 0.018, min(body_sd, shackle_sd))

    if lock > 0.0:
        # Keyhole cutout in padlock center
        kh = min(math.hypot(nx - 0.50, ny - 0.59) - 0.035, _sd_segment(nx, ny, 0.50, 0.59, 0.50, 0.67) - 0.022)
        cut = 1.0 - _smoothstep(-0.01, 0.015, kh)
        eff = lock * (1.0 - cut)
        r = int(r * (1 - eff) + 253 * eff)
        g = int(g * (1 - eff) + 224 * eff)
        b = int(b * (1 - eff) + 71 * eff)

    return (r, g, b, int(alpha * 255))


def ensure_windows_icons(base_dir: Optional[Path] = None) -> Dict[str, Path]:
    """Generate crisp multi-size .ico files if missing and return their paths."""
    target_dir = (base_dir or get_app_base_dir()) / "assets"
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except Exception:
        target_dir = Path.home() / ".config" / "turn-off-screen" / "icons"
        target_dir.mkdir(parents=True, exist_ok=True)

    specs = {
        "guard_ok": lambda: _build_ico_from_renderer(_render_shield_icon((16, 185, 129), (5, 122, 85), warn=False)),
        "guard_warn": lambda: _build_ico_from_renderer(_render_shield_icon((245, 158, 11), (180, 83, 9), warn=True)),
        "soft_off": lambda: _build_ico_from_renderer(_render_soft_moon_icon),
        "hard_off": lambda: _build_ico_from_renderer(_render_hard_lock_icon),
    }

    paths: Dict[str, Path] = {}
    for name, builder in specs.items():
        ico_path = target_dir / f"{name}.ico"
        if not ico_path.exists() or ico_path.stat().st_size < 100:
            ico_path.write_bytes(builder())
        paths[name] = ico_path
    return paths


def _load_hicon(ico_path: Path) -> wintypes.HICON:
    h = user32.LoadImageW(None, str(ico_path), IMAGE_ICON, 0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE)
    if h:
        return ctypes.cast(h, wintypes.HICON)
    return user32.LoadIconW(None, ctypes.cast(32512, wintypes.LPCWSTR))


# ---------------------------------------------------------------------------
# 2. Windows Startup (HKCU\...\Run) & Network / Lid Status Helpers
# ---------------------------------------------------------------------------
def is_startup_enabled() -> bool:
    """Return True if Turn Off Screen 24/7 Watchdog is registered in HKCU Run."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_REG_PATH, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, STARTUP_REG_NAME)
            s = str(val).lower()
            return bool(val and ("kem_screen_guard.py" in s or "turnoffscreen.exe" in s))
    except FileNotFoundError:
        return False
    except Exception:
        return False


def set_startup_enabled(enable: bool, script_path: Path) -> bool:
    """Enable or disable Launch at Windows Startup via HKCU Run (no UAC needed)."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
            if enable:
                if IS_FROZEN:
                    cmd = f'"{Path(sys.executable).resolve()}" watchdog'
                else:
                    pyw = get_pythonw_executable()
                    cmd = f'"{pyw}" "{script_path.resolve()}" watchdog'
                winreg.SetValueEx(key, STARTUP_REG_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, STARTUP_REG_NAME)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False


def is_watchdog_running() -> bool:
    """Return True if the Windows System Tray Watchdog window is currently active."""
    return bool(user32.FindWindowW(TRAY_WATCHDOG_CLASS, None))


def is_hard_lock_running() -> bool:
    """Return True if the Windows Hard Screen Lock hook window is currently active."""
    return bool(user32.FindWindowW(HARD_LOCK_CLASS, None))


def request_hard_lock_unlock() -> bool:
    """Signal an active Windows Hard Screen Lock window to unhook and wake gracefully."""
    hwnd = user32.FindWindowW(HARD_LOCK_CLASS, None)
    if not hwnd:
        return False
    LAST_WAKE_FILE.write_text(str(time.time()), encoding="utf-8")
    user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
    for _ in range(25):
        if not user32.FindWindowW(HARD_LOCK_CLASS, None):
            break
        time.sleep(0.02)
    return True


def check_and_heal_windows_network(auto_reconnect: bool, tr_fn: Callable[..., str]) -> Tuple[bool, str]:
    """
    Locale-independent Windows network & Wi-Fi check with automatic Wi-Fi profile recovery.
    Correctly handles both Wi-Fi laptops and Ethernet LAN workstations on EN/VI/any-locale Windows.
    """
    def has_route() -> bool:
        for host, port in (("1.1.1.1", 53), ("8.8.8.8", 53)):
            try:
                with socket.create_connection((host, port), timeout=1.5):
                    return True
            except OSError:
                continue
        return False

    if has_route():
        return True, tr_fn("wifi_ok")

    # Check if wireless interface exists and try reconnecting top saved profile
    if auto_reconnect:
        try:
            res = subprocess.run(
                ["netsh", "wlan", "show", "profiles"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=4.0,
                creationflags=CREATE_NO_WINDOW,
            )
            profiles = []
            for line in res.stdout.splitlines():
                if ":" in line:
                    candidate = line.split(":", 1)[1].strip()
                    if candidate and candidate not in profiles:
                        profiles.append(candidate)
            for prof in profiles[:3]:
                subprocess.run(
                    ["netsh", "wlan", "connect", f"name={prof}"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5.0,
                    creationflags=CREATE_NO_WINDOW,
                )
                time.sleep(2.0)
                if has_route():
                    return True, tr_fn("wifi_healed")
        except Exception:
            pass

    return False, tr_fn("wifi_down", state="offline")


# ---------------------------------------------------------------------------
# 3. Fast Native Notification Dispatch (Via Existing Tray or Standalone Balloon)
# ---------------------------------------------------------------------------
def send_windows_notification(
    title: str,
    body: str,
    urgency: str = "normal",
    timeout_ms: int = 3500,
    script_path: Optional[Path] = None,
) -> None:
    """
    Deliver instant Windows notification (<5ms via live Tray Watchdog if running,
    or via detached zero-PowerShell Win32 balloon worker).
    """
    tray_hwnd = user32.FindWindowW(TRAY_WATCHDOG_CLASS, None)
    if tray_hwnd:
        try:
            payload = {"title": title, "body": body, "urgency": urgency, "timeout_ms": timeout_ms}
            TRAY_NOTIFY_FILE.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            user32.PostMessageW(tray_hwnd, WM_APP_NOTIFY, 0, 0)
            return
        except Exception:
            pass

    if script_path is not None:
        spawn_detached_command(
            script_path,
            "--win-balloon",
            title[:63],
            body[:250],
            urgency,
            str(timeout_ms),
        )


def notify_tray_refresh() -> None:
    """Ask running Windows Tray Watchdog to refresh labels/tooltips immediately."""
    tray_hwnd = user32.FindWindowW(TRAY_WATCHDOG_CLASS, None)
    if tray_hwnd:
        user32.PostMessageW(tray_hwnd, WM_APP_REFRESH, 0, 0)


def run_standalone_balloon(title: str, body: str, urgency: str = "normal", timeout_ms: int = 3000) -> None:
    """Show a clean Win32 tray balloon notification without spawning PowerShell."""
    icons = ensure_windows_icons()
    ico_key = "guard_warn" if urgency in ("critical", "warning") else "guard_ok"
    hicon = _load_hicon(icons[ico_key])
    hinst = kernel32.GetModuleHandleW(None)
    cls_name = f"KemBalloonWnd_{os.getpid()}"

    @WNDPROC
    def wnd_proc(hwnd, msg, wparam, lparam):
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    wc = WNDCLASSEXW()
    wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
    wc.lpfnWndProc = wnd_proc
    wc.hInstance = hinst
    wc.lpszClassName = cls_name
    user32.RegisterClassExW(ctypes.byref(wc))

    hwnd = user32.CreateWindowExW(0, cls_name, cls_name, 0, 0, 0, 0, 0, None, None, hinst, None)
    nid = NOTIFYICONDATAW()
    nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
    nid.hWnd = hwnd
    nid.uID = 99
    nid.uFlags = NIF_ICON | NIF_TIP | NIF_INFO
    nid.hIcon = hicon
    nid.szTip = "Turn Off Screen"
    nid.szInfoTitle = title[:63]
    nid.szInfo = body[:255]
    nid.uTimeoutOrVersion = max(1500, min(timeout_ms, 5000))
    nid.dwInfoFlags = NIIF_WARNING if urgency in ("critical", "warning") else NIIF_INFO

    shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
    try:
        time.sleep(max(1.8, min(timeout_ms / 1000.0, 3.2)))
    finally:
        shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
        user32.DestroyWindow(hwnd)
        user32.UnregisterClassW(cls_name, hinst)


# ---------------------------------------------------------------------------
# 4. True Windows Hard Screen Off (WH_MOUSE_LL + WH_KEYBOARD_LL)
# ---------------------------------------------------------------------------
def run_windows_hard_lock(max_seconds: float = 0.0, initial_delay_ms: int = 750) -> None:
    """
    Block physical mouse/touchpad movement & clicks and keep monitor powered off
    until ANY physical keyboard key is pressed (or WM_CLOSE / wake is requested).
    Synthetic/injected bot events (LLMHF_INJECTED / LLKHF_INJECTED) are preserved.
    """
    if user32.FindWindowW(HARD_LOCK_CLASS, None):
        return

    hinst = kernel32.GetModuleHandleW(None)
    start_mono = time.monotonic()
    state_holder = {"mouse_hook": None, "kbd_hook": None, "hwnd": None}

    TIMER_KEEP_OFF = 1
    TIMER_REOFF_DEBOUNCE = 2
    TIMER_MAX_DURATION = 3
    TIMER_INITIAL_OFF = 4

    MODIFIER_VKS = {
        0x10, 0x11, 0x12,  # SHIFT, CTRL, ALT
        0x5B, 0x5C,        # LWIN, RWIN
        0xA0, 0xA1,        # LSHIFT, RSHIFT
        0xA2, 0xA3,        # LCONTROL, RCONTROL
        0xA4, 0xA5,        # LMENU, RMENU
    }

    @HOOKPROC
    def mouse_ll_proc(ncode: int, wparam: int, lparam: int) -> int:
        if ncode >= 0 and lparam:
            ms = ctypes.cast(lparam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            if not (ms.flags & LLMHF_INJECTED):
                hwnd = state_holder["hwnd"]
                if hwnd:
                    user32.PostMessageW(hwnd, WM_APP_REOFF, 0, 0)
                return 1  # Swallow physical mouse bump/click
        return user32.CallNextHookEx(None, ncode, wparam, lparam)

    @HOOKPROC
    def kbd_ll_proc(ncode: int, wparam: int, lparam: int) -> int:
        if ncode >= 0 and lparam and wparam in (WM_KEYDOWN, WM_SYSKEYDOWN):
            kb = ctypes.cast(lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            if not (kb.flags & LLKHF_INJECTED) and (time.monotonic() - start_mono) > 0.70:
                LAST_WAKE_FILE.write_text(str(time.time()), encoding="utf-8")
                hwnd = state_holder["hwnd"]
                if hwnd:
                    user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
                # Swallow non-modifier wake keystroke so pressing Space/Enter won't click active UI
                if kb.vkCode not in MODIFIER_VKS:
                    return 1
        return user32.CallNextHookEx(None, ncode, wparam, lparam)

    @WNDPROC
    def lock_wnd_proc(hwnd, msg, wparam, lparam):
        if msg == WM_APP_REOFF:
            user32.SetTimer(hwnd, TIMER_REOFF_DEBOUNCE, 250, None)
            return 0
        if msg == WM_TIMER:
            if wparam == TIMER_INITIAL_OFF:
                user32.KillTimer(hwnd, TIMER_INITIAL_OFF)
                monitor_power_off_async()
                return 0
            if wparam == TIMER_REOFF_DEBOUNCE:
                user32.KillTimer(hwnd, TIMER_REOFF_DEBOUNCE)
                monitor_power_off_async()
                return 0
            if wparam == TIMER_KEEP_OFF:
                monitor_power_off_async()
                return 0
            if wparam == TIMER_MAX_DURATION:
                user32.KillTimer(hwnd, TIMER_MAX_DURATION)
                user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
                return 0
        if msg in (WM_CLOSE, WM_ENDSESSION):
            user32.DestroyWindow(hwnd)
            return 0
        if msg == WM_DESTROY:
            user32.PostQuitMessage(0)
            return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    wc = WNDCLASSEXW()
    wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
    wc.lpfnWndProc = lock_wnd_proc
    wc.hInstance = hinst
    wc.lpszClassName = HARD_LOCK_CLASS
    user32.RegisterClassExW(ctypes.byref(wc))

    hwnd = user32.CreateWindowExW(
        0, HARD_LOCK_CLASS, "Turn Off Screen Hard Lock", 0,
        0, 0, 0, 0, None, None, hinst, None,
    )
    if not hwnd:
        user32.UnregisterClassW(HARD_LOCK_CLASS, hinst)
        return

    state_holder["hwnd"] = hwnd
    m_hook = user32.SetWindowsHookExW(WH_MOUSE_LL, mouse_ll_proc, None, 0)
    k_hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, kbd_ll_proc, None, 0)
    state_holder["mouse_hook"] = m_hook
    state_holder["kbd_hook"] = k_hook

    user32.SetTimer(hwnd, TIMER_KEEP_OFF, 1500, None)
    if initial_delay_ms > 0:
        user32.SetTimer(hwnd, TIMER_INITIAL_OFF, initial_delay_ms, None)
    else:
        monitor_power_off_async()
    if max_seconds > 0:
        user32.SetTimer(hwnd, TIMER_MAX_DURATION, max(300, int(max_seconds * 1000)), None)

    msg = wintypes.MSG()
    try:
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
    finally:
        if state_holder["mouse_hook"]:
            user32.UnhookWindowsHookEx(state_holder["mouse_hook"])
        if state_holder["kbd_hook"]:
            user32.UnhookWindowsHookEx(state_holder["kbd_hook"])
        user32.UnregisterClassW(HARD_LOCK_CLASS, hinst)
        monitor_power_on_async()


# ---------------------------------------------------------------------------
# 5. Native Windows System Tray Watchdog & Global Hotkey Daemon
# ---------------------------------------------------------------------------
def run_windows_tray_watchdog(
    script_path: Path,
    tr_fn: Callable[..., str],
    get_lang_fn: Callable[[], str],
    set_lang_fn: Callable[[str], None],
    configure_power_fn: Callable[[], None],
    health_check_fn: Callable[[bool], Tuple[bool, str]],
    replace_existing: bool = True,
) -> None:
    """
    Persistent 24/7 Windows System Tray & Global Hotkey daemon:
      - Registers global hotkeys: Ctrl+Alt+O (Soft Off), Ctrl+Alt+K (Hard Off), Ctrl+Alt+S (Status).
      - Displays crisp emerald/amber shield icon in Windows System Tray with live tooltip.
      - Provides bilingual EN/VI context menu on Left or Right click, including 1-click
        'Launch at Windows Startup' toggle.
      - Recovers automatically across Windows Explorer restarts and sleep/resume events.
    """
    existing = user32.FindWindowW(TRAY_WATCHDOG_CLASS, None)
    if existing:
        if not replace_existing:
            return
        user32.PostMessageW(existing, WM_CLOSE, 0, 0)
        for _ in range(30):
            if not user32.FindWindowW(TRAY_WATCHDOG_CLASS, None):
                break
            time.sleep(0.05)

    icons = ensure_windows_icons(get_app_base_dir(script_path))
    hicon_ok = _load_hicon(icons["guard_ok"])
    hicon_warn = _load_hicon(icons["guard_warn"])
    hinst = kernel32.GetModuleHandleW(None)
    wm_taskbar_created = user32.RegisterWindowMessageW("TaskbarCreated")

    TIMER_WATCHDOG = 10
    status_cache = {"all_ok": True, "summary": "", "last_ tick": time.monotonic()}
    nid = NOTIFYICONDATAW()

    def build_tooltip(summary: str) -> str:
        hotkeys_hint = "Ctrl+Alt+O / K / S"
        raw = f"{tr_fn('tooltip_header')}\n{summary}\n⌨️ {hotkeys_hint}"
        return raw[:127]

    def update_health_and_icon(is_add: bool = False) -> None:
        configure_power_fn()
        assert_keep_awake()
        all_ok, summary = health_check_fn(True)
        status_cache["all_ok"] = all_ok
        status_cache["summary"] = summary

        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.hIcon = hicon_ok if all_ok else hicon_warn
        nid.szTip = build_tooltip(summary)
        shell32.Shell_NotifyIconW(NIM_ADD if is_add else NIM_MODIFY, ctypes.byref(nid))

    def show_balloon(title: str, body: str, urgency: str = "normal", timeout_ms: int = 3500) -> None:
        nid.uFlags = NIF_ICON | NIF_TIP | NIF_MESSAGE | NIF_INFO
        nid.hIcon = hicon_ok if status_cache["all_ok"] else hicon_warn
        nid.szTip = build_tooltip(status_cache["summary"])
        nid.szInfoTitle = title[:63]
        nid.szInfo = body[:255]
        nid.uTimeoutOrVersion = max(2000, min(timeout_ms, 6000))
        nid.dwInfoFlags = NIIF_WARNING if urgency in ("critical", "warning") else NIIF_INFO
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))
        # Clear NIF_INFO buffers afterwards so regular tooltip updates don't re-pop balloon
        nid.szInfoTitle = ""
        nid.szInfo = ""

    def recently_woke_within(sec: float = 0.65) -> bool:
        try:
            if LAST_WAKE_FILE.exists():
                ts = float(LAST_WAKE_FILE.read_text(encoding="utf-8").strip())
                return (time.time() - ts) < sec
        except Exception:
            pass
        return False

    def open_tray_menu(hwnd: wintypes.HWND) -> None:
        hmenu = user32.CreatePopupMenu()
        if not hmenu:
            return
        try:
            header_key = "win_tray_header_ok" if status_cache["all_ok"] else "win_tray_header_warn"
            user32.AppendMenuW(hmenu, MF_STRING | MF_DISABLED | MF_GRAYED, 0, tr_fn(header_key))
            user32.AppendMenuW(hmenu, MF_STRING | MF_DISABLED | MF_GRAYED, 0, tr_fn("tray_lid"))
            user32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)

            user32.AppendMenuW(hmenu, MF_STRING, MENU_ID_SOFT, tr_fn("tray_soft"))
            hard_label = tr_fn("tray_wake") if is_hard_lock_running() else tr_fn("tray_hard")
            user32.AppendMenuW(hmenu, MF_STRING, MENU_ID_HARD, hard_label)
            user32.AppendMenuW(hmenu, MF_STRING, MENU_ID_WAKE, tr_fn("tray_wake"))
            user32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)

            user32.AppendMenuW(hmenu, MF_STRING, MENU_ID_STATUS, tr_fn("tray_status"))

            startup_on = is_startup_enabled()
            startup_flags = MF_STRING | (MF_CHECKED if startup_on else 0)
            startup_label = tr_fn("tray_startup_on") if startup_on else tr_fn("tray_startup_off")
            user32.AppendMenuW(hmenu, startup_flags, MENU_ID_STARTUP, startup_label)

            user32.AppendMenuW(hmenu, MF_STRING, MENU_ID_LANG, tr_fn("tray_lang"))
            user32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)
            user32.AppendMenuW(hmenu, MF_STRING, MENU_ID_EXIT, tr_fn("tray_exit"))

            pt = wintypes.POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            user32.SetForegroundWindow(hwnd)
            cmd = user32.TrackPopupMenu(
                hmenu,
                TPM_RIGHTBUTTON | TPM_BOTTOMALIGN | TPM_RETURNCMD | TPM_NONOTIFY,
                pt.x,
                pt.y,
                0,
                hwnd,
                None,
            )
            user32.PostMessageW(hwnd, 0, 0, 0)
            if cmd:
                handle_command(hwnd, int(cmd))
        finally:
            user32.DestroyMenu(hmenu)

    def handle_command(hwnd: wintypes.HWND, cmd_id: int) -> None:
        if cmd_id == MENU_ID_SOFT:
            spawn_detached_command(script_path, "soft-off")
        elif cmd_id == MENU_ID_HARD:
            if is_hard_lock_running():
                request_hard_lock_unlock()
            elif not recently_woke_within(0.65):
                spawn_detached_command(script_path, "hard-off")
        elif cmd_id == MENU_ID_WAKE:
            spawn_detached_command(script_path, "wake")
        elif cmd_id == MENU_ID_STATUS:
            spawn_detached_command(script_path, "status")
        elif cmd_id == MENU_ID_STARTUP:
            new_state = not is_startup_enabled()
            set_startup_enabled(new_state, script_path)
            title = tr_fn("startup_on_title") if new_state else tr_fn("startup_off_title")
            body = tr_fn("startup_on_body") if new_state else tr_fn("startup_off_body")
            show_balloon(title, body, "normal", 3000)
        elif cmd_id == MENU_ID_LANG:
            new_lang = "vi" if get_lang_fn() == "en" else "en"
            set_lang_fn(new_lang)
            update_health_and_icon(is_add=False)
            show_balloon(tr_fn("lang_switched_title"), tr_fn("lang_switched_body"), "normal", 3000)
        elif cmd_id == MENU_ID_EXIT:
            user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)

    @WNDPROC
    def tray_wnd_proc(hwnd, msg, wparam, lparam):
        if wm_taskbar_created and msg == wm_taskbar_created:
            update_health_and_icon(is_add=True)
            return 0
        if msg == WM_TRAYICON:
            event = lparam & 0xFFFF
            if event in (WM_LBUTTONUP, WM_RBUTTONUP, WM_CONTEXTMENU):
                open_tray_menu(hwnd)
            return 0
        if msg == WM_HOTKEY:
            hk_id = int(wparam)
            if hk_id == HOTKEY_ID_SOFT:
                handle_command(hwnd, MENU_ID_SOFT)
            elif hk_id == HOTKEY_ID_HARD:
                handle_command(hwnd, MENU_ID_HARD)
            elif hk_id == HOTKEY_ID_STATUS:
                handle_command(hwnd, MENU_ID_STATUS)
            return 0
        if msg == WM_APP_NOTIFY:
            try:
                if TRAY_NOTIFY_FILE.exists():
                    data = json.loads(TRAY_NOTIFY_FILE.read_text(encoding="utf-8"))
                    show_balloon(
                        str(data.get("title", "Turn Off Screen")),
                        str(data.get("body", "")),
                        str(data.get("urgency", "normal")),
                        int(data.get("timeout_ms", 3500)),
                    )
            except Exception:
                pass
            return 0
        if msg == WM_APP_REFRESH:
            update_health_and_icon(is_add=False)
            return 0
        if msg == WM_TIMER and wparam == TIMER_WATCHDOG:
            update_health_and_icon(is_add=False)
            return 0
        if msg == WM_POWERBROADCAST and wparam in (PBT_APMRESUMEAUTOMATIC, PBT_APMRESUMESUSPEND):
            update_health_and_icon(is_add=False)
            return 0
        if msg in (WM_CLOSE, WM_ENDSESSION):
            user32.DestroyWindow(hwnd)
            return 0
        if msg == WM_DESTROY:
            user32.PostQuitMessage(0)
            return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    wc = WNDCLASSEXW()
    wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
    wc.lpfnWndProc = tray_wnd_proc
    wc.hInstance = hinst
    wc.hIcon = hicon_ok
    wc.hIconSm = hicon_ok
    wc.lpszClassName = TRAY_WATCHDOG_CLASS
    user32.RegisterClassExW(ctypes.byref(wc))

    hwnd = user32.CreateWindowExW(
        0, TRAY_WATCHDOG_CLASS, "Turn Off Screen 24/7 Tray Watchdog", 0,
        0, 0, 0, 0, None, None, hinst, None,
    )
    if not hwnd:
        user32.UnregisterClassW(TRAY_WATCHDOG_CLASS, hinst)
        return

    nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
    nid.hWnd = hwnd
    nid.uID = 1
    nid.uCallbackMessage = WM_TRAYICON

    # Register Global Keyboard Shortcuts: Ctrl+Alt+O, Ctrl+Alt+K, Ctrl+Alt+S
    hk_mods = MOD_CONTROL | MOD_ALT | MOD_NOREPEAT
    user32.RegisterHotKey(hwnd, HOTKEY_ID_SOFT, hk_mods, ord("O"))
    user32.RegisterHotKey(hwnd, HOTKEY_ID_HARD, hk_mods, ord("K"))
    user32.RegisterHotKey(hwnd, HOTKEY_ID_STATUS, hk_mods, ord("S"))

    update_health_and_icon(is_add=True)
    user32.SetTimer(hwnd, TIMER_WATCHDOG, 30000, None)

    msg = wintypes.MSG()
    try:
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
    finally:
        user32.UnregisterHotKey(hwnd, HOTKEY_ID_SOFT)
        user32.UnregisterHotKey(hwnd, HOTKEY_ID_HARD)
        user32.UnregisterHotKey(hwnd, HOTKEY_ID_STATUS)
        user32.KillTimer(hwnd, TIMER_WATCHDOG)
        shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
        release_keep_awake()
        user32.UnregisterClassW(TRAY_WATCHDOG_CLASS, hinst)
        if hicon_ok:
            user32.DestroyIcon(hicon_ok)
        if hicon_warn:
            user32.DestroyIcon(hicon_warn)
