import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import serial
import json
import os
import threading
import platform
import time
import smtplib
import urllib.request
import urllib.error
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from collections import deque

# ==========================================
# CONFIGURATION
# ==========================================
SERIAL_PORT     = 'COM3'
BAUD_RATE       = 9600
DATA_FILE       = "library_data.json"
SESSION_TIMEOUT = 120
LOAN_DAYS       = 15
BORROW_LIMIT    = 3
ADMIN_PASSWORD  = "1234"

SENDER_EMAIL        = "email"
SENDER_APP_PASSWORD = "key"
LIBRARIAN_EMAIL     = "email"
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")

# ==========================================
# STUDENT DATABASE
# ==========================================
STUDENTS_DB = {
    "AE35B3E3": {"name": "Arnav Patel",  "roll_no": "CS201"},
    "02A7B4E3": {"name": "Divya Nair",   "roll_no": "CS202"},
    "B487B4E3": {"name": "Rohan Verma",  "roll_no": "EC105"},
    "FA432AF4": {"name": "Ananya Rao",   "roll_no": "ME304"},
}

BOOK_GENRES = {
    "0006A856": "Software Engineering",
    "E1D39066": "Software Engineering",
    "D15E7766": "Computer Science",
    "107ABB56": "Embedded Systems",
}

GENRE_FAMILY = {
    "Software Engineering": "Technology",
    "Computer Science":     "Technology",
    "Embedded Systems":     "Technology",
}

DEFAULT_BOOKS_DB = {
    "0006A856": {"title": "Clean Code",                 "author": "Robert C. Martin",
                 "status": "AVAILABLE", "location": "Shelf 1",
                 "borrowed_by": "-", "due_date": "-", "copies": 2},
    "E1D39066": {"title": "The Pragmatic Programmer",   "author": "Andrew Hunt",
                 "status": "AVAILABLE", "location": "Shelf 2",
                 "borrowed_by": "-", "due_date": "-", "copies": 1},
    "D15E7766": {"title": "Introduction to Algorithms", "author": "CLRS",
                 "status": "AVAILABLE", "location": "Shelf 1",
                 "borrowed_by": "-", "due_date": "-", "copies": 3},
    "107ABB56": {"title": "Embedded Systems Design",    "author": "Frank Vahid",
                 "status": "AVAILABLE", "location": "Shelf 2",
                 "borrowed_by": "-", "due_date": "-", "copies": 2},
}

READER_SHELF = {4: "Shelf 1", 3: "Shelf 2"}

BOOK_HOME_SHELF = {
    "0006A856": "Shelf 1",
    "E1D39066": "Shelf 2",
    "D15E7766": "Shelf 1",
    "107ABB56": "Shelf 2",
}

# ==========================================
# COLORS / DESIGN TOKENS
# ==========================================
C = {
    "bg":      "#0f1117",
    "surface": "#171923",
    "card":    "#1e2435",
    "border":  "#2a3350",
    "accent":  "#4f7cff",
    "accent2": "#7c5cfc",
    "green":   "#22c55e",
    "red":     "#ef4444",
    "amber":   "#f59e0b",
    "cyan":    "#06b6d4",
    "text":    "#e2e8f0",
    "muted":   "#64748b",
    "white":   "#ffffff",
}

FONTS = {
    "h1":    ("Georgia", 22, "bold"),
    "h2":    ("Georgia", 16, "bold"),
    "h3":    ("Georgia", 13, "bold"),
    "body":  ("Segoe UI", 11),
    "small": ("Segoe UI", 9),
    "mono":  ("Consolas", 10),
    "label": ("Segoe UI", 10, "bold"),
    "tiny":  ("Segoe UI", 8),
}

COVER_THEMES = {
    "0006A856": {"bg": "#0d1b2e", "accent": "#00bfff", "art_bg": "#0a3060",
                 "art": "clean_code", "subtitle": "A handbook of software craftsmanship"},
    "E1D39066": {"bg": "#1a0f00", "accent": "#e07b39", "art_bg": "#2e1800",
                 "art": "pragmatic", "subtitle": "From journeyman to master"},
    "D15E7766": {"bg": "#1a1400", "accent": "#f0b429", "art_bg": "#2a2000",
                 "art": "algorithms", "subtitle": "Understand. Analyze. Optimize."},
    "107ABB56": {"bg": "#16003a", "accent": "#9b59f5", "art_bg": "#250060",
                 "art": "embedded", "subtitle": "Design. Build. Innovate."},
}
COVER_FALLBACK = {"bg": "#0f1117", "accent": "#4f7cff", "art_bg": "#1e2435",
                  "art": "clean_code", "subtitle": ""}


def draw_book_cover(canvas, uid, title, author, w=120, h=170):
    t = COVER_THEMES.get(uid, COVER_FALLBACK)
    canvas.delete("all")
    bg, acc, art_bg = t["bg"], t["accent"], t["art_bg"]
    canvas.create_rectangle(0, 0, w, h, fill=bg, outline="")
    cut = max(14, w // 7)
    canvas.create_polygon(w-cut, 0, w, 0, w, cut, fill=acc, outline="")
    scut = max(8, w // 10)
    canvas.create_polygon(0, h-scut, scut, h, 0, h, fill=acc, outline="")
    art_h = int(h * 0.55)
    canvas.create_rectangle(0, 0, w, art_h, fill=art_bg, outline="")
    canvas.create_polygon(0, art_h-10, w, art_h-22, w, art_h, 0, art_h,
                          fill=acc, outline="")
    _draw_flat_art(canvas, t["art"], acc, art_bg, w, art_h)
    text_y = art_h + 6
    title_lines = _wrap_text(title, max_chars=max(8, w // 7))
    for i, line in enumerate(title_lines[:3]):
        canvas.create_text(w//2, text_y + i*max(11, h//14), text=line,
                           anchor="n", font=("Segoe UI", max(7, w//14), "bold"),
                           fill="#ffffff")
    sub_y = text_y + len(title_lines[:3]) * max(11, h//14) + 3
    sub = t.get("subtitle", "")
    if sub and sub_y < h - 18:
        canvas.create_text(w//2, sub_y, text=sub[:30], anchor="n",
                           font=("Segoe UI", max(5, w//20)), fill=acc)
    canvas.create_text(w//2, h-5, anchor="s",
                       text=author[:24]+("…" if len(author)>24 else ""),
                       font=("Segoe UI", max(5, w//22)), fill="#aaaaaa")


def _wrap_text(text, max_chars):
    words, lines, line = text.split(), [], ""
    for word in words:
        test = (line + " " + word).strip()
        if len(test) <= max_chars:
            line = test
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines or [text]


def _draw_flat_art(canvas, art_type, accent, art_bg, w, h):
    zone_h = h - 14
    if art_type == "clean_code":
        mx, my = w//2, zone_h//2
        mw, mh = int(w*0.62), int(zone_h*0.44)
        canvas.create_rectangle(mx-mw//2, my-mh//2, mx+mw//2, my+mh//2,
                                 fill=accent, outline="")
        pad = max(3, mw//8)
        canvas.create_rectangle(mx-mw//2+pad, my-mh//2+pad,
                                 mx+mw//2-pad, my+mh//2-pad,
                                 fill=art_bg, outline="")
        canvas.create_text(mx, my-4, text="</>",
                           font=("Consolas", max(6, mw//7), "bold"),
                           fill=accent, anchor="center")
        canvas.create_text(mx, my+7, text="{ clean }",
                           font=("Consolas", max(5, mw//9)),
                           fill="#ffffff", anchor="center")
        sw = max(4, mw//5)
        canvas.create_rectangle(mx-sw//2, my+mh//2, mx+sw//2,
                                 my+mh//2+max(4, zone_h//10),
                                 fill=accent, outline="")
        canvas.create_rectangle(mx-sw, my+mh//2+max(4, zone_h//10),
                                 mx+sw, my+mh//2+max(4, zone_h//10)+2,
                                 fill=accent, outline="")
    elif art_type == "pragmatic":
        gy = zone_h - 10
        canvas.create_rectangle(0, gy, w, gy+6, fill=accent, outline="")
        px = int(w*0.35)
        ph = int(zone_h*0.55)
        canvas.create_polygon(px, gy, px-int(w*0.28), gy,
                               px-int(w*0.14), gy-ph, fill="#c26a2a", outline="")
        canvas.create_polygon(px, gy, px+int(w*0.1), gy,
                               px-int(w*0.04), gy-int(ph*0.6),
                               fill="#a85520", outline="")
        fx, fy, r = int(w*0.72), gy-2, max(4, w//16)
        canvas.create_oval(fx-r, fy-r*4-r, fx+r, fy-r*2-r, fill=accent, outline="")
        canvas.create_line(fx, fy-r*2-r, fx, fy-r*2+r*2,
                           fill=accent, width=max(2, r//2))
        canvas.create_line(fx, fy-r*2+r*2, fx-r, fy, fill=accent, width=max(2, r//2))
        canvas.create_line(fx, fy-r*2+r*2, fx+r, fy-r, fill=accent, width=max(2, r//2))
        bx, by = fx+r*2, fy-r*3
        canvas.create_oval(bx-r, by-r, bx+r, by+r, fill=accent, outline="")
        canvas.create_line(fx, fy-r*2, bx-r, by+r, fill=accent, width=max(2, r//2))
    elif art_type == "algorithms":
        cx = w//2
        nodes = {
            "root": (cx,        int(zone_h*0.18)),
            "l1":   (cx-w//4,   int(zone_h*0.42)),
            "r1":   (cx+w//4,   int(zone_h*0.42)),
            "l2":   (cx-w//3,   int(zone_h*0.68)),
            "l3":   (cx-w//8,   int(zone_h*0.68)),
            "r2":   (cx+w//3,   int(zone_h*0.68)),
        }
        edges = [("root","l1"),("root","r1"),("l1","l2"),("l1","l3"),("r1","r2")]
        for a, b in edges:
            ax, ay = nodes[a]; bx, by = nodes[b]
            canvas.create_line(ax, ay, bx, by, fill=accent, width=max(2, w//30))
        nr = max(5, w//14)
        for nx, ny in nodes.values():
            canvas.create_oval(nx-nr, ny-nr, nx+nr, ny+nr,
                               fill=accent, outline=art_bg, width=1)
    elif art_type == "embedded":
        cx, cy = w//2, int(zone_h*0.48)
        s  = max(14, min(w, zone_h)//3)
        ps = max(3, s//4)
        pw = max(8, s//2)
        canvas.create_rectangle(cx-s, cy-s, cx+s, cy+s, fill=accent, outline="")
        inner = max(4, s//2)
        canvas.create_rectangle(cx-inner, cy-inner, cx+inner, cy+inner,
                                 fill=art_bg, outline=accent, width=1)
        for i in range(-1, 2):
            px_pos = cx + i*ps*2
            canvas.create_rectangle(px_pos-2, cy-s-pw, px_pos+2, cy-s,
                                     fill=accent, outline="")
            canvas.create_rectangle(px_pos-2, cy+s, px_pos+2, cy+s+pw,
                                     fill=accent, outline="")
        for i in range(-1, 2):
            py_pos = cy + i*ps*2
            canvas.create_rectangle(cx-s-pw, py_pos-2, cx-s, py_pos+2,
                                     fill=accent, outline="")
            canvas.create_rectangle(cx+s, py_pos-2, cx+s+pw, py_pos+2,
                                     fill=accent, outline="")


# ==========================================
# PERSISTENCE
# ==========================================
def load_books_db():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                data = json.load(f)
            for uid, defaults in DEFAULT_BOOKS_DB.items():
                if uid in data and "copies" not in data[uid]:
                    data[uid]["copies"] = defaults["copies"]
            return data
        except Exception:
            pass
    save_books_db(DEFAULT_BOOKS_DB)
    return dict(DEFAULT_BOOKS_DB)


def save_books_db(db):
    with open(DATA_FILE, "w") as f:
        json.dump(db, f, indent=4)


# ==========================================
# EMAIL
# ==========================================
def send_session_summary_email(student_name, roll_no, books_checked_out):
    sender  = SENDER_EMAIL.strip()
    app_pwd = SENDER_APP_PASSWORD.strip()
    if not sender or not app_pwd or "PASTE" in app_pwd:
        print("[EMAIL] Skipped — fill in SENDER_APP_PASSWORD.")
        return
    if not books_checked_out:
        return
    book_lines = ""
    for i, (title, author, due_date) in enumerate(books_checked_out, 1):
        book_lines += f"  {i}. {title}\n"
        book_lines += f"     Author   : {author}\n"
        book_lines += f"     Due Date : {due_date}\n\n"
    subject = f"[Nexus Library] Session Summary — {student_name} ({roll_no})"
    body    = (f"Nexus Library — Session Checkout Summary\n"
               f"=========================================\n\n"
               f"Student Name : {student_name}\nRoll Number  : {roll_no}\n\n"
               f"Books Borrowed This Session ({len(books_checked_out)} book(s)):\n\n"
               f"{book_lines}Please return all books by their due dates.\n\n— Nexus Library System")
    msg = MIMEMultipart()
    msg["From"] = sender; msg["To"] = LIBRARIAN_EMAIL; msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))
    def _send():
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as srv:
                srv.login(sender, app_pwd)
                srv.sendmail(sender, LIBRARIAN_EMAIL, msg.as_string())
            print(f"[EMAIL] ✓ Session summary sent for {student_name}")
        except Exception as e:
            print(f"[EMAIL] ✗ {e}")
    threading.Thread(target=_send, daemon=True).start()


# ==========================================
# ALARM
# ==========================================
def trigger_laptop_alarm():
    if platform.system() == "Windows":
        import winsound
        for _ in range(6):
            winsound.Beep(1400, 400); time.sleep(0.1)
    else:
        for _ in range(6):
            print('\a', end='', flush=True); time.sleep(0.3)


# ==========================================
# GROQ HELPER
# ==========================================
def _groq_headers(key):
    return {"Content-Type": "application/json",
            "Authorization": f"Bearer {key}", "User-Agent": "python-urllib/3"}

def _groq_pick_model(key):
    preference = ["llama-3.3-70b-versatile","llama-3.1-8b-instant",
                  "llama3-70b-8192","llama3-8b-8192","mixtral-8x7b-32768"]
    try:
        req = urllib.request.Request("https://api.groq.com/openai/v1/models",
                                     headers=_groq_headers(key), method="GET")
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            ids  = {m["id"] for m in data.get("data", [])}
            for m in preference:
                if m in ids: return m
            if ids: return sorted(ids)[0]
    except Exception:
        pass
    return preference[0]

def groq_chat(messages):
    key = os.environ.get("GROQ_API_KEY", GROQ_API_KEY).strip()
    if not key:
        return "⚠ GROQ_API_KEY not set. Get a free key at https://console.groq.com"
    model     = _groq_pick_model(key)
    role_map  = {"model": "assistant", "user": "user", "system": "system"}
    groq_msgs = [{"role": role_map.get(m["role"], "user"), "content": m["text"]}
                 for m in messages]
    payload   = json.dumps({"model": model, "messages": groq_msgs,
                             "max_tokens": 1024, "temperature": 0.7}).encode()
    req = urllib.request.Request("https://api.groq.com/openai/v1/chat/completions",
                                 data=payload, headers=_groq_headers(key), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        choices = data.get("choices", [])
        return choices[0]["message"]["content"].strip() if choices else "⚠ No response."
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        try:    msg = json.loads(body).get("error", {}).get("message", body[:300])
        except: msg = body[:300]
        return f"⚠ Groq error {e.code}: {msg}"
    except Exception as e:
        return f"⚠ Error: {e}"


# ==========================================
# THEMED WIDGET HELPERS
# ==========================================
def make_frame(parent, **kw):
    kw.setdefault("bg", C["surface"])
    return tk.Frame(parent, **kw)

def make_label(parent, text, style="body", fg=None, **kw):
    kw.setdefault("bg", parent.cget("bg"))
    kw["font"] = FONTS[style]; kw["fg"] = fg or C["text"]
    return tk.Label(parent, text=text, **kw)

def make_button(parent, text, command, color=None, fg=C["white"], width=18):
    color = color or C["accent"]
    return tk.Button(parent, text=text, command=command,
                     bg=color, fg=fg, activebackground=color,
                     font=FONTS["label"], relief="flat", bd=0,
                     padx=14, pady=7, width=width, cursor="hand2")

def style_treeview(tree):
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Lib.Treeview",
        background=C["card"], fieldbackground=C["card"],
        foreground=C["text"], rowheight=28,
        font=FONTS["body"], borderwidth=0, relief="flat")
    style.configure("Lib.Treeview.Heading",
        background=C["border"], foreground=C["muted"],
        font=FONTS["label"], relief="flat", borderwidth=0)
    style.map("Lib.Treeview",
        background=[("selected", C["accent2"])],
        foreground=[("selected", C["white"])])
    tree.configure(style="Lib.Treeview")


# ==========================================
# AI CHATBOT WINDOW
# ==========================================
class AIChatWindow(tk.Toplevel):
    EXTERNAL_CATALOGUE = {
        "Design Patterns":                {"shelf": "Shelf 3", "available": True,  "copies": 2},
        "The Art of Computer Programming":{"shelf": "Shelf 1", "available": False, "copies": 1},
        "Code Complete":                  {"shelf": "Shelf 2", "available": True,  "copies": 3},
        "Structure and Interpretation":   {"shelf": "Shelf 3", "available": True,  "copies": 1},
        "Computer Networks":              {"shelf": "Shelf 4", "available": True,  "copies": 2},
        "Operating System Concepts":      {"shelf": "Shelf 2", "available": True,  "copies": 4},
        "Database System Concepts":       {"shelf": "Shelf 4", "available": False, "copies": 2},
        "Compilers: Principles":          {"shelf": "Shelf 3", "available": True,  "copies": 1},
        "The Mythical Man-Month":         {"shelf": "Shelf 1", "available": True,  "copies": 2},
        "Refactoring":                    {"shelf": "Shelf 2", "available": True,  "copies": 3},
        "Deep Learning":                  {"shelf": "Shelf 5", "available": True,  "copies": 2},
        "Pattern Recognition & ML":       {"shelf": "Shelf 5", "available": False, "copies": 1},
        "Artificial Intelligence: AIMA":  {"shelf": "Shelf 4", "available": True,  "copies": 2},
        "Modern Operating Systems":       {"shelf": "Shelf 2", "available": True,  "copies": 2},
        "Computer Architecture":          {"shelf": "Shelf 3", "available": True,  "copies": 3},
    }

    def __init__(self, parent, student, borrowed_books, library_books):
        super().__init__(parent)
        self.student = student; self.borrowed_books = borrowed_books
        self.library_books = library_books; self.history = []
        self.title(f"AI Book Assistant — {student['name']}")
        self.geometry("700x560"); self.configure(bg=C["bg"]); self.resizable(True, True)
        self._build_system_context(); self._build_ui()

    def _build_system_context(self):
        borrowed_titles = [b["title"] for _, b in self.borrowed_books]
        lib_snapshot = [f"  • {b['title']} by {b['author']} — "
                        f"{'available' if b['status']=='AVAILABLE' else 'checked out'}, "
                        f"location: {b['location']}"
                        for uid, b in self.library_books.items()]
        ext_lines = [f"  • {title} — {'available' if info['available'] else 'checked out'}, "
                     f"{info['copies']} copy/copies, location: {info['shelf']}"
                     for title, info in self.EXTERNAL_CATALOGUE.items()]
        ctx = (f"You are the smart AI library assistant for Nexus Library.\n"
               f"Student: {self.student['name']} ({self.student['roll_no']})\n"
               f"Currently borrowed: {', '.join(borrowed_titles) or 'nothing yet'}\n\n"
               f"NEXUS LIBRARY COLLECTION:\n{chr(10).join(lib_snapshot)}\n\n"
               f"EXTENDED CATALOGUE:\n{chr(10).join(ext_lines)}\n\n"
               f"Recommend books, give shelf locations and availability. Be concise.")
        self.history.append({"role": "system", "text": ctx})
        self.history.append({"role": "model",
            "text": f"Hi {self.student['name'].split()[0]}! "
                    "Ask me for book recommendations or shelf locations."})

    def _build_ui(self):
        hdr = make_frame(self, bg=C["card"]); hdr.pack(fill=tk.X, side=tk.TOP)
        tk.Label(hdr, text="🤖", font=("Segoe UI", 18), bg=C["card"]).pack(side=tk.LEFT, padx=10, pady=10)
        make_label(hdr, "AI Book Assistant", "h3", fg=C["cyan"], bg=C["card"]).pack(side=tk.LEFT, pady=10)
        tk.Button(hdr, text="✕ Close", command=self.destroy,
                  bg=C["card"], fg=C["muted"], relief="flat",
                  font=FONTS["small"], cursor="hand2").pack(side=tk.RIGHT, padx=10)
        inp_row = tk.Frame(self, bg=C["surface"]); inp_row.pack(fill=tk.X, side=tk.BOTTOM)
        self.entry_var = tk.StringVar()
        self.entry = tk.Entry(inp_row, textvariable=self.entry_var,
                              bg=C["card"], fg=C["white"], insertbackground=C["white"],
                              font=FONTS["body"], relief="solid", bd=1)
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10, pady=10)
        self.entry.bind("<Return>", lambda e: self._send())
        self.send_btn = tk.Button(inp_row, text="Send ➤", command=self._send,
                                  bg=C["accent"], fg=C["white"], font=FONTS["label"],
                                  relief="flat", padx=16, pady=8, cursor="hand2")
        self.send_btn.pack(side=tk.RIGHT, padx=(0, 10), pady=8)
        chat_frame = tk.Frame(self, bg=C["bg"]); chat_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(8,0))
        self.chat_text = tk.Text(chat_frame, bg=C["card"], fg=C["text"], font=FONTS["body"],
                                 relief="flat", bd=0, wrap=tk.WORD, state=tk.DISABLED,
                                 padx=12, pady=10, cursor="arrow")
        sb = ttk.Scrollbar(chat_frame, orient="vertical", command=self.chat_text.yview)
        self.chat_text.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y); self.chat_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.chat_text.tag_configure("assistant", foreground=C["cyan"], font=FONTS["label"])
        self.chat_text.tag_configure("user", foreground=C["accent"], font=FONTS["label"])
        self.chat_text.tag_configure("body", foreground=C["text"], font=FONTS["body"])
        self._append_msg("assistant", "AI Assistant", self.history[-1]["text"])
        self.entry.focus_force()

    def _append_msg(self, role, label, text):
        self.chat_text.configure(state=tk.NORMAL)
        self.chat_text.insert(tk.END, f"\n{label}\n", role)
        self.chat_text.insert(tk.END, text + "\n", "body")
        self.chat_text.configure(state=tk.DISABLED); self.chat_text.see(tk.END)

    def _send(self):
        text = self.entry_var.get().strip()
        if not text: return
        self.entry_var.set(""); self.send_btn.configure(state=tk.DISABLED, text="…")
        self.entry.configure(state=tk.DISABLED)
        self._append_msg("user", self.student["name"].split()[0], text)
        self.history.append({"role": "user", "text": text})
        def call():
            reply = groq_chat(self.history)
            self.history.append({"role": "model", "text": reply})
            self.after(0, self._on_reply, reply)
        threading.Thread(target=call, daemon=True).start()

    def _on_reply(self, reply):
        self._append_msg("assistant", "AI Assistant", reply)
        self.send_btn.configure(state=tk.NORMAL, text="Send ➤")
        self.entry.configure(state=tk.NORMAL); self.entry.focus_set()


# ==========================================
# STUDENT DASHBOARD POPUP
# ==========================================
class StudentDashboard(tk.Toplevel):
    def __init__(self, parent, student_uid, books_db):
        super().__init__(parent)
        self.student_uid = student_uid; self.books_db = books_db
        self.student = STUDENTS_DB[student_uid]
        self.title(f"Student Portal — {self.student['name']}")
        self.geometry("820x600"); self.configure(bg=C["bg"]); self.resizable(False, False)
        self._build()

    def _build(self):
        hdr = make_frame(self, bg=C["card"]); hdr.pack(fill=tk.X)
        tk.Label(hdr, text=self.student["name"][0].upper(),
                 font=("Georgia", 28, "bold"), bg=C["accent2"], fg=C["white"],
                 width=3, pady=10).pack(side=tk.LEFT, padx=16, pady=12)
        info = make_frame(hdr, bg=C["card"]); info.pack(side=tk.LEFT, pady=12)
        make_label(info, self.student["name"], "h2", fg=C["white"], bg=C["card"]).pack(anchor="w")
        make_label(info, f"Roll No: {self.student['roll_no']}", "small", fg=C["muted"], bg=C["card"]).pack(anchor="w")
        tk.Button(hdr, text="🤖  AI Assistant", command=self._open_ai_chat,
                  bg=C["accent2"], fg=C["white"], font=FONTS["label"], relief="flat",
                  padx=10, pady=6, cursor="hand2").pack(side=tk.RIGHT, padx=12, pady=10)
        tk.Button(hdr, text="✕ Close", command=self.destroy,
                  bg=C["card"], fg=C["muted"], relief="flat",
                  font=FONTS["small"], cursor="hand2").pack(side=tk.RIGHT, padx=4)
        body = make_frame(self, bg=C["bg"]); body.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)
        make_label(body, "Currently Borrowed", "h3", fg=C["accent"], bg=C["bg"]).pack(anchor="w", pady=(0, 8))
        borrowed = self._get_borrowed_books()
        if not borrowed:
            make_label(body, "No books currently borrowed.", "small", fg=C["muted"], bg=C["bg"]).pack(anchor="w", pady=4)
        else:
            brow = make_frame(body, bg=C["bg"]); brow.pack(fill=tk.X, pady=(0, 4))
            today = datetime.today().date()
            for col, (uid, book) in enumerate(borrowed):
                self._borrow_card(brow, uid, book, col, today)
        tk.Frame(body, bg=C["border"], height=1).pack(fill=tk.X, pady=14)
        make_label(body, "Recommended For You", "h3", fg=C["cyan"], bg=C["bg"]).pack(anchor="w", pady=(0, 8))
        recs = self._get_recommendations(borrowed)
        if not recs:
            make_label(body, "No other books available to recommend — try the AI Assistant!",
                       "small", fg=C["muted"], bg=C["bg"]).pack(anchor="w")
        else:
            rec_grid = make_frame(body, bg=C["bg"]); rec_grid.pack(fill=tk.X)
            for i, (uid, book) in enumerate(recs[:4]):
                self._rec_card(rec_grid, uid, book, i)

    def _borrow_card(self, parent, uid, book, col, today):
        card = tk.Frame(parent, bg=C["card"], highlightbackground=C["border"], highlightthickness=1)
        card.grid(row=0, column=col, padx=(0, 10), pady=4, sticky="n")
        cv = tk.Canvas(card, width=100, height=140, bg=C["card"], highlightthickness=0)
        cv.pack(padx=8, pady=(8, 4))
        draw_book_cover(cv, uid, book["title"], book["author"], w=100, h=140)
        due_str = book.get("due_date", "-")
        try:
            due_d = datetime.strptime(due_str, "%Y-%m-%d").date()
            days_left = (due_d - today).days
            if days_left < 0:   st_txt, st_col = f"⚠ {abs(days_left)}d overdue", C["red"]
            elif days_left == 0: st_txt, st_col = "Due today", C["amber"]
            else:               st_txt, st_col = f"{days_left}d left", C["green"]
        except Exception:
            st_txt, st_col = "-", C["muted"]
        tk.Label(card, text=st_txt, font=("Segoe UI", 8), bg=C["card"], fg=st_col).pack(pady=(0, 8))

    def _rec_card(self, parent, uid, book, col):
        card = tk.Frame(parent, bg=C["card"], highlightbackground=C["border"], highlightthickness=1)
        card.grid(row=0, column=col, padx=(0, 10), pady=4, sticky="n")
        cv = tk.Canvas(card, width=100, height=140, bg=C["card"], highlightthickness=0)
        cv.pack(padx=6, pady=(8, 4)); draw_book_cover(cv, uid, book["title"], book["author"], w=100, h=140)
        tk.Label(card, text=BOOK_GENRES.get(uid, ""), font=("Segoe UI", 7), bg=C["card"], fg=C["accent"]).pack()
        tk.Label(card, text=book.get("location", "-"), font=("Segoe UI", 7), bg=C["card"], fg=C["green"]).pack(pady=(0, 8))

    def _open_ai_chat(self):
        AIChatWindow(self, self.student, self._get_borrowed_books(), self.books_db)

    def _get_borrowed_books(self):
        name = self.student["name"]; roll = self.student["roll_no"]
        return [(uid, book) for uid, book in self.books_db.items()
                if book.get("status") == "CHECKED_OUT"
                and (name in book.get("borrowed_by", "") or roll in book.get("borrowed_by", ""))]

    def _get_recommendations(self, borrowed):
        borrowed_uids   = {uid for uid, _ in borrowed}
        borrowed_genres = {BOOK_GENRES.get(uid) for uid, _ in borrowed}
        borrowed_fams   = {GENRE_FAMILY.get(g) for g in borrowed_genres if g}
        tier1, tier2, tier3 = [], [], []
        for uid, book in self.books_db.items():
            if uid in borrowed_uids or book.get("status") != "AVAILABLE": continue
            genre = BOOK_GENRES.get(uid); fam = GENRE_FAMILY.get(genre)
            if genre in borrowed_genres: tier1.append((uid, book))
            elif fam and fam in borrowed_fams: tier2.append((uid, book))
            else: tier3.append((uid, book))
        return (tier1 + tier2 + tier3)[:4]


# ==========================================
# LIBRARIAN PANEL
# ==========================================
class LibrarianPanel(tk.Toplevel):
    POLL_MS = 1500

    def __init__(self, parent, books_db, misplacement_log, shelf_log):
        super().__init__(parent)
        self.books_db = books_db; self.misplacement_log = misplacement_log
        self.shelf_log = shelf_log; self._polling = True
        self.title("Librarian Dashboard — Admin View")
        self.geometry("1060x640"); self.configure(bg=C["bg"]); self.resizable(True, True)
        self.grab_set()
        self._snap_misplace = None; self._snap_shelf_len = -1; self._snap_books = None
        self._trees = {}; self._badges = {}
        self._build(); self._poll()

    def _build(self):
        hdr = make_frame(self, bg=C["card"]); hdr.pack(fill=tk.X)
        make_label(hdr, "🔑  Librarian Dashboard", "h2", fg=C["amber"], bg=C["card"]).pack(side=tk.LEFT, padx=16, pady=14)
        self._live_var = tk.StringVar(value="⬤ LIVE")
        tk.Label(hdr, textvariable=self._live_var, bg=C["card"], fg=C["green"], font=FONTS["small"]).pack(side=tk.LEFT, padx=8)
        tk.Button(hdr, text="✕ Close", command=self._on_close, bg=C["card"], fg=C["muted"],
                  relief="flat", font=FONTS["small"], cursor="hand2").pack(side=tk.RIGHT, padx=12)
        body = make_frame(self, bg=C["bg"]); body.pack(fill=tk.BOTH, expand=True, padx=16, pady=12)
        nb = ttk.Notebook(body); nb.pack(fill=tk.BOTH, expand=True)
        tabs = [make_frame(nb, bg=C["bg"]) for _ in range(5)]
        nb.add(tabs[0], text="  Inventory Summary  "); nb.add(tabs[1], text="  All Books  ")
        nb.add(tabs[2], text="  Checked Out  "); nb.add(tabs[3], text="  Misplacement Alerts  ")
        nb.add(tabs[4], text="  Shelf Activity  ")
        self._summary_tab(tabs[0]); self._all_books_tab(tabs[1]); self._checked_out_tab(tabs[2])
        self._misplacement_alerts_tab(tabs[3]); self._shelf_activity_tab(tabs[4])

    def _on_close(self):
        self._polling = False; self.destroy()

    def _poll(self):
        if not self._polling: return
        try:
            self._refresh_all()
            cur = self._live_var.get()
            self._live_var.set("⬤ LIVE" if "○" in cur else "○ LIVE")
        except tk.TclError:
            return
        self.after(self.POLL_MS, self._poll)

    def _refresh_all(self):
        today = datetime.today().date()
        new_snap = tuple((uid, b["status"], b.get("location",""), b.get("borrowed_by",""))
                         for uid, b in self.books_db.items())
        if new_snap != self._snap_books:
            self._snap_books = new_snap
            self._rebuild_summary(); self._rebuild_all_books(); self._rebuild_checked_out(today)
        new_msnap = frozenset((e["uid"], e["timestamp"]) for e in self.misplacement_log.values())
        if new_msnap != self._snap_misplace:
            self._snap_misplace = new_msnap; self._rebuild_misplacement_alerts()
        if len(self.shelf_log) != self._snap_shelf_len:
            self._snap_shelf_len = len(self.shelf_log); self._rebuild_shelf_activity()

    def _make_tree(self, parent, name, columns, widths, anchors=None):
        tree = ttk.Treeview(parent, columns=columns, show="headings")
        style_treeview(tree)
        for i, (col, w) in enumerate(zip(columns, widths)):
            tree.heading(col, text=col.replace("_", " ").title())
            tree.column(col, width=w, anchor=(anchors[i] if anchors else "w"))
        sb = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, pady=8)
        sb.pack(side=tk.RIGHT, fill=tk.Y, pady=8)
        self._trees[name] = tree; return tree

    def _clear_tree(self, name):
        t = self._trees.get(name)
        if t: t.delete(*t.get_children())

    def _set_badge(self, name, text):
        v = self._badges.get(name)
        if v: v.set(text)

    def _summary_tab(self, parent):
        stats_row = make_frame(parent, bg=C["bg"]); stats_row.pack(fill=tk.X, padx=4, pady=(14, 10))
        self._stat_vars = {}
        labels = ["Total Titles","Total Copies","Available Now","Checked Out","Overdue"]
        colors = [C["accent"],C["cyan"],C["green"],C["amber"],C["red"]]
        keys   = ["titles","copies","available","checkedout","overdue"]
        for col, (lbl, col_c, key) in enumerate(zip(labels, colors, keys)):
            f = tk.Frame(stats_row, bg=C["card"], highlightbackground=C["border"], highlightthickness=1)
            f.grid(row=0, column=col, padx=8, sticky="ew"); stats_row.columnconfigure(col, weight=1)
            v = tk.StringVar(value="…"); self._stat_vars[key] = v
            tk.Label(f, textvariable=v, font=("Georgia",28,"bold"), bg=C["card"], fg=col_c).pack(pady=(12,2))
            tk.Label(f, text=lbl, font=("Segoe UI",9), bg=C["card"], fg=C["muted"]).pack(pady=(0,12))
        make_label(parent, "Copy counts per title", "label", fg=C["muted"], bg=C["bg"]).pack(anchor="w", padx=4, pady=(4,0))
        self._make_tree(parent, "summary", ("title","author","total_copies","status","location"),
                        (240,160,100,110,110), ("w","w","center","center","w"))
        self._rebuild_summary()

    def _all_books_tab(self, parent):
        search_row = make_frame(parent, bg=C["bg"]); search_row.pack(fill=tk.X, pady=(10,4))
        make_label(search_row, "Search:", "label", fg=C["muted"], bg=C["bg"]).pack(side=tk.LEFT, padx=(0,6))
        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", lambda *_: self._rebuild_all_books())
        tk.Entry(search_row, textvariable=self._search_var, bg=C["card"], fg=C["white"],
                 insertbackground=C["white"], font=FONTS["body"], relief="solid", bd=1, width=30).pack(side=tk.LEFT)
        tk.Button(search_row, text="✕", command=lambda: self._search_var.set(""),
                  bg=C["card"], fg=C["muted"], relief="flat", font=FONTS["small"], cursor="hand2").pack(side=tk.LEFT, padx=4)
        self._make_tree(parent, "allbooks",
                        ("title","author","copies","status","borrowed_by","due_date","location"),
                        (190,140,60,100,170,100,90), ("w","w","center","center","w","center","w"))
        self._rebuild_all_books()

    def _checked_out_tab(self, parent):
        make_label(parent, "Currently Borrowed", "label", fg=C["muted"], bg=C["bg"]).pack(anchor="w", pady=(10,0))
        self._make_tree(parent, "checkedout", ("title","borrowed_by","due_date","overdue"), (220,220,110,140))
        self._rebuild_checked_out(datetime.today().date())

    def _misplacement_alerts_tab(self, parent):
        hrow = make_frame(parent, bg=C["bg"]); hrow.pack(fill=tk.X, pady=(10,0))
        v = tk.StringVar(); self._badges["misplace"] = v
        tk.Label(hrow, textvariable=v, bg=C["bg"], font=FONTS["label"], fg=C["red"]).pack(side=tk.LEFT)
        make_label(parent, "Lists every book on the wrong shelf. Clears automatically when correctly shelved.",
                   "small", fg=C["muted"], bg=C["bg"]).pack(anchor="w", padx=4, pady=(2,0))
        t = self._make_tree(parent, "misplacealerts",
                            ("timestamp","title","home_shelf","wrong_shelf","checked_out_by"),
                            (145,220,90,90,200))
        t.heading("timestamp", text="Time Detected"); t.heading("title", text="Book Title")
        t.heading("home_shelf", text="Home Shelf"); t.heading("wrong_shelf", text="Placed On")
        t.heading("checked_out_by", text="Checked Out By")
        self._rebuild_misplacement_alerts()

    def _shelf_activity_tab(self, parent):
        hrow = make_frame(parent, bg=C["bg"]); hrow.pack(fill=tk.X, pady=(10,0))
        v = tk.StringVar(); self._badges["shelf"] = v
        tk.Label(hrow, textvariable=v, bg=C["bg"], font=FONTS["label"], fg=C["green"]).pack(side=tk.LEFT)
        t = self._make_tree(parent, "shelflog", ("timestamp","title","shelf","note"), (155,260,100,300))
        t.heading("timestamp", text="Time"); t.heading("title", text="Book Title")
        t.heading("shelf", text="Shelf"); t.heading("note", text="Note")
        self._rebuild_shelf_activity()

    def _rebuild_summary(self):
        today = datetime.today().date()
        total_books  = len(self.books_db)
        total_copies = sum(b.get("copies",1) for b in self.books_db.values())
        checked_out  = sum(1 for b in self.books_db.values() if b["status"] == "CHECKED_OUT")
        available    = total_books - checked_out
        overdue_count = sum(1 for b in self.books_db.values()
                            if b["status"] == "CHECKED_OUT" and
                            (lambda s: datetime.strptime(s,"%Y-%m-%d").date() < today
                             if s != "-" else False)(b.get("due_date","-")))
        for key, val in [("titles",total_books),("copies",total_copies),
                         ("available",available),("checkedout",checked_out),("overdue",overdue_count)]:
            if key in self._stat_vars: self._stat_vars[key].set(str(val))
        self._clear_tree("summary")
        for uid, b in self.books_db.items():
            self._trees["summary"].insert("", tk.END, values=(
                b["title"], b["author"], b.get("copies",1), b["status"], b.get("location","-")))

    def _rebuild_all_books(self):
        self._clear_tree("allbooks")
        q = self._search_var.get().strip().lower() if hasattr(self,"_search_var") else ""
        for uid, b in self.books_db.items():
            if q and not any(q in str(v).lower() for v in [b["title"],b["author"],b.get("borrowed_by",""),b.get("location","")]):
                continue
            self._trees["allbooks"].insert("", tk.END, values=(
                b["title"],b["author"],b.get("copies",1),b["status"],
                b.get("borrowed_by","-"),b.get("due_date","-"),b.get("location","-")))

    def _rebuild_checked_out(self, today):
        self._clear_tree("checkedout")
        for uid, b in self.books_db.items():
            if b.get("status") != "CHECKED_OUT": continue
            due_str = b.get("due_date","-")
            try:
                days_left = (datetime.strptime(due_str,"%Y-%m-%d").date()-today).days
                flag = (f"⚠ OVERDUE by {abs(days_left)}d" if days_left<0
                        else ("Due TODAY" if days_left==0 else f"{days_left}d remaining"))
            except Exception:
                flag = "-"
            self._trees["checkedout"].insert("", tk.END, values=(
                b["title"], b.get("borrowed_by","-"), due_str, flag))

    def _rebuild_misplacement_alerts(self):
        self._clear_tree("misplacealerts")
        entries = list(self.misplacement_log.values()); count = len(entries)
        self._set_badge("misplace",
            f"⚠  {count} misplacement event(s) currently active" if count > 0
            else "✓  No active misplacements — all books on correct shelves")
        if count > 0:
            for entry in reversed(entries):
                self._trees["misplacealerts"].insert("", tk.END, values=(
                    entry["timestamp"],entry["title"],entry["home_shelf"],
                    entry["wrong_shelf"],entry.get("checked_out_by","—")))
        else:
            self._trees["misplacealerts"].insert("", tk.END, values=("—","No misplacements detected.","—","—","—"))

    def _rebuild_shelf_activity(self):
        self._clear_tree("shelflog"); count = len(self.shelf_log)
        self._set_badge("shelf",
            f"✓  {count} shelf event(s) recorded" if count>0 else "No shelf activity yet")
        if not self.shelf_log:
            self._trees["shelflog"].insert("", tk.END, values=("—","No correctly-shelved events yet.","—","—"))
        else:
            for entry in reversed(list(self.shelf_log)):
                self._trees["shelflog"].insert("", tk.END, values=(
                    entry["timestamp"],entry["title"],entry["shelf"],entry.get("note","✓ Correctly shelved")))


# ==========================================
# MAIN APPLICATION
# ==========================================
class SmartLibraryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Nexus Library — Smart RFID System")
        self.root.geometry("1100x680")
        self.root.configure(bg=C["bg"]); self.root.resizable(True, True)
        self.root.bind("<F11>", lambda e: self.root.attributes("-fullscreen", not self.root.attributes("-fullscreen")))
        self.root.bind("<Escape>", lambda e: self.root.attributes("-fullscreen", False))

        self.books_db           = load_books_db()
        self.active_student_uid = None
        self.session_expiry     = 0
        self.is_admin           = False
        self.screen             = "idle"
        self.serial_connected   = False
        self.misplacement_log   = {}
        self.shelf_log          = deque(maxlen=500)
        self._serial_buf        = ""

        # ---- refs to live-update widgets in action screen ----
        self._scan_banner       = None   # Label — updated in-place on every book scan
        self._covers_row        = None   # Frame — only this widget is rebuilt per scan

        self._setup_styles()
        self._build_ui()
        self._show_idle_screen()

        self.running = True
        self.serial_thread = threading.Thread(target=self.read_serial_loop, daemon=True)
        self.serial_thread.start()
        self._check_session_timeout()

    def _setup_styles(self):
        style = ttk.Style(); style.theme_use("clam")
        style.configure("TNotebook", background=C["bg"], tabmargins=[0,0,0,0])
        style.configure("TNotebook.Tab", background=C["card"], foreground=C["muted"],
                        padding=[14,7], font=FONTS["label"], borderwidth=0)
        style.map("TNotebook.Tab",
                  background=[("selected", C["accent"])],
                  foreground=[("selected", C["white"])])

    def _build_ui(self):
        self.nav = make_frame(self.root, bg=C["card"]); self.nav.pack(fill=tk.X)
        tk.Label(self.nav, text="NEXUS", font=("Georgia",18,"bold"),
                 bg=C["card"], fg=C["accent"]).pack(side=tk.LEFT, padx=16, pady=10)
        tk.Label(self.nav, text="Library System", font=("Segoe UI",10),
                 bg=C["card"], fg=C["muted"]).pack(side=tk.LEFT, pady=10)
        self.admin_btn = tk.Button(self.nav, text="🔑 Admin Login", command=self._toggle_admin,
                                   bg=C["card"], fg=C["amber"], font=FONTS["label"], relief="flat",
                                   padx=12, pady=8, cursor="hand2", activebackground=C["border"])
        self.admin_btn.pack(side=tk.RIGHT, padx=10)
        tk.Frame(self.root, bg=C["border"], height=1).pack(fill=tk.X)
        self.main = make_frame(self.root, bg=C["bg"]); self.main.pack(fill=tk.BOTH, expand=True)
        self.status_bar = make_frame(self.root, bg=C["surface"]); self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)
        self.serial_var = tk.StringVar(value="")
        tk.Label(self.status_bar, textvariable=self.serial_var, bg=C["surface"], fg=C["muted"],
                 font=FONTS["small"], anchor="w", padx=12, pady=5).pack(side=tk.LEFT)
        self.session_dot = tk.Label(self.status_bar, text="● No active session",
                                    bg=C["surface"], fg=C["muted"], font=FONTS["small"], padx=12)
        self.session_dot.pack(side=tk.RIGHT)

    def _clear_main(self):
        self._scan_banner = None
        self._covers_row  = None
        for w in self.main.winfo_children():
            w.destroy()

    # ---- IDLE SCREEN ----
    def _show_idle_screen(self):
        self.screen = "idle"
        self._clear_main()
        self.main.configure(bg=C["bg"])
        wrapper = make_frame(self.main, bg=C["bg"])
        wrapper.place(relx=0.5, rely=0.44, anchor="center")
        self.pulse_label = tk.Label(wrapper, text="◉", font=("Georgia",56), bg=C["bg"], fg=C["accent"])
        self.pulse_label.pack()
        self._pulse(0)
        make_label(wrapper, "Tap your ID card to begin", "h1", fg=C["white"], bg=C["bg"]).pack(pady=(12,4))
        make_label(wrapper, "Place your student card on the reader at the circulation desk",
                   "body", fg=C["muted"], bg=C["bg"]).pack()

    def _pulse(self, step):
        colors = [C["accent"], C["accent2"], C["cyan"], C["accent2"]]
        try:
            self.pulse_label.configure(fg=colors[step % len(colors)])
            self.root.after(600, self._pulse, step+1)
        except tk.TclError:
            pass

    # ---- OVERDUE WARNING ----
    def _show_overdue_warning(self, student_uid, overdue_books):
        self.screen = "overdue"
        self._clear_main()
        self.main.configure(bg="#1a0a00")
        wrapper = tk.Frame(self.main, bg="#1a0a00")
        wrapper.place(relx=0.5, rely=0.42, anchor="center")
        tk.Label(wrapper, text="⚠", font=("Georgia",52), bg="#1a0a00", fg=C["amber"]).pack()
        tk.Label(wrapper, text="OVERDUE BOOKS", font=("Georgia",26,"bold"),
                 bg="#1a0a00", fg=C["amber"]).pack(pady=(8,4))
        tk.Label(wrapper, text=f"You have {len(overdue_books)} overdue book(s). Please return them.",
                 font=("Segoe UI",12), bg="#1a0a00", fg="#ffcc80", wraplength=500).pack(pady=(0,12))
        today = datetime.today().date()
        for _, book in overdue_books:
            try:
                days_over = (today - datetime.strptime(book["due_date"],"%Y-%m-%d").date()).days
                txt = f"• {book['title']}  —  {days_over} day(s) overdue"
            except Exception:
                txt = f"• {book['title']}"
            tk.Label(wrapper, text=txt, font=("Segoe UI",11), bg="#1a0a00", fg="#ffaa44").pack(anchor="w")
        tk.Button(wrapper, text="OK — Continue",
                  command=lambda: self._show_action_screen(student_uid),
                  bg=C["amber"], fg="#000000", font=FONTS["label"],
                  relief="flat", padx=20, pady=8, cursor="hand2").pack(pady=(20,0))
        self.root.after(8000, lambda: self._auto_advance_overdue(student_uid))

    def _auto_advance_overdue(self, student_uid):
        if self.screen == "overdue":
            self._show_action_screen(student_uid)

    # ---- ACTION SCREEN ----
    def _show_action_screen(self, student_uid):
        self.screen = "action"
        self._clear_main()
        self.main.configure(bg=C["bg"])
        student = STUDENTS_DB[student_uid]
        name    = student["name"]

        greet = make_frame(self.main, bg=C["surface"]); greet.pack(fill=tk.X, padx=24, pady=(20,0))
        tk.Label(greet, text=name[0].upper(), font=("Georgia",22,"bold"),
                 bg=C["accent2"], fg=C["white"], width=3, pady=6).pack(side=tk.LEFT, padx=(0,12))
        info_f = make_frame(greet, bg=C["surface"]); info_f.pack(side=tk.LEFT, pady=8)
        make_label(info_f, f"Welcome, {name}", "h2", fg=C["white"], bg=C["surface"]).pack(anchor="w")
        make_label(info_f, f"{student['roll_no']}  ·  Session expires in {SESSION_TIMEOUT}s",
                   "small", fg=C["muted"], bg=C["surface"]).pack(anchor="w")
        self.timer_var = tk.StringVar(value=f"⏱  {SESSION_TIMEOUT}s remaining")
        tk.Label(greet, textvariable=self.timer_var, bg=C["surface"], fg=C["amber"],
                 font=FONTS["label"]).pack(side=tk.RIGHT, padx=16)
        self._update_timer()

        body = make_frame(self.main, bg=C["bg"]); body.pack(fill=tk.BOTH, expand=True, padx=24, pady=16)
        make_label(body, "What would you like to do?", "h3", fg=C["muted"], bg=C["bg"]).pack(anchor="w", pady=(0,14))
        btn_row = make_frame(body, bg=C["bg"]); btn_row.pack(anchor="w")
        make_button(btn_row, "📚  View My Books & Profile",
                    lambda: self._open_student_dashboard(student_uid),
                    color=C["accent2"], width=24).pack(side=tk.LEFT, padx=(0,10))
        make_button(btn_row, "↩  Return a Book",
                    lambda: self._update_scan_banner("Tap the book's RFID tag at the desk to return it.", C["green"]),
                    color=C["green"], width=18).pack(side=tk.LEFT, padx=(0,10))
        make_button(btn_row, "✕  End Session", self._end_session_early,
                    color=C["red"], width=14).pack(side=tk.LEFT)

        tk.Frame(body, bg=C["border"], height=1).pack(fill=tk.X, pady=10)

        # ---- SCAN BANNER — stays alive, updated in-place on every book scan ----
        self._scan_banner = tk.Label(
            body,
            text="📖  Tap a book's RFID tag at the desk to borrow or return it.",
            font=FONTS["label"],
            bg=C["border"], fg=C["white"],
            pady=10, padx=12, anchor="w", wraplength=900
        )
        self._scan_banner.pack(fill=tk.X, pady=(0, 10))

        make_label(body, "Your borrowed books", "label", fg=C["cyan"], bg=C["bg"]).pack(anchor="w", pady=(0,8))

        # ---- COVERS WRAPPER — only this inner frame gets rebuilt per scan ----
        self._covers_wrapper = make_frame(body, bg=C["bg"])
        self._covers_wrapper.pack(anchor="w", fill=tk.X)
        self._refresh_borrowed_covers(student_uid)

    # ==========================================
    # KEY METHOD: Updates banner + covers in-place.
    # Zero full-screen rebuilds during a session.
    # ==========================================
    def _update_scan_banner(self, text, color=None, fg=C["white"]):
        """Update just the scan banner label — no screen rebuild."""
        if self._scan_banner and self._scan_banner.winfo_exists():
            self._scan_banner.configure(
                text=text,
                bg=color or C["border"],
                fg=fg
            )

    def _refresh_borrowed_covers(self, student_uid):
        """Destroy and rebuild ONLY the covers row frame, not the whole screen."""
        if not self._covers_wrapper or not self._covers_wrapper.winfo_exists():
            return
        # Clear old covers
        for w in self._covers_wrapper.winfo_children():
            w.destroy()
        # Rebuild
        self._covers_row = make_frame(self._covers_wrapper, bg=C["bg"])
        self._covers_row.pack(anchor="w")
        borrowed = self._get_student_borrowed(student_uid)
        today    = datetime.today().date()
        if not borrowed:
            make_label(self._covers_row, "No books currently borrowed.",
                       "small", fg=C["muted"], bg=C["bg"]).pack(anchor="w")
        else:
            for col, (uid, book) in enumerate(borrowed):
                cf = tk.Frame(self._covers_row, bg=C["card"],
                              highlightbackground=C["border"], highlightthickness=1)
                cf.grid(row=0, column=col, padx=(0,12))
                cv = tk.Canvas(cf, width=80, height=112, bg=C["card"], highlightthickness=0)
                cv.pack(padx=6, pady=(6,2))
                draw_book_cover(cv, uid, book["title"], book["author"], w=80, h=112)
                due_str = book.get("due_date","-")
                try:
                    days_left = (datetime.strptime(due_str,"%Y-%m-%d").date() - today).days
                    st     = (f"⚠ {abs(days_left)}d overdue" if days_left<0
                              else ("Due today" if days_left==0 else f"{days_left}d left"))
                    st_col = (C["red"] if days_left<0 else (C["amber"] if days_left==0 else C["green"]))
                except Exception:
                    st, st_col = "-", C["muted"]
                tk.Label(cf, text=st, font=("Segoe UI",8), bg=C["card"], fg=st_col).pack(pady=(0,6))

    def _update_timer(self):
        try:
            remaining = max(0, int(self.session_expiry - time.time()))
            self.timer_var.set(f"⏱  {remaining}s remaining")
            if remaining > 0:
                self.root.after(500, self._update_timer)
        except tk.TclError:
            pass

    def _end_session_early(self):
        name = STUDENTS_DB.get(self.active_student_uid, {}).get("name","unknown")
        self._log(f"Session ended early by {name}.")
        self._clear_student_session()

    # ---- THEFT SCREEN ----
    def _show_theft_screen(self, title):
        self._clear_main(); self.screen = "theft"
        self.main.configure(bg="#1a0000")
        wrapper = tk.Frame(self.main, bg="#1a0000")
        wrapper.place(relx=0.5, rely=0.42, anchor="center")
        self.alert_icon = tk.Label(wrapper, text="⚠", font=("Georgia",64),
                                   bg="#1a0000", fg=C["red"])
        self.alert_icon.pack(); self._flash_alert(0)
        tk.Label(wrapper, text="SECURITY ALERT", font=("Georgia",32,"bold"),
                 bg="#1a0000", fg=C["red"]).pack(pady=(8,4))
        tk.Label(wrapper, text=f'"{title}"', font=("Georgia",16,"bold"),
                 bg="#1a0000", fg="#ff6b6b", wraplength=600).pack(pady=(0,4))
        tk.Label(wrapper, text="was not checked out and is leaving the premises.",
                 font=("Segoe UI",13), bg="#1a0000", fg="#ff6b6b").pack()
        tk.Label(wrapper, text="Notify security immediately.",
                 font=("Segoe UI",11), bg="#1a0000", fg=C["muted"]).pack(pady=(10,0))
        tk.Button(wrapper, text="✓  Dismiss Alert", command=self._dismiss_theft_alert,
                  bg=C["red"], fg=C["white"], font=FONTS["label"], relief="flat",
                  padx=20, pady=8, cursor="hand2").pack(pady=(28,0))
        self.root.after(30000, self._dismiss_theft_alert)

    def _flash_alert(self, step):
        try:
            if self.screen != "theft": return
            self.alert_icon.configure(fg=[C["red"],"#7f1d1d"][step%2])
            self.root.after(400, self._flash_alert, step+1)
        except tk.TclError:
            pass

    def _dismiss_theft_alert(self):
        if self.screen != "theft": return
        self.main.configure(bg=C["bg"]); self._show_idle_screen()

    def _open_student_dashboard(self, student_uid):
        StudentDashboard(self.root, student_uid, self.books_db)

    def _get_student_borrowed(self, student_uid):
        s = STUDENTS_DB[student_uid]; name, roll = s["name"], s["roll_no"]
        return [(uid, book) for uid, book in self.books_db.items()
                if book.get("status") == "CHECKED_OUT"
                and (name in book.get("borrowed_by","") or roll in book.get("borrowed_by",""))]

    def _get_student_overdue(self, student_uid):
        today = datetime.today().date(); borrowed = self._get_student_borrowed(student_uid)
        return [(uid, book) for uid, book in borrowed
                if (lambda s: datetime.strptime(s,"%Y-%m-%d").date()<today
                    if s!="-" else False)(book.get("due_date","-"))]

    def _show_borrow_limit_warning(self, student_uid):
        name = STUDENTS_DB[student_uid]["name"]
        win  = tk.Toplevel(self.root); win.title("Borrow Limit Reached")
        win.configure(bg=C["card"]); win.resizable(False, False)
        win.geometry("420x180"); win.grab_set()
        tk.Label(win, text="⚠  Borrow Limit Reached", font=("Georgia",15,"bold"),
                 bg=C["card"], fg=C["amber"]).pack(pady=(24,8))
        tk.Label(win, text=f"{name} already has {BORROW_LIMIT} book(s) borrowed.\n"
                           "Please return a book before borrowing another.",
                 font=FONTS["body"], bg=C["card"], fg=C["text"], justify="center").pack()
        tk.Button(win, text="OK", command=win.destroy, bg=C["accent"], fg=C["white"],
                  font=FONTS["label"], relief="flat", padx=20, pady=6, cursor="hand2").pack(pady=(14,0))
        win.after(5000, lambda: win.destroy() if win.winfo_exists() else None)

    # ---- ADMIN ----
    def _toggle_admin(self):
        if self.is_admin:
            LibrarianPanel(self.root, self.books_db, self.misplacement_log, self.shelf_log); return
        pwd = simpledialog.askstring("Admin Login", "Enter admin password:", show="*")
        if pwd == ADMIN_PASSWORD:
            self.is_admin = True
            self.admin_btn.configure(text="🔑 Admin Panel", fg=C["green"])
            LibrarianPanel(self.root, self.books_db, self.misplacement_log, self.shelf_log)
        elif pwd is not None:
            messagebox.showerror("Access Denied", "Incorrect password.")

    # ---- SESSION HELPERS ----
    def _clear_student_session(self):
        if self.active_student_uid:
            student  = STUDENTS_DB[self.active_student_uid]
            borrowed = self._get_student_borrowed(self.active_student_uid)
            if borrowed:
                books_out = [(book["title"], book["author"], book.get("due_date","-"))
                             for _, book in borrowed]
                send_session_summary_email(student["name"], student["roll_no"], books_out)
        self.active_student_uid = None
        self.session_expiry     = 0
        self.session_dot.configure(text="● No active session", fg=C["muted"])
        self._show_idle_screen()

    def _check_session_timeout(self):
        if self.active_student_uid and time.time() > self.session_expiry:
            self._log(f"Session timed out for {STUDENTS_DB[self.active_student_uid]['name']}.")
            self._clear_student_session()
        self.root.after(500, self._check_session_timeout)

    def _log(self, msg):
        print(f"[LOG] {msg}")

    # ==========================================
    # RFID HANDLER
    # ==========================================
    def handle_rfid_scan(self, reader_id, uid):
        uid        = uid.strip().upper()
        is_student = uid in STUDENTS_DB
        is_book    = uid in self.books_db

        if not is_student and not is_book:
            self._log(f"[Reader {reader_id}] Unknown UID: {uid}")
            return

        # ---- READER 1: DESK ----
        if reader_id == 1:
            if is_student:
                student = STUDENTS_DB[uid]
                self.active_student_uid = uid
                self.session_expiry     = time.time() + SESSION_TIMEOUT
                label = f"{student['name']} ({student['roll_no']})"
                self.session_dot.configure(text=f"● {label}", fg=C["green"])
                self._log(f"[Desk] Student: {label}")
                overdue = self._get_student_overdue(uid)
                if overdue:
                    self._show_overdue_warning(uid, overdue)
                else:
                    # Build action screen ONCE per session
                    self._show_action_screen(uid)
                return

            if is_book:
                book  = self.books_db[uid]
                title = book["title"]

                if book["status"] == "CHECKED_OUT":
                    # ---- RETURN ----
                    prev = book.get("borrowed_by", "Unknown")
                    book["status"]      = "AVAILABLE"
                    book["borrowed_by"] = "-"
                    book["due_date"]    = "-"
                    book["location"]    = "Return Desk"
                    save_books_db(self.books_db)
                    self._log(f"[Desk] '{title}' returned from {prev}.")

                    if self.active_student_uid:
                        # In-place update — zero screen rebuild
                        self._update_scan_banner(
                            f"✓  RETURNED: '{title}' — Tap another book, or tap your card again.",
                            C["green"]
                        )
                        self._refresh_borrowed_covers(self.active_student_uid)
                    else:
                        # Walk-up return with no active session — just log it
                        self._update_scan_banner(
                            f"✓  RETURNED: '{title}' (returned from {prev}).",
                            C["green"]
                        )

                else:
                    # ---- CHECKOUT ----
                    if not self.active_student_uid:
                        self._log(f"[Desk] No session. Blocked checkout of '{title}'.")
                        return

                    student = STUDENTS_DB[self.active_student_uid]

                    if len(self._get_student_borrowed(self.active_student_uid)) >= BORROW_LIMIT:
                        self._log(f"[Desk] Borrow limit for {student['name']}.")
                        self._show_borrow_limit_warning(self.active_student_uid)
                        return

                    borrower = f"{student['name']} ({student['roll_no']})"
                    due_dt   = (datetime.today()+timedelta(days=LOAN_DAYS)).strftime("%Y-%m-%d")
                    book["status"]      = "CHECKED_OUT"
                    book["borrowed_by"] = borrower
                    book["due_date"]    = due_dt
                    book["location"]    = "With Student"
                    save_books_db(self.books_db)
                    self._log(f"[Desk] '{title}' → {borrower}, due {due_dt}.")

                    # Reset session timer on each checkout
                    self.session_expiry = time.time() + SESSION_TIMEOUT

                    # In-place update — zero screen rebuild
                    self._update_scan_banner(
                        f"✓  CHECKED OUT: '{title}' — due {due_dt}. Tap another book or end session.",
                        C["accent"]
                    )
                    self._refresh_borrowed_covers(self.active_student_uid)

        # ---- READER 2: EXIT GATE ----
        elif reader_id == 2:
            if is_student: return
            book  = self.books_db[uid]; title = book["title"]
            if book["status"] == "CHECKED_OUT":
                self._log(f"[Exit Gate] OK: '{title}' with {book.get('borrowed_by')}.")
            else:
                self._log(f"[ALERT] UNAUTHORIZED: '{title}' ({uid})!")
                self._clear_student_session()
                self._show_theft_screen(title)
                threading.Thread(target=trigger_laptop_alarm, daemon=True).start()

        # ---- READERS 3 & 4: SHELVES ----
        elif reader_id in (3, 4):
            if is_student: return
            shelf_name     = READER_SHELF[reader_id]
            book           = self.books_db[uid]
            title          = book["title"]
            home_shelf     = BOOK_HOME_SHELF.get(uid, "Unknown")
            checked_out_by = book.get("borrowed_by","—") if book["status"]=="CHECKED_OUT" else "—"
            is_misplaced   = (shelf_name != home_shelf)

            if book["status"] == "CHECKED_OUT":
                prev = book.get("borrowed_by","-")
                book["status"] = "AVAILABLE"; book["borrowed_by"] = "-"; book["due_date"] = "-"
                self._log(f"[{shelf_name}] Auto-return: '{title}' from {prev}.")

            book["location"] = shelf_name
            save_books_db(self.books_db)

            if is_misplaced:
                self.misplacement_log[uid] = {
                    "timestamp":      datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "uid":            uid, "title": title,
                    "home_shelf":     home_shelf, "wrong_shelf": shelf_name,
                    "checked_out_by": checked_out_by,
                }
                self._log(f"[MISPLACED] '{title}': home={home_shelf}, found={shelf_name}.")
            else:
                cleared = uid in self.misplacement_log
                if cleared: del self.misplacement_log[uid]
                note = "✓ Resolved — was misplaced" if cleared else "✓ Correctly shelved"
                self.shelf_log.append({
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "uid": uid, "title": title, "shelf": shelf_name, "note": note,
                })
                self._log(f"[{shelf_name}] '{title}' correctly shelved."
                          + (" Cleared misplacement alert." if cleared else ""))

    # ==========================================
    # SERIAL LOOP — buffered read, low latency
    # ==========================================
    def read_serial_loop(self):
        try:
            ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0)
            self.serial_connected = True
            self.root.after(0, self.serial_var.set, f"● Connected — {SERIAL_PORT} @ {BAUD_RATE} baud")
        except serial.SerialException as e:
            self.root.after(0, self.serial_var.set, f"○ Serial not connected: {e}")
            return

        while self.running:
            try:
                chunk = ser.read(256)
                if chunk:
                    self._serial_buf += chunk.decode("utf-8", errors="ignore")
                    while "\n" in self._serial_buf:
                        line, self._serial_buf = self._serial_buf.split("\n", 1)
                        line = line.strip()
                        if line.startswith("{") and line.endswith("}"):
                            try:
                                data      = json.loads(line)
                                reader_id = int(data.get("reader_id"))
                                uid       = str(data.get("uid"))
                                self.root.after(0, self.handle_rfid_scan, reader_id, uid)
                            except (json.JSONDecodeError, TypeError, ValueError):
                                pass
                else:
                    time.sleep(0.005)
            except Exception as e:
                self._log(f"Serial read error: {e}"); time.sleep(0.1)


# ==========================================
# ENTRY POINT
# ==========================================
if __name__ == "__main__":
    root = tk.Tk()
    app  = SmartLibraryApp(root)
    root.mainloop()