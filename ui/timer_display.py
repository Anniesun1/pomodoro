"""计时显示组件 — 圆形进度环 + 时间数字"""
import tkinter as tk
import math
from timer import TimerState
from ui.themes import STATE_COLORS, STATE_LABELS, LIGHT_THEME


class TimerDisplay(tk.Frame):
    """番茄钟核心显示区域"""

    def __init__(self, parent, theme: dict = None, **kwargs):
        super().__init__(parent, **kwargs)
        self._theme = theme or LIGHT_THEME
        self.configure(bg=self._theme["bg"])

        # 状态标签
        self.state_label = tk.Label(
            self, text=STATE_LABELS[TimerState.IDLE],
            font=("Microsoft YaHei", 14, "bold"),
            fg=STATE_COLORS[TimerState.IDLE], bg=self._theme["bg"],
        )
        self.state_label.pack(pady=(20, 5))

        # 圆形进度环 Canvas
        self._ring_size = 240  # 圆环直径
        self._ring_width = 12  # 环线宽度
        self.progress_canvas = tk.Canvas(
            self, width=self._ring_size + 20, height=self._ring_size + 20,
            bg=self._theme["bg"], highlightthickness=0,
        )
        self.progress_canvas.pack(pady=5)

        # 圆环中心的时间文字
        self.time_label = self.progress_canvas.create_text(
            self._ring_size // 2 + 10, self._ring_size // 2 + 10,
            text="25:00",
            font=("Consolas", 38, "bold"),
            fill=self._theme["text_primary"],
        )

        # 本轮番茄计数
        self.count_label = tk.Label(
            self, text="🍅 x 0",
            font=("Microsoft YaHei", 12),
            fg=self._theme["text_secondary"], bg=self._theme["bg"],
        )
        self.count_label.pack(pady=3)

        # 今日统计
        self.today_label = tk.Label(
            self, text="今日: 0 个番茄",
            font=("Microsoft YaHei", 10),
            fg=self._theme["text_muted"], bg=self._theme["bg"],
        )
        self.today_label.pack(pady=(0, 5))

        # 缓存上次值，避免不必要重绘
        self._last_time_str = ""
        self._last_progress = -1.0
        self._last_state = None
        self._last_focus_count = -1
        self._last_today_count = -1
        self._ring_color = STATE_COLORS[TimerState.IDLE]

        # 绘制初始进度环
        self._draw_ring(0.0, self._ring_color)

    def update_time(self, time_str: str, progress: float):
        """更新时间显示和进度环"""
        if time_str != self._last_time_str:
            self.progress_canvas.itemconfig(self.time_label, text=time_str)
            self._last_time_str = time_str
        # 只在进度变化超过 0.5% 时重绘环
        if abs(progress - self._last_progress) > 0.005:
            self._last_progress = progress
            self._draw_ring(progress, self._ring_color)

    def update_state(self, state: TimerState):
        """更新状态显示"""
        if state == self._last_state:
            return
        self._last_state = state
        self._ring_color = STATE_COLORS.get(state, "#7c8a9b")
        label = STATE_LABELS.get(state, "准备开始")
        self.state_label.configure(text=label, fg=self._ring_color)
        # 重绘进度环颜色
        self._draw_ring(self._last_progress, self._ring_color)

    def update_focus_count(self, count: int):
        """更新本轮番茄计数"""
        if count == self._last_focus_count:
            return
        self._last_focus_count = count
        if count > 0:
            tomatoes = "🍅" * count
            self.count_label.configure(text=f"{tomatoes}  ({count}/4)")
        else:
            self.count_label.configure(text="🍅 x 0")

    def update_today_count(self, count: int):
        """更新今日统计"""
        if count == self._last_today_count:
            return
        self._last_today_count = count
        self.today_label.configure(text=f"今日: {count} 个番茄")

    def apply_theme(self, theme: dict):
        """应用新主题"""
        self._theme = theme
        self.configure(bg=theme["bg"])
        self.state_label.configure(bg=theme["bg"])
        self.count_label.configure(bg=theme["bg"], fg=theme["text_secondary"])
        self.today_label.configure(bg=theme["bg"], fg=theme["text_muted"])
        self.progress_canvas.configure(bg=theme["bg"])
        self.progress_canvas.itemconfig(self.time_label, fill=theme["text_primary"])
        # 重绘圆环
        self._draw_ring(self._last_progress, self._ring_color)

    def _draw_ring(self, progress: float, color: str):
        """绘制圆形进度环"""
        canvas = self.progress_canvas
        canvas.delete("ring")

        cx = self._ring_size // 2 + 10  # 中心 x
        cy = self._ring_size // 2 + 10  # 中心 y
        r = self._ring_size // 2 - 6    # 半径
        width = self._ring_width

        # 背景环（灰色底环）
        self._create_arc(canvas, cx, cy, r, width, 0, 360,
                         self._theme["progress_bg"], "bg_ring")

        # 进度弧
        if progress > 0:
            extent = -progress * 360  # 逆时针
            self._create_arc(canvas, cx, cy, r, width, 90, extent,
                             color, "progress_ring")

    def _create_arc(self, canvas, cx, cy, r, width, start, extent, color, tag):
        """绘制弧形线（用多个小线段模拟圆角粗弧线）"""
        import math
        # 使用 Canvas create_arc 绘制环形进度
        x1 = cx - r
        y1 = cy - r
        x2 = cx + r
        y2 = cy + r

        if extent == 360 or extent == -360:
            # 完整圆
            canvas.create_oval(
                x1 - width//2, y1 - width//2,
                x2 + width//2, y2 + width//2,
                fill="", outline=color, width=width,
                tags=tag,
            )
        else:
            # 弧线
            canvas.create_arc(
                x1, y1, x2, y2,
                start=start, extent=extent,
                style="arc",
                outline=color, width=width,
                tags=tag,
            )
