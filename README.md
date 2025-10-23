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

### Troubleshooting drag-and-drop (tkinterdnd2 / tkdnd)
- If you see an error like `Unable to load tkdnd library` or `cannot find symbol "tkdnd_Init"`, your system's Tk/Tcl cannot load the tkdnd native library.
- The app now falls back automatically: drag-and-drop is disabled, but you can still use the "Browse" button to select images.
- To enable DnD, ensure `tkinterdnd2` is installed and that your Python/Tk installation can load tkdnd:
  - Try reinstalling/upgrading tkinterdnd2: `pip install -U tkinterdnd2`
  - On macOS, if using python.org builds, ensure you have a recent Tk (8.6+). Homebrew Python + Tk may also help.
  - As an alternative, you can uninstall `tkinterdnd2` and rely solely on the Browse button.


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
