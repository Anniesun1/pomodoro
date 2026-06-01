"""番茄钟核心计时器 — 状态机 + 倒计时"""
import threading
import time
from enum import Enum


class TimerState(Enum):
    IDLE = "idle"
    FOCUS = "focus"
    SHORT_BREAK = "short_break"
    LONG_BREAK = "long_break"


# 默认时长（秒）— 可通过设置面板修改
DEFAULT_DURATIONS = {
    TimerState.FOCUS: 25 * 60,       # 25 分钟
    TimerState.SHORT_BREAK: 5 * 60,  # 5 分钟
    TimerState.LONG_BREAK: 15 * 60,  # 15 分钟
}


class PomodoroTimer:
    """番茄钟计时器"""

    def __init__(self):
        self._state: TimerState = TimerState.IDLE
        self._remaining: int = DEFAULT_DURATIONS[TimerState.FOCUS]
        self._total_duration: int = DEFAULT_DURATIONS[TimerState.FOCUS]
        self._running: bool = False
        self._thread: threading.Thread = None
        self._lock = threading.Lock()
        self._focus_count: int = 0  # 本轮已完成的专注次数
        self._long_break_interval: int = 4  # 几个番茄后长休

        # 回调
        self.on_tick = None         # (remaining_seconds: int)
        self.on_state_change = None # (new_state: TimerState)
        self.on_complete = None     # (completed_state: TimerState)

    # === 属性（线程安全读取） ===

    @property
    def state(self) -> TimerState:
        with self._lock:
            return self._state

    @property
    def remaining(self) -> int:
        with self._lock:
            return self._remaining

    @property
    def total_duration(self) -> int:
        with self._lock:
            return self._total_duration

    @property
    def is_running(self) -> bool:
        with self._lock:
            return self._running

    @property
    def focus_count(self) -> int:
        with self._lock:
            return self._focus_count

    @property
    def progress(self) -> float:
        """返回已完成进度 0.0 ~ 1.0"""
        with self._lock:
            if self._total_duration == 0:
                return 0.0
            return 1.0 - (self._remaining / self._total_duration)

    @property
    def time_str(self) -> str:
        """返回 MM:SS 格式字符串"""
        with self._lock:
            m = self._remaining // 60
            s = self._remaining % 60
            return f"{m:02d}:{s:02d}"

    # === 控制 ===

    def start(self):
        """开始或恢复计时"""
        with self._lock:
            if self._state == TimerState.IDLE:
                self._set_state_locked(TimerState.FOCUS)
                self._remaining = DEFAULT_DURATIONS[TimerState.FOCUS]
                self._total_duration = self._remaining
            self._running = True
        self._start_tick_thread()
        self._notify_tick()

    def pause(self):
        """暂停计时"""
        with self._lock:
            self._running = False

    def reset(self):
        """重置计时器到初始状态"""
        with self._lock:
            self._running = False
            self._state = TimerState.IDLE
            self._remaining = DEFAULT_DURATIONS[TimerState.FOCUS]
            self._total_duration = self._remaining
            self._focus_count = 0
        self._notify_tick()
        self._notify_state_change()

    def skip(self):
        """跳过当前阶段，直接进入下一阶段"""
        with self._lock:
            self._running = False
        self._handle_complete()

    # === 内部逻辑 ===

    def _start_tick_thread(self):
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._tick_loop, daemon=True)
        self._thread.start()

    def _tick_loop(self):
        """每秒递减，直到暂停或归零"""
        while True:
            with self._lock:
                if not self._running:
                    break
            time.sleep(1)
            with self._lock:
                if not self._running:
                    break
                self._remaining -= 1
                self._notify_tick()
                done = (self._remaining <= 0)
                if done:
                    self._running = False
            # 锁外处理完成逻辑，避免死锁
            if done:
                self._handle_complete()
                break

    def _handle_complete(self):
        """当前阶段结束时调用"""
        with self._lock:
            prev_state = self._state

            if prev_state == TimerState.FOCUS:
                self._focus_count += 1
                # 达到长休间隔后进入长休
                if self._focus_count >= self._long_break_interval:
                    self._focus_count = 0
                    self._set_state_locked(TimerState.LONG_BREAK)
                    self._remaining = DEFAULT_DURATIONS[TimerState.LONG_BREAK]
                else:
                    self._set_state_locked(TimerState.SHORT_BREAK)
                    self._remaining = DEFAULT_DURATIONS[TimerState.SHORT_BREAK]
            else:
                # 休息结束，回到空闲
                self._set_state_locked(TimerState.IDLE)
                self._remaining = DEFAULT_DURATIONS[TimerState.FOCUS]

            self._total_duration = self._remaining

        # 通知状态变更和阶段完成（锁外调用，避免回调中死锁）
        self._notify_state_change()
        self._notify_complete(prev_state)

    def _set_state_locked(self, new_state: TimerState):
        """在锁内设置状态"""
        old = self._state
        self._state = new_state
        if old != new_state:
            # 锁外通知
            pass

    def _set_state(self, new_state: TimerState):
        """设置状态（带通知）"""
        with self._lock:
            old = self._state
            self._state = new_state
            changed = old != new_state
        if changed:
            self._notify_state_change()

    def _notify_tick(self):
        if self.on_tick:
            self.on_tick(self._remaining)

    def _notify_state_change(self):
        if self.on_state_change:
            self.on_state_change(self._state)

    def _notify_complete(self, completed_state: TimerState):
        if self.on_complete:
            self.on_complete(completed_state)
