#!/usr/bin/env python3
"""
Tkinter GUI for AI Image Captioner

Features:
- Select an image via file dialog OR drag-and-drop an image file into the window.
- Generate a concise 1–2 sentence caption using OpenAI's vision models.
- Non-blocking UI: caption generation runs in a background thread.

Requirements:
- Python 3.9+
- openai>=1.0.0,<2
- tkinter (ships with Python)
- Drag-and-drop support via tkinterdnd2 (installed by default in requirements.txt). If not
  available, the app will still work via the "Browse" button.

Usage:
  python gui_captioner.py

Environment:
  OPENAI_API_KEY must be set.
"""
from __future__ import annotations

import os
import json
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Optional
import sys
import platform

# --- Simple local config storage for OpenAI API key ---
_CONFIG_FILENAME = ".ai_image_captioner.json"


def _sanitize_api_key(key: str) -> str:
    """Best-effort cleanup for pasted API keys.

    - Trims whitespace
    - Strips surrounding quotes
    - Removes common invisible characters (ZWSP/ZWNJ/ZWJ/BOM)
    """
    if not key:
        return ""
    k = key.strip()
    # Remove surrounding single/double quotes if present
    if (k.startswith("\"") and k.endswith("\"")) or (k.startswith("'") and k.endswith("'")):
        k = k[1:-1]
    # Remove common zero-width/invisible chars
    for ch in ("\u200b", "\u200c", "\u200d", "\ufeff"):
        k = k.replace(ch, "")
    return k.strip()

def _get_config_path() -> str:
    home = os.path.expanduser("~")
    return os.path.join(home, _CONFIG_FILENAME)

def _load_api_key_from_config() -> Optional[str]:
    path = _get_config_path()
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            key = data.get("openai_api_key")
            if isinstance(key, str):
                return key
    except Exception:
        # Silently ignore load errors; user can re-enter key
        return None
    return None

def _save_api_key_to_config(key: str) -> None:
    path = _get_config_path()
    # Empty key -> remove stored config if present
    if not key:
        try:
            if os.path.exists(path):
                os.remove(path)
        except Exception as e:
            raise e
        return
    data = {"openai_api_key": key}
    # Write atomically where possible
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    # On POSIX, try to restrict permissions (owner read/write)
    try:
        os.chmod(tmp_path, 0o600)
    except Exception:
        pass
    os.replace(tmp_path, path)

# Optional drag-and-drop via tkinterdnd2 (with robust fallbacks)
# On some systems (especially macOS with Apple Silicon), the bundled tkdnd
# binary in tkinterdnd2 may not match the installed Tk, causing runtime load
# errors like: cannot find symbol "tkdnd_Init". We try a few popular forks and
# capture the reason for better guidance.
TkinterDnD = None  # type: ignore
DND_FILES = None  # type: ignore
_DND_AVAILABLE = False
_DND_REASON = ""

def _try_import_tkinterdnd_variants():
    global TkinterDnD, DND_FILES, _DND_AVAILABLE, _DND_REASON

    # Prefer the more up-to-date/forked variants first when running on modern
    # Python/Tk where tkinter.tix is no longer available (Python 3.13+/Tk 8.7+/9.0+).
    try:
        py_major, py_minor = (int(x) for x in tk.TkVersion.__str__().split(".")[:2])  # type: ignore[attr-defined]
    except Exception:
        py_major = py_minor = 0  # not used if detection fails

    prefer_universal = False
    try:
        # If Python >= 3.13 or Tk >= 8.7, default tkinterdnd2 may import tkinter.tix,
        # which was removed; the universal fork drops that import.
        import sys
        prefer_universal = (sys.version_info >= (3, 13)) or (tk.TkVersion >= 8.7)
    except Exception:
        pass

    variants = []
    if prefer_universal:
        variants.extend([
            ("tkinterdnd2_universal", "tkinterdnd2-universal (modern fork)"),
            ("tkinterdnd2_universal2", "tkinterdnd2_universal2"),
            ("tkinterdnd2", "standard tkinterdnd2"),
            ("TkinterDnD2", "TkinterDnD2 (capitalized package name)"),
        ])
    else:
        variants.extend([
            ("tkinterdnd2", "standard tkinterdnd2"),
            ("tkinterdnd2_universal", "tkinterdnd2-universal (modern fork)"),
            ("tkinterdnd2_universal2", "tkinterdnd2_universal2"),
            ("TkinterDnD2", "TkinterDnD2 (capitalized package name)"),
        ])

    errors = []
    tix_issue_detected = False
    for mod_name, desc in variants:
        try:
            mod = __import__(mod_name, fromlist=["*"])
            TkinterDnD = getattr(mod, "TkinterDnD")
            DND_FILES = getattr(mod, "DND_FILES")
            _DND_AVAILABLE = True
            _DND_REASON = ""
            return
        except Exception as e:  # pragma: no cover
            msg = str(e)
            if "cannot import name 'tix'" in msg or "tix" in msg.lower():
                tix_issue_detected = True
            errors.append(f"{mod_name}: {e}")
    _DND_AVAILABLE = False
    if tix_issue_detected:
        # Attempt a compatibility shim: provide a minimal tkinter.tix module so legacy
        # tkinterdnd2 can import on Python 3.13+/Tk 8.7/9.0 where tix was removed.
        try:
            import sys as _sys
            import types as _types
            # Ensure base tkinter is imported so package namespace exists
            import tkinter as _tk
            if "tkinter.tix" not in _sys.modules:
                _sys.modules["tkinter.tix"] = _types.ModuleType("tix")
            # Retry standard tkinterdnd2 import with shim
            mod = __import__("tkinterdnd2", fromlist=["*"])
            TkinterDnD = getattr(mod, "TkinterDnD")
            DND_FILES = getattr(mod, "DND_FILES")
            _DND_AVAILABLE = True
            _DND_REASON = "Loaded via tkinter.tix compatibility shim"
            return
        except Exception as _shim_err:  # pragma: no cover
            _DND_REASON = (
                "tkinterdnd2 import attempted to use tkinter.tix, which is removed in Python 3.13+/Tk 9. "
                "Install the modern fork: pip install -U tkinterdnd2-universal; "
                f"shim attempt failed: {_shim_err}"
            )
    else:
        _DND_REASON = "; ".join(errors) if errors else "Unknown import error"

_try_import_tkinterdnd_variants()

# Reuse captioning logic from CLI module
try:
    from caption_image import caption_image, DEFAULT_MODEL
except Exception:  # pragma: no cover
    caption_image = None  # type: ignore
    DEFAULT_MODEL = "gpt-4o-mini"  # sensible fallback


def _parse_dropped_path(data: str) -> Optional[str]:
    """Parse the first file path from a DnD event data string.

    tkinterdnd2 provides file paths possibly wrapped in braces when they include spaces,
    e.g.: "{C:/My Pics/photo one.jpg}" or multiple paths: "{file 1} {file 2}".
    We return the first path only.
    """
    if not data:
        return None
    data = data.strip()
    # If wrapped in braces, take the first balanced block
    if data.startswith("{"):
        depth = 0
        buf = []
        for ch in data:
            buf.append(ch)
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    break
        path = "".join(buf).strip()
        if path.startswith("{") and path.endswith("}"):
            path = path[1:-1]
        return path
    # Otherwise, split on whitespace and take the first token
    return data.split()[0]


def _collect_env_info() -> str:
    try:
        import tkinter
        tk_ver = getattr(tkinter, 'TkVersion', tk.TkVersion)
        tcl_ver = getattr(tkinter, 'TclVersion', tk.TclVersion)
    except Exception:
        tk_ver = tk.TkVersion
        tcl_ver = tk.TclVersion
    lines = [
        f"Python: {sys.version.splitlines()[0]}",
        f"Executable: {sys.executable}",
        f"Platform: {platform.platform()}",
        f"Tk version: {tk_ver}",
        f"Tcl version: {tcl_ver}",
        f"DnD available: {_DND_AVAILABLE}",
    ]
    if not _DND_AVAILABLE:
        lines.append(f"DnD reason: {_DND_REASON or 'Unknown'}")
    try:
        import tkinter as _tk
        lines.append(f"tkinter module: {_tk.__file__}")
    except Exception:
        pass
    # which tkinterdnd variant loaded
    dnd_variant = None
    try:
        dnd_variant = TkinterDnD.__module__ if TkinterDnD else None
    except Exception:
        dnd_variant = None
    lines.append(f"DnD module: {dnd_variant or 'not loaded'}")
    return "\n".join(lines)


def _show_env_info(parent: tk.Tk) -> None:
    top = tk.Toplevel(parent)
    top.title("Environment Info")
    top.geometry("720x380")
    frm = ttk.Frame(top, padding=10)
    frm.pack(fill=tk.BOTH, expand=True)
    txt = tk.Text(frm, wrap=tk.WORD)
    txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scr = ttk.Scrollbar(frm, orient=tk.VERTICAL, command=txt.yview)
    scr.pack(side=tk.RIGHT, fill=tk.Y)
    txt.configure(yscrollcommand=scr.set)
    info = _collect_env_info()
    txt.insert("1.0", info)
    txt.configure(state=tk.DISABLED)

    def _copy():
        parent.clipboard_clear()
        parent.clipboard_append(info)
        messagebox.showinfo("Copied", "Environment info copied to clipboard.")

    btns = ttk.Frame(top)
    btns.pack(fill=tk.X, pady=(6, 0))
    ttk.Button(btns, text="Copy to Clipboard", command=_copy).pack(side=tk.LEFT)
    ttk.Button(btns, text="Close", command=top.destroy).pack(side=tk.RIGHT)


class CaptionerApp:
    def __init__(self) -> None:
        # Root window (try TkinterDnD.Tk; on failure, fall back to tk.Tk and disable DnD)
        self._dnd_enabled = False
        if _DND_AVAILABLE:
            try:
                self.root = TkinterDnD.Tk()  # type: ignore[call-arg]
                self._dnd_enabled = True
            except Exception:
                # tkdnd library failed to load at runtime; degrade gracefully
                self.root = tk.Tk()
        else:
            self.root = tk.Tk()
        self.root.title("AI Image Captioner")
        self.root.geometry("640x480")

        # Menu bar with Help -> Environment Info
        try:
            menubar = tk.Menu(self.root)
            helpmenu = tk.Menu(menubar, tearoff=0)
            helpmenu.add_command(label="Environment Info", command=lambda: _show_env_info(self.root))
            menubar.add_cascade(label="Help", menu=helpmenu)
            self.root.config(menu=menubar)
        except Exception:
            pass

        # Workaround: sometimes a default root is implicitly created (e.g., by tkinterdnd2)
        # which shows up as an extra empty Tk window. If such a root exists and it's not
        # our main root, withdraw/destroy it to avoid the duplicate window.
        try:  # best-effort cleanup; safe if not present
            default_root = getattr(tk, "_default_root", None)
            if default_root is not None and default_root is not self.root:
                try:
                    default_root.withdraw()
                except Exception:
                    pass
                try:
                    default_root.destroy()
                except Exception:
                    pass
        except Exception:
            pass

        # Main containers
        self.main = ttk.Frame(self.root, padding=12)
        self.main.pack(fill=tk.BOTH, expand=True)

        # Instruction label
        instr = "Drop an image here or click Browse to select a file."
        if not self._dnd_enabled:
            instr += " (Drag-and-drop unavailable; use Browse.)"
        self.label = ttk.Label(self.main, text=instr, wraplength=600, justify=tk.LEFT)
        self.label.pack(anchor=tk.W)

        # Drop area / file selector row
        row = ttk.Frame(self.main)
        row.pack(fill=tk.X, pady=(8, 4))

        # Drop zone
        self.drop_zone = ttk.Label(
            row,
            text="Drop image file here",
            relief=tk.RIDGE,
            padding=20,
            anchor=tk.CENTER,
        )
        self.drop_zone.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        if self._dnd_enabled:
            # Register drop target
            self.drop_zone.drop_target_register(DND_FILES)  # type: ignore[attr-defined]
            self.drop_zone.dnd_bind("<<Drop>>", self._on_drop)
        else:  # make it clear it's not active
            # If imports failed, show combined reason to aid user in fixing.
            reason = _DND_REASON or ("tkinterdnd2 not installed/loaded")
            active_py = os.path.basename(sys.executable) if sys.executable else "python"
            self.drop_zone.configure(
                text=(
                    "Drag-and-drop unavailable (tkdnd failed to load)\n"
                    f"{reason}\n"
                    f"Active interpreter: {sys.executable}\n"
                    "Tip: Ensure tkinterdnd2-universal is installed in this environment:\n"
                    f"  {active_py} -m pip install -U tkinterdnd2-universal\n"
                    "Use Browse to select a file."
                )
            )

        # File path entry + browse
        path_frame = ttk.Frame(self.main)
        path_frame.pack(fill=tk.X, pady=4)

        ttk.Label(path_frame, text="File:").pack(side=tk.LEFT)
        self.path_var = tk.StringVar(master=self.root)
        self.path_entry = ttk.Entry(path_frame, textvariable=self.path_var)
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        ttk.Button(path_frame, text="Browse…", command=self._browse).pack(side=tk.LEFT)

        # OpenAI API key (optional; saved locally)
        api_frame = ttk.Frame(self.main)
        api_frame.pack(fill=tk.X, pady=4)

        ttk.Label(api_frame, text="OpenAI API Key:").pack(side=tk.LEFT)
        # Preload any saved key; if none, fall back to env var for convenience
        self.api_key_var = tk.StringVar(master=self.root, value=_load_api_key_from_config() or os.getenv("OPENAI_API_KEY", ""))
        self.api_entry = ttk.Entry(api_frame, textvariable=self.api_key_var, show="*", width=40)
        self.api_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        self.api_save_btn = ttk.Button(api_frame, text="Save", command=self._save_api_key)
        self.api_save_btn.pack(side=tk.LEFT)

        # Model and actions
        opts = ttk.Frame(self.main)
        opts.pack(fill=tk.X, pady=(8, 4))

        ttk.Label(opts, text="Model:").pack(side=tk.LEFT)
        self.model_var = tk.StringVar(master=self.root, value=DEFAULT_MODEL)
        self.model_entry = ttk.Entry(opts, textvariable=self.model_var, width=24)
        self.model_entry.pack(side=tk.LEFT, padx=(6, 12))
        # Ensure the model field is prepopulated and visible across themes
        if not self.model_var.get():
            self.model_var.set(DEFAULT_MODEL)
        # Explicitly insert text to avoid rare theme/visibility quirks
        try:
            self.model_entry.delete(0, tk.END)
            self.model_entry.insert(0, self.model_var.get())
        except Exception:
            pass

        self.caption_btn = ttk.Button(opts, text="Generate Caption", command=self._start_caption)
        self.caption_btn.pack(side=tk.LEFT)

        # Status
        dnd_msg = ""
        if not self._dnd_enabled:
            if _DND_AVAILABLE:
                dnd_msg = " (Drag-and-drop disabled: tkdnd failed to load)"
            else:
                dnd_msg = " (Drag-and-drop module not installed/loaded)"
        self.status_var = tk.StringVar(master=self.root, value="Ready" + dnd_msg)
        self.status_label = ttk.Label(self.main, textvariable=self.status_var)
        self.status_label.pack(anchor=tk.W, pady=(6, 2))

        # Output
        out_frame = ttk.Frame(self.main)
        out_frame.pack(fill=tk.BOTH, expand=True)

        self.output = tk.Text(out_frame, wrap=tk.WORD, height=10)
        self.output.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scroll = ttk.Scrollbar(out_frame, orient=tk.VERTICAL, command=self.output.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.output.configure(yscrollcommand=scroll.set)

        # Keyboard shortcuts
        self.root.bind("<Return>", lambda e: self._start_caption())
        self.root.bind("<Escape>", lambda e: self.root.quit())

        # Internal state
        self._worker: Optional[threading.Thread] = None

    # UI event handlers
    def _browse(self) -> None:
        filetypes = [
            ("Image files", ".png .jpg .jpeg .gif .bmp .webp .tiff"),
            ("All files", "*"),
        ]
        path = filedialog.askopenfilename(title="Select an image", filetypes=filetypes)
        if path:
            self.path_var.set(path)
            try:
                self.path_entry.configure(state=tk.NORMAL)
                self.path_entry.delete(0, tk.END)
                self.path_entry.insert(0, path)
                self.root.update_idletasks()
            except Exception:
                pass
            self.status_var.set("Selected: " + os.path.basename(path))

    def _on_drop(self, event) -> None:  # type: ignore[no-untyped-def]
        path = _parse_dropped_path(getattr(event, "data", ""))
        if path and os.path.isfile(path):
            self.path_var.set(path)
            try:
                self.path_entry.configure(state=tk.NORMAL)
                self.path_entry.delete(0, tk.END)
                self.path_entry.insert(0, path)
                self.root.update_idletasks()
            except Exception:
                pass
            self.status_var.set("Dropped: " + os.path.basename(path))
        else:
            self.status_var.set("Drop ignored (not a file)")

    def _save_api_key(self) -> None:
        # Ensure UI state is flushed so we read the latest text
        try:
            self.root.update_idletasks()
        except Exception:
            pass
        # Prefer reading directly from the Entry widget; fall back to StringVar
        entry_text = ""
        try:
            entry_text = self.api_entry.get()
        except Exception:
            entry_text = ""
        var_text = ""
        try:
            var_text = self.api_key_var.get()
        except Exception:
            var_text = ""
        raw = (entry_text if entry_text is not None else var_text)
        key = _sanitize_api_key(raw)
        try:
            _save_api_key_to_config(key)
            # Also set/unset the environment variable for this process so current session uses it
            if key:
                os.environ["OPENAI_API_KEY"] = key
                msg = "API key saved to user config."
            else:
                os.environ.pop("OPENAI_API_KEY", None)
                msg = "API key cleared from this device."
            self.status_var.set(msg)
            messagebox.showinfo("API Key", msg)
        except Exception as e:
            messagebox.showerror("Save failed", f"Could not save API key:\n{e}")

    def _start_caption(self) -> None:
        if caption_image is None:
            messagebox.showerror(
                "Missing dependency",
                "Cannot import captioning logic. Ensure caption_image.py is present.",
            )
            return

        path = self.path_var.get().strip()
        if not path:
            messagebox.showwarning("No file selected", "Please choose an image first.")
            return
        if not os.path.isfile(path):
            messagebox.showerror("File not found", f"The file does not exist:\n{path}")
            return

        model = self.model_var.get().strip() or DEFAULT_MODEL

        # Capture simple values on the main thread BEFORE disabling any widgets
        # to avoid edge cases where disabled Tk widgets/vars return empty values.
        api_key_value = _sanitize_api_key(self.api_key_var.get() if hasattr(self, 'api_key_var') else "")
        if not api_key_value:
            # Fallback to stored config, then to environment variable
            api_key_value = _sanitize_api_key(_load_api_key_from_config() or os.getenv("OPENAI_API_KEY", ""))

        # Disable UI while running
        self._set_running(True)
        self.status_var.set("Generating caption…")
        self.output.delete("1.0", tk.END)

        def worker():
            try:
                text = caption_image(image_path=path, model=model, api_key=(api_key_value or None))
            except Exception as e:
                text = f"Error: {e}"
            # Schedule UI update in main thread
            self.root.after(0, self._finish_caption, text)

        self._worker = threading.Thread(target=worker, daemon=True)
        self._worker.start()

    def _finish_caption(self, text: str) -> None:
        self.output.insert(tk.END, text)
        self.output.see(tk.END)
        self.status_var.set("Done" if not text.startswith("Error:") else "Failed")
        self._set_running(False)

    def _set_running(self, running: bool) -> None:
        state = tk.DISABLED if running else tk.NORMAL
        self.caption_btn.configure(state=state)
        self.path_entry.configure(state=state)
        self.model_entry.configure(state=state)
        # API key controls
        if hasattr(self, 'api_entry'):
            self.api_entry.configure(state=state)
        if hasattr(self, 'api_save_btn'):
            self.api_save_btn.configure(state=state)

    def run(self) -> None:
        self.root.mainloop()


def main() -> int:
    app = CaptionerApp()
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
