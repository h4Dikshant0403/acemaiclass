
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import psutil
import socket
import platform
import shutil
import subprocess
import urllib.request
import datetime
import os
import threading
from collections import deque

# COLORS

BG = "#0b1220"
PANEL = "#172337"
CARD = "#1e3048"
ACCENT = "#38bdf8"
GREEN = "#22c55e"
RED = "#ef4444"
PURPLE = "#a78bfa"
WHITE = "#f1f5f9"
MUTED = "#94a3b8"

# DATA

cpu_history = deque([0] * 50, maxlen=50)
ram_history = deque([0] * 50, maxlen=50)
report = []
monitoring = True

# SYSTEM FUNCTIONS

def check_internet():
    try:
        urllib.request.urlopen(
            "https://www.google.com",
            timeout=4
        )
        return True
    except Exception:
        return False

def check_dns():
    try:
        socket.gethostbyname("google.com")
        return True
    except Exception:
        return False

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(2)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "Unavailable"

def get_wifi():
    if platform.system() == "Windows":
        try:
            result = subprocess.run(
                ["netsh", "wlan", "show", "interfaces"],
                capture_output=True,
                text=True,
                timeout=5
            )

            for line in result.stdout.splitlines():
                if "State" in line and ":" in line:
                    return line.split(":", 1)[1].strip().lower()

            return "Unavailable"

        except Exception:
            return "Unavailable"

    try:
        interfaces = psutil.net_if_stats()

        for name, stats in interfaces.items():
            if stats.isup and (
                "wlan" in name.lower()
                or "wifi" in name.lower()
                or "wi-fi" in name.lower()
            ):
                return "connected"

        return "Not detected"

    except Exception:
        return "Unavailable"

def diagnose():
    global report
    report = []

    results = []

    def add(name, value, status, solution):
        results.append((name, value, status, solution))

    internet = check_internet()

    add(
        "Internet Connection",
        "Connected" if internet else "Not Connected",
        internet,
        "Check router, Wi-Fi connection and ISP."
        if not internet else "Internet connection is working."
    )

    dns = check_dns()

    add(
        "DNS Resolution",
        "Working" if dns else "Failed",
        dns,
        "Check DNS settings. Try 8.8.8.8 or 1.1.1.1."
        if not dns else "DNS resolution is working."
    )

    ip = get_local_ip()

    add(
        "Local Network",
        ip,
        ip != "Unavailable",
        "Reconnect to your network and check your adapter."
        if ip == "Unavailable" else "Local IP detected successfully."
    )

    memory = psutil.virtual_memory()

    add(
        "RAM Usage",
        f"{memory.percent}%",
        memory.percent < 90,
        "Close unnecessary applications to free RAM."
        if memory.percent >= 90 else "RAM usage is normal."
    )

    disk = shutil.disk_usage(os.path.abspath(os.sep))
    disk_percent = round(disk.used / disk.total * 100)

    add(
        "Disk Usage",
        f"{disk_percent}%",
        disk_percent < 90,
        "Free storage space. Remove unnecessary files."
        if disk_percent >= 90 else "Disk storage is sufficient."
    )

    wifi = get_wifi()
    wifi_connected = wifi == "connected"

    add(
        "Wi-Fi Status",
        wifi.capitalize(),
        wifi_connected,
        "Check your Wi-Fi settings and adapter."
        if not wifi_connected else "Wi-Fi is connected."
    )

    for name, value, status, solution in results:
        report.append({
            "name": name,
            "value": value,
            "status": status,
            "solution": solution
        })

    return results

# GRAPH DRAWING

def draw_graph(canvas, history, color, title, current):
    canvas.delete("all")

    width = canvas.winfo_width()
    height = canvas.winfo_height()

    if width < 50:
        return

    left = 40
    right = width - 15
    top = 35
    bottom = height - 30

    graph_height = bottom - top
    graph_width = right - left

    canvas.create_text(
        12, 12,
        text=title,
        fill=WHITE,
        anchor="w",
        font=("Arial", 11, "bold")
    )

    canvas.create_text(
        width - 15, 12,
        text=f"{current:.1f}%",
        fill=color,
        anchor="e",
        font=("Arial", 12, "bold")
    )

    # GRID

    for value in range(0, 101, 20):
        y = bottom - (value / 100) * graph_height

        canvas.create_line(
            left, y, right, y,
            fill="#334155",
            dash=(3, 4)
        )

        canvas.create_text(
            22, y,
            text=str(value),
            fill=MUTED,
            font=("Arial", 8)
        )

    # GRAPH LINE

    points = []

    for i, value in enumerate(history):
        x = left + (i / max(len(history) - 1, 1)) * graph_width
        y = bottom - (value / 100) * graph_height
        points.extend([x, y])

    if len(points) >= 4:
        canvas.create_line(
            *points,
            fill=color,
            width=2,
            smooth=True
        )

    canvas.create_line(
        left, bottom, right, bottom,
        fill=MUTED
    )

# LIVE MONITORING

def update_monitor():
    if not monitoring:
        return

    cpu = psutil.cpu_percent(interval=None)
    ram = psutil.virtual_memory().percent

    cpu_history.append(cpu)
    ram_history.append(ram)

    cpu_value.config(text=f"{cpu:.1f}%")
    ram_value.config(text=f"{ram:.1f}%")

    draw_graph(
        cpu_canvas,
        cpu_history,
        ACCENT,
        "CPU UTILIZATION",
        cpu
    )

    draw_graph(
        ram_canvas,
        ram_history,
        PURPLE,
        "RAM UTILIZATION",
        ram
    )

    root.after(1000, update_monitor)

# DIAGNOSTIC RESULTS

def show_results(results):
    for item in tree.get_children():
        tree.delete(item)

    problems = 0

    for name, value, status, solution in results:

        if status is True:
            state = "NORMAL"
        elif status is False:
            state = "WARNING"
            problems += 1
        else:
            state = "CHECK"

        tree.insert(
            "",
            "end",
            values=(name, value, state)
        )

    problem_label.config(
        text=f"Problems detected: {problems}"
    )

    if problems:
        status_label.config(
            text="ATTENTION REQUIRED",
            fg=RED
        )
    else:
        status_label.config(
            text="SYSTEM HEALTHY",
            fg=GREEN
        )

    result_text.delete("1.0", tk.END)

    for item in report:
        result_text.insert(
            tk.END,
            f"{item['name']}\n"
            f"Result: {item['value']}\n"
            f"Recommendation: {item['solution']}\n"
            f"{'-' * 40}\n\n"
        )

def run_diagnosis():
    scan_button.config(
        state="disabled",
        text="SCANNING..."
    )

    status_label.config(
        text="ANALYZING SYSTEM...",
        fg=ACCENT
    )

    def worker():
        try:
            results = diagnose()

            root.after(
                0,
                lambda: show_results(results)
            )

        except Exception as error:
            root.after(
                0,
                lambda: messagebox.showerror(
                    "Diagnostic Error",
                    str(error)
                )
            )

        finally:
            root.after(
                0,
                lambda: scan_button.config(
                    state="normal",
                    text="RUN FULL DIAGNOSIS"
                )
            )

    threading.Thread(
        target=worker,
        daemon=True
    ).start()

# EXPORT REPORT

def export_report():
    if not report:
        messagebox.showwarning(
            "No Report",
            "Run the diagnosis first."
        )
        return

    path = filedialog.asksaveasfilename(
        defaultextension=".txt",
        filetypes=[("Text Files", "*.txt")],
        initialfile="TechCare_Diagnostic_Report.txt"
    )

    if not path:
        return

    cpu = psutil.cpu_percent(interval=None)
    ram = psutil.virtual_memory().percent

    with open(path, "w", encoding="utf-8") as file:

        file.write("TECHCARE AI - SYSTEM REPORT\n")
        file.write("=" * 45 + "\n")

        file.write(
            f"Date: {datetime.datetime.now()}\n"
        )

        file.write(
            f"Device: {platform.node()}\n"
        )

        file.write(
            f"Operating System: {platform.platform()}\n"
        )

        file.write(
            f"CPU Usage: {cpu}%\n"
        )

        file.write(
            f"RAM Usage: {ram}%\n\n"
        )

        file.write("DIAGNOSTIC RESULTS\n")
        file.write("=" * 45 + "\n\n")

        for item in report:

            file.write(
                f"Component: {item['name']}\n"
            )

            file.write(
                f"Result: {item['value']}\n"
            )

            file.write(
                f"Recommendation: {item['solution']}\n"
            )

            file.write("-" * 45 + "\n")

    messagebox.showinfo(
        "Success",
        "Diagnostic report exported successfully!"
    )

# MAIN WINDOW

root = tk.Tk()

root.title("TechCare AI | Smart System Diagnostics")
root.geometry("1100x950")
root.configure(bg=BG)
root.minsize(850, 750)

# HEADER

header = tk.Frame(root, bg=BG)
header.pack(fill="x", padx=25, pady=(15, 5))

tk.Label(
    header,
    text="TECHCARE AI",
    font=("Arial", 27, "bold"),
    bg=BG,
    fg=ACCENT
).pack(anchor="w")

tk.Label(
    header,
    text="INTELLIGENT SYSTEM MONITORING & TROUBLESHOOTING",
    font=("Arial", 9, "bold"),
    bg=BG,
    fg=MUTED
).pack(anchor="w")

# STATUS

status_label = tk.Label(
    root,
    text="READY TO ANALYZE",
    font=("Arial", 12, "bold"),
    bg=BG,
    fg=ACCENT
)

status_label.pack(pady=8)
#BUTTONS
button_frame = tk.Frame(
    root,
    bg=BG
)

button_frame.pack(pady=10)

scan_button = tk.Button(
    button_frame,
    text="RUN FULL DIAGNOSIS",
    command=run_diagnosis,
    bg=ACCENT,
    fg=BG,
    font=("Arial", 10, "bold"),
    padx=18,
    pady=12,
    relief="flat",
    cursor="hand2"
)

scan_button.pack(
    side="left",
    padx=8
)

export_button = tk.Button(
    button_frame,
    text="EXPORT REPORT",
    command=export_report,
    bg=GREEN,
    fg=BG,
    font=("Arial", 10, "bold"),
    padx=18,
    pady=12,
    relief="flat",
    cursor="hand2"
)

export_button.pack(
    side="left",
    padx=8
)
# LIVE METRIC CARDS

metric_frame = tk.Frame(root, bg=BG)
metric_frame.pack(fill="x", padx=25, pady=8)

cpu_card = tk.Frame(
    metric_frame,
    bg=CARD,
    padx=15,
    pady=12
)

cpu_card.pack(
    side="left",
    fill="both",
    expand=True,
    padx=5
)

tk.Label(
    cpu_card,
    text="CPU USAGE",
    bg=CARD,
    fg=MUTED,
    font=("Arial", 10, "bold")
).pack()

cpu_value = tk.Label(
    cpu_card,
    text="0%",
    bg=CARD,
    fg=ACCENT,
    font=("Arial", 25, "bold")
)

cpu_value.pack(pady=5)

ram_card = tk.Frame(
    metric_frame,
    bg=CARD,
    padx=15,
    pady=12
)

ram_card.pack(
    side="left",
    fill="both",
    expand=True,
    padx=5
)

tk.Label(
    ram_card,
    text="RAM USAGE",
    bg=CARD,
    fg=MUTED,
    font=("Arial", 10, "bold")
).pack()

ram_value = tk.Label(
    ram_card,
    text="0%",
    bg=CARD,
    fg=PURPLE,
    font=("Arial", 25, "bold")
)

ram_value.pack(pady=5)

# LIVE GRAPHS

graph_frame = tk.Frame(
    root,
    bg=BG
)

graph_frame.pack(
    fill="x",
    padx=25,
    pady=8
)

cpu_canvas = tk.Canvas(
    graph_frame,
    height=175,
    bg=PANEL,
    highlightthickness=0
)

cpu_canvas.pack(
    side="left",
    fill="both",
    expand=True,
    padx=5
)

ram_canvas = tk.Canvas(
    graph_frame,
    height=175,
    bg=PANEL,
    highlightthickness=0
)

ram_canvas.pack(
    side="left",
    fill="both",
    expand=True,
    padx=5
)

# DIAGNOSTIC DASHBOARD

dashboard = tk.Frame(
    root,
    bg=PANEL,
    padx=15,
    pady=12
)

dashboard.pack(
    fill="both",
    expand=True,
    padx=25,
    pady=8
)

tk.Label(
    dashboard,
    text="SYSTEM DIAGNOSTIC RESULTS",
    font=("Arial", 12, "bold"),
    bg=PANEL,
    fg=ACCENT
).pack(anchor="w", pady=5)

# TABLE

columns = (
    "Component",
    "Result",
    "Status"
)

tree = ttk.Treeview(
    dashboard,
    columns=columns,
    show="headings",
    height=6
)

tree.heading(
    "Component",
    text="SYSTEM COMPONENT"
)

tree.heading(
    "Result",
    text="DIAGNOSTIC RESULT"
)

tree.heading(
    "Status",
    text="STATUS"
)

tree.column(
    "Component",
    width=220
)

tree.column(
    "Result",
    width=300
)

tree.column(
    "Status",
    width=120
)

style = ttk.Style()

style.theme_use("clam")

style.configure(
    "Treeview",
    background=CARD,
    foreground=WHITE,
    fieldbackground=CARD,
    rowheight=28,
    font=("Arial", 9)
)

style.configure(
    "Treeview.Heading",
    background="#334155",
    foreground=WHITE,
    font=("Arial", 9, "bold")
)


tree.pack(
    fill="x",
    pady=8
)

problem_label = tk.Label(
    dashboard,
    text="Problems detected: 0",
    bg=PANEL,
    fg=WHITE,
    font=("Arial", 11, "bold")
)

problem_label.pack(anchor="w", pady=5)

# TROUBLESHOOTING

tk.Label(
    dashboard,
    text="TROUBLESHOOTING RECOMMENDATIONS",
    font=("Arial", 10, "bold"),
    bg=PANEL,
    fg=ACCENT
).pack(anchor="w", pady=5)

result_text = tk.Text(
    dashboard,
    height=7,
    bg=BG,
    fg=WHITE,
    insertbackground=WHITE,
    font=("Consolas", 9),
    wrap="word",
    relief="flat"
)

result_text.pack(
    fill="both",
    expand=True,
    pady=5
)

# BUTTONS



# FOOTER

tk.Label(
    root,
    text="TECHCARE AI | PYTHON ENGINEERING PROJECT | LIVE SYSTEM MONITORING",
    bg=BG,
    fg=MUTED,
    font=("Arial", 8)
).pack(pady=8)

# START APPLICATION

psutil.cpu_percent(interval=None)

def close_application():
    global monitoring
    monitoring = False
    root.destroy()

root.protocol(
    "WM_DELETE_WINDOW",
    close_application
)

root.after(500, update_monitor)

root.mainloop()