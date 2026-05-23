# Image Rotator (Python - tkinter)

图片左旋转90°工具。**初版 tkinter GUI 实现，已知 Wine 交叉编译后 tkinter DLL 不兼容。**

## 用法

```
pip install Pillow
python image_rotator.py
```

## 已知问题
- 此版本使用 tkinter，Wine 环境下交叉编译的 exe 在 Windows 上可能报 "Failed to execute script"
- 推荐使用 `python` 分支（纯 ctypes 实现）

## 特性
- tkinter GUI 窗口
- 文件选择 / 拖入
- 90° 左旋转
