"""迷你置顶悬浮窗 — 带进度环和主题支持"""
import tkinter as tk
from timer import TimerState
from ui.themes import STATE_COLORS, STATE_LABELS, LIGHT_THEME


class MiniWindow:
    """迷你悬浮窗 — 始终置顶，仅显示时间和进度"""

    def __init__(self, master=None):
        self._theme = LIGHT_THEME
        self._window = tk.Toplevel(master)
        self._window.title("番茄钟")
        self._window.geometry("160x160")
        self._window.overrideredirect(True)  # 无边框
        self._window.attributes("-topmost", True)  # 置顶
        self._window.configure(bg=self._theme["bg_secondary"])

        # 拖动支持
        self._drag_x = 0
        self._drag_y = 0
        self._window.bind("<Button-1>", self._start_drag)
        self._window.bind("<B1-Motion>", self._do_drag)
        self._window.bind("<Double-Button-1>", self._on_double_click)
        self._window.bind("<Button-3>", self._on_right_click)  # 右键菜单

        self.on_restore = None      # 恢复主窗口回调
        self.on_start_pause = None  # 开始/暂停回调
        self.on_skip = None         # 跳过回调

        self._visible = False

        # 构建 UI
        self._build_ui()

    def _build_ui(self):
        bg = self._theme["bg_secondary"]

        # 顶部栏（拖动标题 + 关闭按钮）
        top_bar = tk.Frame(self._window, bg=bg, height=22)
        top_bar.pack(fill="x", padx=4, pady=(4, 0))
        top_bar.pack_propagate(False)

        tk.Label(
            top_bar, text="🍅", font=("", 10),
            fg=self._theme["text_primary"], bg=bg,
        ).pack(side="left")

        close_btn = tk.Label(
            top_bar, text="×", font=("", 12, "bold"),
            fg=self._theme["text_muted"], bg=bg,
            cursor="hand2",
        )
        close_btn.pack(side="right")
        close_btn.bind("<Button-1>", lambda e: self.hide())

        # 进度环 Canvas（60x60 小号）
        self._ring_size = 90
        self._ring_width = 6
        self.ring_canvas = tk.Canvas(
            self._window, width=self._ring_size + 10,
            height=self._ring_size + 20,
            bg=bg, highlightthickness=0,
        )
        self.ring_canvas.pack(pady=(4, 0))

        # 环中心的时间文字
        self.time_text_id = self.ring_canvas.create_text(
            self._ring_size // 2 + 5, self._ring_size // 2 + 8,
            text="25:00",
            font=("Consolas", 16, "bold"),
            fill=self._theme["text_primary"],
        )

        # 状态标签
        self.state_label = tk.Label(
            self._window, text="准备开始",
            font=("Microsoft YaHei", 8),
            fg=STATE_COLORS[TimerState.IDLE], bg=bg,
        )
        self.state_label.pack(pady=(2, 4))

        # 按钮栏
        btn_frame = tk.Frame(self._window, bg=bg)
        btn_frame.pack()

        self.play_btn = tk.Label(
            btn_frame, text="▶",
            font=("", 11, "bold"),
            fg=self._theme["start_btn"], bg=bg,
            cursor="hand2", padx=6,
        )
        self.play_btn.pack(side="left")
        self.play_btn.bind("<Button-1>", lambda e: self._on_play_click())

        tk.Label(btn_frame, text="  ", bg=bg, font=("", 4)).pack(side="left")

        self.skip_btn_label = tk.Label(
            btn_frame, text="⏭",
            font=("", 10),
            fg=self._theme["text_muted"], bg=bg,
            cursor="hand2", padx=6,
        )
        self.skip_btn_label.pack(side="left")
        self.skip_btn_label.bind("<Button-1>", lambda e: self._on_skip_click())

        self._last_time_str = ""
        self._last_progress = -1.0
        self._last_state = None
        self._last_running = False

        # 初始环
        self._draw_ring(0.0, STATE_COLORS[TimerState.IDLE])

    def _on_play_click(self):
        if self.on_start_pause:
            self.on_start_pause()

    def _on_skip_click(self):
        if self.on_skip:
            self.on_skip()

    def _on_right_click(self, event):
        menu = tk.Menu(self._window, tearoff=0)
        menu.add_command(label="恢复主窗口", command=self._on_double_click)
        menu.add_separator()
        menu.add_command(label="隐藏迷你窗口", command=self.hide)
        menu.tk_popup(event.x_root, event.y_root)

    def show(self):
        self._window.deiconify()
        self._visible = True

    def hide(self):
        self._window.withdraw()
        self._visible = False

    @property
    def visible(self):
        return self._visible

    def toggle(self):
        if self._visible:
            self.hide()
        else:
            self.show()

    def update_time(self, time_str: str):
        if time_str != self._last_time_str:
            self.ring_canvas.itemconfig(self.time_text_id, text=time_str)
            self._last_time_str = time_str

    def update_state(self, state: TimerState):
        if state == self._last_state:
            return
        self._last_state = state
        color = STATE_COLORS.get(state, "#7c8a9b")
        self.state_label.configure(text=STATE_LABELS.get(state, "准备开始"), fg=color)

    def update_running(self, is_running: bool):
        """更新播放按钮图标"""
        if is_running == self._last_running:
            return
        self._last_running = is_running
        self.play_btn.configure(text="⏸" if is_running else "▶")

    def update_ring(self, progress: float, state: TimerState):
        """更新迷你进度环"""
        if abs(progress - self._last_progress) > 0.005:
            self._last_progress = progress
        color = STATE_COLORS.get(state, "#7c8a9b")
        self._draw_ring(progress, color)

    def apply_theme(self, theme: dict):
        """应用主题"""
        self._theme = theme
        bg = theme["bg_secondary"]
        self._window.configure(bg=bg)
        self.ring_canvas.configure(bg=bg)
        self.ring_canvas.itemconfig(self.time_text_id, fill=theme["text_primary"])
        self.state_label.configure(bg=bg)
        for widget in self._window.winfo_children():
            if isinstance(widget, tk.Frame):
                widget.configure(bg=bg)
                for child in widget.winfo_children():
                    if isinstance(child, tk.Label):
                        child.configure(bg=bg, fg=theme["text_muted"])
        # 重绘环
        color = STATE_COLORS.get(self._last_state, "#7c8a9b")
        self._draw_ring(self._last_progress, color)

    def destroy(self):
        self._window.destroy()

    # === 窗口拖动 ===

    def _start_drag(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _do_drag(self, event):
        x = self._window.winfo_pointerx() - self._drag_x
        y = self._window.winfo_pointery() - self._drag_y
        self._window.geometry(f"+{x}+{y}")

    def _on_double_click(self, event=None):
        if self.on_restore:
            self.on_restore()

    # === 进度环 ===

    def _draw_ring(self, progress: float, color: str):
        canvas = self.ring_canvas
        canvas.delete("ring")

        cx = self._ring_size // 2 + 5
        cy = self._ring_size // 2 + 8
        r = self._ring_size // 2 - 4
        width = self._ring_width

        # 背景环
        x1, y1 = cx - r, cy - r
        x2, y2 = cx + r, cy + r
        canvas.create_oval(
            x1 - width//2, y1 - width//2,
            x2 + width//2, y2 + width//2,
            fill="", outline=self._theme["progress_bg"], width=width,
            tags="ring",
        )

        # 进度弧
        if progress > 0:
            canvas.create_arc(
                x1, y1, x2, y2,
                start=90, extent=-progress * 360,
                style="arc",
                outline=color, width=width,
                tags="ring",
            )
