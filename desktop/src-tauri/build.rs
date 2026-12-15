fn main() {
    // WebView2 needs Tauri's Common Controls v6 manifest. Some MinGW versions
    // also inject their own manifest. Exclude only that optional GCC object.
    if std::env::var("CARGO_CFG_TARGET_ENV").as_deref() == Ok("gnu") {
        if let Ok(output) = std::process::Command::new("gcc").arg("-dumpspecs").output() {
            let specs = String::from_utf8_lossy(&output.stdout).replace("\r\n", "\n");
            if let Some(end) = specs.split("*endfile:\n").nth(1).and_then(|s| s.lines().next()) {
                let default = "%{!shared:%:if-exists(default-manifest.o%s)}";
                if end.contains(default) {
                    let path = std::path::PathBuf::from(std::env::var_os("OUT_DIR").unwrap())
                        .join("tauri.specs");
                    std::fs::write(&path, format!("*endfile:\n{}\n\n", end.replace(default, "")))
                        .expect("Cannot write GCC specs");
                    println!("cargo:rustc-link-arg=-specs={}", path.display());
                }
            }
        }
    }
    tauri_build::build()
}
