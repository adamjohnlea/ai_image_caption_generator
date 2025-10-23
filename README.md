# AI Image Captioner

A minimal Python script that takes an image file path, encodes the image, and uses an OpenAI vision-capable model to describe what's in the image in one or two sentences.

## Features
- Handles local image files (JPG, PNG, GIF, etc.)
- Encodes images as base64 data URLs for multimodal input
- Uses OpenAI's vision models (default: `gpt-4o-mini`)
- Simple CLI usage

## Prerequisites
- Python 3.9+
- OpenAI API key with access to a vision-capable model

## Setup
1. Create and activate a virtual environment (optional but recommended):
   - macOS/Linux:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```
   - Windows (PowerShell):
     ```powershell
     py -m venv .venv
     .venv\Scripts\Activate.ps1
     ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set your OpenAI API key:
   - macOS/Linux:
     ```bash
     export OPENAI_API_KEY=your_api_key_here
     ```
   - Windows (PowerShell):
     ```powershell
     setx OPENAI_API_KEY "your_api_key_here"
     # then restart the terminal or run in-process for current session only:
     $env:OPENAI_API_KEY = "your_api_key_here"
     ```

## Usage
```bash
python caption_image.py /path/to/image.jpg --model gpt-4o-mini --max-tokens 100
```
- `--model` is optional; defaults to `gpt-4o-mini`.
- `--max-tokens` is optional; defaults to 100.

The script prints a concise, 1–2 sentence caption to stdout.

## Notes
- Supported image types depend on your local file and Python's `mimetypes` module.
- If your file type isn't recognized, the script still attempts to send it using the generic `application/octet-stream` MIME type.
- Ensure your API key has sufficient permissions and quota.


## GUI App (Tkinter)
You can run a simple GUI to select or drag-and-drop an image and generate a caption directly in the app.

### Run the GUI
```bash
python gui_captioner.py
```

### Drag-and-drop
- Drag-and-drop is implemented using the `tkinterdnd2` package (included in `requirements.txt`).
- If drag-and-drop does not work on your system, you can still use the "Browse" button to select a file.

### Notes
- You can enter your OpenAI API key directly in the GUI and click "Save". It is stored in a user config file at `~/.ai_image_captioner.json`. If the entry is left empty, the app will fall back to the `OPENAI_API_KEY` environment variable.
- Security note: the stored key is saved in plain text on your machine with restricted file permissions where possible (owner read/write). Consider using environment variables if you prefer not to store the key on disk.
- The GUI reuses the same captioning logic as the CLI and will use the default model `gpt-4o-mini` unless changed.

## Web UI (Flask) — Alternative to Tk DnD
If Tk drag‑and‑drop is troublesome on your system, use the built‑in Web UI for a reliable HTML5 drag‑and‑drop experience in your browser.

### Run the Web UI
```bash
python web_captioner.py
# Open http://127.0.0.1:5000 in your browser
```

### Features
- HTML5 drag‑and‑drop OR Browse to select a file
- Live image preview
- Supports common image types including PNG (and APNG), JPEG/JPG, GIF, BMP, TIFF, and WebP. Files are accepted by extension or if the browser reports an `image/*` MIME type.
- Settings panel: choose model (defaults to the same as CLI/GUI) and max tokens
- In‑browser API key field with Save / Clear. The key is stored locally at `~/.ai_image_captioner.json` and used immediately without server restart.
- Clear, Copy result, loading spinner, and disabled state while processing
- Server status line shows whether an API key is available

### How it works
- Drag and drop an image onto the page (or click Browse) and click "Generate Caption".
- The server reuses the same captioning logic as the CLI.
- API key: The server reads `OPENAI_API_KEY` from your environment. If not set, it will also look for a key saved by the GUI at `~/.ai_image_captioner.json`.

### Troubleshooting
- Ensure your virtual environment is active and Flask is installed via `pip install -r requirements.txt`.
- If you see `OPENAI_API_KEY not set`, set it in your shell before launching the server or save the key via the GUI first.
- Large images are supported but may take longer to upload depending on your network and hardware.

### Troubleshooting drag-and-drop (tkinterdnd2 / tkdnd)
If you see messages like “Drag-and-drop unavailable (tkdnd failed to load)” or errors such as `Unable to load tkdnd library`, `cannot find symbol "tkdnd_Init"`, or `cannot import name 'tix' from 'tkinter'`, your Tk installation cannot load the tkdnd binary bundled with the package you installed or you’re using a Python/Tk version where `tkinter.tix` was removed (Python 3.13+ / Tk 8.7+/9.0+).

Note: The app now attempts a safe compatibility shim for `tkinter.tix` on Python 3.13+/new Tk. If the shim works, DnD will load automatically and the drop zone will state it was "Loaded via tkinter.tix compatibility shim". Even so, the recommended long-term fix is to install the modern fork below.

The app will still work via the Browse button, but to enable DnD try the following:

0) Make sure you are using the intended virtual environment
- Check which interpreter the app is using:
  ```bash
  which python      # macOS/Linux
  # or on Windows PowerShell
  Get-Command python
  ```
- Check where pip will install:
  ```bash
  python -m pip -V
  # Example output: pip X.Y from /path/to/your/project/.venv/lib/python3.X/site-packages/pip (python 3.X)
  ```
- If the paths don’t point at your project’s .venv, activate it and reinstall deps:
  ```bash
  source .venv/bin/activate           # macOS/Linux
  # or
  .venv\Scripts\Activate.ps1         # Windows PowerShell
  python -m pip install -r requirements.txt
  ```

1) Python 3.13+ or Tk >= 8.7 (macOS/Homebrew often here)
- Install the modern fork that doesn’t depend on `tkinter.tix` into the active env:
  ```bash
  python -m pip install -U tkinterdnd2-universal
  ```
  The app auto-detects and prefers this variant on modern Python/Tk.

2) Other environments
- Standard package (works on many platforms):
  ```bash
  python -m pip install -U tkinterdnd2
  ```

3) Ensure you have a modern Tk
- On macOS with Homebrew Python, install matching Tk for your Python version:
  ```bash
  brew install python-tk@3.13  # or the matching version for your Python
  ```
- Or install the latest Python from python.org, which bundles a recent Tk.
- You can check your Tk version from Python:
  ```bash
  python - <<'PY'
  import tkinter as tk
  print('Tk version:', tk.TkVersion)
  print('Tcl version:', tk.TclVersion)
  PY
  ```

4) If DnD still won’t load
- Use the GUI menu Help → Environment Info to copy diagnostics (Python/Tk versions, interpreter path, DnD status).
- The drop zone shows the exact import error reason; follow its suggestion.
- Try reinstalling the indicated package into the active environment, then restart the app.
- As a last resort, uninstall tkinterdnd2 packages and use the Browse button.


## Version control and .gitignore
A project-wide .gitignore has been added to keep noise and sensitive files out of version control. Highlights:

- Python artifacts: __pycache__/, *.pyc, *.pyo
- Build/packaging: build/, dist/, *.egg-info
- Virtual environments: .venv/, venv/, env/
- Caches: .pytest_cache/, .mypy_cache/, .ruff_cache/, .tox/
- IDE/Editor: .idea/, .vscode/, *.iml
- OS files: .DS_Store, Thumbs.db
- Local env files: .env, .env.* (do not commit API keys)
- Image files: common image extensions are ignored to prevent accidental commits of large photos during testing. Remove those lines from .gitignore if you intend to version sample images.

Note: If any of these items were previously committed (for example, .idea/), you may need to untrack them once:

```bash
# Example: stop tracking PyCharm project files already committed
git rm -r --cached .idea
# Commit the removal
git commit -m "Stop tracking IDE files; rely on .gitignore"
```

Security reminder: Never commit your OpenAI API key. The GUI stores your key in a user-level file at `~/.ai_image_captioner.json` (outside the repository) and the CLI reads the key from the `OPENAI_API_KEY` environment variable.
