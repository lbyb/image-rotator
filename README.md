# Image Rotator (Python - Raw)

图片左旋转90度工具。初版 ctypes 实现，无 tkinter 依赖。

## 用法

```
pip install Pillow
python image_rotator.py
```

- 双击运行 → 弹出多选对话框 → 确认 → 左旋转90°
- 拖图片到 exe 上 → 自动处理

## 特性
- Windows 原生多选文件对话框
- 固定 90° 左旋转
- 单次处理（无循环/角度选择）
- 保留 EXIF / ICC profile
