"""任务列表面板 — 支持主题和编辑"""
import tkinter as tk
from tkinter import simpledialog
from data.storage import Storage
from ui.themes import LIGHT_THEME


class TaskPanel(tk.Frame):
    """左侧任务列表"""

    def __init__(self, parent, storage: Storage, on_task_select=None,
                 theme: dict = None, **kwargs):
        super().__init__(parent, **kwargs)
        self._theme = theme or LIGHT_THEME
        t = self._theme
        self.configure(bg=t["bg_secondary"], width=220)
        self.storage = storage
        self.on_task_select = on_task_select  # callback(task_id)
        self._current_task_id = None
        self._has_tasks = False

        # 标题
        self.title_label = tk.Label(
            self, text="📋 任务列表",
            font=("Microsoft YaHei", 12, "bold"),
            fg=t["text_primary"], bg=t["bg_secondary"],
        )
        self.title_label.pack(pady=(15, 5), padx=10, anchor="w")

        # 输入框 + 添加按钮
        input_frame = tk.Frame(self, bg=t["bg_secondary"])
        input_frame.pack(fill="x", padx=10, pady=5)

        self.entry = tk.Entry(
            input_frame, font=("Microsoft YaHei", 10),
            relief="solid", bd=1,
            bg=t["bg_input"], fg=t["text_primary"],
            insertbackground=t["text_primary"],
        )
        self.entry.pack(side="left", fill="x", expand=True, ipady=3)
        self.entry.bind("<Return>", lambda e: self.add_task())

        self.add_btn = tk.Button(
            input_frame, text="＋", font=("", 12, "bold"),
            command=self.add_task,
            bg=t["accent"], fg="white", relief="flat",
            padx=8, cursor="hand2",
        )
        self.add_btn.pack(side="left", padx=(5, 0))

        # 任务列表(带滚动条)
        list_frame = tk.Frame(self, bg=t["bg_secondary"])
        list_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.listbox = tk.Listbox(
            list_frame,
            font=("Microsoft YaHei", 10),
            selectmode="single",
            activestyle="none",
            relief="flat", bd=1,
            bg=t["bg_input"], fg=t["text_primary"],
            selectbackground=t["select_bg"],
            selectforeground=t["text_primary"],
        )
        self.listbox.pack(side="left", fill="both", expand=True)

        scrollbar = tk.Scrollbar(list_frame, orient="vertical")
        scrollbar.pack(side="right", fill="y")
        self.listbox.configure(yscrollcommand=scrollbar.set)
        scrollbar.configure(command=self.listbox.yview)

        self.listbox.bind("<<ListboxSelect>>", self._on_select)
        self.listbox.bind("<Double-Button-1>", self._on_double_click)
        self.listbox.bind("<Delete>", lambda e: self.delete_task())

        # 空状态提示
        self.empty_label = tk.Label(
            list_frame, text="还没有任务\n添加一个吧~",
            font=("Microsoft YaHei", 10),
            fg=t["text_muted"], bg=t["bg_secondary"],
            justify="center",
        )

        # 删除按钮
        btn_frame = tk.Frame(self, bg=t["bg_secondary"])
        btn_frame.pack(fill="x", padx=10, pady=(5, 15))

        self.del_btn = tk.Button(
            btn_frame, text="删除选中",
            font=("Microsoft YaHei", 9),
            command=self.delete_task,
            bg=t["reset_btn"], fg="white", relief="flat",
            padx=10, cursor="hand2",
        )
        self.del_btn.pack(side="left")

        # 加载已有任务
        self.refresh()

    def add_task(self):
        title = self.entry.get().strip()
        if not title:
            return
        self.storage.add_task(title)
        self.entry.delete(0, "end")
        self.refresh()

    def delete_task(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        tasks = self.storage.load_tasks()
        if idx < len(tasks):
            task = tasks[idx]
            self.storage.delete_task(task.id)
            self.refresh()

    def rename_task(self, idx: int, new_title: str):
        """重命名任务"""
        tasks = self.storage.load_tasks()
        if idx < len(tasks):
            tasks[idx].title = new_title
            self.storage.save_tasks(tasks)
            self.refresh()

    def refresh(self):
        """刷新任务列表显示"""
        t = self._theme
        self.listbox.delete(0, "end")
        self._task_id_map = {}
        tasks = self.storage.load_tasks()
        self._has_tasks = len(tasks) > 0

        # 空状态
        if not tasks:
            self.listbox.pack_forget()
            self.empty_label.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self.empty_label.place_forget()
            self.listbox.pack(side="left", fill="both", expand=True)

        for i, task in enumerate(tasks):
            tomato_str = "🍅" * min(task.completed_pomodoros, 8) if task.completed_pomodoros > 0 else ""
            display = f"  {task.title}"
            self.listbox.insert("end", display)
            self._task_id_map[i] = task.id

            # 番茄计数提示
            if task.completed_pomodoros > 0:
                self.listbox.insert("end", f"     {tomato_str} ×{task.completed_pomodoros}")
                self._task_id_map[i + 1] = None  # 子项，不对应 task
                # 重新：只用一行显示
            # 简化：只显示标题行，番茄数用小字后缀

        # 重新加载（简化版：一行 = 标题 + 番茄数）
        self.listbox.delete(0, "end")
        self._task_id_map = {}
        for i, task in enumerate(tasks):
            pomo_str = f"  🍅×{task.completed_pomodoros}" if task.completed_pomodoros > 0 else ""
            display = f"  {task.title}  {pomo_str}"
            self.listbox.insert("end", display)
            self._task_id_map[i] = task.id

            # 交替行颜色
            if i % 2 == 0:
                self.listbox.itemconfig(i, bg=t["task_row_even"])
            else:
                self.listbox.itemconfig(i, bg=t["task_row_odd"])

    def focus_entry(self):
        """聚焦输入框"""
        self.entry.focus_set()

    def apply_theme(self, theme: dict):
        """应用新主题"""
        self._theme = theme
        t = theme
        self.configure(bg=t["bg_secondary"])
        self.title_label.configure(bg=t["bg_secondary"], fg=t["text_primary"])
        self.entry.configure(bg=t["bg_input"], fg=t["text_primary"],
                             insertbackground=t["text_primary"])
        self.add_btn.configure(bg=t["accent"])
        self.listbox.configure(
            bg=t["bg_input"], fg=t["text_primary"],
            selectbackground=t["select_bg"], selectforeground=t["text_primary"],
        )
        self.empty_label.configure(bg=t["bg_secondary"], fg=t["text_muted"])
        self.del_btn.configure(bg=t["reset_btn"])

        # 递归更新内部 frame
        for child in self.winfo_children():
            if isinstance(child, tk.Frame):
                child.configure(bg=t["bg_secondary"])

    # === 事件 ===

    def _on_select(self, event):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        task_id = self._task_id_map.get(idx)
        self._current_task_id = task_id
        if self.on_task_select and task_id:
            self.on_task_select(task_id)

    def _on_double_click(self, event):
        """双击编辑任务标题"""
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        task_id = self._task_id_map.get(idx)
        if not task_id:
            return
        task = self.storage.get_task(task_id)
        if not task:
            return

        new_title = simpledialog.askstring(
            "编辑任务", "修改任务名称:",
            initialvalue=task.title,
            parent=self,
        )
        if new_title and new_title.strip():
            self.rename_task(idx, new_title.strip())

    @property
    def current_task_id(self):
        return self._current_task_id
