"""CustomTkinter desktop interface for Smart To-Do List Manager."""
import tkinter as tk
from tkinter import messagebox
import calendar
import sqlite3
from datetime import date, datetime
import customtkinter as ctk
from shared.utils import CATEGORIES, PRIORITIES, countdown_text
from frontend.game_ui import ArcadeWindow


class TodoApp(ctk.CTk):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.title("Smart To-Do | Task Manager")
        self.geometry("1180x820")
        self.minsize(900, 700)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.configure(fg_color="#10121a")
        self.timer_labels = {}
        self.today_only = False
        self._build()
        self.refresh()
        self.after(1000, self._tick_timers)
        self.after(2000, self._poll_external_changes)

    def _build(self):
        self.grid_columnconfigure(1, weight=1); self.grid_rowconfigure(0, weight=1)
        sidebar = ctk.CTkFrame(self, width=210, corner_radius=0, fg_color="#171a25")
        sidebar.grid(row=0, column=0, sticky="nsew"); sidebar.grid_propagate(False)
        ctk.CTkLabel(sidebar, text="✦ SMART TODO", font=ctk.CTkFont(size=21, weight="bold"), text_color="#69b8ff").pack(padx=20, pady=(30, 8), anchor="w")
        ctk.CTkLabel(sidebar, text="PLAN • PRIORITIZE • FINISH", font=ctk.CTkFont(size=10), text_color="#9298aa").pack(padx=20, pady=(0, 30), anchor="w")
        ctk.CTkButton(sidebar, text="＋  Add a task", command=self.add_dialog, height=42, corner_radius=12).pack(fill="x", padx=16, pady=6)
        ctk.CTkButton(sidebar, text="↶  Undo delete", command=self.undo, fg_color="#292d3b", hover_color="#373c50", height=40).pack(fill="x", padx=16, pady=6)
        ctk.CTkButton(sidebar, text="▶  Next pending task", command=self.next_task, fg_color="#292d3b", hover_color="#373c50", height=40).pack(fill="x", padx=16, pady=6)
        ctk.CTkButton(sidebar, text="🎮  Game Arcade", command=self.open_arcade,
                      fg_color="#4b3971", hover_color="#60488e", height=40).pack(fill="x", padx=16, pady=(14, 6))
        ctk.CTkLabel(sidebar, text="Five DSA concepts", text_color="#aeb5c8", font=ctk.CTkFont(size=12, weight="bold")).pack(padx=20, pady=(35, 6), anchor="w")
        ctk.CTkLabel(sidebar, text="Linked list  •  live tasks\nStack  •  undo\nQueue  •  FIFO\nHash table  •  ID lookup\nMerge sort  •  task ordering", justify="left", text_color="#80879a", font=ctk.CTkFont(size=12),).pack(padx=20, anchor="w")

        main = ctk.CTkFrame(self, fg_color="transparent"); main.grid(row=0, column=1, sticky="nsew", padx=28, pady=24)
        main.grid_columnconfigure(0, weight=1); main.grid_rowconfigure(6, weight=1)
        main.grid_columnconfigure(1, weight=0)
        ctk.CTkLabel(main, text="Your day, organized.", font=ctk.CTkFont(size=28, weight="bold")).grid(row=0, column=0, sticky="w")
        self.refresh_button = ctk.CTkButton(main, text="↻  Refresh", width=108, height=34,
                                            fg_color="#292d3b", hover_color="#3a4156",
                                            command=self.reload_tasks)
        self.refresh_button.grid(row=0, column=1, sticky="e", padx=(10, 0))
        ctk.CTkLabel(main, text="Deadlines are reminders. Click Complete when the task is finished.", text_color="#9298aa").grid(row=1, column=0, sticky="w", pady=(2, 18))
        self.stats = ctk.CTkFrame(main, fg_color="transparent"); self.stats.grid(row=2, column=0, sticky="ew", pady=(0, 18))
        self.insights = ctk.CTkFrame(main, fg_color="#171b27", corner_radius=16)
        self.insights.grid(row=3, column=0, sticky="ew", pady=(0, 16))
        self.insights.grid_columnconfigure(0, weight=1); self.insights.grid_columnconfigure(1, weight=1)
        progress_panel = ctk.CTkFrame(self.insights, fg_color="transparent")
        progress_panel.grid(row=0, column=0, sticky="nsew", padx=(18, 12), pady=14)
        ctk.CTkLabel(progress_panel, text="OVERALL PROGRESS", text_color="#a5aec2", font=ctk.CTkFont(size=11, weight="bold")).pack(anchor="w")
        self.progress_value = ctk.CTkLabel(progress_panel, text="0%", text_color="#a98bff", font=ctk.CTkFont(size=25, weight="bold"))
        self.progress_value.pack(anchor="w", pady=(5, 0))
        self.progress_bar = ctk.CTkProgressBar(progress_panel, height=10, corner_radius=6, progress_color="#8f73ff", fg_color="#303448")
        self.progress_bar.pack(fill="x", pady=(8, 5)); self.progress_bar.set(0)
        self.progress_caption = ctk.CTkLabel(progress_panel, text="Complete a task to start your progress.", text_color="#8992a8", font=ctk.CTkFont(size=11))
        self.progress_caption.pack(anchor="w")
        activity_panel = ctk.CTkFrame(self.insights, fg_color="transparent")
        activity_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 16), pady=10)
        ctk.CTkLabel(activity_panel, text="7-DAY ACTIVITY", text_color="#a5aec2", font=ctk.CTkFont(size=11, weight="bold")).pack(anchor="w", padx=5)
        self.activity_canvas = tk.Canvas(activity_panel, height=82, bg="#171b27", highlightthickness=0)
        self.activity_canvas.pack(fill="x", expand=True)
        self.activity_canvas.bind("<Configure>", lambda _event: self._draw_activity())
        self.search = ctk.CTkEntry(main, placeholder_text="Search task titles…", width=220)
        self.search.grid(row=4, column=0, sticky="new"); self.search.bind("<KeyRelease>", lambda _e: self.refresh())
        filters = ctk.CTkFrame(main, fg_color="transparent"); filters.grid(row=5, column=0, sticky="new", pady=(10, 10))
        self.today_button = ctk.CTkButton(filters, text="Due today", width=100, height=32, command=self.toggle_today,
                                          fg_color="#302743", hover_color="#46345e")
        self.today_button.pack(side="left", padx=(0, 8))
        self.status_filter = ctk.CTkOptionMenu(filters, values=["All tasks", "Pending tasks", "Completed tasks"], command=lambda _v: self.refresh(), width=150); self.status_filter.pack(side="left", padx=(0, 8))
        self.category_filter = ctk.CTkOptionMenu(filters, values=["All", *CATEGORIES], command=lambda _v: self.refresh(), width=130); self.category_filter.pack(side="left", padx=8)
        self.priority_filter = ctk.CTkOptionMenu(filters, values=["All", *PRIORITIES], command=lambda _v: self.refresh(), width=115); self.priority_filter.pack(side="left", padx=8)
        self.sort_filter = ctk.CTkOptionMenu(filters, values=["Created", "Priority", "Deadline"], command=lambda _v: self.refresh(), width=130); self.sort_filter.pack(side="left", padx=8)
        self.list_frame = ctk.CTkScrollableFrame(main, fg_color="#151824", corner_radius=16)
        self.list_frame.grid(row=6, column=0, sticky="nsew", pady=(8, 0))

    def refresh(self):
        if not hasattr(self, "list_frame"): return
        self.timer_labels = {}
        stats = self.manager.dashboard()
        for child in self.stats.winfo_children(): child.destroy()
        values = [("TOTAL", stats["total"], "#6bbcff"), ("PENDING", stats["pending"], "#b38aff"), ("COMPLETED", stats["completed"], "#51d6ae"), ("OVERDUE", stats["overdue"], "#ff777f"), ("DONE", f'{stats["completion"]}%', "#e9baff")]
        for label, value, color in values:
            card = ctk.CTkFrame(self.stats, fg_color="#1a1e2b", corner_radius=14); card.pack(side="left", fill="x", expand=True, padx=(0, 9))
            ctk.CTkLabel(card, text=label, text_color="#939bad", font=ctk.CTkFont(size=10, weight="bold")).pack(anchor="w", padx=13, pady=(11, 0))
            ctk.CTkLabel(card, text=str(value), text_color=color, font=ctk.CTkFont(size=23, weight="bold")).pack(anchor="w", padx=13, pady=(0, 10))
        self.progress_value.configure(text=f'{stats["completion"]}%')
        self.progress_bar.set(stats["completion"] / 100)
        self.progress_caption.configure(text=f'{stats["completed"]} of {stats["total"]} tasks complete')
        self._draw_activity()
        sort_map = {"Created": "created_at", "Priority": "priority", "Deadline": "due_date"}
        status_map = {"All tasks": "All", "Pending tasks": "Pending", "Completed tasks": "Completed"}
        tasks = self.manager.query(self.search.get(), status_map[self.status_filter.get()], self.category_filter.get(), self.priority_filter.get(), sort_map[self.sort_filter.get()])
        if self.today_only:
            today = date.today().isoformat()
            tasks = [task for task in tasks if task.get("due_date") == today]
        self._db_snapshot = self._task_snapshot(self.manager.all_tasks())
        for child in self.list_frame.winfo_children(): child.destroy()
        ctk.CTkLabel(self.list_frame, text=f'{self.status_filter.get()}  ·  {len(tasks)} shown',
                     text_color="#aeb7ca", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=12, pady=(10, 2))
        if not tasks:
            empty_text = {"All tasks": "No tasks yet. Add one to get started.",
                          "Pending tasks": "No pending tasks. New tasks will appear here.",
                          "Completed tasks": "No completed tasks yet. Click Complete on a finished task."}[self.status_filter.get()]
            ctk.CTkLabel(self.list_frame, text=empty_text, text_color="#a0a6b5").pack(pady=35)
        for task in tasks:
            self._task_card(task)

    def toggle_today(self):
        self.today_only = not self.today_only
        self.today_button.configure(fg_color="#7555cc" if self.today_only else "#302743")
        self.refresh()

    def reload_tasks(self):
        try:
            self.manager.refresh()
            self.refresh()
            self.refresh_button.configure(text="✓  Updated")
            self.after(1200, lambda: self.refresh_button.configure(text="↻  Refresh"))
        except sqlite3.Error as error:
            messagebox.showerror("Could not refresh tasks", str(error), parent=self)

    def _draw_activity(self):
        if not hasattr(self, "activity_canvas"):
            return
        canvas = self.activity_canvas
        width = max(canvas.winfo_width(), 280)
        height = max(canvas.winfo_height(), 72)
        canvas.delete("all")
        today = date.today()
        days = [date.fromordinal(today.toordinal() - offset) for offset in range(6, -1, -1)]
        completed_by_day = {}
        for task in self.manager.all_tasks():
            if task.get("status") == "Completed" and task.get("completed_at"):
                completed_date = task["completed_at"][:10]
                completed_by_day[completed_date] = completed_by_day.get(completed_date, 0) + 1
        counts = [completed_by_day.get(day.isoformat(), 0) for day in days]
        maximum = max(counts, default=0) or 1
        chart_top, chart_bottom = 8, height - 19
        chart_height = chart_bottom - chart_top
        gap = 10
        bar_width = max(12, min(30, (width - 34 - gap * 6) // 7))
        total_width = bar_width * 7 + gap * 6
        start_x = max(17, (width - total_width) // 2)
        for index, (day, count) in enumerate(zip(days, counts)):
            x0 = start_x + index * (bar_width + gap)
            bar_height = max(3, int((count / maximum) * (chart_height - 15)))
            color = "#8f73ff" if day == today else "#45b9d6" if count else "#343a4b"
            canvas.create_rectangle(x0, chart_bottom - bar_height, x0 + bar_width, chart_bottom,
                                    fill=color, outline="", width=0)
            if count:
                canvas.create_text(x0 + bar_width / 2, chart_bottom - bar_height - 7, text=str(count),
                                   fill="#cbd2e2", font=("Segoe UI", 8))
            canvas.create_text(x0 + bar_width / 2, height - 8, text=day.strftime("%a")[0],
                               fill="#929bb0", font=("Segoe UI", 8))

    @staticmethod
    def _task_snapshot(tasks):
        fields = ("id", "title", "description", "category", "priority", "due_date", "due_time", "status", "created_at", "completed_at")
        return tuple(tuple(task.get(field) for field in fields) for task in tasks)

    def _poll_external_changes(self):
        try:
            current = self.manager.database.get_all_tasks()
            if self._task_snapshot(current) != self._db_snapshot:
                self.manager.refresh()
                self.refresh()
        except sqlite3.Error as error:
            messagebox.showerror("Database", str(error), parent=self)
        self.after(2000, self._poll_external_changes)

    def _task_card(self, task):
        colors = {"High": ("#ff7185", "#48232d"), "Medium": ("#eeb95c", "#41351f"), "Low": ("#56c9aa", "#1c403a")}
        card = ctk.CTkFrame(self.list_frame, fg_color="#1d2230", corner_radius=13); card.pack(fill="x", padx=7, pady=6)
        card.grid_columnconfigure(0, weight=1)
        title = f'{"✓  " if task["status"] == "Completed" else ""}{task["title"]}'
        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=15, weight="bold"), anchor="w").grid(row=0, column=0, sticky="ew", padx=14, pady=(11, 1))
        due_label = task["due_date"] or "not set"
        if task.get("due_time"): due_label += " at " + task["due_time"]
        info = f'{task["category"]}   •   Due {due_label}   •   {task["status"]}'
        ctk.CTkLabel(card, text=info, text_color="#bdc5d8", font=ctk.CTkFont(size=11), anchor="w").grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 3))
        priority_color, priority_bg = colors[task["priority"]]
        ctk.CTkLabel(card, text=f'{task["priority"].upper()} PRIORITY', text_color=priority_color,
                     fg_color=priority_bg, corner_radius=7, font=ctk.CTkFont(size=10, weight="bold")).grid(row=0, column=1, padx=8, pady=8)
        timer = ctk.CTkLabel(card, text=countdown_text(task), text_color="#aeb5c8", font=ctk.CTkFont(size=11), anchor="w")
        timer.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 10))
        self.timer_labels[task["id"]] = (timer, task)
        actions = ctk.CTkFrame(card, fg_color="transparent"); actions.grid(row=1, column=2, rowspan=2, padx=9)
        if task["status"] == "Pending": ctk.CTkButton(actions, text="Complete", width=78, command=lambda i=task["id"]: self.complete(i)).pack(side="left", padx=3)
        ctk.CTkButton(actions, text="Edit", width=48, fg_color="#33394a", command=lambda t=task: self.edit_dialog(t)).pack(side="left", padx=3)
        ctk.CTkButton(actions, text="×", width=34, fg_color="#633640", hover_color="#82434e", command=lambda i=task["id"]: self.delete(i)).pack(side="left", padx=3)

    def _tick_timers(self):
        now = datetime.now()
        for label, task in self.timer_labels.values():
            label.configure(text=countdown_text(task, now))
            if task.get("status") == "Completed" or not task.get("due_date"):
                color = "#7f879a"
            else:
                due = datetime.fromisoformat(task["due_date"] + "T" + (task.get("due_time") or "23:59"))
                seconds_left = (due - now).total_seconds()
                color = "#ff737d" if seconds_left <= 3600 else "#edb957" if seconds_left <= 86400 else "#8e97ad"
            label.configure(text_color=color)
        self.after(1000, self._tick_timers)

    def task_dialog(self, task=None):
        dialog = ctk.CTkToplevel(self); dialog.title("Edit task" if task else "Add task"); dialog.geometry("460x620"); dialog.transient(self); dialog.grab_set()
        dialog.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(dialog, text="Update your task" if task else "Create a task", font=ctk.CTkFont(size=22, weight="bold")).pack(padx=24, pady=(22, 14), anchor="w")
        title = ctk.CTkEntry(dialog, placeholder_text="Task title *", height=40); title.pack(fill="x", padx=24, pady=6)
        desc = ctk.CTkTextbox(dialog, height=105); desc.pack(fill="x", padx=24, pady=6)
        category = ctk.CTkOptionMenu(dialog, values=list(CATEGORIES)); category.pack(fill="x", padx=24, pady=6)
        priority = ctk.CTkOptionMenu(dialog, values=list(PRIORITIES)); priority.pack(fill="x", padx=24, pady=6)
        date_row = ctk.CTkFrame(dialog, fg_color="transparent"); date_row.pack(fill="x", padx=24, pady=6)
        due = ctk.CTkEntry(date_row, placeholder_text="Due date (YYYY-MM-DD, optional)"); due.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkButton(date_row, text="Choose date", width=100, command=lambda: self._open_calendar(dialog, due)).pack(side="left")
        due_time = ctk.CTkEntry(dialog, placeholder_text="Due time (24-hour HH:MM, optional)"); due_time.pack(fill="x", padx=24, pady=6)
        ctk.CTkLabel(dialog, text="Past dates and times are not accepted.", text_color="#969daf", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=24)
        if task:
            title.insert(0, task["title"]); desc.insert("1.0", task["description"] or "")
            category.set(task["category"]); priority.set(task["priority"]); due.insert(0, task["due_date"] or "")
            due_time.insert(0, task.get("due_time") or "")
        def save():
            try:
                args = (title.get(), desc.get("1.0", "end").strip(), category.get(), priority.get(), due.get().strip(), due_time.get().strip())
                if task: self.manager.edit_task(task["id"], *args)
                else: self.manager.add_task(*args)
                dialog.destroy(); self.refresh()
            except (ValueError, KeyError, OSError, sqlite3.Error) as error:
                messagebox.showerror("Could not save task", str(error), parent=dialog)
        ctk.CTkButton(dialog, text="Save task", height=42, command=save).pack(fill="x", padx=24, pady=20)

    def _open_calendar(self, parent, date_entry):
        window = ctk.CTkToplevel(parent); window.title("Choose due date"); window.geometry("340x360"); window.transient(parent); window.grab_set()
        month_start = [date.today().replace(day=1)]
        header = ctk.CTkFrame(window, fg_color="transparent"); header.pack(fill="x", padx=12, pady=12)
        body = ctk.CTkFrame(window, fg_color="transparent"); body.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        def draw_month():
            for widget in body.winfo_children(): widget.destroy()
            current_month = month_start[0]
            ctk.CTkButton(header, text="‹", width=42, command=lambda: shift_month(-1)).grid(row=0, column=0, padx=4)
            ctk.CTkLabel(header, text=current_month.strftime("%B %Y"), font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=1, padx=20)
            ctk.CTkButton(header, text="›", width=42, command=lambda: shift_month(1)).grid(row=0, column=2, padx=4)
            for column, name in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")):
                ctk.CTkLabel(body, text=name, text_color="#9da5b8").grid(row=0, column=column, padx=3, pady=5)
            weeks = calendar.monthcalendar(current_month.year, current_month.month)
            for row, week in enumerate(weeks, start=1):
                for column, day in enumerate(week):
                    if not day: continue
                    selected_date = date(current_month.year, current_month.month, day)
                    button = ctk.CTkButton(body, text=str(day), width=36, height=34,
                        state="normal" if selected_date >= date.today() else "disabled",
                        command=lambda value=selected_date: choose_date(value))
                    button.grid(row=row, column=column, padx=3, pady=3)
        def shift_month(offset):
            current = month_start[0]
            month = current.month - 1 + offset
            year = current.year + month // 12
            month = month % 12 + 1
            month_start[0] = date(year, month, 1); draw_month()
        def choose_date(value):
            date_entry.delete(0, "end"); date_entry.insert(0, value.isoformat()); window.destroy()
        draw_month()

    def add_dialog(self): self.task_dialog()
    def edit_dialog(self, task): self.task_dialog(task)
    def open_arcade(self): ArcadeWindow(self, self.manager.database)
    def complete(self, task_id):
        try:
            self.manager.complete_task(task_id)
            self.refresh()
            messagebox.showinfo("Task completed", "Marked complete. Choose 'Completed tasks' in the status filter to view it.", parent=self)
        except (KeyError, sqlite3.Error) as error: messagebox.showerror("Task", str(error), parent=self)
    def delete(self, task_id):
        try:
            if self.manager.delete_task(task_id): self.refresh()
        except sqlite3.Error as error: messagebox.showerror("Could not delete task", str(error), parent=self)
    def undo(self):
        try:
            if self.manager.undo_delete() is None: messagebox.showinfo("Undo", "There is no deleted task to restore.", parent=self)
            self.refresh()
        except sqlite3.Error as error: messagebox.showerror("Could not restore task", str(error), parent=self)
    def next_task(self):
        task = self.manager.next_pending()
        if task: messagebox.showinfo("Next pending task", f'{task["title"]}\n\n{task["priority"]} priority • {task["category"]}')
        else: messagebox.showinfo("Task queue", "There are no pending tasks.")

