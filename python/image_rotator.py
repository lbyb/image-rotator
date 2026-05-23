"""
图片左旋转90°工具 - 支持批量拖入图片，原地输出 (tkinter 版本)
已知问题: tkinter DLL 在 Wine 交叉编译后可能不兼容，推荐用 python 分支
"""
import sys
import os
import threading
import traceback
from pathlib import Path

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

HAS_TK = False
try:
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog
    HAS_TK = True
except ImportError:
    pass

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


def process_images(files, status_cb=None, progress_cb=None):
    ok = 0
    failed = []
    total = len(files)
    for i, f in enumerate(files):
        try:
            if status_cb:
                status_cb(f"({i+1}/{total}) {os.path.basename(f)}")
            rotate_image(f)
            ok += 1
        except Exception as e:
            failed.append((os.path.basename(f), str(e)))
            if status_cb:
                status_cb(f"失败: {os.path.basename(f)} - {e}")
        if progress_cb:
            progress_cb((i + 1) / total)
    return ok, failed


class RotatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("图片旋转工具")
        self.root.geometry("520x400")
        self.root.resizable(True, True)
        self.files = []
        self._build_ui()

        if len(sys.argv) > 1:
            files = [f for f in sys.argv[1:] if Path(f).suffix.lower() in SUPPORTED_EXTS]
            if files:
                self.files = files
                self._update_list()
                self._do_process()

    def _build_ui(self):
        ttk.Label(self.root, text="图片左旋转90°工具",
                  font=("", 16, "bold")).pack(pady=(20, 5))
        ttk.Label(self.root, text="点击选择文件，或拖图片到本程序图标",
                  font=("", 9)).pack(pady=(0, 15))

        frame = ttk.Frame(self.root)
        frame.pack(fill="both", expand=True, padx=20, pady=(0, 5))
        scrollbar = ttk.Scrollbar(frame)
        scrollbar.pack(side="right", fill="y")
        self.listbox = tk.Listbox(frame, yscrollcommand=scrollbar.set,
                                  font=("", 9), height=8)
        self.listbox.pack(fill="both", expand=True)
        scrollbar.config(command=self.listbox.yview)

        self.progress = ttk.Progressbar(self.root, mode='determinate')
        self.progress.pack(fill="x", padx=20, pady=(0, 5))

        self.status_label = ttk.Label(self.root, text="就绪", font=("", 9))
        self.status_label.pack(pady=(0, 8))

        btn = ttk.Frame(self.root)
        btn.pack(fill="x", padx=20, pady=(0, 15))
        self.btn_select = ttk.Button(btn, text="选择文件", command=self._select)
        self.btn_select.pack(side="left", padx=(0, 10))
        self.btn_clear = ttk.Button(btn, text="清空", command=self._clear)
        self.btn_clear.pack(side="left", padx=(0, 10))
        self.btn_go = ttk.Button(btn, text="开始旋转", command=self._do_process)
        self.btn_go.pack(side="left")
        ttk.Label(btn, text="覆盖原文件，请先备份",
                  font=("", 8), foreground="#999").pack(side="right")

    def _select(self):
        files = filedialog.askopenfilenames(
            title="选择图片",
            filetypes=[("图片", "*.jpg *.jpeg *.png *.bmp *.gif *.tiff *.tif *.webp"), ("全部", "*.*")]
        )
        if files:
            valid = [f for f in files if Path(f).suffix.lower() in SUPPORTED_EXTS]
            self.files.extend(valid)
            self.files = list(dict.fromkeys(self.files))
            self._update_list()

    def _update_list(self):
        self.listbox.delete(0, "end")
        for f in self.files:
            self.listbox.insert("end", os.path.basename(f))

    def _clear(self):
        self.files = []
        self.listbox.delete(0, "end")
        self.progress['value'] = 0
        self.status_label.config(text="就绪")

    def _do_process(self):
        if not self.files:
            messagebox.showwarning("提示", "请先选择图片文件")
            return
        ok = messagebox.askokcancel("确认", f"将左旋转 {len(self.files)} 张图片\n直接覆盖原文件！\n\n确定继续？")
        if not ok:
            return
        self._set_ui(False)
        self.progress['value'] = 0
        self.status_label.config(text="处理中...")
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        files = self.files.copy()
        def s(msg): self.root.after(0, lambda: self.status_label.config(text=msg))
        def p(v): self.root.after(0, lambda: self.progress.configure(value=v*100))
        ok, ng = process_images(files, s, p)
        self.root.after(0, lambda: self._done(ok, ng))

    def _done(self, ok, ng):
        self._set_ui(True)
        self.progress['value'] = 100
        msg = f"完成! 成功:{ok} 失败:{ng}"
        self.status_label.config(text=msg)
        messagebox.showinfo("结果", msg)

    def _set_ui(self, enabled):
        s = "normal" if enabled else "disabled"
        self.btn_select.config(state=s)
        self.btn_clear.config(state=s)
        self.btn_go.config(state=s)


def main():
    if not HAS_PIL:
        if HAS_TK:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("错误", "缺少 Pillow 库")
        sys.exit(1)

    if not HAS_TK:
        files = [f for f in sys.argv[1:] if Path(f).suffix.lower() in SUPPORTED_EXTS]
        if not files:
            print("请将图片文件拖放到此程序上")
            input("按回车退出...")
            return
        print(f"处理 {len(files)} 张图片...")
        ok, ng = process_images(files, lambda m: print(m))
        print(f"完成! 成功:{ok} 失败:{ng}")
        input("按回车退出...")
        return

    root = tk.Tk()
    RotatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
