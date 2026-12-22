#![cfg_attr(target_os = "windows", windows_subsystem = "windows")]

mod config;
mod i18n;

#[cfg(target_os = "windows")]
mod win;
#[cfg(target_os = "linux")]
mod linux;
#[cfg(target_os = "macos")]
mod macos;

use std::env;

use config::{set_language, toggle_quiet_hours};
use i18n::tr;

pub const APP_VERSION: &str = env!("CARGO_PKG_VERSION");

fn print_usage() {
    println!(
        "Turn Off Screen v{} (Pure Rust Edition) — 24/7 Clamshell Server & Display Guard\n\
         Author: Duong Birken (https://duongbirken.deta.vn)\n\n\
         Usage:\n  \
           turn-off-screen soft-off                  Turn off display (wake on mouse or key)\n  \
           turn-off-screen hard-off [--max-seconds N] Lock display & ignore physical mouse (wake on key)\n  \
           turn-off-screen wake                      Unlock mouse & wake display immediately\n  \
           turn-off-screen status                    Show network, lid-close & keep-awake status\n  \
           turn-off-screen watchdog                  Run 24/7 System Tray Guard & Global Hotkeys\n  \
           turn-off-screen timer sleep <minutes>     Turn off screen & sleep after N minutes\n  \
           turn-off-screen timer shutdown <minutes>  Turn off screen & shut down after N minutes\n  \
           turn-off-screen timer cancel              Cancel active sleep/shutdown countdown\n  \
           turn-off-screen quiet-hours [on|off]      Toggle Auto Night-Lock schedule (23:30-06:30)\n  \
           turn-off-screen lang <en|vi>              Switch UI language (default: en)\n  \
           turn-off-screen startup <on|off|status>   Manage automatic launch at OS login\n  \
           turn-off-screen install [--silent]        Install shortcuts, lid guard & auto-start",
        APP_VERSION
    );
}

fn parse_max_seconds(args: &[String]) -> u64 {
    for i in 0..args.len() {
        if args[i] == "--max-seconds" {
            if let Some(val) = args.get(i + 1) {
                return val.parse::<f64>().map(|f| f.max(1.0) as u64).unwrap_or(0);
            }
        }
    }
    0
}

fn main() {
    #[cfg(target_os = "windows")]
    win::attach_cli_console();

    let args: Vec<String> = env::args().collect();

    if args.len() <= 1 {
        #[cfg(target_os = "windows")]
        {
            win::handle_default_no_arg_launch();
            return;
        }
        #[cfg(target_os = "linux")]
        {
            linux::soft_screen_off();
            return;
        }
        #[cfg(target_os = "macos")]
        {
            macos::soft_screen_off();
            return;
        }
    }

    let cmd = args[1].as_str();
    let is_silent = args.iter().any(|a| {
        a.eq_ignore_ascii_case("--silent") || a.eq_ignore_ascii_case("/silent")
    });

    match cmd {
        "soft-off" => {
            #[cfg(target_os = "windows")]
            win::soft_screen_off();
            #[cfg(target_os = "linux")]
            linux::soft_screen_off();
            #[cfg(target_os = "macos")]
            macos::soft_screen_off();
        }
        "hard-off" => {
            let max_s = parse_max_seconds(&args);
            #[cfg(target_os = "windows")]
            win::hard_screen_off(max_s);
            #[cfg(target_os = "linux")]
            linux::hard_screen_off(max_s);
            #[cfg(target_os = "macos")]
            macos::hard_screen_off(max_s);
        }
        "wake" => {
            #[cfg(target_os = "windows")]
            win::wake_screen(true);
            #[cfg(target_os = "linux")]
            linux::wake_screen(true);
            #[cfg(target_os = "macos")]
            macos::wake_screen(true);
        }
        "status" => {
            #[cfg(target_os = "windows")]
            win::show_status();
            #[cfg(target_os = "linux")]
            linux::show_status();
            #[cfg(target_os = "macos")]
            macos::show_status();
        }
        "watchdog" => {
            #[cfg(target_os = "windows")]
            win::run_watchdog();
            #[cfg(target_os = "linux")]
            linux::run_watchdog();
            #[cfg(target_os = "macos")]
            macos::run_watchdog();
        }
        "timer" => {
            let sub = args.get(2).map(|s| s.as_str()).unwrap_or("cancel");
            let mins = args
                .get(3)
                .and_then(|s| s.parse::<u64>().ok())
                .unwrap_or(60);
            let screen_off = !args.iter().any(|a| a == "--no-screen-off");
            if matches!(sub, "sleep" | "shutdown" | "cancel") {
                #[cfg(target_os = "windows")]
                win::schedule_timer(sub, mins, screen_off);
                #[cfg(target_os = "linux")]
                linux::schedule_timer(sub, mins, screen_off);
                #[cfg(target_os = "macos")]
                macos::schedule_timer(sub, mins, screen_off);
            } else {
                print_usage();
            }
        }
        "quiet-hours" => {
            let mut cfg = config::load_config();
            let enabled = match args.get(2).map(|s| s.as_str()) {
                Some("on") | Some("enable") => {
                    cfg.quiet_hours_enabled = true;
                    config::save_config(&cfg);
                    true
                }
                Some("off") | Some("disable") => {
                    cfg.quiet_hours_enabled = false;
                    config::save_config(&cfg);
                    false
                }
                _ => toggle_quiet_hours(),
            };
            #[cfg(target_os = "windows")]
            {
                win::notify_tray_refresh();
                win::notify(
                    if enabled { tr("tray_quiet_on") } else { tr("tray_quiet_off") },
                    if enabled { tr("quiet_on_body") } else { tr("quiet_off_body") },
                    "normal",
                );
            }
            println!(
                "{}",
                if enabled { tr("quiet_on_body") } else { tr("quiet_off_body") }
            );
        }
        "lang" => {
            let target = args.get(2).map(|s| s.as_str()).unwrap_or("en");
            set_language(target);
            #[cfg(target_os = "windows")]
            {
                win::notify_tray_refresh();
                win::notify(tr("lang_switched_title"), tr("lang_switched_body"), "normal");
            }
            #[cfg(target_os = "linux")]
            linux::notify(tr("lang_switched_title"), tr("lang_switched_body"), "normal");
            #[cfg(target_os = "macos")]
            macos::notify(tr("lang_switched_title"), tr("lang_switched_body"), "normal");
            println!("{}", tr("lang_switched_body"));
        }
        "startup" => {
            let sub = args.get(2).map(|s| s.to_lowercase()).unwrap_or_else(|| "status".into());
            #[cfg(target_os = "windows")]
            {
                match sub.as_str() {
                    "on" | "enable" => {
                        win::set_startup_enabled(true);
                        win::notify_tray_refresh();
                        win::notify(tr("startup_on_title"), tr("startup_on_body"), "normal");
                        println!("{}", tr("startup_on_body"));
                    }
                    "off" | "disable" => {
                        win::set_startup_enabled(false);
                        win::notify_tray_refresh();
                        win::notify(tr("startup_off_title"), tr("startup_off_body"), "normal");
                        println!("{}", tr("startup_off_body"));
                    }
                    _ => {
                        println!(
                            "{}",
                            if win::is_startup_enabled() {
                                tr("startup_on_line")
                            } else {
                                tr("startup_off_line")
                            }
                        );
                    }
                }
            }
            #[cfg(target_os = "linux")]
            linux::set_startup(sub == "on" || sub == "enable");
            #[cfg(target_os = "macos")]
            macos::set_startup(sub == "on" || sub == "enable");
        }
        "install" | "--install" | "--setup-install" | "/SILENT" | "/silent" => {
            #[cfg(target_os = "windows")]
            win::install_to_system(is_silent || cmd.eq_ignore_ascii_case("/silent") || cmd == "--setup-install", true);
        }
        "uninstall" | "--uninstall" | "--setup-uninstall" | "/UNINSTALL" | "/uninstall" => {
            #[cfg(target_os = "windows")]
            win::uninstall_from_system(is_silent || cmd == "--setup-uninstall");
        }
        "mac-ui" => {
            #[cfg(target_os = "macos")]
            macos::run_macos_ui();
        }
        "--win-balloon" => {
            #[cfg(target_os = "windows")]
            {
                let t = args.get(2).map(|s| s.as_str()).unwrap_or("Turn Off Screen");
                let b = args.get(3).map(|s| s.as_str()).unwrap_or("");
                let u = args.get(4).map(|s| s.as_str()).unwrap_or("normal");
                win::run_standalone_balloon(t, b, u);
            }
        }
        "--version" | "-v" => {
            println!("Turn Off Screen v{} (Pure Rust Edition)", APP_VERSION);
        }
        "--help" | "-h" | "help" => {
            print_usage();
        }
        _ => {
            print_usage();
            std::process::exit(1);
        }
    }
}
