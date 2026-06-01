"""主题和颜色常量定义"""

from timer import TimerState

# === 状态颜色 ===
STATE_COLORS = {
    TimerState.IDLE: "#7c8a9b",
    TimerState.FOCUS: "#e74c3c",
    TimerState.SHORT_BREAK: "#2ecc71",
    TimerState.LONG_BREAK: "#3498db",
}

STATE_LABELS = {
    TimerState.IDLE: "准备开始",
    TimerState.FOCUS: "专注中",
    TimerState.SHORT_BREAK: "短休息",
    TimerState.LONG_BREAK: "长休息",
}

# === 亮色主题 ===
LIGHT_THEME = {
    "name": "light",
    "bg": "#f5f6fa",
    "bg_secondary": "#ffffff",
    "bg_input": "#f8f9fa",
    "text_primary": "#2c3e50",
    "text_secondary": "#7c8a9b",
    "text_muted": "#95a5a6",
    "border": "#e0e0e0",
    "divider": "#e0e0e0",
    "accent": "#3498db",
    "select_bg": "#d5e8f8",
    "progress_bg": "#e0e0e0",
    "progress_fill": "#3498db",
    "start_btn": "#2ecc71",
    "start_btn_disabled": "#a0d9b8",
    "pause_btn": "#f39c12",
    "pause_btn_disabled": "#f5cba7",
    "skip_btn": "#95a5a6",
    "skip_btn_disabled": "#cdd3d7",
    "reset_btn": "#e74c3c",
    "reset_btn_disabled": "#f5a69a",
    "task_row_odd": "#ffffff",
    "task_row_even": "#f8f9fa",
}

# === 暗色主题 ===
DARK_THEME = {
    "name": "dark",
    "bg": "#1e1e2e",
    "bg_secondary": "#282840",
    "bg_input": "#313150",
    "text_primary": "#e0e0f0",
    "text_secondary": "#b0b0c8",
    "text_muted": "#7878a0",
    "border": "#404060",
    "divider": "#404060",
    "accent": "#5dade2",
    "select_bg": "#3a3a6a",
    "progress_bg": "#404060",
    "progress_fill": "#5dade2",
    "start_btn": "#27ae60",
    "start_btn_disabled": "#1d6b42",
    "pause_btn": "#e67e22",
    "pause_btn_disabled": "#7d5a30",
    "skip_btn": "#6c7a89",
    "skip_btn_disabled": "#4a5460",
    "reset_btn": "#c0392b",
    "reset_btn_disabled": "#6b2a22",
    "task_row_odd": "#282840",
    "task_row_even": "#303050",
}
