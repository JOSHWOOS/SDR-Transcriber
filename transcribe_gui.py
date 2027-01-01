# SDR-Transcriber
# Copyright (C) 2026 Josh
# SPDX-License-Identifier: GPL-3.0-or-later
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It is distributed WITHOUT ANY WARRANTY; without even the implied
# warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
# See the LICENSE file for details.

import importlib, importlib.util, itertools, json, os, pathlib, queue, re, site
import subprocess, sys, threading, time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# pythonw.exe has no console; the model downloader needs somewhere to write
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

# import name -> pip package name
REQUIRED = {"faster_whisper": "faster-whisper"}

SETTINGS = pathlib.Path.home() / ".radio_transcriber.json"
DEFAULTS = {
    "rec": str(pathlib.Path.home() / "Recordings"),
    "log": str(pathlib.Path.home() / "RadioLogs"),
    "model": "small.en",
    "dark": False,
}

# window, field, button, text, disabled text, highlight
THEMES = {
    False: ("#f0f0f0", "#ffffff", "#e1e1e1", "#000000", "#777777", "#cce4f7"),
    True: ("#1e1e1e", "#2b2b2b", "#3a3a3a", "#e6e6e6", "#8a8a8a", "#264f78"),
}


def recordings(rec):
    return {p for p in rec.rglob("*") if p.suffix.lower() in (".mp3", ".wav")
            and "baseband" not in p.name.lower()}


def log_path(audio, log_dir):
    # 20261230_222522_Weather-Radio_TO_4 -> date 20261230, channel Weather-Radio
    m = re.match(r"(\d{8})_\d{6}_*(.*?)(?:_*TO_.*)?$", audio.stem)
    if m:
        day = f"{m[1][:4]}-{m[1][4:6]}-{m[1][6:]}"
        channel = m[2]
    else:
        day = time.strftime("%Y-%m-%d", time.localtime(audio.stat().st_mtime))
        channel = ""
    return log_dir / f"{day}_radio_log_{channel or 'unknown'}.txt"


class App:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.worker = None
        self.model = None
        self.model_name = None
        self.link_ids = itertools.count()

        try:
            saved = json.loads(SETTINGS.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        cfg = {**DEFAULTS, **saved}
        self.rec = tk.StringVar(value=cfg["rec"])
        self.log = tk.StringVar(value=cfg["log"])
        self.model_var = tk.StringVar(value=cfg["model"])
        self.status = tk.StringVar(value="Stopped")
        self.dark = tk.BooleanVar(value=cfg["dark"])

        root.title("SDR-Transcriber")
        root.geometry("900x550")
        root.columnconfigure(1, weight=1)
        root.rowconfigure(4, weight=1)

        self.inputs = []
        for row, (label, var) in enumerate(
                [("Recordings folder", self.rec), ("Log folder", self.log)]):
            ttk.Label(root, text=label).grid(row=row, column=0, sticky="w", padx=8, pady=4)
            entry = ttk.Entry(root, textvariable=var)
            entry.grid(row=row, column=1, sticky="ew", pady=4)
            button = ttk.Button(root, text="Browse...", command=lambda v=var: self.browse(v))
            button.grid(row=row, column=2, padx=8)
            self.inputs += [entry, button]

        ttk.Label(root, text="Model").grid(row=2, column=0, sticky="w", padx=8)
        self.combo = ttk.Combobox(root, textvariable=self.model_var, state="readonly",
                                  values=["tiny.en", "base.en", "small.en", "medium.en"])
        self.combo.grid(row=2, column=1, sticky="w", pady=4)

        bar = ttk.Frame(root)
        bar.grid(row=3, column=0, columnspan=3, sticky="ew", padx=8, pady=4)
        self.start_btn = ttk.Button(bar, text="Start", command=self.start)
        self.stop_btn = ttk.Button(bar, text="Stop", command=self.halt, state="disabled")
        self.start_btn.pack(side="left")
        self.stop_btn.pack(side="left", padx=6)
        ttk.Button(bar, text="Clear screen", command=self.clear).pack(side="left")
        ttk.Button(bar, text="Open log folder", command=self.open_logs).pack(side="left", padx=6)

        ttk.Checkbutton(bar, text="Dark mode", variable=self.dark,
                        command=self.toggle_theme).pack(side="right")

        panel = ttk.Frame(root)
        panel.grid(row=4, column=0, columnspan=3, sticky="nsew", padx=8)
        self.output = tk.Text(panel, wrap="word", state="disabled",
                              borderwidth=0, highlightthickness=1)
        # Recording names are clickable links
        self.output.tag_config("link", underline=True)
        self.output.tag_bind("link", "<Enter>", lambda e: self.output.config(cursor="hand2"))
        self.output.tag_bind("link", "<Leave>", lambda e: self.output.config(cursor=""))
        scroll = ttk.Scrollbar(panel, command=self.output.yview)
        self.output.config(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.output.pack(side="left", fill="both", expand=True)
        ttk.Label(root, textvariable=self.status).grid(
            row=5, column=0, columnspan=3, sticky="w", padx=8, pady=4)

        root.protocol("WM_DELETE_WINDOW", self.close)
        self.apply_theme()
        self.poll()
        self.check_dependencies()

    def check_dependencies(self):
        missing = [pkg for name, pkg in REQUIRED.items()
                   if importlib.util.find_spec(name) is None]
        if missing:
            self.start_btn.config(state="disabled")
            self.status.set("Installing dependencies (needs internet, may take a few minutes)...")
            threading.Thread(target=self.install, args=(missing,), daemon=True).start()

    # Runs in the background thread
    def install(self, packages):
        python = pathlib.Path(sys.executable)
        if python.name.lower() == "pythonw.exe":
            python = python.with_name("python.exe")

        def run(*args):
            proc = subprocess.Popen(
                [str(python), "-m", *args], stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            for line in proc.stdout:
                self.events.put(("line", line.rstrip()))
            return proc.wait()

        try:
            if importlib.util.find_spec("pip") is None:
                run("ensurepip", "--upgrade")
            if run("pip", "install", *packages) != 0:
                raise RuntimeError("pip reported an error (details above)")
            # pip may have used the per-user folder, which might be new
            if site.ENABLE_USER_SITE:
                site.addsitedir(site.getusersitepackages())
            importlib.invalidate_caches()
            self.events.put(("done", "Dependencies installed. Press Start."))
        except Exception as e:
            self.events.put(("line", f"ERROR: {e}"))
            self.events.put(("status", "Install failed. Restart the program to try again."))

    def toggle_theme(self):
        self.apply_theme()
        self.save()

    def apply_theme(self):
        dark = self.dark.get()
        bg, field, button, fg, dim, select = THEMES[dark]
        style = ttk.Style(self.root)
        style.theme_use("clam")  # the native Windows theme ignores custom colors
        style.configure(".", background=bg, foreground=fg, fieldbackground=field,
                        bordercolor=button, lightcolor=button, darkcolor=button,
                        troughcolor=field, insertcolor=fg, arrowcolor=fg,
                        selectbackground=select, selectforeground=fg)
        style.configure("TButton", background=button)
        style.configure("TScrollbar", background=button)
        style.configure("TCheckbutton", indicatorbackground=field, indicatorforeground=fg)
        style.map("TButton", background=[("disabled", bg), ("active", select)],
                  foreground=[("disabled", dim)])
        style.map("TCheckbutton", background=[("active", bg)])
        style.map("TEntry", foreground=[("disabled", dim)])
        style.map("TCombobox", foreground=[("disabled", dim)],
                  fieldbackground=[("disabled", bg), ("readonly", field)])
        style.map("TScrollbar", background=[("active", select)])
        self.root.config(bg=bg)
        self.output.config(bg=field, fg=fg, selectbackground=select,
                           highlightbackground=button, highlightcolor=button)
        self.output.tag_config("link", foreground="#6cb6ff" if dark else "#0a58ca")
        # The model drop-down list is a plain Tk listbox, styled separately
        popdown = self.root.tk.call("ttk::combobox::PopdownWindow", self.combo)
        self.root.tk.call(f"{popdown}.f.l", "configure", "-background", field,
                          "-foreground", fg, "-selectbackground", select,
                          "-selectforeground", fg)
        self.dark_title_bar(dark)

    def dark_title_bar(self, dark):
        if sys.platform != "win32":
            return
        import ctypes
        self.root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
        value = ctypes.c_int(dark)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd), 20, ctypes.byref(value), ctypes.sizeof(value))

    def browse(self, var):
        folder = filedialog.askdirectory(initialdir=var.get())
        if folder:
            var.set(folder)

    def save(self):
        data = {"rec": self.rec.get(), "log": self.log.get(), "model": self.model_var.get(),
                "dark": self.dark.get()}
        try:
            SETTINGS.write_text(json.dumps(data), encoding="utf-8")
        except OSError:
            pass

    def set_running(self, running):
        for w in self.inputs:
            w.config(state="disabled" if running else "normal")
        self.combo.config(state="disabled" if running else "readonly")
        self.start_btn.config(state="disabled" if running else "normal")
        self.stop_btn.config(state="normal" if running else "disabled")

    def start(self):
        rec, log_dir = pathlib.Path(self.rec.get()), pathlib.Path(self.log.get())
        if self.log.get() == DEFAULTS["log"]:
            log_dir.mkdir(parents=True, exist_ok=True)
        for name, folder in (("Recordings", rec), ("Log", log_dir)):
            if not folder.is_dir():
                messagebox.showerror("Folder not found", f"{name} folder not found:\n{folder}")
                return
        self.save()
        self.stop.clear()
        self.set_running(True)
        self.worker = threading.Thread(
            target=self.watch, args=(rec, log_dir, self.model_var.get()), daemon=True)
        self.worker.start()

    def halt(self):
        self.stop.set()
        self.stop_btn.config(state="disabled")
        self.status.set("Stopping after the current step...")

    # Runs in the background thread: it only talks to the window through the queue
    def watch(self, rec, log_dir, model_name):
        say = lambda kind, msg: self.events.put((kind, msg))
        try:
            seen = recordings(rec)  # skip calls recorded before Start
            if self.model_name != model_name:
                say("status", "Loading model (first run downloads it)...")
                from faster_whisper import WhisperModel
                self.model = WhisperModel(model_name, device="cpu", compute_type="int8")
                self.model_name = model_name
            say("status", "Watching for new calls")
            while not self.stop.is_set():
                for audio in sorted(recordings(rec) - seen):
                    if self.stop.is_set():
                        break
                    try:
                        mtime = audio.stat().st_mtime
                        if time.time() - mtime < 5:
                            continue  # may still be writing
                        segments, _ = self.model.transcribe(
                            str(audio), vad_filter=False,
                            condition_on_previous_text=False)
                        text = " ".join(s.text.strip() for s in segments)
                        if text:
                            when = time.strftime("%Y-%m-%d %H:%M:%S",
                                                 time.localtime(mtime))
                            line = f"{when} | {audio.stem} | {text}"
                            say("call", (when, audio, text))
                            with log_path(audio, log_dir).open("a", encoding="utf-8") as f:
                                f.write(line + "\n")
                        seen.add(audio)
                    except Exception as e:
                        say("line", f"ERROR {audio.name}: {e}")
                self.stop.wait(5)
        except Exception as e:
            say("line", f"ERROR: {e}")
        say("done", "Stopped")

    def poll(self):
        while not self.events.empty():
            kind, msg = self.events.get()
            if kind == "line":
                self.output.config(state="normal")
                self.output.insert("end", msg + "\n")
                self.output.see("end")
                self.output.config(state="disabled")
            elif kind == "call":
                self.add_call(*msg)
            else:
                self.status.set(msg)
                if kind == "done":
                    self.set_running(False)
        self.root.after(200, self.poll)

    def add_call(self, when, audio, text):
        tag = f"rec{next(self.link_ids)}"
        self.output.tag_bind(tag, "<Button-1>", lambda e, a=audio: self.play(a))
        self.output.config(state="normal")
        self.output.insert("end", f"{when} | ")
        self.output.insert("end", audio.stem, ("link", tag))
        self.output.insert("end", f" | {text}\n")
        self.output.see("end")
        self.output.config(state="disabled")

    def play(self, audio):
        if not audio.is_file():
            messagebox.showwarning("Recording not found",
                                   f"The recording was moved or deleted:\n{audio}")
            return
        try:
            self.open_path(audio)
        except OSError as e:
            messagebox.showerror("Can't play recording", str(e))

    def open_path(self, path):
        # Opens a file or folder with the system's default program
        if sys.platform == "win32":
            os.startfile(path)
        else:
            opener = "open" if sys.platform == "darwin" else "xdg-open"
            subprocess.Popen([opener, str(path)])

    def clear(self):
        self.output.config(state="normal")
        self.output.delete("1.0", "end")
        for tag in self.output.tag_names():
            if tag.startswith("rec"):
                self.output.tag_delete(tag)
        self.output.config(state="disabled")

    def open_logs(self):
        try:
            self.open_path(self.log.get())
        except OSError as e:
            messagebox.showerror("Can't open folder", str(e))

    def close(self):
        self.save()
        self.stop.set()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
