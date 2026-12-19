"""The Cube Alpha Client • Python 3.11+ with Tk."""
from __future__ import annotations

import math
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import webbrowser

import alpha_core as core
import mod_profile
from art import BLUE, LILAC, MINT, cube, landscape

BG, PANEL, LINE = "#0e0e19", "#191928", "#32324b"
WHITE, MUTED = "#faf9ff", "#aaaac5"
ACCENTS = {"Alpha": MINT, "Stable": "#ffd091", "Nightly": LILAC, "Local": BLUE}
FONT = {"win32": "Segoe UI", "darwin": "Helvetica Neue"}.get(sys.platform, "DejaVu Sans")
TITLE = "The Cube Alpha Client"


def font(size, bold=False):
    return FONT, -size, "bold" if bold else "normal"


def label(parent, text, size=14, color=WHITE, bold=False):
    return tk.Label(parent, bg=parent["bg"], text=text, fg=color, font=font(size, bold), bd=0)


def button(parent, text, action, bg=None, fg=WHITE):
    return tk.Button(parent, text=text, command=action, font=font(14, True), bd=0,
                     bg=bg or parent["bg"], fg=fg, activebackground="#393854",
                     activeforeground=WHITE, disabledforeground="#777797", cursor="hand2",
                     padx=14, pady=8, relief="flat", highlightthickness=1,
                     highlightbackground=bg or parent["bg"], highlightcolor=LILAC)


def open_folder(folder):
    if sys.platform == "win32":
        os.startfile(folder)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(folder)])


class Client:
    def __init__(self, window, root):
        self.window, self.root = window, root
        root.mkdir(parents=True, exist_ok=True)
        self.local_file = root / "local.txt"
        self.local = Path(self.local_file.read_text(encoding="utf-8")) if self.local_file.is_file() else None
        self.games = core.installed(root)
        self.releases = {}
        self.mode = "Alpha"
        self.queue = Queue()
        self.checking = self.downloading = False
        self.process = None
        self.phase = 0

        window.title(TITLE)
        window.configure(bg=BG)
        window.geometry("960x670")
        window.minsize(835, 635)
        window.protocol("WM_DELETE_WINDOW", self.close)
        shell = tk.Frame(window, bg=BG)
        shell.pack(fill="both", expand=True, padx=30)
        header = tk.Frame(shell, bg=BG, height=76)
        header.pack(fill="x")
        header.pack_propagate(False)
        mark = tk.Canvas(header, bg=BG, width=38, height=42, highlightthickness=0)
        mark.pack(side="left", padx=(0, 10))
        cube(mark, 19, 21, 16, ("#c6ffeb", MINT, "#288f84"))
        label(header, TITLE, 19, bold=True).pack(side="left")
        for title, url in [("GitHub  ↗", core.GITHUB), ("Website  ↗", core.SITE)]:
            button(header, title, lambda target=url: self.browse(target), fg=MUTED).pack(side="right")

        self.hero = tk.Canvas(shell, bg="#181739", height=260, highlightthickness=0)
        self.hero.pack(fill="both", expand=True)
        self.hero.bind("<Configure>", self.draw)
        self.primary = button(self.hero, "", self.primary_action, MINT, BG)
        self.secondary = button(self.hero, "", self.secondary_action, "#363456")
        self.primary.place(x=32, rely=.71, height=45, width=180)
        self.secondary.place(x=224, rely=.71, height=45, width=145)

        row = tk.Frame(shell, bg=BG)
        row.pack(fill="x", pady=(16, 8))
        label(row, "Game version", 17, bold=True).pack(side="left")
        self.refresh = button(row, "Refresh", self.discover, fg=LILAC)
        self.refresh.pack(side="right")
        self.cards = {}
        cards = tk.Frame(shell, bg=BG)
        cards.pack(fill="x")
        for i, key in enumerate(ACCENTS):
            cards.columnconfigure(i, weight=1, uniform="card")
            card = tk.Frame(cards, height=86, cursor="hand2", highlightthickness=1,
                            takefocus=True, highlightcolor=WHITE, bg=PANEL)
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0 if i == len(ACCENTS)-1 else 6))
            heading = label(card, key if key != "Local" else "Local game", 16, bold=True)
            heading.place(x=17, y=17)
            detail = label(card, "", 13, MUTED)
            detail.place(x=17, y=46)
            dot = label(card, "", 17)
            dot.place(relx=1, x=-20, y=15, anchor="ne")
            for widget in (card, heading, detail, dot):
                for event in ("<Button-1>", "<Return>", "<space>"):
                    widget.bind(event, lambda _, key=key: self.select(key))
            self.cards[key] = (card, heading, detail, dot)

        pack = tk.Frame(shell, bg=PANEL, height=80)
        pack.pack(fill="x", pady=(16, 0))
        icon = tk.Canvas(pack, width=46, height=46, bg=PANEL, highlightthickness=0)
        icon.place(x=15, y=17)
        for x, y, color in [(23, 12, MINT), (12, 31, LILAC), (34, 31, BLUE)]:
            icon.create_polygon(x, y-10, x+9, y, x, y+10, x-9, y, fill=color)
        label(pack, "Alpha Pack", 16, bold=True).place(x=78, y=14)
        label(pack, "Two new shapes and the Orbital Drift low-gravity event.", 13, MUTED).place(x=78, y=42)
        self.pack_button = button(pack, "View pack", self.pack_action, "#2a2a43")
        self.pack_button.place(relx=1, x=-18, rely=.5, anchor="e")
        footer = tk.Frame(shell, bg=BG, height=61)
        footer.pack(fill="x")
        footer.pack_propagate(False)
        button(footer, "Game files", self.files, fg=MUTED).pack(side="right")
        self.status = label(footer, "", 13, MUTED)
        self.status.configure(wraplength=620, justify="left")
        self.status.pack(side="left")
        self.render()
        self.discover()
        window.after(60, self.poll)
        window.after(40, self.animate)

    def browse(self, url):
        if not webbrowser.open(url):
            self.status.configure(text=f"Open in a browser  •  {url}")

    def select(self, mode):
        if not self.downloading and not self.process:
            self.mode = mode
            self.render()

    def current(self):
        if self.mode == "Alpha":
            path = mod_profile.entry(self.root)
            return path if path.is_file() else None
        return self.local if self.mode == "Local" else self.games.get(self.mode)

    def draw(self, event=None):
        c = self.hero
        w, h = c.winfo_width(), c.winfo_height()
        if w < 2:
            return
        landscape(c, w, h, self.mode)
        release = self.releases.get(self.mode)
        game = self.current()
        if self.mode == "Alpha":
            title = "Modded edition    /    1.1.1"
            info = "NuttyMod Client   /   Build Mode   /   Ortain"
        elif self.mode == "Local":
            title = "Local installation"
            info = game.name if game else "Choose a trusted game EXE or Python entry point."
        else:
            title = "Stable release" if self.mode == "Stable" else "Experimental nightly"
            if game:
                info = f"{game.parent.name}    /    Installed    /    Windows x64"
            elif release:
                info = f"{release.tag}    /    {release.size / 1024**2:.1f} MB    /    Windows x64"
            else:
                info = "Checking official downloads…" if self.checking else "Release unavailable. Refresh or use Local game."
        c.create_text(33, h*.195, text=title.upper(), anchor="w", font=font(13, True), fill=ACCENTS[self.mode])
        c.create_text(30, h*.36, text="Alpha Client" if self.mode == "Alpha" else "The Cube Beta",
                      anchor="w", font=font(43, True), fill=WHITE)
        c.create_text(33, h*.545, text=info, anchor="w", font=font(14), fill="#cecaee", width=365)

    def animate(self):
        if self.process is not None or not self.window.winfo_viewable():
            self.window.after(500, self.animate)
            return
        self.phase += .05
        self.hero.move("puzzle", 0, .24*math.sin(self.phase))
        self.window.after(40, self.animate)

    def render(self):
        game = self.current()
        release = self.releases.get(self.mode)
        local = self.mode == "Local"
        alpha = self.mode == "Alpha"
        busy = self.downloading or self.process is not None
        self.refresh.configure(state="disabled" if busy or self.checking else "normal")
        for key, (card, heading, detail, dot) in self.cards.items():
            selected = key == self.mode
            accent = ACCENTS[key]
            bg = "#22223a" if selected else PANEL
            card.configure(bg=bg, highlightbackground=accent if selected else LINE)
            for widget in (heading, detail, dot):
                widget.configure(bg=bg)
            dot.configure(text="●" if selected else "○", fg=accent if selected else MUTED)
            if key == "Alpha":
                detail.configure(text="Installed" if mod_profile.entry(self.root).is_file() else "Mods + optimizer")
            elif key == "Local":
                detail.configure(text="Linked game" if self.local else "Use an existing copy")
            elif key in self.games:
                detail.configure(text=f"{self.games[key].parent.name}  •  Ready")
            elif key in self.releases:
                detail.configure(text=self.releases[key].tag)
            else:
                detail.configure(text="Checking…" if self.checking else "Unavailable")

        primary = "Choose game" if local else "Install portable"
        secondary = "Change game" if local else "Release notes"
        if alpha:
            primary, secondary = "Install Alpha", "Mod guide"
        if game:
            primary = "Play game" if sys.platform == "win32" or game.suffix == ".py" else "Open folder"
            if release and core.version(release.tag) > core.version(game.parent.name):
                secondary = "Install newer"
        if busy:
            primary = "Installing…" if self.downloading else "Running…"
        self.primary.configure(text=primary, bg=ACCENTS[self.mode], highlightbackground=ACCENTS[self.mode],
                               state="disabled" if busy or not (alpha or local or game or release) else "normal")
        self.secondary.configure(text=secondary, state="disabled" if busy or (local and not game) else "normal")
        if local and not game:
            self.secondary.place_forget()
        else:
            self.secondary.place(x=224, rely=.71, height=45, width=145)
        action = "View pack"
        if game and not local:
            action = "Remove pack" if self.pack_path().exists() else "Add pack"
        self.pack_button.configure(text=action, state="disabled" if busy else "normal")
        self.draw()

    def discover(self):
        self.checking = True
        self.status.configure(text="Checking the official website and GitHub releases…")
        self.render()
        self.worker("catalog", core.discover)

    def post(self, kind, value=None, error=None):
        """All worker updates use the same message format consumed by poll."""
        self.queue.put((kind, value, error))

    def worker(self, kind, work):
        def run():
            try:
                self.post(kind, work())
            except Exception as exc:
                self.post(kind, error=str(exc))
        threading.Thread(target=run, daemon=True).start()

    def poll(self):
        while True:
            try:
                kind, value, error = self.queue.get_nowait()
            except Empty:
                break
            if kind == "stage":
                self.status.configure(text=value)
                continue
            if kind == "progress":
                self.status.configure(text=f"Downloading from GitHub  •  {value}%" if value < 100
                                      else "Verifying SHA-256 and unpacking…")
                continue
            if kind == "catalog":
                self.checking = False
                if not error:
                    self.releases = value
                if self.downloading or self.process:
                    self.render()
                    continue
                message = ("Portable list unavailable. Installed games still work." if error else
                           "Alpha uses Python   /   Stable and Nightly use Windows x64")
            else:
                self.downloading = False
                self.games = core.installed(self.root)
                message = "Installation failed." if error else "SHA-256 verified  •  Installed in a separate game folder."
                if error:
                    messagebox.showerror("Install failed", error)
            self.status.configure(text=message)
            self.render()
        if self.process is not None:
            code = self.process.poll()
            if code is not None:
                self.process = None
                self.status.configure(text="Game closed." if code == 0 else f"Game exited with code {code}. Check game dependencies.")
                self.render()
        self.window.after(80, self.poll)

    def choose(self):
        path = filedialog.askopenfilename(title="Select a trusted Cube Beta game file",
                                          filetypes=[("The Cube Beta", ("*.exe", "the_cube_beta_summer.py"))])
        if not path:
            return
        game = Path(path).resolve()
        try:
            core.launch_command(game)
            self.local_file.write_text(str(game), encoding="utf-8")
            self.local = game
            self.status.configure(text="Linked local game. Alpha leaves its files unchanged.")
            self.render()
        except (ValueError, OSError) as exc:
            messagebox.showerror("Cannot link game", str(exc))

    def install_alpha(self):
        if not messagebox.askokcancel("Install Alpha in a new folder",
                "Download Cube Beta nightly.3, NuttyMod Client, Build Mode and Ortain from GitHub? "
                "Alpha also installs pygame-ce and Pymunk in a private Python environment.\n\n"
                "This enables CPELoader's unlocked mode, NuttyMod Root and Root Mode only in the "
                "new game copy. Mods run Python code. In-game updates stay blocked. "
                "Other installations and saves are unchanged."):
            return
        self.downloading = True
        self.render()
        self.worker("install", lambda: mod_profile.install(
            self.root, lambda message: self.post("stage", message), allow_unlock=True))

    def start_install(self):
        release = self.releases[self.mode]
        if not messagebox.askokcancel("Install The Cube Beta",
                f"Download {release.tag} from GitHub ({release.size/1024**2:.1f} MB)?\n\n"
                "This is an unsigned Windows x64 build. Alpha checks its SHA-256 before "
                "extracting it into a new folder. Saves from other versions stay separate."):
            return
        self.downloading = True
        self.render()
        self.status.configure(text="Connecting to GitHub…")
        self.worker("install", lambda: core.install(self.root, release,
                    lambda p: self.post("progress", p)))

    def primary_action(self):
        game = self.current()
        if not game:
            if self.mode == "Alpha":
                return self.install_alpha()
            return self.choose() if self.mode == "Local" else self.start_install()
        if sys.platform != "win32" and game.suffix.lower() == ".exe":
            return self.files()
        try:
            self.process = mod_profile.launch(self.root) if self.mode == "Alpha" else core.launch(game)
            self.status.configure(text="The Cube Beta is running.")
            self.render()
        except (OSError, ValueError) as exc:
            messagebox.showerror("Could not launch", str(exc))

    def secondary_action(self):
        if self.mode == "Alpha":
            return messagebox.showinfo("Alpha mod guide",
                "Press Enter at the CPELoader warning.\n\n"
                "B   Build Mode in solo play\n1 / 2 / 3   Block, ball or fixed beam\n"
                "Click to place, R to rotate, Z to undo, Esc to leave.\n\n"
                "F8   NuttyMod HUD, physics and CPE settings\n"
                "Solo optimizer limits particles and solver work for speed.\n"
                "Ortain adds motion trails and a pulse when shapes spawn.\n\n"
                "Alpha Pack is a separate optional add-on.")
        if self.mode == "Local":
            return self.choose()
        game, release = self.current(), self.releases.get(self.mode)
        if game and release and core.version(release.tag) > core.version(game.parent.name):
            return self.start_install()
        tag = game.parent.name if game else release.tag if release else None
        self.browse(core.GITHUB + "/releases" + (f"/tag/{tag}" if tag else ""))

    def pack_path(self):
        return self.current().parent / "addons" / core.PACK.name

    def pack_action(self):
        if not self.current() or self.mode == "Local":
            messagebox.showinfo("Alpha Pack", "Install Alpha or a portable build here to toggle Alpha Pack. "
                                "For a local game, drag alpha_pack.py into the game's Add-on Dock "
                                "and select Reload. The file's folder will open now.")
            return self.files(core.PACK.parent.resolve())
        try:
            enable = not self.pack_path().exists()
            core.set_pack(self.current(), enable)
            self.status.configure(text="Alpha Pack added. Start the game to use it." if enable else "Alpha Pack removed.")
            self.render()
        except (OSError, ValueError) as exc:
            messagebox.showerror("Cannot change Alpha Pack", str(exc))

    def files(self, folder=None):
        try:
            open_folder(folder or (self.current().parent if self.current() else self.root))
        except OSError as exc:
            messagebox.showerror("Cannot open folder", str(exc))

    def close(self):
        if self.downloading:
            messagebox.showinfo(TITLE, "Please wait for the installation to finish.")
        else:
            self.window.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    Client(window, core.data_dir())
    window.mainloop()
