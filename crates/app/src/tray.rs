//! The menu bar / system tray icon that keeps FluxDM reachable while its
//! window is closed.

use crate::autostart;
use eframe::egui;
use std::sync::mpsc::{channel, Receiver};
use tray_icon::menu::{CheckMenuItem, Menu, MenuEvent, MenuId, MenuItem, PredefinedMenuItem};
use tray_icon::{Icon, TrayIcon, TrayIconBuilder};

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Action {
    Open,
    StartQueue,
    PauseAll,
    Login,
    Quit,
}

pub struct Tray {
    _icon: TrayIcon,
    events: Receiver<MenuId>,
    open: MenuId,
    start: MenuId,
    pause: MenuId,
    quit: MenuId,
    login: CheckMenuItem,
}

impl Tray {
    pub fn new(ctx: &egui::Context, png: &[u8]) -> anyhow::Result<Self> {
        let image = eframe::icon_data::from_png_bytes(png)?;
        let icon = Icon::from_rgba(image.rgba, image.width, image.height)?;
        let open = MenuItem::new("Open FluxDM", true, None);
        let start = MenuItem::new("Start queue", true, None);
        let pause = MenuItem::new("Pause all", true, None);
        let login = CheckMenuItem::new("Open at login", true, autostart::is_enabled(), None);
        let quit = MenuItem::new("Quit FluxDM", true, None);
        let menu = Menu::new();
        menu.append_items(&[
            &open,
            &PredefinedMenuItem::separator(),
            &start,
            &pause,
            &PredefinedMenuItem::separator(),
            &login,
            &PredefinedMenuItem::separator(),
            &quit,
        ])?;
        let tray = TrayIconBuilder::new()
            .with_icon(icon)
            .with_tooltip("FluxDM")
            .with_menu(Box::new(menu))
            .build()?;
        // The handler runs on the system's thread, so it only queues the id and
        // wakes the window.
        let (send, events) = channel();
        let wake = ctx.clone();
        let handler = std::sync::Arc::new(std::sync::Mutex::new(send));
        MenuEvent::set_event_handler(Some(std::sync::Arc::new(move |event: MenuEvent| {
            let _ = handler.lock().unwrap().send(event.id);
            wake.request_repaint();
        })));
        Ok(Self {
            _icon: tray,
            events,
            open: open.id().clone(),
            start: start.id().clone(),
            pause: pause.id().clone(),
            quit: quit.id().clone(),
            login,
        })
    }

    pub fn poll(&self) -> Vec<Action> {
        self.events
            .try_iter()
            .filter_map(|id| {
                Some(if id == self.open {
                    Action::Open
                } else if id == self.start {
                    Action::StartQueue
                } else if id == self.pause {
                    Action::PauseAll
                } else if id == self.quit {
                    Action::Quit
                } else if id == *self.login.id() {
                    Action::Login
                } else {
                    return None;
                })
            })
            .collect()
    }

    /// Applies the checkbox the user just toggled, undoing it if that failed.
    pub fn apply_login(&self) -> Option<String> {
        let want = self.login.is_checked();
        match autostart::set(want) {
            Ok(()) => None,
            Err(e) => {
                self.login.set_checked(!want);
                Some(format!("Could not change the startup setting: {e}"))
            }
        }
    }

    pub fn sync_login(&self, on: bool) {
        self.login.set_checked(on);
    }
}
