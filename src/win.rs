use std::env;
use std::fs;
use std::net::{SocketAddr, TcpStream};
use std::os::windows::process::CommandExt;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::ptr::{null, null_mut};
use std::sync::atomic::{AtomicBool, AtomicIsize, AtomicU64, Ordering};
use std::sync::Mutex;
use std::thread;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use windows_sys::Win32::Foundation::{
    HWND, INVALID_HANDLE_VALUE, LPARAM, LRESULT, POINT, SYSTEMTIME, WPARAM,
};
use windows_sys::Win32::System::Console::{
    AttachConsole, GetStdHandle, SetConsoleOutputCP, ATTACH_PARENT_PROCESS, STD_OUTPUT_HANDLE,
};
use windows_sys::Win32::System::LibraryLoader::GetModuleHandleW;
use windows_sys::Win32::System::Power::{
    SetSuspendState, SetThreadExecutionState, ES_AWAYMODE_REQUIRED, ES_CONTINUOUS,
    ES_SYSTEM_REQUIRED,
};
use windows_sys::Win32::System::Registry::{
    RegCloseKey, RegDeleteValueW, RegOpenKeyExW, RegQueryValueExW, RegSetValueExW, HKEY,
    HKEY_CURRENT_USER, KEY_READ, KEY_SET_VALUE, REG_SZ,
};
use windows_sys::Win32::System::SystemInformation::GetLocalTime;
use windows_sys::Win32::UI::Input::KeyboardAndMouse::{
    mouse_event, RegisterHotKey, UnregisterHotKey, MOD_ALT, MOD_CONTROL, MOD_NOREPEAT,
    MOUSEEVENTF_MOVE,
};
use windows_sys::Win32::UI::Shell::{
    Shell_NotifyIconW, NIF_ICON, NIF_INFO, NIF_MESSAGE, NIF_TIP, NIIF_INFO, NIIF_WARNING, NIM_ADD,
    NIM_DELETE, NIM_MODIFY, NOTIFYICONDATAW,
};
use windows_sys::Win32::UI::WindowsAndMessaging::*;

use crate::config::{config_dir, is_within_quiet_window, load_config, set_language, toggle_quiet_hours};
use crate::i18n::tr;

const CREATE_NO_WINDOW: u32 = 0x0800_0000;
const DETACHED_PROCESS: u32 = 0x0000_0008;

const ICO_GUARD_OK: &[u8] = include_bytes!("../assets/guard_ok.ico");
const ICO_GUARD_WARN: &[u8] = include_bytes!("../assets/guard_warn.ico");
const ICO_SOFT_OFF: &[u8] = include_bytes!("../assets/soft_off.ico");
const ICO_HARD_OFF: &[u8] = include_bytes!("../assets/hard_off.ico");

const WM_TRAYICON: u32 = WM_APP + 1;
const WM_APP_REOFF: u32 = WM_APP + 10;
const WM_APP_NOTIFY: u32 = WM_APP + 50;
const WM_APP_REFRESH: u32 = WM_APP + 51;
const WM_APP_TOGGLE_HARD: u32 = WM_APP + 52;
const WM_APP_WAKE: u32 = WM_APP + 53;
const WM_APP_SOFT: u32 = WM_APP + 54;

const TIMER_WATCHDOG: usize = 10;
const TIMER_HARD_KEEP_OFF: usize = 11;
const TIMER_HARD_DEBOUNCE: usize = 12;
const TIMER_HARD_INITIAL: usize = 13;
const TIMER_POWER_COUNTDOWN: usize = 14;
const TIMER_SOFT_DELAY: usize = 15;
const TIMER_MAX_STANDALONE: usize = 16;

const HOTKEY_SOFT: i32 = 101;
const HOTKEY_HARD: i32 = 102;
const HOTKEY_STATUS: i32 = 103;

const MENU_SOFT: usize = 2001;
const MENU_HARD: usize = 2002;
const MENU_WAKE: usize = 2003;
const MENU_STATUS: usize = 2004;
const MENU_STARTUP: usize = 2005;
const MENU_QUIET: usize = 2006;
const MENU_INSTALL: usize = 2007;
const MENU_LANG: usize = 2008;
const MENU_EXIT: usize = 2099;

const MENU_TIMER_SLEEP_30: usize = 2101;
const MENU_TIMER_SLEEP_60: usize = 2102;
const MENU_TIMER_SLEEP_120: usize = 2103;
const MENU_TIMER_SHUT_30: usize = 2111;
const MENU_TIMER_SHUT_60: usize = 2112;
const MENU_TIMER_SHUT_120: usize = 2113;
const MENU_TIMER_SHUT_240: usize = 2114;
const MENU_TIMER_CANCEL: usize = 2199;

const TRAY_CLASS: &str = "KemTrayWatchdogWindow";
const STANDALONE_LOCK_CLASS: &str = "KemHardLockWindow";
const STARTUP_REG_SUBKEY: &str = "Software\\Microsoft\\Windows\\CurrentVersion\\Run";
const STARTUP_REG_VALUE: &str = "TurnOffScreenGuard";

static ACTIVE_HWND: AtomicIsize = AtomicIsize::new(0);
static HARD_LOCK_ACTIVE: AtomicBool = AtomicBool::new(false);
static HARD_LOCK_START_MS: AtomicU64 = AtomicU64::new(0);
static LAST_WAKE_MS: AtomicU64 = AtomicU64::new(0);
static MOUSE_HOOK_HANDLE: AtomicIsize = AtomicIsize::new(0);
static KBD_HOOK_HANDLE: AtomicIsize = AtomicIsize::new(0);
static NETWORK_OK: AtomicBool = AtomicBool::new(true);
static HEALTH_CHECKING: AtomicBool = AtomicBool::new(false);
static AUTO_LOCKED_TONIGHT: AtomicBool = AtomicBool::new(false);
static LAST_POWERCFG_EPOCH: AtomicU64 = AtomicU64::new(0);

static TRAY_STATE: Mutex<Option<TrayRuntime>> = Mutex::new(None);

struct TrayRuntime {
    nid: NOTIFYICONDATAW,
    hicon_ok: HICON,
    hicon_warn: HICON,
    wm_taskbar_created: u32,
}

unsafe impl Send for TrayRuntime {}

fn wide_null(s: &str) -> Vec<u16> {
    s.encode_utf16().chain(std::iter::once(0)).collect()
}

fn copy_wide_fixed(dst: &mut [u16], s: &str) {
    for slot in dst.iter_mut() {
        *slot = 0;
    }
    let max_chars = dst.len().saturating_sub(1);
    for (i, code) in s.encode_utf16().take(max_chars).enumerate() {
        dst[i] = code;
    }
}

fn mono_ms() -> u64 {
    static BOOT: std::sync::OnceLock<Instant> = std::sync::OnceLock::new();
    BOOT.get_or_init(Instant::now).elapsed().as_millis() as u64
}

fn epoch_secs() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs()
}

pub fn attach_cli_console() {
    unsafe {
        let h_out = GetStdHandle(STD_OUTPUT_HANDLE);
        if h_out.is_null() || h_out == INVALID_HANDLE_VALUE {
            if AttachConsole(ATTACH_PARENT_PROCESS) != 0 {
                let _ = SetConsoleOutputCP(65001);
            }
        } else {
            let _ = SetConsoleOutputCP(65001);
        }
    }
}

fn notify_file() -> PathBuf {
    env::temp_dir().join("kem_rust_notify.txt")
}

fn timer_file() -> PathBuf {
    env::temp_dir().join("kem_power_timer.txt")
}

pub fn ensure_embedded_icons(base_dir: &Path) -> (PathBuf, PathBuf, PathBuf, PathBuf) {
    let dir = base_dir.join("assets");
    let target = if fs::create_dir_all(&dir).is_ok() {
        dir
    } else {
        let fallback = config_dir().join("icons");
        let _ = fs::create_dir_all(&fallback);
        fallback
    };

    let p_ok = target.join("guard_ok.ico");
    let p_warn = target.join("guard_warn.ico");
    let p_soft = target.join("soft_off.ico");
    let p_hard = target.join("hard_off.ico");

    if !p_ok.exists() {
        let _ = fs::write(&p_ok, ICO_GUARD_OK);
    }
    if !p_warn.exists() {
        let _ = fs::write(&p_warn, ICO_GUARD_WARN);
    }
    if !p_soft.exists() {
        let _ = fs::write(&p_soft, ICO_SOFT_OFF);
    }
    if !p_hard.exists() {
        let _ = fs::write(&p_hard, ICO_HARD_OFF);
    }
    (p_ok, p_warn, p_soft, p_hard)
}

unsafe fn load_hicon(path: &Path) -> HICON {
    let w = wide_null(&path.to_string_lossy());
    let h = LoadImageW(
        null_mut(),
        w.as_ptr(),
        IMAGE_ICON,
        0,
        0,
        LR_LOADFROMFILE | LR_DEFAULTSIZE,
    );
    if !h.is_null() {
        h as HICON
    } else {
        LoadIconW(null_mut(), IDI_SHIELD)
    }
}

pub fn assert_keep_awake() {
    unsafe {
        SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_AWAYMODE_REQUIRED);
    }
}

pub fn release_keep_awake() {
    unsafe {
        SetThreadExecutionState(ES_CONTINUOUS);
    }
}

pub fn monitor_power_off() {
    assert_keep_awake();
    unsafe {
        SendNotifyMessageW(0xFFFFusize as HWND, WM_SYSCOMMAND, SC_MONITORPOWER as WPARAM, 2);
    }
}

pub fn monitor_power_on() {
    unsafe {
        SendNotifyMessageW(0xFFFFusize as HWND, WM_SYSCOMMAND, SC_MONITORPOWER as WPARAM, -1);
        mouse_event(MOUSEEVENTF_MOVE, 1, 0, 0, 0);
        mouse_event(MOUSEEVENTF_MOVE, -1, 0, 0, 0);
    }
}

fn run_hidden(prog: &str, args: &[&str]) -> bool {
    Command::new(prog)
        .args(args)
        .creation_flags(CREATE_NO_WINDOW)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()
        .map(|s| s.success())
        .unwrap_or(false)
}

pub fn configure_powercfg_lid(force: bool) {
    assert_keep_awake();
    let now = epoch_secs();
    let prev = LAST_POWERCFG_EPOCH.load(Ordering::Relaxed);
    if !force && prev > 0 && now.saturating_sub(prev) < 1800 {
        return;
    }
    LAST_POWERCFG_EPOCH.store(now, Ordering::Relaxed);
    thread::spawn(|| {
        let _ = run_hidden(
            "powercfg",
            &["/setacvalueindex", "SCHEME_CURRENT", "SUB_BUTTONS", "LIDACTION", "0"],
        );
        let _ = run_hidden(
            "powercfg",
            &["/setdcvalueindex", "SCHEME_CURRENT", "SUB_BUTTONS", "LIDACTION", "0"],
        );
        let _ = run_hidden("powercfg", &["/change", "standby-timeout-ac", "0"]);
        let _ = run_hidden("powercfg", &["/change", "standby-timeout-dc", "0"]);
        let _ = run_hidden("powercfg", &["/setactive", "SCHEME_CURRENT"]);
    });
}

fn has_route() -> bool {
    for target in ["1.1.1.1:53", "8.8.8.8:53"] {
        if let Ok(addr) = target.parse::<SocketAddr>() {
            if TcpStream::connect_timeout(&addr, Duration::from_millis(1400)).is_ok() {
                return true;
            }
        }
    }
    false
}

pub fn check_and_heal_network(auto_heal: bool) -> (bool, String) {
    if has_route() {
        NETWORK_OK.store(true, Ordering::Relaxed);
        return (true, tr("wifi_ok").to_string());
    }
    if auto_heal {
        if let Ok(out) = Command::new("netsh")
            .args(["wlan", "show", "profiles"])
            .creation_flags(CREATE_NO_WINDOW)
            .output()
        {
            let txt = String::from_utf8_lossy(&out.stdout);
            let mut profiles = Vec::new();
            for line in txt.lines() {
                if let Some((_, right)) = line.split_once(':') {
                    let p = right.trim();
                    if !p.is_empty() && !profiles.contains(&p.to_string()) {
                        profiles.push(p.to_string());
                    }
                }
            }
            for prof in profiles.into_iter().take(2) {
                let arg = format!("name={}", prof);
                let _ = run_hidden("netsh", &["wlan", "connect", &arg]);
                thread::sleep(Duration::from_millis(1800));
                if has_route() {
                    NETWORK_OK.store(true, Ordering::Relaxed);
                    return (true, tr("wifi_healed").to_string());
                }
            }
        }
    }
    NETWORK_OK.store(false, Ordering::Relaxed);
    (false, tr("wifi_down").to_string())
}

pub fn is_startup_enabled() -> bool {
    unsafe {
        let mut hkey: HKEY = null_mut();
        let sub = wide_null(STARTUP_REG_SUBKEY);
        if RegOpenKeyExW(HKEY_CURRENT_USER, sub.as_ptr(), 0, KEY_READ, &mut hkey) != 0 {
            return false;
        }
        let val_name = wide_null(STARTUP_REG_VALUE);
        let mut buf = [0u16; 512];
        let mut byte_len = (buf.len() * 2) as u32;
        let mut reg_type = 0u32;
        let status = RegQueryValueExW(
            hkey,
            val_name.as_ptr(),
            null_mut(),
            &mut reg_type,
            buf.as_mut_ptr() as *mut u8,
            &mut byte_len,
        );
        RegCloseKey(hkey);
        status == 0 && byte_len > 4
    }
}

pub fn set_startup_enabled(enable: bool) -> bool {
    unsafe {
        let mut hkey: HKEY = null_mut();
        let sub = wide_null(STARTUP_REG_SUBKEY);
        if RegOpenKeyExW(HKEY_CURRENT_USER, sub.as_ptr(), 0, KEY_SET_VALUE, &mut hkey) != 0 {
            return false;
        }
        let val_name = wide_null(STARTUP_REG_VALUE);
        let ok = if enable {
            let Ok(exe) = env::current_exe() else {
                RegCloseKey(hkey);
                return false;
            };
            let cmd = format!("\"{}\" watchdog", exe.display());
            let wcmd = wide_null(&cmd);
            RegSetValueExW(
                hkey,
                val_name.as_ptr(),
                0,
                REG_SZ,
                wcmd.as_ptr() as *const u8,
                (wcmd.len() * 2) as u32,
            ) == 0
        } else {
            let res = RegDeleteValueW(hkey, val_name.as_ptr());
            res == 0 || res == 2
        };
        RegCloseKey(hkey);
        ok
    }
}

pub fn find_tray_hwnd() -> HWND {
    unsafe {
        let cls = wide_null(TRAY_CLASS);
        FindWindowW(cls.as_ptr(), null())
    }
}

pub fn find_standalone_lock_hwnd() -> HWND {
    unsafe {
        let cls = wide_null(STANDALONE_LOCK_CLASS);
        FindWindowW(cls.as_ptr(), null())
    }
}

pub fn notify(title: &str, body: &str, urgency: &str) {
    let tray = find_tray_hwnd();
    if !tray.is_null() {
        let payload = format!(
            "{}\n{}\n{}",
            urgency,
            title.replace('\n', " "),
            body
        );
        let _ = fs::write(notify_file(), payload);
        unsafe {
            PostMessageW(tray, WM_APP_NOTIFY, 0, 0);
        }
        return;
    }
    if let Ok(exe) = env::current_exe() {
        let _ = Command::new(exe)
            .args(["--win-balloon", title, body, urgency])
            .creation_flags(CREATE_NO_WINDOW | DETACHED_PROCESS)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn();
    }
}

pub fn notify_tray_refresh() {
    let tray = find_tray_hwnd();
    if !tray.is_null() {
        unsafe {
            PostMessageW(tray, WM_APP_REFRESH, 0, 0);
        }
    }
}

pub fn run_standalone_balloon(title: &str, body: &str, urgency: &str) {
    unsafe {
        let (p_ok, p_warn, _, _) = ensure_embedded_icons(&config_dir());
        let hicon = load_hicon(if urgency == "warning" { &p_warn } else { &p_ok });
        let hinst = GetModuleHandleW(null());
        let cls = wide_null(&format!("KemRustBalloon_{}", std::process::id()));

        let mut wc: WNDCLASSEXW = std::mem::zeroed();
        wc.cbSize = std::mem::size_of::<WNDCLASSEXW>() as u32;
        wc.lpfnWndProc = Some(DefWindowProcW);
        wc.hInstance = hinst;
        wc.lpszClassName = cls.as_ptr();
        RegisterClassExW(&wc);

        let hwnd = CreateWindowExW(0, cls.as_ptr(), cls.as_ptr(), 0, 0, 0, 0, 0, null_mut(), null_mut(), hinst, null());
        let mut nid: NOTIFYICONDATAW = std::mem::zeroed();
        nid.cbSize = std::mem::size_of::<NOTIFYICONDATAW>() as u32;
        nid.hWnd = hwnd;
        nid.uID = 99;
        nid.uFlags = NIF_ICON | NIF_TIP | NIF_INFO;
        nid.hIcon = hicon;
        copy_wide_fixed(&mut nid.szTip, "Turn Off Screen");
        copy_wide_fixed(&mut nid.szInfoTitle, title);
        copy_wide_fixed(&mut nid.szInfo, body);
        nid.dwInfoFlags = if urgency == "warning" { NIIF_WARNING } else { NIIF_INFO };

        Shell_NotifyIconW(NIM_ADD, &nid);
        thread::sleep(Duration::from_millis(2600));
        Shell_NotifyIconW(NIM_DELETE, &nid);
        DestroyIcon(hicon);
        DestroyWindow(hwnd);
        UnregisterClassW(cls.as_ptr(), hinst);
    }
}

unsafe extern "system" fn mouse_ll_proc(code: i32, wparam: WPARAM, lparam: LPARAM) -> LRESULT {
    if code >= 0 && lparam != 0 && HARD_LOCK_ACTIVE.load(Ordering::Relaxed) {
        let ms = &*(lparam as *const MSLLHOOKSTRUCT);
        if (ms.flags & LLMHF_INJECTED) == 0 {
            let hwnd = ACTIVE_HWND.load(Ordering::Relaxed) as HWND;
            if !hwnd.is_null() {
                PostMessageW(hwnd, WM_APP_REOFF, 0, 0);
            }
            return 1;
        }
    }
    CallNextHookEx(null_mut(), code, wparam, lparam)
}

unsafe extern "system" fn kbd_ll_proc(code: i32, wparam: WPARAM, lparam: LPARAM) -> LRESULT {
    if code >= 0
        && lparam != 0
        && HARD_LOCK_ACTIVE.load(Ordering::Relaxed)
        && (wparam as u32 == WM_KEYDOWN || wparam as u32 == WM_SYSKEYDOWN)
    {
        let kb = &*(lparam as *const KBDLLHOOKSTRUCT);
        let elapsed = mono_ms().saturating_sub(HARD_LOCK_START_MS.load(Ordering::Relaxed));
        if (kb.flags & LLKHF_INJECTED) == 0 && elapsed > 650 {
            LAST_WAKE_MS.store(mono_ms(), Ordering::Relaxed);
            let hwnd = ACTIVE_HWND.load(Ordering::Relaxed) as HWND;
            if !hwnd.is_null() {
                PostMessageW(hwnd, WM_APP_WAKE, 1, 0);
            }
            let vk = kb.vkCode;
            let is_mod = matches!(
                vk,
                0x10 | 0x11 | 0x12 | 0x5B | 0x5C | 0xA0 | 0xA1 | 0xA2 | 0xA3 | 0xA4 | 0xA5
            );
            if !is_mod {
                return 1;
            }
        }
    }
    CallNextHookEx(null_mut(), code, wparam, lparam)
}

unsafe fn engage_inproc_hard_lock(hwnd: HWND) {
    if HARD_LOCK_ACTIVE.load(Ordering::Relaxed) {
        return;
    }
    HARD_LOCK_START_MS.store(mono_ms(), Ordering::Relaxed);
    HARD_LOCK_ACTIVE.store(true, Ordering::Relaxed);

    let mh = SetWindowsHookExW(WH_MOUSE_LL, Some(mouse_ll_proc), null_mut(), 0);
    let kh = SetWindowsHookExW(WH_KEYBOARD_LL, Some(kbd_ll_proc), null_mut(), 0);
    MOUSE_HOOK_HANDLE.store(mh as isize, Ordering::Relaxed);
    KBD_HOOK_HANDLE.store(kh as isize, Ordering::Relaxed);

    SetTimer(hwnd, TIMER_HARD_INITIAL, 750, None);
    SetTimer(hwnd, TIMER_HARD_KEEP_OFF, 1500, None);
}

unsafe fn release_inproc_hard_lock(hwnd: HWND, show_toast: bool) {
    if !HARD_LOCK_ACTIVE.swap(false, Ordering::Relaxed) {
        return;
    }
    LAST_WAKE_MS.store(mono_ms(), Ordering::Relaxed);
    KillTimer(hwnd, TIMER_HARD_INITIAL);
    KillTimer(hwnd, TIMER_HARD_KEEP_OFF);
    KillTimer(hwnd, TIMER_HARD_DEBOUNCE);

    let mh = MOUSE_HOOK_HANDLE.swap(0, Ordering::Relaxed) as HHOOK;
    if !mh.is_null() {
        UnhookWindowsHookEx(mh);
    }
    let kh = KBD_HOOK_HANDLE.swap(0, Ordering::Relaxed) as HHOOK;
    if !kh.is_null() {
        UnhookWindowsHookEx(kh);
    }
    monitor_power_on();
    if show_toast {
        show_tray_balloon(tr("wake_title"), tr("wake_body"), false);
    }
}

pub fn wake_screen(show_notify: bool) {
    let tray = find_tray_hwnd();
    if !tray.is_null() {
        unsafe {
            PostMessageW(tray, WM_APP_WAKE, if show_notify { 1 } else { 0 }, 0);
        }
    }
    let standalone = find_standalone_lock_hwnd();
    if !standalone.is_null() {
        unsafe {
            PostMessageW(standalone, WM_CLOSE, 0, 0);
        }
        return;
    }
    monitor_power_on();
    if show_notify && tray.is_null() {
        notify(tr("wake_title"), tr("wake_body"), "normal");
    }
}

pub fn soft_screen_off() {
    let tray = find_tray_hwnd();
    if !tray.is_null() {
        unsafe {
            PostMessageW(tray, WM_APP_SOFT, 0, 0);
        }
        return;
    }
    if !find_standalone_lock_hwnd().is_null() {
        wake_screen(true);
        return;
    }
    configure_powercfg_lid(false);
    let (_, summary) = check_and_heal_network(true);
    notify(
        tr("soft_title"),
        &format!("{}\n{}", summary, tr("soft_hint")),
        "normal",
    );
    thread::sleep(Duration::from_millis(950));
    monitor_power_off();
}

pub fn hard_screen_off(max_seconds: u64) {
    let tray = find_tray_hwnd();
    if max_seconds == 0 && !tray.is_null() {
        unsafe {
            PostMessageW(tray, WM_APP_TOGGLE_HARD, 0, 0);
        }
        return;
    }

    let existing = find_standalone_lock_hwnd();
    if !existing.is_null() {
        unsafe {
            PostMessageW(existing, WM_CLOSE, 0, 0);
        }
        return;
    }

    configure_powercfg_lid(false);
    let (_, summary) = check_and_heal_network(true);
    notify(
        tr("hard_title"),
        &format!("{}\n{}", summary, tr("hard_hint")),
        "normal",
    );

    unsafe {
        let hinst = GetModuleHandleW(null());
        let cls = wide_null(STANDALONE_LOCK_CLASS);
        let mut wc: WNDCLASSEXW = std::mem::zeroed();
        wc.cbSize = std::mem::size_of::<WNDCLASSEXW>() as u32;
        wc.lpfnWndProc = Some(standalone_lock_proc);
        wc.hInstance = hinst;
        wc.lpszClassName = cls.as_ptr();
        RegisterClassExW(&wc);

        let hwnd = CreateWindowExW(
            0,
            cls.as_ptr(),
            cls.as_ptr(),
            0,
            0,
            0,
            0,
            0,
            null_mut(),
            null_mut(),
            hinst,
            null(),
        );
        if hwnd.is_null() {
            UnregisterClassW(cls.as_ptr(), hinst);
            return;
        }
        ACTIVE_HWND.store(hwnd as isize, Ordering::Relaxed);
        engage_inproc_hard_lock(hwnd);
        if max_seconds > 0 {
            SetTimer(hwnd, TIMER_MAX_STANDALONE, (max_seconds * 1000) as u32, None);
        }

        let mut msg: MSG = std::mem::zeroed();
        while GetMessageW(&mut msg, null_mut(), 0, 0) > 0 {
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }

        release_inproc_hard_lock(hwnd, false);
        ACTIVE_HWND.store(0, Ordering::Relaxed);
        UnregisterClassW(cls.as_ptr(), hinst);
    }
    notify(tr("wake_title"), tr("wake_body"), "normal");
}

unsafe extern "system" fn standalone_lock_proc(
    hwnd: HWND,
    msg: u32,
    wparam: WPARAM,
    lparam: LPARAM,
) -> LRESULT {
    match msg {
        WM_APP_REOFF => {
            SetTimer(hwnd, TIMER_HARD_DEBOUNCE, 250, None);
            0
        }
        WM_APP_WAKE => {
            DestroyWindow(hwnd);
            0
        }
        WM_TIMER => {
            if wparam == TIMER_HARD_INITIAL || wparam == TIMER_HARD_DEBOUNCE {
                KillTimer(hwnd, wparam);
                monitor_power_off();
            } else if wparam == TIMER_HARD_KEEP_OFF {
                monitor_power_off();
            } else if wparam == TIMER_MAX_STANDALONE {
                KillTimer(hwnd, TIMER_MAX_STANDALONE);
                DestroyWindow(hwnd);
            }
            0
        }
        WM_CLOSE | WM_ENDSESSION => {
            DestroyWindow(hwnd);
            0
        }
        WM_DESTROY => {
            PostQuitMessage(0);
            0
        }
        _ => DefWindowProcW(hwnd, msg, wparam, lparam),
    }
}

fn active_timer_summary() -> Option<(String, u64, bool)> {
    let raw = fs::read_to_string(timer_file()).ok()?;
    let parts: Vec<&str> = raw.trim().split('|').collect();
    if parts.len() < 2 {
        return None;
    }
    let action = parts[0].to_string();
    let deadline: u64 = parts[1].parse().ok()?;
    let warned = parts.get(2).copied().unwrap_or("0") == "1";
    Some((action, deadline, warned))
}

pub fn schedule_timer(action: &str, minutes: u64, turn_off_now: bool) {
    if action == "cancel" {
        let _ = fs::remove_file(timer_file());
        notify_tray_refresh();
        println!("{}", tr("timer_cancelled_body"));
        notify(tr("timer_cancelled_title"), tr("timer_cancelled_body"), "normal");
        return;
    }
    let deadline = epoch_secs() + minutes.max(1) * 60;
    let _ = fs::write(timer_file(), format!("{}|{}|0", action, deadline));
    notify_tray_refresh();
    let body = format!(
        "Scheduled {} in {} minutes (60s safety warning enabled).",
        action.to_uppercase(),
        minutes.max(1)
    );
    println!("{}", body);
    notify(tr("timer_armed_title"), &body, "normal");
    if turn_off_now {
        soft_screen_off();
    }
}

pub fn show_status() {
    configure_powercfg_lid(true);
    let (ok, net_line) = check_and_heal_network(true);
    let guard_line = if !find_tray_hwnd().is_null() {
        tr("guard_on")
    } else {
        tr("guard_off")
    };
    let startup_line = if is_startup_enabled() {
        tr("startup_on_line")
    } else {
        tr("startup_off_line")
    };
    let mut lines = vec![
        net_line,
        guard_line.to_string(),
        tr("lid_on").to_string(),
        startup_line.to_string(),
    ];
    if let Some((act, dl, _)) = active_timer_summary() {
        let rem = dl.saturating_sub(epoch_secs());
        lines.push(format!("⏱️ Active Timer: {} in {}m {}s", act.to_uppercase(), rem / 60, rem % 60));
    }
    let msg = lines.join("\n");
    println!("{}", msg);
    notify(tr("status_title"), &msg, if ok { "normal" } else { "warning" });
}

fn build_tooltip_string() -> String {
    let net = if NETWORK_OK.load(Ordering::Relaxed) {
        tr("wifi_ok")
    } else {
        tr("wifi_down")
    };
    let mut tip = format!("{}\n{}\n💻 Clamshell 24/7: ON", tr("tooltip_header"), net);
    if let Some((act, dl, _)) = active_timer_summary() {
        let rem = dl.saturating_sub(epoch_secs());
        tip.push_str(&format!("\n⏱️ {}: {}m", act.to_uppercase(), (rem + 59) / 60));
    }
    tip
}

unsafe fn refresh_tray_icon(is_add: bool) {
    let Ok(mut guard) = TRAY_STATE.lock() else {
        return;
    };
    let Some(rt) = guard.as_mut() else {
        return;
    };
    rt.nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP;
    rt.nid.hIcon = if NETWORK_OK.load(Ordering::Relaxed) {
        rt.hicon_ok
    } else {
        rt.hicon_warn
    };
    copy_wide_fixed(&mut rt.nid.szTip, &build_tooltip_string());
    Shell_NotifyIconW(if is_add { NIM_ADD } else { NIM_MODIFY }, &rt.nid);
}

unsafe fn show_tray_balloon(title: &str, body: &str, is_warn: bool) {
    let Ok(mut guard) = TRAY_STATE.lock() else {
        return;
    };
    let Some(rt) = guard.as_mut() else {
        return;
    };
    rt.nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP | NIF_INFO;
    rt.nid.hIcon = if NETWORK_OK.load(Ordering::Relaxed) {
        rt.hicon_ok
    } else {
        rt.hicon_warn
    };
    copy_wide_fixed(&mut rt.nid.szTip, &build_tooltip_string());
    copy_wide_fixed(&mut rt.nid.szInfoTitle, title);
    copy_wide_fixed(&mut rt.nid.szInfo, body);
    rt.nid.dwInfoFlags = if is_warn { NIIF_WARNING } else { NIIF_INFO };
    Shell_NotifyIconW(NIM_MODIFY, &rt.nid);
    rt.nid.szInfoTitle[0] = 0;
    rt.nid.szInfo[0] = 0;
}

fn spawn_async_health_check(hwnd_val: isize) {
    if HEALTH_CHECKING.swap(true, Ordering::Relaxed) {
        return;
    }
    thread::spawn(move || {
        let _ = check_and_heal_network(true);
        HEALTH_CHECKING.store(false, Ordering::Relaxed);
        if hwnd_val != 0 {
            unsafe {
                PostMessageW(hwnd_val as HWND, WM_APP_REFRESH, 0, 0);
            }
        }
    });
}

fn local_now_minutes() -> u32 {
    unsafe {
        let mut st: SYSTEMTIME = std::mem::zeroed();
        GetLocalTime(&mut st);
        (st.wHour as u32) * 60 + (st.wMinute as u32)
    }
}

unsafe fn evaluate_timers_and_schedule(hwnd: HWND) {
    // 1. Check active Sleep / Shutdown countdown timer
    if let Some((action, deadline, warned)) = active_timer_summary() {
        let now = epoch_secs();
        if now >= deadline {
            let _ = fs::remove_file(timer_file());
            release_inproc_hard_lock(hwnd, false);
            if action == "sleep" {
                SetSuspendState(0, 0, 0);
            } else if action == "shutdown" {
                let _ = run_hidden("shutdown", &["/s", "/t", "0"]);
            }
        } else if !warned && (deadline - now) <= 60 {
            let _ = fs::write(timer_file(), format!("{}|{}|1", action, deadline));
            release_inproc_hard_lock(hwnd, false);
            monitor_power_on();
            show_tray_balloon(tr("timer_warn60_title"), tr("timer_warn60_body"), true);
        }
        refresh_tray_icon(false);
    }

    // 2. Check Auto Night-Lock (Quiet Hours, e.g. 23:30 -> 06:30)
    let cfg = load_config();
    if cfg.quiet_hours_enabled {
        let in_quiet = is_within_quiet_window(local_now_minutes(), &cfg.quiet_start, &cfg.quiet_end);
        if in_quiet && !AUTO_LOCKED_TONIGHT.load(Ordering::Relaxed) && !HARD_LOCK_ACTIVE.load(Ordering::Relaxed) {
            AUTO_LOCKED_TONIGHT.store(true, Ordering::Relaxed);
            show_tray_balloon(tr("hard_title"), tr("hard_hint"), false);
            engage_inproc_hard_lock(hwnd);
        } else if !in_quiet && AUTO_LOCKED_TONIGHT.load(Ordering::Relaxed) {
            AUTO_LOCKED_TONIGHT.store(false, Ordering::Relaxed);
            if HARD_LOCK_ACTIVE.load(Ordering::Relaxed) {
                release_inproc_hard_lock(hwnd, false);
            }
        }
    }
}

unsafe fn open_tray_popup_menu(hwnd: HWND) {
    let hmenu = CreatePopupMenu();
    if hmenu.is_null() {
        return;
    }

    let hdr = if NETWORK_OK.load(Ordering::Relaxed) {
        tr("tray_header_ok")
    } else {
        tr("tray_header_warn")
    };
    AppendMenuW(hmenu, MF_STRING | MF_DISABLED | MF_GRAYED, 0, wide_null(hdr).as_ptr());
    AppendMenuW(
        hmenu,
        MF_STRING | MF_DISABLED | MF_GRAYED,
        0,
        wide_null(tr("tray_lid")).as_ptr(),
    );
    if let Some((act, dl, _)) = active_timer_summary() {
        let rem = dl.saturating_sub(epoch_secs());
        let line = format!("⏱️ Active {}: {}m {}s remaining", act.to_uppercase(), rem / 60, rem % 60);
        AppendMenuW(hmenu, MF_STRING | MF_DISABLED | MF_GRAYED, 0, wide_null(&line).as_ptr());
    }
    AppendMenuW(hmenu, MF_SEPARATOR, 0, null());

    AppendMenuW(hmenu, MF_STRING, MENU_SOFT, wide_null(tr("tray_soft")).as_ptr());
    let hard_lbl = if HARD_LOCK_ACTIVE.load(Ordering::Relaxed) {
        tr("tray_wake")
    } else {
        tr("tray_hard")
    };
    AppendMenuW(hmenu, MF_STRING, MENU_HARD, wide_null(hard_lbl).as_ptr());
    AppendMenuW(hmenu, MF_STRING, MENU_WAKE, wide_null(tr("tray_wake")).as_ptr());

    // Submenu: Smart Power Timer (Sleep / Shutdown)
    let hsub = CreatePopupMenu();
    if !hsub.is_null() {
        AppendMenuW(hsub, MF_STRING, MENU_TIMER_SLEEP_30, wide_null(tr("timer_sleep_30")).as_ptr());
        AppendMenuW(hsub, MF_STRING, MENU_TIMER_SLEEP_60, wide_null(tr("timer_sleep_60")).as_ptr());
        AppendMenuW(hsub, MF_STRING, MENU_TIMER_SLEEP_120, wide_null(tr("timer_sleep_120")).as_ptr());
        AppendMenuW(hsub, MF_SEPARATOR, 0, null());
        AppendMenuW(hsub, MF_STRING, MENU_TIMER_SHUT_30, wide_null(tr("timer_shut_30")).as_ptr());
        AppendMenuW(hsub, MF_STRING, MENU_TIMER_SHUT_60, wide_null(tr("timer_shut_60")).as_ptr());
        AppendMenuW(hsub, MF_STRING, MENU_TIMER_SHUT_120, wide_null(tr("timer_shut_120")).as_ptr());
        AppendMenuW(hsub, MF_STRING, MENU_TIMER_SHUT_240, wide_null(tr("timer_shut_240")).as_ptr());
        AppendMenuW(hsub, MF_SEPARATOR, 0, null());
        AppendMenuW(hsub, MF_STRING, MENU_TIMER_CANCEL, wide_null(tr("timer_cancel")).as_ptr());
        AppendMenuW(
            hmenu,
            MF_POPUP,
            hsub as usize,
            wide_null(tr("tray_timer_menu")).as_ptr(),
        );
    }

    let cfg = load_config();
    let quiet_flags = MF_STRING | if cfg.quiet_hours_enabled { MF_CHECKED } else { 0 };
    let quiet_lbl = if cfg.quiet_hours_enabled {
        tr("tray_quiet_on")
    } else {
        tr("tray_quiet_off")
    };
    AppendMenuW(hmenu, quiet_flags, MENU_QUIET, wide_null(quiet_lbl).as_ptr());

    AppendMenuW(hmenu, MF_SEPARATOR, 0, null());
    AppendMenuW(hmenu, MF_STRING, MENU_STATUS, wide_null(tr("tray_status")).as_ptr());

    let st_on = is_startup_enabled();
    let st_flags = MF_STRING | if st_on { MF_CHECKED } else { 0 };
    let st_lbl = if st_on {
        tr("tray_startup_on")
    } else {
        tr("tray_startup_off")
    };
    AppendMenuW(hmenu, st_flags, MENU_STARTUP, wide_null(st_lbl).as_ptr());
    AppendMenuW(hmenu, MF_STRING, MENU_INSTALL, wide_null(tr("tray_install")).as_ptr());
    AppendMenuW(hmenu, MF_STRING, MENU_LANG, wide_null(tr("tray_lang")).as_ptr());

    AppendMenuW(hmenu, MF_SEPARATOR, 0, null());
    AppendMenuW(hmenu, MF_STRING, MENU_EXIT, wide_null(tr("tray_exit")).as_ptr());

    let mut pt: POINT = std::mem::zeroed();
    GetCursorPos(&mut pt);
    SetForegroundWindow(hwnd);
    let cmd = TrackPopupMenu(
        hmenu,
        TPM_RIGHTBUTTON | TPM_BOTTOMALIGN | TPM_RETURNCMD | TPM_NONOTIFY,
        pt.x,
        pt.y,
        0,
        hwnd,
        null(),
    ) as usize;
    PostMessageW(hwnd, 0, 0, 0);
    DestroyMenu(hmenu);

    if cmd != 0 {
        handle_tray_command(hwnd, cmd);
    }
}

unsafe fn handle_tray_command(hwnd: HWND, cmd: usize) {
    match cmd {
        MENU_SOFT => {
            if HARD_LOCK_ACTIVE.load(Ordering::Relaxed) {
                release_inproc_hard_lock(hwnd, true);
            } else {
                show_tray_balloon(tr("soft_title"), tr("soft_hint"), false);
                SetTimer(hwnd, TIMER_SOFT_DELAY, 950, None);
            }
        }
        MENU_HARD => {
            if HARD_LOCK_ACTIVE.load(Ordering::Relaxed) {
                release_inproc_hard_lock(hwnd, true);
            } else if mono_ms().saturating_sub(LAST_WAKE_MS.load(Ordering::Relaxed)) > 650 {
                show_tray_balloon(tr("hard_title"), tr("hard_hint"), false);
                engage_inproc_hard_lock(hwnd);
            }
        }
        MENU_WAKE => {
            release_inproc_hard_lock(hwnd, false);
            monitor_power_on();
            show_tray_balloon(tr("wake_title"), tr("wake_body"), false);
        }
        MENU_STATUS => {
            if let Ok(exe) = env::current_exe() {
                let _ = Command::new(exe)
                    .arg("status")
                    .creation_flags(CREATE_NO_WINDOW | DETACHED_PROCESS)
                    .spawn();
            }
        }
        MENU_STARTUP => {
            let next = !is_startup_enabled();
            set_startup_enabled(next);
            show_tray_balloon(
                if next { tr("startup_on_title") } else { tr("startup_off_title") },
                if next { tr("startup_on_body") } else { tr("startup_off_body") },
                false,
            );
        }
        MENU_QUIET => {
            let enabled = toggle_quiet_hours();
            show_tray_balloon(
                if enabled { tr("tray_quiet_on") } else { tr("tray_quiet_off") },
                if enabled { tr("quiet_on_body") } else { tr("quiet_off_body") },
                false,
            );
        }
        MENU_INSTALL => {
            install_to_system(true, false);
            show_tray_balloon(tr("installed_title"), tr("installed_body"), false);
        }
        MENU_LANG => {
            let next = if load_config().language == "en" { "vi" } else { "en" };
            set_language(next);
            refresh_tray_icon(false);
            show_tray_balloon(tr("lang_switched_title"), tr("lang_switched_body"), false);
        }
        MENU_TIMER_SLEEP_30 => arm_tray_timer(hwnd, "sleep", 30),
        MENU_TIMER_SLEEP_60 => arm_tray_timer(hwnd, "sleep", 60),
        MENU_TIMER_SLEEP_120 => arm_tray_timer(hwnd, "sleep", 120),
        MENU_TIMER_SHUT_30 => arm_tray_timer(hwnd, "shutdown", 30),
        MENU_TIMER_SHUT_60 => arm_tray_timer(hwnd, "shutdown", 60),
        MENU_TIMER_SHUT_120 => arm_tray_timer(hwnd, "shutdown", 120),
        MENU_TIMER_SHUT_240 => arm_tray_timer(hwnd, "shutdown", 240),
        MENU_TIMER_CANCEL => {
            let _ = fs::remove_file(timer_file());
            refresh_tray_icon(false);
            show_tray_balloon(tr("timer_cancelled_title"), tr("timer_cancelled_body"), false);
        }
        MENU_EXIT => {
            PostMessageW(hwnd, WM_CLOSE, 0, 0);
        }
        _ => {}
    }
}

unsafe fn arm_tray_timer(hwnd: HWND, action: &str, minutes: u64) {
    let deadline = epoch_secs() + minutes * 60;
    let _ = fs::write(timer_file(), format!("{}|{}|0", action, deadline));
    refresh_tray_icon(false);
    let body = format!(
        "Screen turning off now • {} in {} min (60s safety alert enabled).",
        action.to_uppercase(),
        minutes
    );
    show_tray_balloon(tr("timer_armed_title"), &body, false);
    SetTimer(hwnd, TIMER_SOFT_DELAY, 1100, None);
}

unsafe extern "system" fn tray_wnd_proc(
    hwnd: HWND,
    msg: u32,
    wparam: WPARAM,
    lparam: LPARAM,
) -> LRESULT {
    let taskbar_msg = TRAY_STATE
        .lock()
        .ok()
        .and_then(|g| g.as_ref().map(|r| r.wm_taskbar_created))
        .unwrap_or(0);
    if taskbar_msg != 0 && msg == taskbar_msg {
        refresh_tray_icon(true);
        return 0;
    }

    match msg {
        WM_TRAYICON => {
            let ev = (lparam as u32) & 0xFFFF;
            if ev == WM_LBUTTONUP || ev == WM_RBUTTONUP || ev == WM_CONTEXTMENU {
                open_tray_popup_menu(hwnd);
            }
            0
        }
        WM_HOTKEY => {
            match wparam as i32 {
                HOTKEY_SOFT => handle_tray_command(hwnd, MENU_SOFT),
                HOTKEY_HARD => handle_tray_command(hwnd, MENU_HARD),
                HOTKEY_STATUS => handle_tray_command(hwnd, MENU_STATUS),
                _ => {}
            }
            0
        }
        WM_APP_REOFF => {
            SetTimer(hwnd, TIMER_HARD_DEBOUNCE, 250, None);
            0
        }
        WM_APP_TOGGLE_HARD => {
            handle_tray_command(hwnd, MENU_HARD);
            0
        }
        WM_APP_SOFT => {
            handle_tray_command(hwnd, MENU_SOFT);
            0
        }
        WM_APP_WAKE => {
            release_inproc_hard_lock(hwnd, wparam != 0);
            monitor_power_on();
            0
        }
        WM_APP_REFRESH => {
            refresh_tray_icon(false);
            0
        }
        WM_APP_NOTIFY => {
            if let Ok(raw) = fs::read_to_string(notify_file()) {
                let mut lines = raw.lines();
                let urg = lines.next().unwrap_or("normal");
                let title = lines.next().unwrap_or("Turn Off Screen");
                let body: String = lines.collect::<Vec<_>>().join("\n");
                show_tray_balloon(title, &body, urg == "warning");
            }
            0
        }
        WM_TIMER => {
            if wparam == TIMER_SOFT_DELAY {
                KillTimer(hwnd, TIMER_SOFT_DELAY);
                monitor_power_off();
            } else if wparam == TIMER_HARD_INITIAL || wparam == TIMER_HARD_DEBOUNCE {
                KillTimer(hwnd, wparam);
                monitor_power_off();
            } else if wparam == TIMER_HARD_KEEP_OFF {
                monitor_power_off();
            } else if wparam == TIMER_POWER_COUNTDOWN {
                evaluate_timers_and_schedule(hwnd);
            } else if wparam == TIMER_WATCHDOG {
                configure_powercfg_lid(false);
                spawn_async_health_check(hwnd as isize);
            }
            0
        }
        WM_POWERBROADCAST => {
            configure_powercfg_lid(false);
            spawn_async_health_check(hwnd as isize);
            0
        }
        WM_CLOSE | WM_ENDSESSION => {
            DestroyWindow(hwnd);
            0
        }
        WM_DESTROY => {
            PostQuitMessage(0);
            0
        }
        _ => DefWindowProcW(hwnd, msg, wparam, lparam),
    }
}

pub fn run_watchdog() {
    let existing = find_tray_hwnd();
    if !existing.is_null() {
        unsafe {
            PostMessageW(existing, WM_CLOSE, 0, 0);
        }
        for _ in 0..25 {
            if find_tray_hwnd().is_null() {
                break;
            }
            thread::sleep(Duration::from_millis(40));
        }
    }

    configure_powercfg_lid(true);
    let exe_dir = env::current_exe()
        .ok()
        .and_then(|p| p.parent().map(|d| d.to_path_buf()))
        .unwrap_or_else(config_dir);
    let (p_ok, p_warn, _, _) = ensure_embedded_icons(&exe_dir);

    unsafe {
        let hicon_ok = load_hicon(&p_ok);
        let hicon_warn = load_hicon(&p_warn);
        let hinst = GetModuleHandleW(null());
        let cls = wide_null(TRAY_CLASS);
        let wm_taskbar_created = RegisterWindowMessageW(wide_null("TaskbarCreated").as_ptr());

        let mut wc: WNDCLASSEXW = std::mem::zeroed();
        wc.cbSize = std::mem::size_of::<WNDCLASSEXW>() as u32;
        wc.lpfnWndProc = Some(tray_wnd_proc);
        wc.hInstance = hinst;
        wc.hIcon = hicon_ok;
        wc.hIconSm = hicon_ok;
        wc.lpszClassName = cls.as_ptr();
        RegisterClassExW(&wc);

        let hwnd = CreateWindowExW(
            0,
            cls.as_ptr(),
            wide_null("Turn Off Screen v3.0 Pure Rust Guard").as_ptr(),
            0,
            0,
            0,
            0,
            0,
            null_mut(),
            null_mut(),
            hinst,
            null(),
        );
        if hwnd.is_null() {
            UnregisterClassW(cls.as_ptr(), hinst);
            return;
        }
        ACTIVE_HWND.store(hwnd as isize, Ordering::Relaxed);

        let mut nid: NOTIFYICONDATAW = std::mem::zeroed();
        nid.cbSize = std::mem::size_of::<NOTIFYICONDATAW>() as u32;
        nid.hWnd = hwnd;
        nid.uID = 1;
        nid.uCallbackMessage = WM_TRAYICON;

        if let Ok(mut g) = TRAY_STATE.lock() {
            *g = Some(TrayRuntime {
                nid,
                hicon_ok,
                hicon_warn,
                wm_taskbar_created,
            });
        }

        let mods = MOD_CONTROL | MOD_ALT | MOD_NOREPEAT;
        RegisterHotKey(hwnd, HOTKEY_SOFT, mods, b'O' as u32);
        RegisterHotKey(hwnd, HOTKEY_HARD, mods, b'K' as u32);
        RegisterHotKey(hwnd, HOTKEY_STATUS, mods, b'S' as u32);

        refresh_tray_icon(true);
        spawn_async_health_check(hwnd as isize);
        SetTimer(hwnd, TIMER_WATCHDOG, 30_000, None);
        SetTimer(hwnd, TIMER_POWER_COUNTDOWN, 5_000, None);

        let mut msg: MSG = std::mem::zeroed();
        while GetMessageW(&mut msg, null_mut(), 0, 0) > 0 {
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }

        release_inproc_hard_lock(hwnd, false);
        UnregisterHotKey(hwnd, HOTKEY_SOFT);
        UnregisterHotKey(hwnd, HOTKEY_HARD);
        UnregisterHotKey(hwnd, HOTKEY_STATUS);
        KillTimer(hwnd, TIMER_WATCHDOG);
        KillTimer(hwnd, TIMER_POWER_COUNTDOWN);

        if let Ok(mut g) = TRAY_STATE.lock() {
            if let Some(rt) = g.take() {
                Shell_NotifyIconW(NIM_DELETE, &rt.nid);
                DestroyIcon(rt.hicon_ok);
                DestroyIcon(rt.hicon_warn);
            }
        }
        ACTIVE_HWND.store(0, Ordering::Relaxed);
        release_keep_awake();
        UnregisterClassW(cls.as_ptr(), hinst);
    }
}

pub fn install_dirs() -> PathBuf {
    env::var("LOCALAPPDATA")
        .map(PathBuf::from)
        .unwrap_or_else(|_| config_dir())
        .join("Programs")
        .join("TurnOffScreen")
}

pub fn install_to_system(silent: bool, spawn_tray_after: bool) {
    if !silent {
        let prompt = "Install Turn Off Screen v3.0.1 (Pure Rust Edition)?\n\n• Ultra-lightweight (<355 KB, ~1.8 MB RAM, 0% CPU)\n• 1 Clean Desktop Shortcut + System Tray Guard\n• Close Laptop Lid Without Sleeping (24/7 Clamshell Guard)\n• Hard Mouse Night-Lock & Smart Power Timers (Ctrl+Alt+O / K / S)";
        let ans = unsafe {
            MessageBoxW(
                null_mut(),
                wide_null(prompt).as_ptr(),
                wide_null("Turn Off Screen v3.0.1 — 1-Click Native Setup").as_ptr(),
                MB_YESNO | MB_ICONQUESTION,
            )
        };
        if ans != IDYES {
            return;
        }
    }

    let target_dir = install_dirs();
    let _ = fs::create_dir_all(&target_dir);
    let target_exe = target_dir.join("TurnOffScreen.exe");
    let uninst_exe = target_dir.join("Uninstall-TurnOffScreen.exe");

    if let Ok(cur_exe) = env::current_exe() {
        let same_path = cur_exe
            .to_string_lossy()
            .eq_ignore_ascii_case(&target_exe.to_string_lossy());
        if !same_path {
            let old_tray = find_tray_hwnd();
            if !old_tray.is_null() {
                unsafe {
                    PostMessageW(old_tray, WM_CLOSE, 0, 0);
                }
                thread::sleep(Duration::from_millis(350));
            }
            let _ = fs::copy(&cur_exe, &target_exe);
        }
        let _ = fs::copy(&cur_exe, &uninst_exe);
    }

    let (p_ok, _, _p_soft, p_hard) = ensure_embedded_icons(&target_dir);
    configure_powercfg_lid(true);

    // Register HKCU Run pointing to installed TurnOffScreen.exe
    unsafe {
        let mut hkey: HKEY = null_mut();
        let sub = wide_null(STARTUP_REG_SUBKEY);
        if RegOpenKeyExW(HKEY_CURRENT_USER, sub.as_ptr(), 0, KEY_SET_VALUE, &mut hkey) == 0 {
            let cmd = format!("\"{}\" watchdog", target_exe.display());
            let wcmd = wide_null(&cmd);
            let _ = RegSetValueExW(
                hkey,
                wide_null(STARTUP_REG_VALUE).as_ptr(),
                0,
                REG_SZ,
                wcmd.as_ptr() as *const u8,
                (wcmd.len() * 2) as u32,
            );
            RegCloseKey(hkey);
        }
    }

    let ps = format!(
        "$ws = New-Object -ComObject WScript.Shell; \
         $desk = [Environment]::GetFolderPath('Desktop'); \
         $sm = Join-Path ([Environment]::GetFolderPath('Programs')) 'Turn Off Screen'; \
         New-Item -ItemType Directory -Force -Path $sm | Out-Null; \
         foreach ($old in @('Turn Off Screen (Soft Mode).lnk','Hard Screen Lock (Press Key to Wake).lnk','Turn Off Screen 24-7 Tray Guard.lnk')) {{ \
           Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $desk $old) \
         }}; \
         $dlnk = $ws.CreateShortcut((Join-Path $desk 'Turn Off Screen.lnk')); \
         $dlnk.TargetPath = '{}'; \
         $dlnk.Arguments = ''; \
         $dlnk.WorkingDirectory = '{}'; \
         $dlnk.IconLocation = '{}'; \
         $dlnk.Save(); \
         $smItems = @( \
           @{{N='Turn Off Screen.lnk';A='';I='{}';T='{}'}}, \
           @{{N='Hard Screen Lock (Press Key to Wake).lnk';A='hard-off';I='{}';T='{}'}}, \
           @{{N='Uninstall Turn Off Screen.lnk';A='--uninstall';I='{}';T='{}'}} \
         ); \
         foreach ($it in $smItems) {{ \
           $s = $ws.CreateShortcut((Join-Path $sm $it.N)); \
           $s.TargetPath = $it.T; \
           $s.Arguments = $it.A; \
           $s.WorkingDirectory = '{}'; \
           $s.IconLocation = $it.I; \
           $s.Save() \
         }}",
        target_exe.display(),
        target_dir.display(),
        p_ok.display(),
        p_ok.display(),
        target_exe.display(),
        p_hard.display(),
        target_exe.display(),
        p_ok.display(),
        uninst_exe.display(),
        target_dir.display()
    );
    let _ = run_hidden(
        "powershell",
        &["-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", &ps],
    );

    if spawn_tray_after {
        let _ = Command::new(&target_exe)
            .arg("watchdog")
            .creation_flags(CREATE_NO_WINDOW | DETACHED_PROCESS)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn();
    }

    if !silent {
        let done_msg = "Turn Off Screen v3.0.1 (Pure Rust) is installed and active!\n\n• Desktop Shortcut: Turn Off Screen (1-Click Screen Off & Tray Guard)\n• System Tray Icon: Emerald Shield running in bottom-right tray\n• Close Laptop Lid: Laptop keeps running 24/7\n• Ctrl + Alt + O : Soft Screen Off\n• Ctrl + Alt + K : Hard Screen Lock (Mouse Ignored)\n• Ctrl + Alt + S : System & Network Status";
        unsafe {
            MessageBoxW(
                null_mut(),
                wide_null(done_msg).as_ptr(),
                wide_null("Turn Off Screen — Installed").as_ptr(),
                MB_OK | MB_ICONINFORMATION,
            );
        }
    }
}

pub fn uninstall_from_system(silent: bool) {
    let old_lock = find_standalone_lock_hwnd();
    if !old_lock.is_null() {
        unsafe {
            PostMessageW(old_lock, WM_CLOSE, 0, 0);
        }
    }
    let old_tray = find_tray_hwnd();
    if !old_tray.is_null() {
        unsafe {
            PostMessageW(old_tray, WM_CLOSE, 0, 0);
        }
    }
    set_startup_enabled(false);

    let ps = "$desk = [Environment]::GetFolderPath('Desktop'); \
              $sm = Join-Path ([Environment]::GetFolderPath('Programs')) 'Turn Off Screen'; \
              foreach ($n in @('Turn Off Screen.lnk','Turn Off Screen (Soft Mode).lnk','Hard Screen Lock (Press Key to Wake).lnk','Turn Off Screen 24-7 Tray Guard.lnk')) { \
                Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $desk $n) \
              }; \
              Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $sm";
    let _ = run_hidden(
        "powershell",
        &["-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
    );

    if !silent {
        unsafe {
            MessageBoxW(
                null_mut(),
                wide_null("Turn Off Screen shortcuts, tray daemon, and auto-start have been removed cleanly.").as_ptr(),
                wide_null("Turn Off Screen — Uninstalled").as_ptr(),
                MB_OK | MB_ICONINFORMATION,
            );
        }
    }
}

pub fn handle_default_no_arg_launch() {
    let exe_name = env::current_exe()
        .ok()
        .and_then(|p| p.file_name().map(|n| n.to_string_lossy().to_lowercase()))
        .unwrap_or_default();

    if exe_name.contains("uninstall") {
        uninstall_from_system(false);
        return;
    }
    if exe_name.contains("setup") || exe_name.contains("installer") {
        install_to_system(false, true);
        return;
    }

    if find_tray_hwnd().is_null() {
        if let Ok(exe) = env::current_exe() {
            let _ = Command::new(exe)
                .arg("watchdog")
                .creation_flags(CREATE_NO_WINDOW | DETACHED_PROCESS)
                .stdin(Stdio::null())
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .spawn();
            for _ in 0..20 {
                if !find_tray_hwnd().is_null() {
                    break;
                }
                thread::sleep(Duration::from_millis(40));
            }
        }
    }
    soft_screen_off();
}
