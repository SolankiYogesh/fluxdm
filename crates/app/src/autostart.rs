//! Starting FluxDM when the user logs in, without a window.

use anyhow::{Context, Result};
use std::path::PathBuf;

#[cfg(unix)]
const LABEL: &str = "local.fluxdm.app";

fn exe() -> Result<PathBuf> {
    std::env::current_exe().context("find the app")
}

#[cfg(unix)]
fn entry_path() -> Result<PathBuf> {
    let home = PathBuf::from(std::env::var_os("HOME").context("no home folder")?);
    Ok(if cfg!(target_os = "macos") {
        home.join("Library/LaunchAgents").join(format!("{LABEL}.plist"))
    } else {
        home.join(".config/autostart/fluxdm.desktop")
    })
}

#[cfg(unix)]
fn entry(exe: &std::path::Path) -> String {
    let exe = exe.display();
    if cfg!(target_os = "macos") {
        format!(
            "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n\
             <!DOCTYPE plist PUBLIC \"-//Apple//DTD PLIST 1.0//EN\" \"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">\n\
             <plist version=\"1.0\"><dict>\n\
             \t<key>Label</key><string>local.fluxdm.app</string>\n\
             \t<key>ProgramArguments</key><array><string>{exe}</string><string>--background</string></array>\n\
             \t<key>RunAtLoad</key><true/>\n\
             \t<key>ProcessType</key><string>Interactive</string>\n\
             </dict></plist>\n"
        )
    } else {
        format!(
            "[Desktop Entry]\nType=Application\nName=FluxDM\nExec=\"{exe}\" --background\n\
             X-GNOME-Autostart-enabled=true\n"
        )
    }
}

/// Only the tray asks, and Linux has no tray yet.
#[cfg(unix)]
#[cfg_attr(target_os = "linux", allow(dead_code))]
pub fn is_enabled() -> bool {
    entry_path().is_ok_and(|p| p.is_file())
}

#[cfg(unix)]
pub fn set(enabled: bool) -> Result<()> {
    let path = entry_path()?;
    if enabled {
        if let Some(dir) = path.parent() {
            std::fs::create_dir_all(dir)?;
        }
        std::fs::write(&path, entry(&exe()?)).with_context(|| format!("write {}", path.display()))
    } else if path.exists() {
        std::fs::remove_file(&path).with_context(|| format!("remove {}", path.display()))
    } else {
        Ok(())
    }
}

#[cfg(windows)]
const RUN_KEY: &str = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run";

#[cfg(windows)]
pub fn is_enabled() -> bool {
    std::process::Command::new("reg")
        .args(["query", RUN_KEY, "/v", "FluxDM"])
        .output()
        .is_ok_and(|o| o.status.success())
}

#[cfg(windows)]
pub fn set(enabled: bool) -> Result<()> {
    use std::os::windows::process::CommandExt;
    let mut reg = std::process::Command::new("reg");
    reg.creation_flags(0x0800_0000);
    if enabled {
        let value = format!("\"{}\" --background", exe()?.display());
        reg.args(["add", RUN_KEY, "/v", "FluxDM", "/t", "REG_SZ", "/d", &value, "/f"]);
    } else {
        reg.args(["delete", RUN_KEY, "/v", "FluxDM", "/f"]);
    }
    let status = reg.output()?.status;
    if enabled && !status.success() {
        anyhow::bail!("could not write the startup entry");
    }
    Ok(())
}
