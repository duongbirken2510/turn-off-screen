use crate::config::load_config;

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Lang {
    En,
    Vi,
}

pub fn active_lang() -> Lang {
    if load_config().language == "vi" {
        Lang::Vi
    } else {
        Lang::En
    }
}

pub fn tr(key: &str) -> &'static str {
    let lang = active_lang();
    match (lang, key) {
        (Lang::En, "wifi_ok") => "📶 Network / Wi-Fi: Connected & Stable",
        (Lang::Vi, "wifi_ok") => "📶 Mạng / Wi-Fi: Đang kết nối ổn định",

        (Lang::En, "wifi_healed") => "🔄 Wi-Fi: Auto-reconnected successfully",
        (Lang::Vi, "wifi_healed") => "🔄 Wi-Fi: Đã tự động kết nối lại thành công",

        (Lang::En, "wifi_down") => "⚠️ Network / Wi-Fi: Disconnected",
        (Lang::Vi, "wifi_down") => "⚠️ Mạng / Wi-Fi: Đang mất kết nối",

        (Lang::En, "wake_title") => "☀️ Screen Restored",
        (Lang::Vi, "wake_title") => "☀️ Đã Bật Lại Màn Hình",

        (Lang::En, "wake_body") => "Mouse, touchpad, and display restored. 24/7 guard remains active.",
        (Lang::Vi, "wake_body") => "Chuột, Touchpad và màn hình đã khôi phục. Bảo vệ 24/7 vẫn đang chạy.",

        (Lang::En, "soft_title") => "🌙 Turning Off Screen (Soft Mode)",
        (Lang::Vi, "soft_title") => "🌙 Đang Tắt Màn Hình (Chế Độ Thường)",

        (Lang::En, "soft_hint") => "💡 Move mouse or press any key to wake the screen.",
        (Lang::Vi, "soft_hint") => "💡 Chạm chuột hoặc bấm phím bất kỳ để bật lại.",

        (Lang::En, "hard_title") => "🔒 Hard Screen Lock Active (Mouse Ignored)",
        (Lang::Vi, "hard_title") => "🔒 Khóa Tắt Cứng Màn Hình (Chống Chuột Rung)",

        (Lang::En, "hard_hint") => "⌨️ Press ANY KEY on the keyboard to unlock and wake.",
        (Lang::Vi, "hard_hint") => "⌨️ Bấm PHÍM BẤT KỲ trên bàn phím để mở lại màn hình.",

        (Lang::En, "status_title") => "📊 System, Clamshell & Power Guard Status",
        (Lang::Vi, "status_title") => "📊 Trạng Thái Hệ Thống, Gập Nắp & Nguồn Máy",

        (Lang::En, "lid_on") => "💻 Lid-Close Clamshell: Enabled (Keep running 24/7)",
        (Lang::Vi, "lid_on") => "💻 Gập nắp Laptop: Bật (Gập nắp máy vẫn chạy 24/7)",

        (Lang::En, "guard_on") => "🛡️ Keep-Awake Guard: Active 24/7 (Pure Rust Tray)",
        (Lang::Vi, "guard_on") => "🛡️ Chống Sleep: Đang bảo vệ 24/7 (Pure Rust Tray)",

        (Lang::En, "guard_off") => "🛡️ Keep-Awake Guard: Background tray inactive",
        (Lang::Vi, "guard_off") => "🛡️ Chống Sleep: Chưa bật khay hệ thống ngầm",

        (Lang::En, "startup_on_line") => "🚀 Launch at Startup: Enabled",
        (Lang::Vi, "startup_on_line") => "🚀 Tự khởi động cùng máy: Đang bật",

        (Lang::En, "startup_off_line") => "🚀 Launch at Startup: Disabled",
        (Lang::Vi, "startup_off_line") => "🚀 Tự khởi động cùng máy: Đang tắt",

        (Lang::En, "tray_header_ok") => "🟢 24/7 Guard: Keep-Awake, Lid-Close & Network Active",
        (Lang::Vi, "tray_header_ok") => "🟢 Hệ thống: Chống Ngủ, Gập Nắp & Mạng Ổn Định",

        (Lang::En, "tray_header_warn") => "⚠️ 24/7 Guard: Network Disconnected!",
        (Lang::Vi, "tray_header_warn") => "⚠️ Hệ thống: Đang mất kết nối mạng!",

        (Lang::En, "tray_lid") => "💻 Close Laptop Lid Without Sleeping: ON (24/7)",
        (Lang::Vi, "tray_lid") => "💻 Gập Nắp Laptop Vẫn Chạy 24/7: ĐANG BẬT",

        (Lang::En, "tray_soft") => "🌙 Soft Screen Off (Move mouse to wake)\tCtrl+Alt+O",
        (Lang::Vi, "tray_soft") => "🌙 Tắt màn hình thường (Di chuột là sáng)\tCtrl+Alt+O",

        (Lang::En, "tray_hard") => "🔒 Hard Screen Lock (Press key to wake)\tCtrl+Alt+K",
        (Lang::Vi, "tray_hard") => "🔒 Khóa tắt cứng màn hình (Bấm phím mới sáng)\tCtrl+Alt+K",

        (Lang::En, "tray_wake") => "☀️ Wake / Unlock Screen Now",
        (Lang::Vi, "tray_wake") => "☀️ Mở khóa & Bật sáng màn hình ngay",

        (Lang::En, "tray_timer_menu") => "⏱️ Screen Off + Power Timer (Sleep / Shutdown)",
        (Lang::Vi, "tray_timer_menu") => "⏱️ Tắt màn + Hẹn giờ Sleep / Tắt máy",

        (Lang::En, "timer_sleep_30") => "🌙 Screen Off + Sleep in 30 Minutes",
        (Lang::Vi, "timer_sleep_30") => "🌙 Tắt màn ngay + Sleep sau 30 phút",

        (Lang::En, "timer_sleep_60") => "🌙 Screen Off + Sleep in 1 Hour",
        (Lang::Vi, "timer_sleep_60") => "🌙 Tắt màn ngay + Sleep sau 1 giờ",

        (Lang::En, "timer_sleep_120") => "🌙 Screen Off + Sleep in 2 Hours",
        (Lang::Vi, "timer_sleep_120") => "🌙 Tắt màn ngay + Sleep sau 2 giờ",

        (Lang::En, "timer_shut_30") => "🔌 Screen Off + Shutdown PC in 30 Minutes",
        (Lang::Vi, "timer_shut_30") => "🔌 Tắt màn ngay + Tắt máy sau 30 phút",

        (Lang::En, "timer_shut_60") => "🔌 Screen Off + Shutdown PC in 1 Hour",
        (Lang::Vi, "timer_shut_60") => "🔌 Tắt màn ngay + Tắt máy sau 1 giờ",

        (Lang::En, "timer_shut_120") => "🔌 Screen Off + Shutdown PC in 2 Hours",
        (Lang::Vi, "timer_shut_120") => "🔌 Tắt màn ngay + Tắt máy sau 2 giờ",

        (Lang::En, "timer_shut_240") => "🔌 Screen Off + Shutdown PC in 4 Hours",
        (Lang::Vi, "timer_shut_240") => "🔌 Tắt màn ngay + Tắt máy sau 4 giờ",

        (Lang::En, "timer_cancel") => "❌ Cancel Active Power Timer",
        (Lang::Vi, "timer_cancel") => "❌ Hủy bộ hẹn giờ hiện tại",

        (Lang::En, "timer_armed_title") => "⏱️ Power Timer Scheduled",
        (Lang::Vi, "timer_armed_title") => "⏱️ Đã Bật Hẹn Giờ Nguồn",

        (Lang::En, "timer_cancelled_title") => "❌ Power Timer Cancelled",
        (Lang::Vi, "timer_cancelled_title") => "❌ Đã Hủy Hẹn Giờ",

        (Lang::En, "timer_cancelled_body") => "Scheduled shutdown/sleep timer has been aborted. 24/7 guard active.",
        (Lang::Vi, "timer_cancelled_body") => "Đã hủy lệnh hẹn giờ tắt máy/ngủ. Chế độ treo máy 24/7 tiếp tục chạy.",

        (Lang::En, "timer_warn60_title") => "⚠️ Scheduled Power Action in 60 Seconds!",
        (Lang::Vi, "timer_warn60_title") => "⚠️ Máy Sắp Tắt / Ngủ Sau 60 Giây Nữa!",

        (Lang::En, "timer_warn60_body") => "Click Tray icon -> Cancel Power Timer (or run 'timer cancel') to abort.",
        (Lang::Vi, "timer_warn60_body") => "Bấm icon khay hệ thống -> Hủy hẹn giờ nếu bạn vẫn đang làm việc!",

        (Lang::En, "tray_quiet_on") => "🛡️ Auto Night-Lock (23:30–06:30): ON",
        (Lang::Vi, "tray_quiet_on") => "🛡️ Tự khóa màn đêm (23:30–06:30): ĐANG BẬT",

        (Lang::En, "tray_quiet_off") => "🛡️ Auto Night-Lock (23:30–06:30): OFF",
        (Lang::Vi, "tray_quiet_off") => "🛡️ Tự khóa màn đêm (23:30–06:30): ĐANG TẮT",

        (Lang::En, "quiet_on_body") => "Screen will automatically enter Hard Night-Lock during 23:30–06:30.",
        (Lang::Vi, "quiet_on_body") => "Màn hình sẽ tự động khóa cứng chống chuột rung từ 23:30 đến 06:30.",

        (Lang::En, "quiet_off_body") => "Automatic overnight screen lock schedule is now disabled.",
        (Lang::Vi, "quiet_off_body") => "Đã tắt lịch tự động khóa cứng màn hình ban đêm.",

        (Lang::En, "tray_status") => "📊 Check Status & Show Notification\tCtrl+Alt+S",
        (Lang::Vi, "tray_status") => "📊 Kiểm tra trạng thái & Hiện thông báo\tCtrl+Alt+S",

        (Lang::En, "tray_startup_on") => "🚀 Launch at Startup: ON",
        (Lang::Vi, "tray_startup_on") => "🚀 Tự khởi động cùng máy: ĐANG BẬT",

        (Lang::En, "tray_startup_off") => "🚀 Launch at Startup: OFF",
        (Lang::Vi, "tray_startup_off") => "🚀 Tự khởi động cùng máy: ĐANG TẮT",

        (Lang::En, "tray_install") => "💿 Install Shortcuts to Desktop & Start Menu",
        (Lang::Vi, "tray_install") => "💿 Tạo biểu tượng ra Desktop & Start Menu",

        (Lang::En, "tray_lang") => "🌐 Switch Language to Tiếng Việt (Vietnamese)",
        (Lang::Vi, "tray_lang") => "🌐 Switch Language to English (Tiếng Anh)",

        (Lang::En, "tray_exit") => "❌ Exit 24/7 Tray Guard",
        (Lang::Vi, "tray_exit") => "❌ Thoát Khay Bảo Vệ Ngầm",

        (Lang::En, "lang_switched_title") => "🌐 Language Updated",
        (Lang::Vi, "lang_switched_title") => "🌐 Đã Đổi Ngôn Ngữ",

        (Lang::En, "lang_switched_body") => "Interface language is now set to English.",
        (Lang::Vi, "lang_switched_body") => "Ngôn ngữ hiển thị đã chuyển sang Tiếng Việt.",

        (Lang::En, "startup_on_title") => "🚀 Auto-Start Enabled",
        (Lang::Vi, "startup_on_title") => "🚀 Đã Bật Tự Khởi Động",

        (Lang::En, "startup_on_body") => "Turn Off Screen 24/7 Guard will start automatically on sign-in.",
        (Lang::Vi, "startup_on_body") => "Turn Off Screen 24/7 sẽ tự động chạy ngay khi mở máy.",

        (Lang::En, "startup_off_title") => "🚀 Auto-Start Disabled",
        (Lang::Vi, "startup_off_title") => "🚀 Đã Tắt Tự Khởi Động",

        (Lang::En, "startup_off_body") => "Turn Off Screen will no longer start automatically on login.",
        (Lang::Vi, "startup_off_body") => "Turn Off Screen sẽ không tự động chạy khi mở máy nữa.",

        (Lang::En, "installed_title") => "✅ Turn Off Screen Installed",
        (Lang::Vi, "installed_title") => "✅ Đã Cài Đặt Turn Off Screen",

        (Lang::En, "installed_body") => "Shortcuts, Lid-Close Guard, Auto-Start & Global Hotkeys (Ctrl+Alt+O/K/S) ready!",
        (Lang::Vi, "installed_body") => "Đã tạo Shortcut, Chống ngủ gập nắp & Phím tắt (Ctrl+Alt+O/K/S)!",

        (Lang::En, "tooltip_header") => "Turn Off Screen v3.0 (Pure Rust)",
        (Lang::Vi, "tooltip_header") => "Turn Off Screen v3.0 (Pure Rust)",

        _ => "",
    }
}
