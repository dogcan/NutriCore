#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use serde_json::Value;
use std::io::Write;
use std::os::windows::process::CommandExt;
use std::path::Path;
use std::process::{Command, Stdio};

fn request(payload: Value) -> Result<Value, String> {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap().parent().unwrap();
    let mut child = Command::new(root.join(".venv/Scripts/python.exe"))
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
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![calculate])
        .run(tauri::generate_context!())
        .expect("NutriCore başlatılamadı");
}

#[test]
fn python_summary() {
    let response = request(serde_json::json!({
        "action": "summary", "form": {"name":"Örnek", "patient":{
            "age":45, "gender":"male", "height_cm":"200", "weight_kg":"100"
        }}
    })).unwrap();
    assert_eq!(response["category"], "Hafif kilolu");
    assert_eq!(response["within"], false);
}
