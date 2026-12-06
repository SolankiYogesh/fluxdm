//! The "new download" window shown for browser and clipboard offers. It is a
//! window of its own so it appears above the browser even when the main window
//! is minimised, hidden or covered.

use crate::lookup::Lookup;
use crate::theme::{self, icon, Kind};
use eframe::egui;
use fluxdm_core::{naming, preview, Manager};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Duration;

const SIZE: [f32; 2] = [540.0, 340.0];

fn window_id() -> egui::ViewportId {
    egui::ViewportId::from_hash_of("new-download")
}

/// What the window keeps between frames.
#[derive(Default)]
pub struct Popup {
    lookup: Arc<Mutex<Lookup>>,
    open: bool,
}

impl Popup {
    /// The main window must keep drawing while this is true, including the one
    /// frame after the last offer that closes the popup.
    pub fn needs_drawing(&self, manager: &Manager) -> bool {
        self.open || manager.pending().is_some()
    }

    pub fn show(&mut self, ctx: &egui::Context, manager: &Arc<Manager>, runtime: &tokio::runtime::Handle) {
        self.open = manager.pending().is_some();
        if !self.open {
            // Not declaring the window on a frame is what closes it.
            *self.lookup.lock().unwrap() = Lookup::default();
            ctx.data_mut(|d| d.remove_temp::<Arc<AtomicBool>>(window_id().0));
            return;
        }
        let mut window = egui::ViewportBuilder::default()
            .with_title("New download - FluxDM")
            .with_app_id("fluxdm")
            .with_inner_size(SIZE)
            .with_resizable(false)
            .with_minimize_button(false)
            .with_maximize_button(false)
            .with_always_on_top()
            .with_active(true);
        if let Some(position) = centre_of_screen(ctx) {
            window = window.with_position(position);
        }
        let (manager, runtime, lookup) = (manager.clone(), runtime.clone(), self.lookup.clone());
        // This has to be a deferred window. eframe 0.37 panics if an immediate
        // one is opened while the main window is minimised.
        let id = window_id();
        let focused = ctx.data_mut(|d| d.get_temp_mut_or_insert_with(id.0, Arc::<AtomicBool>::default).clone());
        ctx.show_viewport_deferred(id, window, move |ui, _| {
            contents(ui, &manager, &runtime, &mut lookup.lock().unwrap(), &focused);
        });
    }
}

fn contents(
    ui: &mut egui::Ui,
    manager: &Manager,
    runtime: &tokio::runtime::Handle,
    lookup: &mut Lookup,
    focused: &AtomicBool,
) {
    let ctx = ui.ctx().clone();
    let pending = manager.pending();
    lookup.update(&ctx, manager, runtime, pending.as_ref().map(|(r, _)| r.clone()));
    let Some((req, waiting)) = pending else { return };
    // Details arrive on another thread, and more offers can queue up.
    ctx.request_repaint_after(Duration::from_millis(if lookup.is_busy() { 100 } else { 500 }));
    // The browser's suggested name wins, exactly as it does when downloading.
    let name = lookup
        .info()
        .map_or_else(|| naming::guess_name(req.filename.as_deref(), None, &req.url), |i| i.name.clone());
    let folder = req.dir.clone().unwrap_or_else(|| preview::folder_for(&manager.settings(), &name));

    let (closed, escape) = ui.input(|i| (i.viewport().close_requested(), i.key_pressed(egui::Key::Escape)));
    let frame = egui::Frame::new().fill(theme::BACKGROUND).inner_margin(egui::Margin::same(20));
    egui::CentralPanel::default().frame(frame).show(ui, |ui| {
        ui.label(theme::title("New download"));
        ui.add(egui::Label::new(theme::muted(&req.url)).truncate()).on_hover_text(&req.url);
        ui.add_space(6.0);
        // The details scroll if warnings make them tall; the buttons stay put.
        let height = (ui.available_height() - 74.0).max(80.0);
        let details = egui::ScrollArea::vertical().max_height(height).min_scrolled_height(height).auto_shrink(false);
        details.show(ui, |ui| {
            lookup.card(ui, &name, &folder);
        });
        ui.label(theme::muted(match waiting {
            1 => String::new(),
            n => format!("{} more waiting", n - 1),
        }));
        ui.horizontal(|ui| {
            let now = theme::button(ui, Kind::Primary, icon::DOWNLOAD, "Start download").clicked();
            let later = theme::button(ui, Kind::Outline, icon::CLOCK, "Later").clicked();
            let all = waiting > 1 && theme::button(ui, Kind::Outline, icon::LAYERS, "Start all").clicked();
            let skip = theme::button(ui, Kind::Ghost, "", "Cancel").clicked();
            if now || later {
                if let Some(r) = manager.take_pending() {
                    let _ = manager.add(r, now);
                }
            } else if all {
                while let Some(r) = manager.take_pending() {
                    let _ = manager.add(r, true);
                }
            } else if skip || closed || escape {
                manager.take_pending();
            }
            if now || later || all || skip || closed || escape {
                ctx.request_repaint_of(egui::ViewportId::ROOT);
                ctx.request_repaint();
            }
        });
    });
    // Ask for focus once, after the window exists. Asking again would keep
    // pulling the user away from whatever they switched to.
    if !focused.swap(true, Ordering::Relaxed) {
        ctx.send_viewport_cmd(egui::ViewportCommand::Focus);
    }
}

fn centre_of_screen(ctx: &egui::Context) -> Option<egui::Pos2> {
    let screen = ctx.input(|i| i.viewport().monitor_size)?;
    Some(egui::pos2((screen.x - SIZE[0]) / 2.0, (screen.y - SIZE[1]) / 3.0))
}
