//! Registers the native messaging host with Chromium-based browsers.

use anyhow::{bail, Context, Result};
use std::path::Path;
#[cfg(unix)]
use std::path::PathBuf;

const HOST_NAME: &str = "com.fluxdm.host";
/// Fixed by the public key in the extension's manifest.
pub const EXTENSION_ID: &str = "pgeikcgbajlfkbdcapnkcplfimggflda";

fn manifest(id: &str) -> Result<Vec<u8>> {
    if id.len() != 32 || !id.bytes().all(|b| (b'a'..=b'p').contains(&b)) {
        bail!("an extension id is 32 letters from a to p");
    }
    Ok(serde_json::to_vec_pretty(&serde_json::json!({
        "name": HOST_NAME,
        "description": "FluxDM browser helper",
        "type": "stdio",
        "path": std::env::current_exe()?,
        "allowed_origins": [format!("chrome-extension://{id}/")],
    }))?)
}

#[cfg(unix)]
fn browser_dirs() -> Result<Vec<(&'static str, PathBuf)>> {
    let list: &[(&str, &str)] = if cfg!(target_os = "macos") {
        &[
            ("Chrome", "Google/Chrome"),
            ("Edge", "Microsoft Edge"),
            ("Brave", "BraveSoftware/Brave-Browser"),
            ("Chromium", "Chromium"),
            ("Vivaldi", "Vivaldi"),
        ]
    } else {
        &[
            ("Chrome", "google-chrome"),
            ("Edge", "microsoft-edge"),
            ("Brave", "BraveSoftware/Brave-Browser"),
            ("Chromium", "chromium"),
            ("Vivaldi", "vivaldi"),
        ]
    };
    let base = dirs::config_dir().context("no configuration folder")?;
    Ok(list.iter().map(|(n, d)| (*n, base.join(d))).collect())
}

/// The packaged extension shipped beside the app, and its version. Looked for
/// next to the program, and in the macOS bundle's Resources folder.
fn package() -> Option<(std::path::PathBuf, String)> {
    let exe = std::env::current_exe().ok()?;
    let here = exe.parent()?;
    let places = [here.to_path_buf(), here.join("../Resources")];
    places.iter().find_map(|dir| {
        let crx = dir.join("FluxDM.crx").canonicalize().ok()?;
        let manifest = std::fs::read_to_string(dir.join("extension/manifest.json")).ok()?;
        let json: serde_json::Value = serde_json::from_str(&manifest).ok()?;
        Some((crx, json.get("version")?.as_str()?.to_string()))
    })
}

fn write(path: &Path, data: &[u8]) -> Result<()> {
    if let Some(parent) = path.parent() {
        std::fs::create_dir_all(parent)?;
    }
    std::fs::write(path, data).with_context(|| format!("write {}", path.display()))
}

#[cfg(unix)]
pub fn install(id: &str) -> Result<()> {
    let data = manifest(id)?;
    let mut count = 0;
    for (name, dir) in browser_dirs()? {
        if dir.is_dir() {
            let path = dir.join("NativeMessagingHosts").join(format!("{HOST_NAME}.json"));
            write(&path, &data)?;
            println!("registered for {name}: {}", path.display());
            count += 1;
        }
    }
    if count == 0 {
        bail!("no supported browser profile was found");
    }
    install_extension(id)
}

/// Offers the extension to every browser found. Each one asks the user before
/// turning it on, the first time it starts.
#[cfg(unix)]
fn install_extension(id: &str) -> Result<()> {
    let Some((crx, version)) = package() else {
        println!("no packaged extension found; load the extension folder by hand");
        return Ok(());
    };
    let entry = serde_json::to_vec_pretty(&serde_json::json!({
        "external_crx": crx,
        "external_version": version,
    }))?;
    for (name, dir) in browser_dirs()? {
        if dir.is_dir() {
            // One browser refusing must not stop the others.
            match write(&dir.join("External Extensions").join(format!("{id}.json")), &entry) {
                Ok(()) => println!("extension offered to {name}"),
                Err(e) => println!("could not offer the extension to {name}: {e:#}"),
            }
        }
    }
    Ok(())
}

#[cfg(unix)]
pub fn uninstall() -> Result<()> {
    for (name, dir) in browser_dirs()? {
        let path = dir.join("NativeMessagingHosts").join(format!("{HOST_NAME}.json"));
        if std::fs::remove_file(path).is_ok() {
            println!("removed from {name}");
        }
        let _ = std::fs::remove_file(dir.join("External Extensions").join(format!("{EXTENSION_ID}.json")));
    }
    Ok(())
}

#[cfg(windows)]
const REGISTRY_ROOTS: [&str; 2] = [
    r"HKCU\Software\Google\Chrome\NativeMessagingHosts",
    r"HKCU\Software\Microsoft\Edge\NativeMessagingHosts",
];

#[cfg(windows)]
pub fn install(id: &str) -> Result<()> {
    let path = fluxdm_core::manager::default_data_dir().join(format!("{HOST_NAME}.json"));
    write(&path, &manifest(id)?)?;
    for root in REGISTRY_ROOTS {
        let status = std::process::Command::new("reg")
            .args(["add", &format!(r"{root}\{HOST_NAME}"), "/ve", "/t", "REG_SZ", "/d"])
            .arg(&path)
            .arg("/f")
            .status()?;
        if !status.success() {
            bail!("could not write the registry");
        }
    }
    println!("registered for Chrome and Edge");
    if let Some((crx, version)) = package() {
        for root in [r"HKCU\Software\Google\Chrome\Extensions", r"HKCU\Software\Microsoft\Edge\Extensions"] {
            let key = format!(r"{root}\{id}");
            for (name, value) in [("path", crx.display().to_string()), ("version", version.clone())] {
                let _ = std::process::Command::new("reg")
                    .args(["add", &key, "/v", name, "/t", "REG_SZ", "/d", &value, "/f"])
                    .status();
            }
        }
        println!("extension offered to Chrome and Edge");
    }
    Ok(())
}

#[cfg(windows)]
pub fn uninstall() -> Result<()> {
    for root in REGISTRY_ROOTS {
        let _ = std::process::Command::new("reg")
            .args(["delete", &format!(r"{root}\{HOST_NAME}"), "/f"])
            .status();
    }
    Ok(())
}
