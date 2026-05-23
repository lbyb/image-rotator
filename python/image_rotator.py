"""
图片旋转工具 - 多选/拖入图片，原地输出，可选 90°/180°/270°
双击打开 → 选角度 → 多选图片 → 处理 → 可继续
拖图片到 exe 图标上 → 自动用 90° 处理 → 自动退出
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
ANGLES = [90, 180, 270]


def rotate_image(image_path, angle):
    """旋转图片，保留 EXIF"""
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


def process_images(files, angle):
    ok = 0
    failed = []
    total = len(files)
    for i, f in enumerate(files):
        print(f"  [{i+1}/{total}] {os.path.basename(f)}", end=" ... ", flush=True)
        try:
            rotate_image(f, angle)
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


def choose_angle():
    """交互式选择旋转角度"""
    print("  旋转角度（逆时针）:")
    print("    [1] 90°     [2] 180°     [3] 270°")
    while True:
        try:
            c = input("  输入 1/2/3 (默认 1, 输入 q 退出): ").strip().lower()
            if c == 'q':
                return None
            if c == '':
                return 90
            v = int(c)
            if 1 <= v <= 3:
                return ANGLES[v - 1]
            print("  无效，请输入 1/2/3")
        except (ValueError, EOFError):
            print("  无效，请输入 1/2/3")


def parse_args(args):
    """从命令行提取图片和角度参数"""
    files = []
    angle = None
    for a in args:
        if a.startswith('--angle='):
            try:
                v = int(a.split('=', 1)[1])
                if v in ANGLES:
                    angle = v
            except ValueError:
                pass
        elif Path(a).suffix.lower() in SUPPORTED_EXTS:
            files.append(a)
    for i, a in enumerate(args):
        if a == '--angle' and i + 1 < len(args):
            try:
                v = int(args[i + 1])
                if v in ANGLES:
                    angle = v
            except ValueError:
                pass
    return files, angle


def run_one_round():
    """执行一轮处理，返回 True 继续，False 退出"""
    angle = choose_angle()
    if angle is None:
        print("已退出。")
        return False

    print("\n正在打开文件选择对话框 (可多选 Ctrl+A)...")
    files = file_dialog()

    if not files:
        print("未选择任何文件。")
        resp = ctypes.windll.user32.MessageBoxW(0, "未选择文件，是否继续？", "提示", 0x04 | 0x20)
        return resp == 6

    valid = [f for f in files if os.path.isfile(f)]
    if not valid:
        print("没有有效的图片文件")
        ctypes.windll.user32.MessageBoxW(0, "无有效图片\n支持: JPG PNG BMP GIF TIFF WebP", "提示", 0x40)
        return True

    print(f"\n共 {len(valid)} 张, 旋转 {angle}°")
    print("-" * 50)

    resp = ctypes.windll.user32.MessageBoxW(
        0,
        f"旋转 {angle}° 处理以下图片:\n\n" +
        "\n".join([os.path.basename(f) for f in valid[:10]]) +
        ("..." if len(valid) > 10 else "") +
        f"\n\n共 {len(valid)} 张，直接覆盖原文件！\n\n确定继续？",
        "确认操作", 0x01 | 0x30
    )
    if resp != 1:
        print("已取消。\n")
        return True

    ok, failed = process_images(valid, angle)

    print("-" * 50)
    msg = f"完成! 成功: {ok} 张, 失败: {len(failed)} 张"
    print(msg)
    if failed:
        msg += "\n\n失败:\n" + "\n".join([f"{n}: {e}" for n, e in failed])

    msg += "\n\n是否继续处理其他图片？"
    resp = ctypes.windll.user32.MessageBoxW(0, msg, "处理完成", 0x04 | 0x40)
    print()
    return resp == 6


def main():
    files, angle = parse_args(sys.argv[1:])

    if files:
        # 拖图片到 exe 图标上 → 自动 90° 处理并退出
        valid = [f for f in files if os.path.isfile(f)]
        if valid:
            if angle is None:
                angle = 90
            print(f"从拖入获取 {len(valid)} 张图片, 使用 {angle}° 旋转")
            print("-" * 50)
            ok, failed = process_images(valid, angle)
            print(f"\n完成! 成功: {ok}, 失败: {len(failed)}")
        return

    print("=" * 50)
    print("  图片旋转工具  (90° / 180° / 270°)")
    print("=" * 50)
    print()

    while True:
        if not run_one_round():
            break

    print("\n感谢使用，按回车键退出...")
    try:
        input()
    except:
        pass


if __name__ == "__main__":
    main()
