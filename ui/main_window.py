"""主窗口 — 整合所有 UI 组件和计时器"""
import tkinter as tk
from datetime import datetime

from timer import PomodoroTimer, TimerState
from data.storage import Storage
from data.models import PomodoroRecord
from ui.timer_display import TimerDisplay
from ui.task_panel import TaskPanel
from ui.mini_window import MiniWindow
from ui.themes import STATE_COLORS, STATE_LABELS, LIGHT_THEME, DARK_THEME
from utils.notifications import notify_timer_complete


class MainWindow:
    """番茄钟主窗口"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🍅 番茄钟")
        self.root.geometry("620x480")
        self.root.minsize(500, 380)
        self.root.configure(bg=LIGHT_THEME["bg"])
        self.root.resizable(True, True)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # 主题
        self._theme = LIGHT_THEME
        self._dark_mode = False

        # 核心
        self.timer = PomodoroTimer()
        self.storage = Storage()
        self._load_settings()

        # 今日番茄数缓存
        self._cached_today_count = 0
        self._today_count_dirty = True

        # 当前任务
        self._current_task_id = None

        # 上次状态（用于减少不必要的 UI 更新）
        self._last_running = False
        self._last_state = TimerState.IDLE

        # 迷你窗口
        self._mini = MiniWindow(self.root)
        self._mini.on_restore = self._restore_from_mini
        self._mini.on_start_pause = self._on_start_pause
        self._mini.on_skip = self._on_skip
        self._mini.hide()

        # 绑定回调（on_tick 和 on_state_change 不设置在 timer 上，由轮询处理）
        self.timer.on_complete = self._on_complete

        # 构建 UI
        self._build_ui()

        # 绑定键盘快捷键
        self._bind_keys()

        # 定时刷新 UI (100ms 一次)
        self._poll_timer()

    # === 构建 UI ===

    def _build_ui(self):
        t = self._theme

        # --- 左侧: 任务面板 ---
        self.task_panel = TaskPanel(
            self.root, self.storage,
            on_task_select=self._on_task_select,
            theme=t,
        )
        self.task_panel.pack(side="left", fill="y")

        # 分隔线
        tk.Frame(self.root, width=1, bg=t["divider"]).pack(side="left", fill="y")

        # --- 右侧: 计时区 ---
        right_frame = tk.Frame(self.root, bg=t["bg"])
        right_frame.pack(side="left", fill="both", expand=True)

        # 计时显示
        self.display = TimerDisplay(right_frame, theme=t)
        self.display.pack(fill="both", expand=True, pady=5)

        # 控制按钮
        btn_frame = tk.Frame(right_frame, bg=t["bg"])
        btn_frame.pack(pady=10)

        self.start_btn = tk.Button(
            btn_frame, text="▶ 开始",
            font=("Microsoft YaHei", 11, "bold"),
            command=self._on_start,
            bg=t["start_btn"], fg="white", relief="flat",
            padx=16, pady=6, cursor="hand2",
        )
        self.start_btn.pack(side="left", padx=4)

        self.pause_btn = tk.Button(
            btn_frame, text="⏸ 暂停",
            font=("Microsoft YaHei", 11, "bold"),
            command=self._on_pause,
            bg=t["pause_btn"], fg="white", relief="flat",
            padx=16, pady=6, cursor="hand2", state="disabled",
        )
        self.pause_btn.pack(side="left", padx=4)

        self.skip_btn = tk.Button(
            btn_frame, text="⏭ 跳过",
            font=("Microsoft YaHei", 11),
            command=self._on_skip,
            bg=t["skip_btn"], fg="white", relief="flat",
            padx=16, pady=6, cursor="hand2",
        )
        self.skip_btn.pack(side="left", padx=4)

        self.reset_btn = tk.Button(
            btn_frame, text="↺ 重置",
            font=("Microsoft YaHei", 11),
            command=self._on_reset,
            bg=t["reset_btn"], fg="white", relief="flat",
            padx=16, pady=6, cursor="hand2",
        )
        self.reset_btn.pack(side="left", padx=4)

        # 底部工具栏
        tool_frame = tk.Frame(right_frame, bg=t["bg"])
        tool_frame.pack(pady=(5, 15))

        # 主题切换
        self.theme_btn = tk.Button(
            tool_frame, text="🌙 暗色",
            font=("Microsoft YaHei", 9),
            command=self._toggle_theme,
            bg=t["bg"], fg=t["text_secondary"], relief="flat",
            cursor="hand2",
        )
        self.theme_btn.pack(side="left", padx=4)

        # 迷你窗口切换
        self.mini_btn = tk.Button(
            tool_frame, text="📌 迷你窗口",
            font=("Microsoft YaHei", 9),
            command=self._toggle_mini,
            bg=t["bg"], fg=t["text_secondary"], relief="flat",
            cursor="hand2",
        )
        self.mini_btn.pack(side="left", padx=4)

        # 设置按钮
        self.settings_btn = tk.Button(
            tool_frame, text="⚙ 设置",
            font=("Microsoft YaHei", 9),
            command=self._open_settings,
            bg=t["bg"], fg=t["text_secondary"], relief="flat",
            cursor="hand2",
        )
        self.settings_btn.pack(side="left", padx=4)

    # === 键盘快捷键 ===

    def _bind_keys(self):
        self.root.bind("<space>", lambda e: self._on_start_pause())
        self.root.bind("<Control-Shift-S>", lambda e: self._on_skip())
        self.root.bind("<Control-Shift-R>", lambda e: self._on_reset())
        self.root.bind("<Control-m>", lambda e: self._toggle_mini())
        self.root.bind("<Control-n>", lambda e: self.task_panel.focus_entry())

    # === 按钮回调 ===

    def _on_start_pause(self):
        """智能开始/暂停"""
        if self.timer.is_running:
            self._on_pause()
        else:
            self._on_start()

    def _on_start(self):
        if self.timer.state == TimerState.IDLE and not self.timer.is_running:
            self.timer.start()
        elif not self.timer.is_running:
            self.timer.start()
        self._last_running = self.timer.is_running
        self._last_state = self.timer.state
        self._update_buttons()

    def _on_pause(self):
        self.timer.pause()
        self._last_running = self.timer.is_running
        self._update_buttons()

    def _on_skip(self):
        self.timer.skip()
        self._last_state = self.timer.state
        self._last_running = self.timer.is_running
        self._update_buttons()

    def _on_reset(self):
        self.timer.reset()
        self._last_state = self.timer.state
        self._last_running = self.timer.is_running
        self._update_buttons()

    def _toggle_mini(self):
        self._mini.toggle()

    def _toggle_theme(self):
        """切换亮色/暗色主题"""
        self._dark_mode = not self._dark_mode
        self._theme = DARK_THEME if self._dark_mode else LIGHT_THEME
        t = self._theme

        # 更新主窗口
        self.root.configure(bg=t["bg"])

        # 更新子组件
        self.display.apply_theme(t)
        self.task_panel.apply_theme(t)
        self._mini.apply_theme(t)

        # 更新工具栏按钮
        self.theme_btn.configure(
            text="☀️ 亮色" if self._dark_mode else "🌙 暗色",
            bg=t["bg"], fg=t["text_secondary"],
        )
        self.mini_btn.configure(bg=t["bg"], fg=t["text_secondary"])
        self.settings_btn.configure(bg=t["bg"], fg=t["text_secondary"])

        # 遍历控件更新背景色
        self._update_widget_theme(self.root, t)

        # 更新控制按钮
        self._update_buttons()

    def _update_widget_theme(self, parent, t: dict):
        """递归更新所有控件主题"""
        for child in parent.winfo_children():
            if isinstance(child, tk.Frame) and child not in (
                self.task_panel, self.display,
            ):
                try:
                    child.configure(bg=t["bg"])
                except tk.TclError:
                    pass
                self._update_widget_theme(child, t)

    def _restore_from_mini(self):
        self._mini.hide()
        self.root.deiconify()
        self.root.lift()

    def _open_settings(self):
        """打开设置面板"""
        try:
            from ui.settings_panel import SettingsPanel
            SettingsPanel(self.root, self.timer, theme=self._theme)
        except ImportError:
            pass  # 设置面板稍后创建

    # === 计时器回调 ===

    def _on_complete(self, completed_state: TimerState):
        """阶段完成 — 写记录、发通知"""
        task_id = self._current_task_id

        # 记录番茄
        if completed_state == TimerState.FOCUS:
            record = PomodoroRecord(
                task_id=task_id,
                end_time=datetime.now().isoformat(),
                record_type="focus",
                completed=True,
            )
            self.storage.add_record(record)

            if task_id:
                self.storage.increment_pomodoro(task_id)
                self.task_panel.refresh()
        else:
            record = PomodoroRecord(
                task_id=task_id,
                end_time=datetime.now().isoformat(),
                record_type=completed_state.value,
                completed=True,
            )
            self.storage.add_record(record)

        # 刷新今日计数
        self._today_count_dirty = True

        # 通知
        notify_timer_complete(completed_state.value)

    # === 轮询 UI 更新 (主线程安全) ===

    def _poll_timer(self):
        """定时从计时器同步状态到 UI（优化：只在值变化时更新）"""
        running = self.timer.is_running
        state = self.timer.state

        # 更新时间（每次都更新，因为计时器回调的粒度不够）
        self.display.update_time(self.timer.time_str, self.timer.progress)

        # 状态变化时更新
        if state != self._last_state:
            self.display.update_state(state)
            self._last_state = state

        # 运行状态变化时更新按钮
        if running != self._last_running or state != self._last_state:
            self._update_buttons()
            self._last_running = running

        # 更新番茄计数
        self.display.update_focus_count(self.timer.focus_count)

        # 更新今日统计（缓存刷新）
        if self._today_count_dirty:
            self._cached_today_count = self.storage.count_today_focus()
            self._today_count_dirty = False
        self.display.update_today_count(self._cached_today_count)

        # 更新迷你窗口
        if self._mini.visible:
            self._mini.update_time(self.timer.time_str)
            self._mini.update_state(state)
            self._mini.update_running(running)
            self._mini.update_ring(self.timer.progress, state)

        # 继续轮询
        self.root.after(100, self._poll_timer)

    # === 按钮状态管理 ===

    def _update_buttons(self):
        """更新控制按钮状态"""
        t = self._theme
        running = self.timer.is_running
        idle = self.timer.state == TimerState.IDLE

        if running:
            self.start_btn.configure(state="disabled", bg=t["start_btn_disabled"])
            self.pause_btn.configure(state="normal", bg=t["pause_btn"])
        else:
            self.start_btn.configure(state="normal", bg=t["start_btn"])
            self.pause_btn.configure(state="disabled", bg=t["pause_btn_disabled"])

        if idle and not running:
            self.reset_btn.configure(state="disabled", bg=t["reset_btn_disabled"])
            self.skip_btn.configure(state="disabled", bg=t["skip_btn_disabled"])
        else:
            self.reset_btn.configure(state="normal", bg=t["reset_btn"])
            self.skip_btn.configure(state="normal", bg=t["skip_btn"])

    # === 设置加载 ===

    def _load_settings(self):
        """从文件加载设置"""
        from timer import DEFAULT_DURATIONS
        settings = self.storage.load_settings()
        if settings:
            if "focus" in settings:
                DEFAULT_DURATIONS[TimerState.FOCUS] = settings["focus"] * 60
            if "short_break" in settings:
                DEFAULT_DURATIONS[TimerState.SHORT_BREAK] = settings["short_break"] * 60
            if "long_break" in settings:
                DEFAULT_DURATIONS[TimerState.LONG_BREAK] = settings["long_break"] * 60
            if "long_break_interval" in settings:
                self.timer._long_break_interval = settings["long_break_interval"]
            # 更新计时器初始值
            self.timer._remaining = DEFAULT_DURATIONS[TimerState.FOCUS]
            self.timer._total_duration = self.timer._remaining

    def _on_task_select(self, task_id: str):
        self._current_task_id = task_id

    # === 生命周期 ===

    def _on_close(self):
        self.timer.reset()
        self._mini.destroy()
        self.root.destroy()

    def run(self):
        self.root.mainloop()
