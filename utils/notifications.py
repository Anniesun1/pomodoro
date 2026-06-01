"""Windows 系统通知和声音"""
import sys


def show_notification(title: str, message: str, duration: int = 5):
    """弹出系统通知 - 使用 winotify 或回退到 winsound"""
    # 尝试 winotify
    try:
        from winotify import Notification
        toast = Notification(
            app_id="番茄钟",
            title=title,
            msg=message,
            duration="short" if duration <= 3 else "long",
        )
        toast.show()
        return
    except ImportError:
        pass

    # 回退: 使用 PowerShell 弹出系统通知 (Win10+)
    try:
        import subprocess
        ps_script = f'''
        [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
        $template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
        $textNodes = $template.GetElementsByTagName("text")
        $textNodes.Item(0).AppendChild($template.CreateTextNode("{title}")) > $null
        $textNodes.Item(1).AppendChild($template.CreateTextNode("{message}")) > $null
        $toast = [Windows.UI.Notifications.ToastNotification]::new($template)
        [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("番茄钟").Show($toast)
        '''
        subprocess.run(
            ["powershell", "-Command", ps_script],
            capture_output=True, creationflags=0x08000000  # CREATE_NO_WINDOW
        )
    except Exception:
        pass


def play_sound():
    """播放提示音"""
    # 方法1: winsound (Windows 内置)
    try:
        import winsound
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        # 再播放一段简单音调
        winsound.Beep(800, 200)
        winsound.Beep(1000, 200)
        winsound.Beep(1200, 300)
        return
    except ImportError:
        pass

    # 方法2: 控制台响铃
    sys.stdout.write('\a')
    sys.stdout.flush()


def notify_timer_complete(state_name: str):
    """计时完成时的通知组合"""
    title = "⏰ 番茄钟"
    if state_name == "focus":
        message = "专注时间结束！休息一下吧~"
    elif "break" in state_name:
        message = "休息时间结束！开始新的番茄吧~"
    else:
        message = "计时结束！"

    play_sound()
    show_notification(title, message)
