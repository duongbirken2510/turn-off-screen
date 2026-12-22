use std::env;
use std::fs;
use std::path::PathBuf;

#[derive(Clone, Debug)]
pub struct AppConfig {
    pub language: String,
    pub quiet_hours_enabled: bool,
    pub quiet_start: String, // "HH:MM", default "23:30"
    pub quiet_end: String,   // "HH:MM", default "06:30"
    pub linux_wifi_ssid: String,
    pub linux_services: Vec<String>,
}

impl Default for AppConfig {
    fn default() -> Self {
        Self {
            language: "en".to_string(),
            quiet_hours_enabled: false,
            quiet_start: "23:30".to_string(),
            quiet_end: "06:30".to_string(),
            linux_wifi_ssid: String::new(),
            linux_services: vec![
                "deta-ai.service".to_string(),
                "deta-tunnel.service".to_string(),
            ],
        }
    }
}

pub fn home_dir() -> PathBuf {
    if let Ok(h) = env::var("USERPROFILE") {
        if !h.is_empty() {
            return PathBuf::from(h);
        }
    }
    if let Ok(h) = env::var("HOME") {
        if !h.is_empty() {
            return PathBuf::from(h);
        }
    }
    env::temp_dir()
}

pub fn config_dir() -> PathBuf {
    home_dir().join(".config").join("turn-off-screen")
}

pub fn config_file_path() -> PathBuf {
    config_dir().join("settings.json")
}

pub fn load_config() -> AppConfig {
    let mut cfg = AppConfig::default();
    if let Ok(env_lang) = env::var("TURN_OFF_SCREEN_LANG") {
        let l = env_lang.trim().to_lowercase();
        if l == "en" || l == "vi" {
            cfg.language = l;
        }
    }
    let path = config_file_path();
    let Ok(raw) = fs::read_to_string(&path) else {
        return cfg;
    };

    if let Some(v) = extract_json_str(&raw, "language") {
        let l = v.to_lowercase();
        if l == "vi" || l == "en" {
            cfg.language = l;
        }
    }
    if let Some(b) = extract_json_bool(&raw, "quiet_hours_enabled") {
        cfg.quiet_hours_enabled = b;
    }
    if let Some(v) = extract_json_str(&raw, "quiet_start") {
        if parse_hhmm(&v).is_some() {
            cfg.quiet_start = v;
        }
    }
    if let Some(v) = extract_json_str(&raw, "quiet_end") {
        if parse_hhmm(&v).is_some() {
            cfg.quiet_end = v;
        }
    }
    if let Some(v) = extract_json_str(&raw, "linux_wifi_ssid") {
        cfg.linux_wifi_ssid = v;
    }
    if let Some(arr) = extract_json_str_array(&raw, "linux_services") {
        cfg.linux_services = arr;
    }
    cfg
}

pub fn save_config(cfg: &AppConfig) {
    let dir = config_dir();
    let _ = fs::create_dir_all(&dir);
    let svcs: Vec<String> = cfg
        .linux_services
        .iter()
        .map(|s| format!("\"{}\"", escape_json(s)))
        .collect();
    let json = format!(
        "{{\n  \"language\": \"{}\",\n  \"quiet_hours_enabled\": {},\n  \"quiet_start\": \"{}\",\n  \"quiet_end\": \"{}\",\n  \"linux_wifi_ssid\": \"{}\",\n  \"linux_services\": [{}]\n}}\n",
        escape_json(&cfg.language),
        if cfg.quiet_hours_enabled { "true" } else { "false" },
        escape_json(&cfg.quiet_start),
        escape_json(&cfg.quiet_end),
        escape_json(&cfg.linux_wifi_ssid),
        svcs.join(", ")
    );
    let _ = fs::write(config_file_path(), json);
}

pub fn set_language(lang: &str) -> String {
    let mut cfg = load_config();
    cfg.language = if lang.trim().eq_ignore_ascii_case("vi") {
        "vi".to_string()
    } else {
        "en".to_string()
    };
    save_config(&cfg);
    cfg.language
}

pub fn toggle_quiet_hours() -> bool {
    let mut cfg = load_config();
    cfg.quiet_hours_enabled = !cfg.quiet_hours_enabled;
    save_config(&cfg);
    cfg.quiet_hours_enabled
}

pub fn parse_hhmm(s: &str) -> Option<u32> {
    let parts: Vec<&str> = s.trim().split(':').collect();
    if parts.len() != 2 {
        return None;
    }
    let h: u32 = parts[0].parse().ok()?;
    let m: u32 = parts[1].parse().ok()?;
    if h < 24 && m < 60 {
        Some(h * 60 + m)
    } else {
        None
    }
}

pub fn is_within_quiet_window(now_minutes: u32, start_str: &str, end_str: &str) -> bool {
    let Some(start) = parse_hhmm(start_str) else {
        return false;
    };
    let Some(end) = parse_hhmm(end_str) else {
        return false;
    };
    if start == end {
        return false;
    }
    if start < end {
        now_minutes >= start && now_minutes < end
    } else {
        // Crosses midnight, e.g., 23:30 -> 06:30
        now_minutes >= start || now_minutes < end
    }
}

fn escape_json(s: &str) -> String {
    s.replace('\\', "\\\\").replace('"', "\\\"")
}

fn find_key_value_slice<'a>(raw: &'a str, key: &str) -> Option<&'a str> {
    let needle = format!("\"{}\"", key);
    let idx = raw.find(&needle)?;
    let after_key = &raw[idx + needle.len()..];
    let colon = after_key.find(':')?;
    Some(after_key[colon + 1..].trim_start())
}

fn extract_json_str(raw: &str, key: &str) -> Option<String> {
    let rest = find_key_value_slice(raw, key)?;
    if !rest.starts_with('"') {
        return None;
    }
    let mut out = String::new();
    let mut escaped = false;
    for ch in rest[1..].chars() {
        if escaped {
            out.push(ch);
            escaped = false;
        } else if ch == '\\' {
            escaped = true;
        } else if ch == '"' {
            return Some(out);
        } else {
            out.push(ch);
        }
    }
    None
}

fn extract_json_bool(raw: &str, key: &str) -> Option<bool> {
    let rest = find_key_value_slice(raw, key)?;
    if rest.starts_with("true") {
        Some(true)
    } else if rest.starts_with("false") {
        Some(false)
    } else {
        None
    }
}

fn extract_json_str_array(raw: &str, key: &str) -> Option<Vec<String>> {
    let rest = find_key_value_slice(raw, key)?;
    if !rest.starts_with('[') {
        return None;
    }
    let end = rest.find(']')?;
    let inner = &rest[1..end];
    let mut items = Vec::new();
    for part in inner.split(',') {
        let t = part.trim();
        if t.len() >= 2 && t.starts_with('"') && t.ends_with('"') {
            items.push(t[1..t.len() - 1].replace("\\\"", "\""));
        }
    }
    Some(items)
}
