use std::env;
use std::fs;
use std::io::{BufRead, BufReader};
use std::net::{SocketAddr, TcpStream};
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::thread;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use crate::config::{is_within_quiet_window, load_config};
use crate::i18n::tr;

const BACKLIGHT_HELPER: &str = "/usr/libexec/csd-backlight-helper";
const DEFAULT_BRIGHTNESS: u64 = 23529;

fn pid_file() -> PathBuf {
    PathBuf::from("/tmp/kem_hard_off_watcher.pid")
}

fn timer_file() -> PathBuf {
    PathBuf::from("/tmp/kem_power_timer.txt")
}

fn state_brightness_file() -> PathBuf {
    PathBuf::from("/tmp/kem_saved_brightness.txt")
}

fn run_cmd(prog: &str, args: &[&str]) -> (i32, String) {
    let mut cmd = Command::new(prog);
    cmd.args(args);
    if env::var("DISPLAY").is_err() {
        cmd.env("DISPLAY", ":0");
    }
    match cmd.output() {
        Ok(out) => (
            out.status.code().unwrap_or(1),
            String::from_utf8_lossy(&out.stdout).trim().to_string(),
        ),
        Err(_) => (1, String::new()),
    }
}

pub fn notify(title: &str, body: &str, urgency: &str) {
    let icon = if urgency == "warning" {
        "dialog-warning"
    } else {
        "security-high"
    };
    let _ = Command::new("notify-send")
        .args(["-i", icon, "-u", urgency, "-t", "3500", title, body])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn();
}

pub fn configure_keep_awake_and_lid() {
    let schema = "org.cinnamon.settings-daemon.plugins.power";
    let settings = [
        ("sleep-inactive-ac-timeout", "0"),
        ("sleep-inactive-battery-timeout", "0"),
        ("lid-close-ac-action", "'nothing'"),
        ("lid-close-battery-action", "'nothing'"),
        ("lid-close-suspend-with-external-monitor", "false"),
        ("idle-dim-ac", "false"),
        ("lock-on-suspend", "false"),
    ];
    for (k, v) in settings {
        let _ = run_cmd("gsettings", &["set", schema, k, v]);
    }
    let _ = run_cmd(
        "gsettings",
        &["set", "org.cinnamon.desktop.screensaver", "lock-enabled", "false"],
    );
    let _ = run_cmd(
        "gsettings",
        &[
            "set",
            "org.cinnamon.desktop.screensaver",
            "idle-activation-enabled",
            "false",
        ],
    );
}

fn has_route() -> bool {
    let targets = ["1.1.1.1:53", "8.8.8.8:53"];
    for t in targets {
        if let Ok(addr) = t.parse::<SocketAddr>() {
            if TcpStream::connect_timeout(&addr, Duration::from_millis(1500)).is_ok() {
                return true;
            }
        }
    }
    false
}

pub fn check_and_heal_services(auto_heal: bool) -> (bool, String) {
    let mut lines = Vec::new();
    let mut all_ok = true;
    let cfg = load_config();

    if has_route() {
        lines.push(tr("wifi_ok").to_string());
    } else if auto_heal {
        let _ = run_cmd("rfkill", &["unblock", "wifi"]);
        let _ = run_cmd("nmcli", &["networking", "on"]);
        let _ = run_cmd("nmcli", &["radio", "wifi", "on"]);
        if !cfg.linux_wifi_ssid.is_empty() {
            let _ = run_cmd("nmcli", &["connection", "up", &cfg.linux_wifi_ssid]);
        }
        thread::sleep(Duration::from_secs(2));
        if has_route() {
            lines.push(tr("wifi_healed").to_string());
        } else {
            all_ok = false;
            lines.push(tr("wifi_down").to_string());
        }
    } else {
        all_ok = false;
        lines.push(tr("wifi_down").to_string());
    }

    for svc in &cfg.linux_services {
        if svc.trim().is_empty() {
            continue;
        }
        let (code, out) = run_cmd("systemctl", &["--user", "is-active", svc]);
        if code != 0 || out != "active" {
            if auto_heal {
                let _ = run_cmd("systemctl", &["--user", "restart", svc]);
            }
        }
    }

    (all_ok, lines.join("\n"))
}

fn get_hw_brightness() -> u64 {
    let (code, out) = run_cmd(BACKLIGHT_HELPER, &["-b", "raw", "--get-brightness"]);
    if code == 0 {
        if let Ok(v) = out.parse::<u64>() {
            return v;
        }
    }
    fs::read_to_string("/sys/class/backlight/intel_backlight/brightness")
        .ok()
        .and_then(|s| s.trim().parse::<u64>().ok())
        .unwrap_or(DEFAULT_BRIGHTNESS)
}

fn set_hw_brightness(val: u64) {
    let s = val.to_string();
    let _ = run_cmd("pkexec", &[BACKLIGHT_HELPER, "-b", "raw", "--set-brightness", &s]);
}

fn get_xinput_devices() -> (Vec<u32>, Vec<u32>) {
    let (code, out) = run_cmd("xinput", &["list"]);
    let mut pointers = Vec::new();
    let mut keyboards = Vec::new();
    if code != 0 {
        return (pointers, keyboards);
    }
    for line in out.lines() {
        let lower = line.to_lowercase();
        if lower.contains("xtest") {
            continue;
        }
        if let Some(id_idx) = line.find("id=") {
            let after = &line[id_idx + 3..];
            let digits: String = after.chars().take_while(|c| c.is_ascii_digit()).collect();
            let Ok(dev_id) = digits.parse::<u32>() else {
                continue;
            };
            if lower.contains("[slave  pointer") || lower.contains("[slave pointer") {
                pointers.push(dev_id);
            } else if lower.contains("[slave  keyboard") || lower.contains("[slave keyboard") {
                if !["power button", "video bus", "hotkeys", "sleep button"]
                    .iter()
                    .any(|skip| lower.contains(skip))
                {
                    keyboards.push(dev_id);
                }
            }
        }
    }
    (pointers, keyboards)
}

pub fn wake_screen(show_notify: bool) {
    if let Ok(pid_str) = fs::read_to_string(pid_file()) {
        if let Ok(pid) = pid_str.trim().parse::<u32>() {
            if pid != std::process::id() {
                let _ = run_cmd("kill", &["-TERM", &pid.to_string()]);
            }
        }
    }
    let _ = fs::remove_file(pid_file());

    let (pointers, _) = get_xinput_devices();
    for p in pointers {
        let _ = run_cmd("xinput", &["enable", &p.to_string()]);
    }

    let saved = fs::read_to_string(state_brightness_file())
        .ok()
        .and_then(|s| s.trim().parse::<u64>().ok())
        .unwrap_or(DEFAULT_BRIGHTNESS);
    if get_hw_brightness() == 0 {
        set_hw_brightness(saved.max(DEFAULT_BRIGHTNESS));
    }

    let _ = run_cmd("xset", &["dpms", "force", "on"]);
    let _ = run_cmd("xset", &["s", "reset"]);

    if show_notify {
        notify(tr("wake_title"), tr("wake_body"), "normal");
    }
}

pub fn soft_screen_off() {
    if pid_file().exists() {
        wake_screen(true);
        return;
    }
    configure_keep_awake_and_lid();
    let (_, summary) = check_and_heal_services(true);
    notify(
        tr("soft_title"),
        &format!("{}\n{}", summary, tr("soft_hint")),
        "normal",
    );
    thread::sleep(Duration::from_secs(1));
    let _ = run_cmd("xset", &["dpms", "force", "off"]);
}

pub fn hard_screen_off(max_seconds: u64) {
    if pid_file().exists() || get_hw_brightness() == 0 {
        wake_screen(true);
        return;
    }
    configure_keep_awake_and_lid();
    let (_, summary) = check_and_heal_services(true);
    let cur_b = get_hw_brightness().max(DEFAULT_BRIGHTNESS);
    let _ = fs::write(state_brightness_file(), cur_b.to_string());
    let _ = fs::write(pid_file(), std::process::id().to_string());

    let (pointers, keyboards) = get_xinput_devices();
    notify(
        tr("hard_title"),
        &format!("{}\n{}", summary, tr("hard_hint")),
        "normal",
    );
    thread::sleep(Duration::from_secs(1));

    for p in &pointers {
        let _ = run_cmd("xinput", &["disable", &p.to_string()]);
    }
    set_hw_brightness(0);
    let _ = run_cmd("xset", &["dpms", "force", "off"]);

    let kbd_id = keyboards.first().copied().unwrap_or(9);
    let start = Instant::now();
    if let Ok(mut child) = Command::new("xinput")
        .args(["test", &kbd_id.to_string()])
        .env("DISPLAY", env::var("DISPLAY").unwrap_or_else(|_| ":0".into()))
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
    {
        if let Some(stdout) = child.stdout.take() {
            let reader = BufReader::new(stdout);
            for line in reader.lines().map_while(Result::ok) {
                if !pid_file().exists() {
                    break;
                }
                if line.contains("key press") && start.elapsed() > Duration::from_millis(350) {
                    break;
                }
                if max_seconds > 0 && start.elapsed() >= Duration::from_secs(max_seconds) {
                    break;
                }
            }
        }
        let _ = child.kill();
    }
    wake_screen(true);
}

pub fn show_status() {
    configure_keep_awake_and_lid();
    let (ok, summary) = check_and_heal_services(true);
    let (svc_code, _) = run_cmd("systemctl", &["--user", "is-active", "kem-screen-guard.service"]);
    let guard_line = if svc_code == 0 {
        tr("guard_on")
    } else {
        tr("guard_off")
    };
    let msg = format!("{}\n{}\n{}", summary, guard_line, tr("lid_on"));
    println!("{}", msg);
    notify(
        tr("status_title"),
        &msg,
        if ok { "normal" } else { "warning" },
    );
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
            let _ = run_cmd("systemctl", &["suspend"]);
        } else if action == "shutdown" {
            let _ = run_cmd("systemctl", &["poweroff"]);
        }
    } else if !warned && (deadline - now) <= 60 {
        let _ = fs::write(timer_file(), format!("{}|{}|1", action, deadline));
        wake_screen(false);
        notify(tr("timer_warn60_title"), tr("timer_warn60_body"), "warning");
    }
}

fn local_now_minutes() -> Option<u32> {
    let (code, out) = run_cmd("date", &["+%H:%M"]);
    if code == 0 {
        crate::config::parse_hhmm(&out)
    } else {
        None
    }
}

pub fn run_watchdog() {
    configure_keep_awake_and_lid();
    let mut auto_locked_tonight = false;
    loop {
        configure_keep_awake_and_lid();
        let _ = check_and_heal_services(true);
        check_scheduled_timer();

        let cfg = load_config();
        if cfg.quiet_hours_enabled {
            if let Some(now_m) = local_now_minutes() {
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
        thread::sleep(Duration::from_secs(10));
    }
}

pub fn set_startup(enable: bool) {
    println!(
        "{}",
        if enable {
            "Use 'install.sh' or 'systemctl --user enable --now kem-screen-guard.service' on Linux."
        } else {
            "Run 'systemctl --user disable --now kem-screen-guard.service' on Linux."
        }
    );
}
