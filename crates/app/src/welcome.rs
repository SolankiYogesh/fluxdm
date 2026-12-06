//! The first-run window that asks whether FluxDM may start with the computer.

use crate::autostart;
use crate::theme::{self, icon, Kind};
use eframe::egui;
use std::path::{Path, PathBuf};

pub struct Welcome {
    marker: PathBuf,
    login: bool,
    extension: bool,
    error: String,
}

impl Welcome {
    /// Only on the first launch: `None` once the window has been answered.
    pub fn first_run(data_dir: &Path) -> Option<Self> {
        let marker = data_dir.join(".welcomed");
        (!marker.exists()).then_some(Self { marker, login: true, extension: true, error: String::new() })
    }

    /// Returns false once the user has answered.
    pub fn show(&mut self, ctx: &egui::Context, on_login: impl FnOnce(bool)) -> bool {
        let mut done = false;
        let mut dismissed = theme::dialog(
            ctx,
            "welcome",
            "Welcome to FluxDM",
            "FluxDM can wait quietly in the menu bar and offer to download links as you copy them or click them in your browser.",
            460.0,
            |ui| {
                theme::switch(ui, &mut self.login, "Open FluxDM when I log in");
                ui.add(egui::Label::new(theme::muted(
                    "It starts without a window. The menu bar icon opens it, and its menu can turn this off again.",
                ))
                .wrap());
                ui.add_space(4.0);
                theme::switch(ui, &mut self.extension, "Add the extension to my browsers");
                ui.add(egui::Label::new(theme::muted(
                    "Chrome, Edge, Brave, Chromium and Vivaldi each ask you to turn it on the next time they open.",
                ))
                .wrap());
                if !self.error.is_empty() {
                    ui.colored_label(theme::RED, &self.error);
                }
                ui.add_space(8.0);
                done = theme::button(ui, Kind::Primary, icon::DONE, "Continue").clicked();
            },
        );
        if done {
            if let Err(e) = autostart::set(self.login) {
                self.error = format!("Could not set up startup: {e}");
                return true;
            }
            if self.extension {
                offer_extension();
            }
            on_login(self.login);
            dismissed = true;
        }
        if dismissed {
            let _ = std::fs::write(&self.marker, b"");
        }
        !dismissed
    }
}

/// Runs the browser helper's installer, which registers it with each browser
/// and offers them the extension.
fn offer_extension() {
    std::thread::spawn(|| {
        let name = if cfg!(windows) { "fluxdm-host.exe" } else { "fluxdm-host" };
        let Ok(exe) = std::env::current_exe() else { return };
        let mut host = std::process::Command::new(exe.with_file_name(name));
        host.arg("install").stdin(std::process::Stdio::null());
        #[cfg(windows)]
        std::os::windows::process::CommandExt::creation_flags(&mut host, 0x0800_0000);
        let _ = host.output();
    });
}
