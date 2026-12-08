"""Phone-friendly local web companion; uses only Python's standard library."""
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import sqlite3
from urllib.parse import parse_qs, urlparse
import socket

from database.database import Database
from backend.task_manager import TaskManager
from shared.utils import CATEGORIES, PRIORITIES


manager = TaskManager(Database())


def page(content, error=""):
    message = f'<div class="error">{escape(error)}</div>' if error else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#10121a"><title>Smart To-Do</title>
<style>
:root{{color-scheme:dark;font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:#10121a;color:#f5f6fa}}
*{{box-sizing:border-box}}body{{margin:0 auto;max-width:720px;padding:20px 16px calc(30px + env(safe-area-inset-bottom))}}
h1{{margin:6px 0;color:#75bbff;font-size:1.8rem}}.sub{{color:#aab1c2;margin:0 0 18px}}
.stats{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:16px}}
.stat,.panel,.task{{background:#1a1e2b;border:1px solid #292e3d;border-radius:15px;padding:13px}}
.stat b{{display:block;font-size:1.3rem;color:#77bdff}}.stat span{{font-size:.75rem;color:#aab1c2}}
.panel{{margin:12px 0 18px}}label{{display:block;font-size:.85rem;color:#c2c8d6;margin:10px 0 5px}}
input,select,textarea,button{{font:inherit}}input,select,textarea{{width:100%;padding:12px;border-radius:10px;border:1px solid #42495c;background:#11141d;color:#fff}}
textarea{{min-height:75px;resize:vertical}}button{{padding:11px 14px;border:0;border-radius:10px;background:#287bb4;color:white;font-weight:650;cursor:pointer}}
.submit{{width:100%;margin-top:12px}}.error{{background:#4c252d;color:#ffb4bc;padding:12px;border-radius:10px;margin:10px 0}}
.task{{margin:10px 0;border-left:5px solid var(--priority);display:flex;gap:10px;justify-content:space-between;align-items:center}}
.task h2{{font-size:1rem;margin:0 0 4px;overflow-wrap:anywhere}}.meta{{font-size:.83rem;color:#bac2d2}}
.badge{{font-size:.72rem;font-weight:800;color:var(--priority);margin:5px 0}}.timer{{font-variant-numeric:tabular-nums;color:#d9ddeb;font-size:.85rem;margin-top:5px}}
.actions{{display:flex;flex-direction:column;gap:7px;flex-shrink:0}}.delete{{background:#663742}}.empty{{text-align:center;color:#aab1c2;padding:26px}}
@media(min-width:600px){{body{{padding-top:32px}}.task{{padding:16px}}}}
</style></head><body>{message}{content}
<script>
function tick(){{const now=Date.now();document.querySelectorAll('[data-due]').forEach(el=>{{const seconds=Math.floor((Date.parse(el.dataset.due)-now)/1000);if(Number.isNaN(seconds))return;const late=seconds<0;let n=Math.abs(seconds);const d=Math.floor(n/86400);n%=86400;const h=Math.floor(n/3600);n%=3600;const m=Math.floor(n/60);const s=n%60;el.textContent=late?'Overdue by ':'Due in ';el.textContent+=(d?d+'d ':'')+String(h).padStart(2,'0')+'h '+String(m).padStart(2,'0')+'m '+String(s).padStart(2,'0')+'s';el.style.color=late||seconds<3600?'#ff737d':seconds<86400?'#edb957':'#aeb8cc'}})}}
tick();setInterval(tick,1000);
</script></body></html>"""


def render(error=""):
    manager.refresh()
    tasks = manager.query(sort_by="due_date")
    stats = manager.dashboard()
    cards = []
    color = {"High": "#ff7185", "Medium": "#eeb95c", "Low": "#56c9aa"}
    for task in tasks:
        priority = escape(task["priority"])
        due = escape(task.get("due_date") or "No date")
        due_time = escape(task.get("due_time") or "")
        due_attr = ""
        timer = "Completed" if task["status"] == "Completed" else "No deadline set"
        if task.get("due_date") and task["status"] == "Pending":
            due_iso = task["due_date"] + "T" + (task.get("due_time") or "23:59")
            due_attr = f' data-due="{escape(due_iso)}"'
            timer = "Countdown loading…"
        completed = task["status"] == "Completed"
        actions = ""
        if not completed:
            actions += f'<form method="post" action="/complete/{task["id"]}"><button>Complete</button></form>'
        actions += f'<form method="post" action="/delete/{task["id"]}" onsubmit="return confirm(\'Delete this task?\')"><button class="delete">Delete</button></form>'
        category_options = "".join(f'<option{" selected" if value == task["category"] else ""}>{escape(value)}</option>' for value in CATEGORIES)
        priority_options = "".join(f'<option{" selected" if value == task["priority"] else ""}>{escape(value)}</option>' for value in PRIORITIES)
        actions += f'''<details><summary>Edit</summary><form method="post" action="/edit/{task["id"]}">
<label>Title</label><input name="title" value="{escape(task["title"])}" required>
<label>Description</label><textarea name="description">{escape(task.get("description") or "")}</textarea>
<label>Category</label><select name="category">{category_options}</select>
<label>Priority</label><select name="priority">{priority_options}</select>
<label>Due date</label><input type="date" name="due_date" min="{__import__("datetime").date.today().isoformat()}" value="{escape(task.get("due_date") or "")}">
<label>Due time</label><input type="time" name="due_time" value="{escape(task.get("due_time") or "")}">
<button style="margin-top:8px">Save changes</button></form></details>'''
        cards.append(f'''<article class="task" style="--priority:{color.get(priority, "#aab1c2")}">
<div><h2>{escape(task["title"])}</h2><div class="badge">{priority.upper()} PRIORITY</div>
<div class="meta">{escape(task["category"])} · Due {due}{(" at " + due_time) if due_time else ""} · {escape(task["status"])}</div>
<div class="timer"{due_attr}>{timer}</div></div><div class="actions">{actions}</div></article>''')
    task_html = "".join(cards) or '<div class="empty">No tasks yet. Add one above.</div>'
    category_options = "".join(f'<option>{escape(value)}</option>' for value in CATEGORIES)
    priority_options = "".join(f'<option>{escape(value)}</option>' for value in PRIORITIES)
    content = f'''<h1>Smart To-Do</h1><p class="sub">Your tasks, ready on your phone.</p>
<div class="stats"><div class="stat"><b>{stats["total"]}</b><span>Total</span></div><div class="stat"><b>{stats["pending"]}</b><span>Pending</span></div><div class="stat"><b>{stats["completed"]}</b><span>Completed</span></div></div>
<form class="panel" method="post" action="/add"><h2 style="margin:0">Add a task</h2>
<label>Title</label><input name="title" maxlength="200" required>
<label>Description</label><textarea name="description"></textarea>
<label>Category</label><select name="category">{category_options}</select>
<label>Priority</label><select name="priority">{priority_options}</select>
<label>Due date (optional)</label><input type="date" name="due_date" min="{__import__("datetime").date.today().isoformat()}">
<label>Due time (optional)</label><input type="time" name="due_time">
<button class="submit">Save task</button></form>
<div style="display:flex;align-items:center;justify-content:space-between"><h2>Tasks</h2><form method="post" action="/undo"><button>Undo delete</button></form></div>{task_html}'''
    return page(content, error)


class MobileHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if urlparse(self.path).path != "/":
            self.send_error(404); return
        try:
            self._respond(200, render())
        except sqlite3.Error as error:
            self._respond(500, page("<h1>Smart To-Do</h1>", str(error)))

    def do_POST(self):
        manager.refresh()
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", "0"))
        values = parse_qs(self.rfile.read(length).decode("utf-8"), keep_blank_values=True)
        get = lambda name, default="": values.get(name, [default])[0]
        error = ""
        try:
            if path == "/add":
                manager.add_task(get("title"), get("description"), get("category"), get("priority"), get("due_date"), get("due_time"))
            elif path.startswith("/edit/"):
                manager.edit_task(int(path.rsplit("/", 1)[1]), get("title"), get("description"), get("category"), get("priority"), get("due_date"), get("due_time"))
            elif path.startswith("/complete/"):
                manager.complete_task(int(path.rsplit("/", 1)[1]))
            elif path.startswith("/delete/"):
                manager.delete_task(int(path.rsplit("/", 1)[1]))
            elif path == "/undo":
                manager.undo_delete()
            else:
                self.send_error(404); return
        except (ValueError, KeyError, sqlite3.Error) as exception:
            error = str(exception)
        try:
            self._respond(200, render(error))
        except sqlite3.Error as exception:
            self._respond(500, page("<h1>Smart To-Do</h1>", str(exception)))

    def _respond(self, status, html):
        data = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(data)

    def log_message(self, format_string, *args):
        print("[mobile] " + format_string % args)


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8000), MobileHandler)
    try:
        address = socket.gethostbyname(socket.gethostname())
    except OSError:
        address = "<your-computer-ip>"
    print("Smart To-Do phone view is running.")
    print(f"On your phone, open http://{address}:8000 (both devices must use the same Wi-Fi).")
    print("Keep this terminal open while using the phone view. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nPhone view stopped.")
    finally:
        server.server_close()
