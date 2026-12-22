fn main() {
    #[cfg(windows)]
    {
        let mut res = winres::WindowsResource::new();
        res.set_icon("assets/guard_ok.ico");
        res.set("ProductName", "Turn Off Screen");
        res.set("FileDescription", "Turn Off Screen — 24/7 Clamshell Server & Display Guard");
        res.set("CompanyName", "Duong Birken (duongbirken.deta.vn)");
        res.set("LegalCopyright", "Copyright (c) Duong Birken. MIT License.");
        let _ = res.compile();
    }
}
