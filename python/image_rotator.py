"""
图片旋转工具 - 批量拖入图片，左旋转90°，原地输出
双击打开可浏览选择文件，拖图片到exe上可直接批量处理
"""
import sys
import os
import ctypes
from ctypes import wintypes
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    ctypes.windll.user32.MessageBoxW(0, "缺少 Pillow 库", "错误", 0x10)
    sys.exit(1)

SUPPORTED_EXTS = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.tif', '.webp', '.ico'}
EXIF_ORIENTATION_TAG = 0x0112


def rotate_image(image_path, angle=90):
    img = Image.open(image_path)
    exif_data = img.info.get('exif') if 'exif' in (img.info or {}) else None
    icc = img.info.get('icc_profile')
    rotated = img.rotate(angle, expand=True)
    save_kwargs = {}
    if exif_data:
        try:
            d = Image.Exif(exif_data)
            if EXIF_ORIENTATION_TAG in d:
                del d[EXIF_ORIENTATION_TAG]
            save_kwargs['exif'] = d.tobytes()
        except:
            save_kwargs['exif'] = exif_data
    if icc:
        save_kwargs['icc_profile'] = icc
    ext = Path(image_path).suffix.lower()
    m = {'.jpg': 'JPEG', '.jpeg': 'JPEG', '.png': 'PNG', '.bmp': 'BMP',
         '.gif': 'GIF', '.webp': 'WEBP', '.tiff': 'TIFF', '.tif': 'TIFF'}
    fmt = m.get(ext)
    if fmt:
        rotated.save(image_path, format=fmt, **save_kwargs)
    else:
        rotated.save(image_path, **save_kwargs)
    return True


def process_images(files):
    ok = 0
    failed = []
    total = len(files)
    for i, f in enumerate(files):
        print(f"  [{i+1}/{total}] {os.path.basename(f)}", end=" ... ", flush=True)
        try:
            rotate_image(f)
            print("OK")
            ok += 1
        except Exception as e:
            print(f"失败: {e}")
            failed.append((os.path.basename(f), str(e)))
    return ok, failed


def file_dialog():
    """Windows 原生多文件选择对话框"""
    buf_size = 32768
    buf = ctypes.create_unicode_buffer(buf_size)
    fs = "图片文件\0*.jpg;*.jpeg;*.png;*.bmp;*.gif;*.tiff;*.tif;*.webp\0所有文件\0*.*\0"
    fb = ctypes.create_unicode_buffer(fs)

    class OFN(ctypes.Structure):
        _fields_ = [
            ("lStructSize", wintypes.DWORD), ("hwndOwner", wintypes.HWND),
            ("hInstance", wintypes.HINSTANCE), ("lpstrFilter", wintypes.LPCWSTR),
            ("lpstrCustomFilter", wintypes.LPWSTR), ("nMaxCustFilter", wintypes.DWORD),
            ("nFilterIndex", wintypes.DWORD), ("lpstrFile", wintypes.LPWSTR),
            ("nMaxFile", wintypes.DWORD), ("lpstrFileTitle", wintypes.LPWSTR),
            ("nMaxFileTitle", wintypes.DWORD), ("lpstrInitialDir", wintypes.LPCWSTR),
            ("lpstrTitle", wintypes.LPCWSTR), ("Flags", wintypes.DWORD),
            ("nFileOffset", wintypes.WORD), ("nFileExtension", wintypes.WORD),
            ("lpstrDefExt", wintypes.LPCWSTR), ("lCustData", wintypes.LPARAM),
            ("lpfnHook", ctypes.c_void_p), ("lpTemplateName", wintypes.LPCWSTR),
        ]

    ofn = OFN()
    ofn.lStructSize = ctypes.sizeof(OFN)
    ofn.lpstrFilter = ctypes.cast(fb, wintypes.LPCWSTR)
    ofn.lpstrFile = ctypes.cast(buf, wintypes.LPWSTR)
    ofn.nMaxFile = buf_size
    ofn.lpstrTitle = "选择要旋转的图片 (可多选 Ctrl+A)"
    ofn.Flags = 0x200 | 0x80000 | 0x1000

    if not ctypes.windll.comdlg32.GetOpenFileNameW(ctypes.byref(ofn)):
        return []
    raw_bytes = ctypes.string_at(ctypes.byref(buf), buf_size * 2)
    raw_str = raw_bytes.decode('utf-16-le')
    parts = [p for p in raw_str.split('\0') if p]
    if not parts:
        return []
    if len(parts) == 1:
        return [parts[0]]
    return [os.path.join(parts[0], f) for f in parts[1:]]


def main():
    files = [f for f in sys.argv[1:] if Path(f).suffix.lower() in SUPPORTED_EXTS]

    if not files:
        # 双击打开 → 弹出文件选择对话框
        print("=" * 50)
        print("  图片左旋转90度工具")
        print("=" * 50)
        print()
        print("正在打开文件选择对话框...")
        files = file_dialog()

        if not files:
            print("\n未选择任何文件。")
            print("提示: 也可以将图片文件直接拖到这个exe上")
            print("\n按回车键退出...")
            try:
                input()
            except:
                pass
            return

    valid = [f for f in files if os.path.isfile(f) and Path(f).suffix.lower() in SUPPORTED_EXTS]
    if not valid:
        print("没有支持的图片文件")
        ctypes.windll.user32.MessageBoxW(0, "没有支持的图片文件\n支持: JPG PNG BMP GIF TIFF WebP", "提示", 0x40)
        return

    print(f"\n共 {len(valid)} 张图片待处理")
    print("-" * 50)

    resp = ctypes.windll.user32.MessageBoxW(
        0,
        f"将左旋转 90° 处理以下图片:\n\n" +
        "\n".join([os.path.basename(f) for f in valid[:10]]) +
        ("..." if len(valid) > 10 else "") +
        f"\n\n共 {len(valid)} 张，直接覆盖原文件！\n\n确定继续？",
        "确认操作", 0x01 | 0x30
    )
    if resp != 1:
        print("用户取消")
        return

    ok, failed = process_images(valid)

    print("-" * 50)
    msg = f"完成! 成功: {ok} 张, 失败: {len(failed)} 张"
    print(msg)
    if failed:
        msg += "\n\n失败列表:\n" + "\n".join([f"{n}: {e}" for n, e in failed])

    ctypes.windll.user32.MessageBoxW(0, msg, "处理完成", 0x40)
    print("\n按回车键退出...")
    try:
        input()
    except:
        pass


if __name__ == "__main__":
    main()
