# AI Image Captioner (Web)

A simple browser-based app for generating concise captions for images using OpenAI’s vision-capable models. Runs locally with a lightweight Flask server and an HTML5 drag-and-drop UI — no desktop GUI or CLI required.

## Features
- Drag-and-drop or Browse to select an image
- Live image preview
- Supports common image types, including PNG (and APNG), JPEG/JPG, GIF, BMP, TIFF, and WebP
  - Files are accepted by extension or whenever the browser reports an `image/*` MIME type
- Model and max-tokens controls (default model: `gpt-4o-mini`)
- In-browser API key field with Save / Clear; key is stored at `~/.ai_image_captioner.json` (owner-only permissions where possible)
- Copy caption button, clear/reset, and clear status feedback while processing

## Prerequisites
- Python 3.9+
- An OpenAI API key with access to a vision-capable model

## Setup
1) (Optional) create and activate a virtual environment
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

2) Install dependencies
```bash
pip install -r requirements.txt
```

## Run the Web UI
```bash
python web_captioner.py
# Open http://127.0.0.1:5000 in your browser
```

## API key options
- Recommended: set `OPENAI_API_KEY` in your environment before you start the server.
- Or: paste your key in the API Key panel in the right column and click “Save Key.” The server will immediately begin using the saved key for requests.
- Keys are stored at `~/.ai_image_captioner.json` on this machine in plain text with owner-only permissions where possible (0600). Prefer environment variables if you don’t want a key stored on disk.

## How it works
- Drop or select an image, optionally adjust model/tokens, then click “Generate Caption.”
- The server encodes your image as a data URL and calls OpenAI’s chat completions API with the image and a short captioning prompt.
- The resulting caption is shown in the Result panel. Use “Copy” to copy it to your clipboard.

## Troubleshooting
- If you see `OPENAI_API_KEY not set` in the UI:
  - Set it in your shell before launching, or
  - Paste and Save a key in the API Key panel (no restart needed)
- Large images are supported but upload and processing times vary by system and network.
- Ensure you installed requirements into the correct environment:
  ```bash
  which python          # macOS/Linux
  python -m pip -V      # shows which interpreter pip targets
  ```

## Notes
- The command-line CLI and the desktop Tk GUI have been removed and are no longer included in this repository. Please use the Web UI via `python web_captioner.py` and open http://127.0.0.1:5000 in your browser.

## Version control and .gitignore
A project-wide .gitignore keeps noise and sensitive files out of version control. Highlights:

- Python artifacts: `__pycache__/`, `*.pyc`, etc.
- Build/packaging: `build/`, `dist/`, `*.egg-info`
- Virtual environments: `.venv/`, `venv/`, `env/`
- Caches: `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `.tox/`
- IDE/Editor: `.idea/`, `.vscode/`, `*.iml`
- OS files: `.DS_Store`, `Thumbs.db`
- Local env files: `.env`, `.env.*` (never commit API keys)
- Image files: common image extensions are ignored to avoid committing large test files. Remove those lines from `.gitignore` if you intend to version sample images.

If any of these items were previously committed (e.g., `.idea/`), untrack them once:
```bash
git rm -r --cached .idea
git commit -m "Stop tracking IDE files; rely on .gitignore"
```
