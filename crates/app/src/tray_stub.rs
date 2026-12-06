//! Linux has no menu bar icon yet: the tray library needs GTK and its own
//! event loop. Without a tray the window closes normally and quits the app.
#![allow(dead_code)]

use eframe::egui;

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Action {
    Open,
    StartQueue,
    PauseAll,
    Login,
    Quit,
}

pub struct Tray;

impl Tray {
    pub fn new(_: &egui::Context, _: &[u8]) -> anyhow::Result<Self> {
        anyhow::bail!("not available on Linux")
    }

    pub fn poll(&self) -> Vec<Action> {
        Vec::new()
    }

    pub fn apply_login(&self) -> Option<String> {
        None
    }

    pub fn sync_login(&self, _: bool) {}
}
