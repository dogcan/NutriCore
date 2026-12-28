#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use serde_json::Value;
use std::io::Write;
use std::os::windows::process::CommandExt;
#[cfg(not(feature = "trial-runtime"))]
use std::path::Path;
use std::process::{Command, Stdio};

fn request(payload: Value) -> Result<Value, String> {
    #[cfg(not(feature = "trial-runtime"))]
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap().parent().unwrap();
    #[cfg(not(feature = "trial-runtime"))]
    let python = root.join(".venv/Scripts/python.exe");
    #[cfg(feature = "trial-runtime")]
    let root = std::env::current_exe().map_err(|_| "Uygulama yolu bulunamadı.")?
        .parent().ok_or("Uygulama klasörü bulunamadı.")?.join("runtime");
    #[cfg(feature = "trial-runtime")]
    let python = root.join("python.exe");
    let mut command = Command::new(python);
    #[cfg(feature = "trial-runtime")]
    {
        let local = std::env::var_os("LOCALAPPDATA").ok_or("Profil bulunamadı.")?;
        command.env("LOCALAPPDATA", std::path::PathBuf::from(local).join("NutriCoreTrial"));
    }
    let mut child = command
        .current_dir(root)
        .args(["-I", "-B", "-X", "utf8", "-c",
            "import sys; sys.path.insert(0, '.'); from app.services.desktop import main; main()"])
        .creation_flags(0x08000000)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .map_err(|_| "Projenin Python ortamı bulunamadı.")?;
    let sent = child.stdin.take().unwrap().write_all(payload.to_string().as_bytes());
    let output = child.wait_with_output().map_err(|_| "Hesaplama durdu.")?;
    if sent.is_err() || !output.status.success() {
        return Err("Python ortamını kontrol et.".into());
    }
    serde_json::from_slice(&output.stdout).map_err(|_| "Yanıt okunamadı.".into())
}

#[tauri::command]
async fn calculate(payload: Value) -> Result<Value, String> {
    tauri::async_runtime::spawn_blocking(move || request(payload))
        .await.map_err(|_| "İşlem tamamlanamadı.")?
}

fn main() {
    #[cfg(feature = "trial-runtime")]
    if std::env::args_os().nth(1).as_deref() == Some(std::ffi::OsStr::new("--check-install")) {
        std::process::exit(if summary_works() { 0 } else { 1 });
    }
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![calculate])
        .run(tauri::generate_context!())
        .expect("NutriCore başlatılamadı");
}

#[cfg(any(test, feature = "trial-runtime"))]
fn summary_works() -> bool {
    let Ok(response) = request(serde_json::json!({
        "action": "summary", "form": {"name":"Örnek", "patient":{
            "age":45, "gender":"male", "height_cm":"200", "weight_kg":"100"
        }}
    })) else { return false };
    response["category"] == "Hafif kilolu" && response["within"] == false
}

#[test]
fn python_summary() {
    assert!(summary_works());
}
