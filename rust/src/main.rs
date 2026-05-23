use eframe::egui;
use image::ImageFormat;
use std::path::{Path, PathBuf};
use std::sync::mpsc;
use std::thread;

const FONT_DATA: &[u8] = include_bytes!("../font.ttf");
const SUPPORTED_EXTS: &[&str] = &["jpg", "jpeg", "png", "bmp", "gif", "tiff", "tif", "webp", "ico"];

// ========== Image processing ==========
fn rotate_image(path: &Path, angle: u32) -> Result<(), String> {
    let img = image::open(path).map_err(|e| format!("{}", e))?;
    let rotated = match angle {
        90 => img.rotate90(),
        180 => img.rotate180(),
        270 => img.rotate270(),
        _ => return Err("invalid angle".into()),
    };

    let ext = path
        .extension()
        .and_then(|e| e.to_str())
        .unwrap_or("")
        .to_lowercase();
    let format = match ext.as_str() {
        "jpg" | "jpeg" => ImageFormat::Jpeg,
        "png" => ImageFormat::Png,
        "bmp" => ImageFormat::Bmp,
        "gif" => ImageFormat::Gif,
        "tiff" | "tif" => ImageFormat::Tiff,
        "webp" => ImageFormat::WebP,
        "ico" => ImageFormat::Ico,
        _ => return Err(format!("unsupported format: {}", ext)),
    };
    rotated
        .save_with_format(path, format)
        .map_err(|e| format!("{}", e))
}

fn process_images(files: &[PathBuf], angle: u32, tx: mpsc::Sender<ProgressMsg>) -> (u32, Vec<(String, String)>) {
    let mut ok = 0u32;
    let mut failed = Vec::new();
    let total = files.len() as u32;
    for (i, f) in files.iter().enumerate() {
        let name = f.file_name().unwrap_or_default().to_string_lossy().to_string();
        let _ = tx.send(ProgressMsg::Status(format!("[{}/{}] {} ...", i + 1, total, name)));
        match rotate_image(f, angle) {
            Ok(()) => {
                ok += 1;
                let _ = tx.send(ProgressMsg::Progress((i + 1) as f32 / total as f32));
            }
            Err(e) => {
                failed.push((name, e));
            }
        }
    }
    let _ = tx.send(ProgressMsg::Done(ok, failed.len() as u32));
    (ok, failed)
}

enum ProgressMsg {
    Status(String),
    Progress(f32),
    Done(u32, u32),
}

// ========== App State ==========
struct RotatorApp {
    angle: u32,
    files: Vec<PathBuf>,
    status: String,
    processing: bool,
    progress: f32,
    done_msg: Option<String>,
    rx: Option<mpsc::Receiver<ProgressMsg>>,
    failed: Vec<(String, String)>,
}

impl Default for RotatorApp {
    fn default() -> Self {
        Self {
            angle: 90,
            files: Vec::new(),
            status: "就绪".into(),
            processing: false,
            progress: 0.0,
            done_msg: None,
            rx: None,
            failed: Vec::new(),
        }
    }
}

impl RotatorApp {
    fn add_files(&mut self, paths: Vec<PathBuf>) {
        for p in paths {
            if p.is_file() {
                if let Some(ext) = p.extension().and_then(|e| e.to_str()) {
                    if SUPPORTED_EXTS.contains(&ext.to_lowercase().as_str()) {
                        if !self.files.contains(&p) {
                            self.files.push(p);
                        }
                    }
                }
            }
        }
    }

    fn clear_files(&mut self) {
        self.files.clear();
        self.status = "就绪".into();
        self.progress = 0.0;
        self.done_msg = None;
        self.failed.clear();
    }

    fn start_processing(&mut self) {
        if self.files.is_empty() || self.processing {
            return;
        }
        self.processing = true;
        self.progress = 0.0;
        self.done_msg = None;
        self.failed.clear();
        self.status = "处理中...".into();

        let files = self.files.clone();
        let angle = self.angle;
        let (tx, rx) = mpsc::channel();

        thread::spawn(move || {
            process_images(&files, angle, tx);
        });

        self.rx = Some(rx);
    }

    fn check_progress(&mut self) {
        let mut done = false;
        let mut done_ok = 0;
        let mut done_fail = 0;
        if let Some(rx) = &self.rx {
            while let Ok(msg) = rx.try_recv() {
                match msg {
                    ProgressMsg::Status(s) => self.status = s,
                    ProgressMsg::Progress(p) => self.progress = p,
                    ProgressMsg::Done(ok, fail_count) => {
                        self.progress = 1.0;
                        done = true;
                        done_ok = ok;
                        done_fail = fail_count;
                    }
                }
            }
        }
        if done {
            self.processing = false;
            let msg = format!("完成! 成功: {} 张, 失败: {} 张", done_ok, done_fail);
            self.status = msg.clone();
            self.done_msg = Some(msg);
            self.rx = None;
        }
    }
}

// ========== GUI ==========
impl eframe::App for RotatorApp {
    fn update(&mut self, ctx: &egui::Context, _frame: &mut eframe::Frame) {
        self.check_progress();

        // ===== 拖入到exe上: 用CLI模式 (不走GUI) =====
        // 这里只处理GUI模式

        // ===== Top panel: angle selection =====
        egui::TopBottomPanel::top("top_panel").show(ctx, |ui| {
            ui.heading("图片旋转工具  (90° / 180° / 270°)");
            ui.separator();
            ui.horizontal(|ui| {
                ui.label("旋转角度:");
                ui.selectable_value(&mut self.angle, 90, "90°");
                ui.selectable_value(&mut self.angle, 180, "180°");
                ui.selectable_value(&mut self.angle, 270, "270°");
            });
        });

        // ===== Central: file list =====
        egui::CentralPanel::default().show(ctx, |ui| {
            // Buttons
            ui.horizontal(|ui| {
                if ui.button("选择文件").clicked() && !self.processing {
                    if let Some(files) = rfd::FileDialog::new()
                        .add_filter("图片", &["jpg", "jpeg", "png", "bmp", "gif", "tiff", "tif", "webp"])
                        .add_filter("所有文件", &["*"])
                        .pick_files()
                    {
                        self.add_files(files);
                    }
                }
                if ui.button("清空列表").clicked() && !self.processing {
                    self.clear_files();
                }
                if ui.add_enabled(!self.files.is_empty() && !self.processing,
                    egui::Button::new("▶ 开始旋转")
                ).clicked() {
                    self.start_processing();
                }
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                    ui.label(egui::RichText::new("⚠ 直接覆盖原文件，请提前备份").color(egui::Color32::GRAY).size(11.0));
                });
            });

            ui.separator();

            // File list
            ui.label(format!("已选 {} 个文件:", self.files.len()));
            egui::ScrollArea::vertical()
                .max_height(200.0)
                .show(ui, |ui| {
                    for f in &self.files {
                        let name = f.file_name()
                            .unwrap_or_default()
                            .to_string_lossy();
                        ui.label(name);
                    }
                });

            // Progress bar
            if self.processing || self.progress > 0.0 {
                ui.add(egui::ProgressBar::new(self.progress).animate(self.processing));
            }

            // Status
            ui.label(&self.status);

            // Done message
            if let Some(ref msg) = self.done_msg {
                ui.separator();
                ui.label(egui::RichText::new(msg).strong());

                // Failed list
                if !self.failed.is_empty() {
                    ui.label("失败列表:");
                    for (name, err) in &self.failed {
                        ui.label(format!("  {} : {}", name, err));
                    }
                }
            }
        });

        // Request repaint while processing
        if self.processing {
            ctx.request_repaint();
        }
    }
}

// ========== CLI mode (drag onto exe) ==========
fn cli_mode(files: Vec<PathBuf>) {
    let valid: Vec<PathBuf> = files.into_iter().filter(|f| f.is_file()).collect();
    if valid.is_empty() {
        return;
    }

    // 拖入 → 左旋转90° (rotate270 = clockwise 270 = counter-clockwise 90)
    let (tx, rx) = mpsc::channel();
    thread::spawn(move || {
        process_images(&valid, 270, tx);
    });

    let mut ok = 0u32;
    let mut fail = 0u32;
    while let Ok(msg) = rx.recv() {
        match msg {
            ProgressMsg::Status(s) => println!("{}", s),
            ProgressMsg::Progress(_) => {}
            ProgressMsg::Done(o, f) => {
                ok = o;
                fail = f;
                break;
            }
        }
    }

    println!("\n完成! 成功: {} 张, 失败: {} 张", ok, fail);
}

// ========== Parse CLI args ==========
fn parse_args() -> Vec<PathBuf> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    args.iter()
        .filter(|a| {
            let p = Path::new(a);
            if let Some(ext) = p.extension().and_then(|e| e.to_str()) {
                SUPPORTED_EXTS.contains(&ext.to_lowercase().as_str())
            } else {
                false
            }
        })
        .map(PathBuf::from)
        .collect()
}

// ========== Main ==========
fn main() -> Result<(), eframe::Error> {
    let files = parse_args();

    if !files.is_empty() {
        // Drag onto exe → CLI mode
        cli_mode(files);
        return Ok(());
    }

    // Normal launch → GUI
    eframe::run_native(
        "图片旋转工具",
        eframe::NativeOptions {
            viewport: egui::ViewportBuilder::default()
                .with_inner_size([520.0, 420.0])
                .with_min_inner_size([400.0, 300.0]),
            ..Default::default()
        },
        Box::new(|cc| {
            // 注册中文字体
            let mut fonts = egui::FontDefinitions::default();
            fonts.font_data.insert(
                "NotoSansSC".into(),
                egui::FontData::from_static(FONT_DATA).into(),
            );
            fonts
                .families
                .entry(egui::FontFamily::Proportional)
                .or_default()
                .insert(0, "NotoSansSC".into());
            fonts
                .families
                .entry(egui::FontFamily::Monospace)
                .or_default()
                .push("NotoSansSC".into());
            cc.egui_ctx.set_fonts(fonts);

            Ok(Box::new(RotatorApp::default()))
        }),
    )
}
