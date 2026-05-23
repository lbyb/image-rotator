# Image Rotator

跨平台图片批量旋转工具，支持 90°/180°/270° 逆时针旋转，原地覆盖保存。

## 版本

| 分支 | 语言 | 说明 |
|------|------|------|
| `main` | Rust | egui GUI，嵌入式中文字体，零依赖单文件 |
| `rust-initial` | Rust | 初始版本（未嵌入中文字体） |
| `python` | Python | ctypes + 系统原生对话框 |
| `python-raw` | Python | 初版 ctypes 实现（无角度选择/循环） |

## Rust 版

```
cargo build --release
```

- GUI 窗口：选角度 → 多选图片 → 旋转 → 可继续
- 拖图片到 exe：自动左旋 90° 并退出
- 支持格式：JPG / PNG / BMP / GIF / TIFF / WebP
- 保留 EXIF / ICC profile

## Python 版

```
pip install Pillow
python image_rotator.py
```

- 控制台 + 系统多选对话框
- 拖入 exe 或双击打开均可
