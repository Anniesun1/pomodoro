"""设置面板 — 自定义番茄时长、休息时长等"""
import tkinter as tk
from tkinter import messagebox
from timer import TimerState, DEFAULT_DURATIONS
from ui.themes import LIGHT_THEME


class SettingsPanel:
    """设置弹窗"""

    def __init__(self, parent, timer, theme: dict = None):
        self._theme = theme or LIGHT_THEME
        self._timer = timer
        t = self._theme

        self._dialog = tk.Toplevel(parent)
        self._dialog.title("⚙ 番茄钟设置")
        self._dialog.geometry("360x320")
        self._dialog.configure(bg=t["bg_secondary"])
        self._dialog.resizable(False, False)
        self._dialog.transient(parent)
        self._dialog.grab_set()

        # 标题
        tk.Label(
            self._dialog, text="⚙ 番茄钟设置",
            font=("Microsoft YaHei", 14, "bold"),
            fg=t["text_primary"], bg=t["bg_secondary"],
        ).pack(pady=(15, 10))

        # 专注时长
        self._focus_var = tk.IntVar(value=DEFAULT_DURATIONS[TimerState.FOCUS] // 60)
        self._add_slider("🍅 专注时长 (分钟)", self._focus_var, 5, 60)

        # 短休时长
        self._short_break_var = tk.IntVar(value=DEFAULT_DURATIONS[TimerState.SHORT_BREAK] // 60)
        self._add_slider("☕ 短休时长 (分钟)", self._short_break_var, 1, 15)

        # 长休时长
        self._long_break_var = tk.IntVar(value=DEFAULT_DURATIONS[TimerState.LONG_BREAK] // 60)
        self._add_slider("🌴 长休时长 (分钟)", self._long_break_var, 10, 30)

        # 长休间隔
        self._interval_var = tk.IntVar(value=getattr(timer, '_long_break_interval', 4))
        self._add_slider("🔄 长休间隔 (番茄数)", self._interval_var, 2, 8)

        # 按钮
        btn_frame = tk.Frame(self._dialog, bg=t["bg_secondary"])
        btn_frame.pack(pady=(15, 10))

        tk.Button(
            btn_frame, text="保存",
            font=("Microsoft YaHei", 10, "bold"),
            command=self._on_save,
            bg=t["accent"], fg="white", relief="flat",
            padx=24, pady=6, cursor="hand2",
        ).pack(side="left", padx=5)

        tk.Button(
            btn_frame, text="取消",
            font=("Microsoft YaHei", 10),
            command=self._dialog.destroy,
            bg=t["text_muted"], fg="white", relief="flat",
            padx=24, pady=6, cursor="hand2",
        ).pack(side="left", padx=5)

        # 居中显示
        self._dialog.update_idletasks()
        self._center_on_parent(parent)

    def _add_slider(self, label: str, var: tk.IntVar, min_val: int, max_val: int):
        t = self._theme
        frame = tk.Frame(self._dialog, bg=t["bg_secondary"])
        frame.pack(fill="x", padx=30, pady=8)

        tk.Label(
            frame, text=label,
            font=("Microsoft YaHei", 10),
            fg=t["text_primary"], bg=t["bg_secondary"],
        ).pack(anchor="w")

        slider_frame = tk.Frame(frame, bg=t["bg_secondary"])
        slider_frame.pack(fill="x")

        tk.Scale(
            slider_frame, from_=min_val, to=max_val,
            orient="horizontal", variable=var,
            bg=t["bg_secondary"], fg=t["text_primary"],
            highlightbackground=t["bg_secondary"],
            troughcolor=t["progress_bg"],
            length=200, cursor="hand2",
        ).pack(side="left")

        val_label = tk.Label(
            slider_frame, textvariable=var,
            font=("Consolas", 12, "bold"),
            fg=t["accent"], bg=t["bg_secondary"], width=4,
        )
        val_label.pack(side="left", padx=(10, 0))

    def _on_save(self):
        """应用并保存设置"""
        # 更新全局时长
        DEFAULT_DURATIONS[TimerState.FOCUS] = self._focus_var.get() * 60
        DEFAULT_DURATIONS[TimerState.SHORT_BREAK] = self._short_break_var.get() * 60
        DEFAULT_DURATIONS[TimerState.LONG_BREAK] = self._long_break_var.get() * 60

        # 更新长休间隔
        self._timer._long_break_interval = self._interval_var.get()

        # 如果空闲，重置计时器以使用新时长
        if self._timer.state == TimerState.IDLE and not self._timer.is_running:
            self._timer._remaining = DEFAULT_DURATIONS[TimerState.FOCUS]
            self._timer._total_duration = self._timer._remaining

        # 保存到文件
        from data.storage import Storage
        storage = Storage()
        storage.save_settings({
            "focus": self._focus_var.get(),
            "short_break": self._short_break_var.get(),
            "long_break": self._long_break_var.get(),
            "long_break_interval": self._interval_var.get(),
        })

        self._dialog.destroy()

    def _center_on_parent(self, parent):
        """在父窗口居中"""
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()

        dw = self._dialog.winfo_width()
        dh = self._dialog.winfo_height()

        x = px + (pw - dw) // 2
        y = py + (ph - dh) // 2
        self._dialog.geometry(f"+{x}+{y}")
