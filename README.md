# Image Rotator (Python)

图片批量旋转工具，支持 90°/180°/270° 逆时针旋转，原地覆盖保存。

## 用法

```
pip install Pillow
python image_rotator.py
```

- 双击运行 → 选角度 → 弹出多选对话框 → 确认 → 旋转 → 可继续
- 拖图片到 exe 上 → 自动 90° 处理并退出

## 特性
- Windows 原生多选文件对话框
- 保留 EXIF / ICC profile
- 支持格式：JPG / PNG / BMP / GIF / TIFF / WebP
- 纯 ctypes 实现，无 tkinter 依赖
