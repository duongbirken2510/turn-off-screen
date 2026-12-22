use std::env;
use std::fs;
use std::net::{SocketAddr, TcpStream};
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::thread;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use crate::config::{home_dir, is_within_quiet_window, load_config};
use crate::i18n::tr;

fn pid_file() -> PathBuf {
    PathBuf::from("/tmp/kem_hard_off_watcher.pid")
}

fn caff_pid_file() -> PathBuf {
    PathBuf::from("/tmp/kem_mac_caffeinate.pid")
}

fn timer_file() -> PathBuf {
    PathBuf::from("/tmp/kem_power_timer.txt")
}

fn launch_agent_path() -> PathBuf {
    home_dir()
        .join("Library")
        .join("LaunchAgents")
        .join("com.duongbirken.turnoffscreen.plist")
}

fn run_cmd(prog: &str, args: &[&str]) -> (i32, String) {
    match Command::new(prog).args(args).output() {
        Ok(out) => (
            out.status.code().unwrap_or(1),
            String::from_utf8_lossy(&out.stdout).trim().to_string(),
        ),
        Err(_) => (1, String::new()),
    }
}

pub fn notify(title: &str, body: &str, _urgency: &str) {
    let clean_body = body.replace('\n', " • ");
    let _ = Command::new("/usr/bin/osascript")
        .args([
            "-e",
            "on run argv",
            "-e",
            "display notification (item 2 of argv) with title (item 1 of argv)",
            "-e",
            "end run",
            "--",
            title,
            &clean_body,
        ])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn();
}

pub fn ensure_caffeinate() {
    if let Ok(s) = fs::read_to_string(caff_pid_file()) {
        if let Ok(pid) = s.trim().parse::<u32>() {
            let (code, _) = run_cmd("/bin/kill", &["-0", &pid.to_string()]);
            if code == 0 {
                return;
            }
        }
    }
    if let Ok(child) = Command::new("/usr/bin/caffeinate")
        .args(["-i", "-s"])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
    {
        let _ = fs::write(caff_pid_file(), child.id().to_string());
    }
}

fn has_route() -> bool {
    for t in ["1.1.1.1:53", "8.8.8.8:53"] {
        if let Ok(addr) = t.parse::<SocketAddr>() {
            if TcpStream::connect_timeout(&addr, Duration::from_millis(1500)).is_ok() {
                return true;
            }
        }
    }
    false
}

pub fn check_and_heal_network(auto_heal: bool) -> (bool, String) {
    if has_route() {
        return (true, tr("wifi_ok").to_string());
    }
    if auto_heal {
        let _ = run_cmd("/usr/sbin/networksetup", &["-setairportpower", "en0", "off"]);
        thread::sleep(Duration::from_secs(1));
        let _ = run_cmd("/usr/sbin/networksetup", &["-setairportpower", "en0", "on"]);
        thread::sleep(Duration::from_secs(2));
        if has_route() {
            return (true, tr("wifi_healed").to_string());
        }
    }
    (false, tr("wifi_down").to_string())
}

pub fn wake_screen(show_notify: bool) {
    if let Ok(s) = fs::read_to_string(pid_file()) {
        if let Ok(pid) = s.trim().parse::<u32>() {
            if pid != std::process::id() {
                let _ = run_cmd("/bin/kill", &["-TERM", &pid.to_string()]);
            }
        }
    }
    let _ = fs::remove_file(pid_file());
    let _ = Command::new("/usr/bin/caffeinate")
        .args(["-u", "-t", "2"])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn();
    if show_notify {
        notify(tr("wake_title"), tr("wake_body"), "normal");
    }
}

pub fn soft_screen_off() {
    if pid_file().exists() {
        wake_screen(true);
        return;
    }
    ensure_caffeinate();
    let (_, summary) = check_and_heal_network(true);
    notify(
        tr("soft_title"),
        &format!("{}\n{}", summary, tr("soft_hint")),
        "normal",
    );
    thread::sleep(Duration::from_secs(1));
    let _ = run_cmd("/usr/bin/pmset", &["displaysleepnow"]);
}

pub fn hard_screen_off(max_seconds: u64) {
    if pid_file().exists() {
        wake_screen(true);
        return;
    }
    ensure_caffeinate();
    let (_, summary) = check_and_heal_network(true);
    let _ = fs::write(pid_file(), std::process::id().to_string());
    notify(
        tr("hard_title"),
        &format!("{}\n{}", summary, tr("hard_hint")),
        "normal",
    );
    thread::sleep(Duration::from_secs(1));

    let start = Instant::now();
    while pid_file().exists() {
        let _ = run_cmd("/usr/bin/pmset", &["displaysleepnow"]);
        if max_seconds > 0 && start.elapsed() >= Duration::from_secs(max_seconds) {
            break;
        }
        thread::sleep(Duration::from_millis(1200));
    }
    wake_screen(true);
}

pub fn set_startup(enable: bool) {
    let plist_path = launch_agent_path();
    if enable {
        if let Some(parent) = plist_path.parent() {
            let _ = fs::create_dir_all(parent);
        }
        let exe = env::current_exe().unwrap_or_else(|_| PathBuf::from("/usr/local/bin/turn-off-screen"));
        let xml = format!(
            "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<!DOCTYPE plist PUBLIC \"-//Apple//DTD PLIST 1.0//EN\" \"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">\n<plist version=\"1.0\">\n<dict>\n  <key>Label</key><string>com.duongbirken.turnoffscreen</string>\n  <key>ProgramArguments</key>\n  <array>\n    <string>{}</string>\n    <string>watchdog</string>\n  </array>\n  <key>RunAtLoad</key><true/>\n  <key>KeepAlive</key><true/>\n</dict>\n</plist>\n",
            exe.display()
        );
        let _ = fs::write(&plist_path, xml);
        let p_str = plist_path.to_string_lossy().to_string();
        let _ = run_cmd("/bin/launchctl", &["unload", &p_str]);
        let _ = run_cmd("/bin/launchctl", &["load", "-w", &p_str]);
        notify(tr("startup_on_title"), tr("startup_on_body"), "normal");
        println!("{}", tr("startup_on_body"));
    } else {
        let p_str = plist_path.to_string_lossy().to_string();
        let _ = run_cmd("/bin/launchctl", &["unload", &p_str]);
        let _ = fs::remove_file(&plist_path);
        notify(tr("startup_off_title"), tr("startup_off_body"), "normal");
        println!("{}", tr("startup_off_body"));
    }
}

pub fn show_status() {
    ensure_caffeinate();
    let (ok, summary) = check_and_heal_network(true);
    let startup_line = if launch_agent_path().exists() {
        tr("startup_on_line")
    } else {
        tr("startup_off_line")
    };
    let msg = format!("{}\n{}\n{}\n{}", summary, tr("guard_on"), tr("lid_on"), startup_line);
    println!("{}", msg);
    notify(tr("status_title"), &msg, if ok { "normal" } else { "warning" });
}

pub fn schedule_timer(action: &str, minutes: u64, turn_off_now: bool) {
    if action == "cancel" {
        let _ = fs::remove_file(timer_file());
        println!("{}", tr("timer_cancelled_body"));
        notify(tr("timer_cancelled_title"), tr("timer_cancelled_body"), "normal");
        return;
    }
    let now = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs();
    let deadline = now + minutes.max(1) * 60;
    let _ = fs::write(timer_file(), format!("{}|{}|0", action, deadline));
    let body = format!("Action: {} in {} minutes.", action.to_uppercase(), minutes.max(1));
    println!("{}", body);
    notify(tr("timer_armed_title"), &body, "normal");
    if turn_off_now {
        soft_screen_off();
    }
}

fn check_scheduled_timer() {
    let Ok(raw) = fs::read_to_string(timer_file()) else {
        return;
    };
    let parts: Vec<&str> = raw.trim().split('|').collect();
    if parts.len() < 2 {
        return;
    }
    let action = parts[0];
    let Ok(deadline) = parts[1].parse::<u64>() else {
        return;
    };
    let warned = parts.get(2).copied().unwrap_or("0") == "1";
    let now = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs();

    if now >= deadline {
        let _ = fs::remove_file(timer_file());
        if action == "sleep" {
            let _ = run_cmd("/usr/bin/pmset", &["sleepnow"]);
        } else if action == "shutdown" {
            let _ = run_cmd(
                "/usr/bin/osascript",
                &["-e", "tell app \"System Events\" to shut down"],
            );
        }
    } else if !warned && (deadline - now) <= 60 {
        let _ = fs::write(timer_file(), format!("{}|{}|1", action, deadline));
        wake_screen(false);
        notify(tr("timer_warn60_title"), tr("timer_warn60_body"), "warning");
    }
}

pub fn run_macos_ui() {
    let script = "set choiceList to {\"🌙 Soft Screen Off (Move mouse to wake)\", \"🔒 Hard Screen Lock (Continuous off)\", \"☀️ Wake / Unlock Screen Now\", \"⏱️ Screen Off + Sleep in 60 Minutes\", \"❌ Cancel Active Power Timer\", \"💻 Enable Clamshell Lid-Close No-Sleep (Admin)\", \"🔓 Restore Default macOS Lid-Close Sleep\", \"📊 Check System & Network Status\", \"🚀 Toggle Launch at macOS Login\", \"🌐 Switch Language (EN / VI)\"}\nset picked to choose from list choiceList with title \"Turn Off Screen v3.0 (Pure Rust)\" with prompt \"Choose an action (24/7 Server Guard):\" default items {\"🌙 Soft Screen Off (Move mouse to wake)\"}\nif picked is false then return \"\"\nreturn item 1 of picked";
    let (code, out) = run_cmd("/usr/bin/osascript", &["-e", script]);
    if code != 0 || out.is_empty() {
        return;
    }
    if out.contains("Soft Screen Off") {
        soft_screen_off();
    } else if out.contains("Hard Screen Lock") {
        if let Ok(exe) = env::current_exe() {
            let _ = Command::new(exe).arg("hard-off").spawn();
        }
    } else if out.contains("Wake") {
        wake_screen(true);
    } else if out.contains("Sleep in 60") {
        schedule_timer("sleep", 60, true);
    } else if out.contains("Cancel Active") {
        schedule_timer("cancel", 0, false);
    } else if out.contains("Enable Clamshell") {
        let _ = run_cmd(
            "/usr/bin/osascript",
            &[
                "-e",
                "do shell script \"/usr/bin/pmset -a disablesleep 1\" with administrator privileges",
            ],
        );
        notify(
            "💻 Clamshell Lid-Close Enabled",
            "MacBook will stay awake 24/7 even when the lid is closed.",
            "normal",
        );
    } else if out.contains("Restore Default") {
        let _ = run_cmd(
            "/usr/bin/osascript",
            &[
                "-e",
                "do shell script \"/usr/bin/pmset -a disablesleep 0\" with administrator privileges",
            ],
        );
        notify(
            "🔓 Default Lid-Close Restored",
            "Standard macOS lid-close sleep restored.",
            "normal",
        );
    } else if out.contains("Check System") {
        show_status();
    } else if out.contains("Toggle Launch") {
        set_startup(!launch_agent_path().exists());
    } else if out.contains("Switch Language") {
        let next = if load_config().language == "en" { "vi" } else { "en" };
        crate::config::set_language(next);
        notify(tr("lang_switched_title"), tr("lang_switched_body"), "normal");
    }
}

pub fn run_watchdog() {
    ensure_caffeinate();
    let mut auto_locked_tonight = false;
    loop {
        ensure_caffeinate();
        let _ = check_and_heal_network(true);
        check_scheduled_timer();

        let cfg = load_config();
        if cfg.quiet_hours_enabled {
            let (code, out) = run_cmd("/bin/date", &["+%H:%M"]);
            if code == 0 {
                if let Some(now_m) = crate::config::parse_hhmm(&out) {
                    let in_quiet = is_within_quiet_window(now_m, &cfg.quiet_start, &cfg.quiet_end);
                    if in_quiet && !auto_locked_tonight && !pid_file().exists() {
                        auto_locked_tonight = true;
                        if let Ok(exe) = env::current_exe() {
                            let _ = Command::new(exe).arg("hard-off").spawn();
                        }
                    } else if !in_quiet && auto_locked_tonight {
                        auto_locked_tonight = false;
                        if pid_file().exists() {
                            wake_screen(false);
                        }
                    }
                }
            }
        }
        thread::sleep(Duration::from_secs(10));
    }
}
