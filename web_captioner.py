#!/usr/bin/env python3
"""
Web UI for AI Image Captioner (HTML5 drag-and-drop)

Why: Some environments have trouble loading tkdnd for drag-and-drop in Tkinter.
This lightweight Flask app provides a reliable, cross‑platform drag‑and‑drop
experience in the browser while reusing the same captioning logic.

Usage:
  python web_captioner.py
  # then open http://127.0.0.1:5000 in your browser

API key:
- Preferred: set OPENAI_API_KEY in your environment.
- Fallback: if you previously saved a key via the GUI, it will be read from
  ~/.ai_image_captioner.json automatically.

Dependencies: Flask (added to requirements.txt)
"""
from __future__ import annotations

import os
import json
import tempfile
import base64
import mimetypes
from typing import Optional

from flask import Flask, request, jsonify, Response

# Inline captioning logic so the project no longer depends on the CLI module
try:
    from openai import OpenAI
except Exception:  # pragma: no cover
    OpenAI = None  # type: ignore

DEFAULT_MODEL = "gpt-4o-mini"

CONFIG_FILENAME = ".ai_image_captioner.json"


def _infer_mime_type(path: str) -> str:
    mime, _ = mimetypes.guess_type(path)
    return mime or "application/octet-stream"


def _encode_image_to_data_url(path: str) -> str:
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Image file not found: {path}")
    mime = _infer_mime_type(path)
    with open(path, "rb") as f:
        data = f.read()
    b64 = base64.b64encode(data).decode("utf-8")
    return f"data:{mime};base64,{b64}"


def _build_prompt() -> str:
    return (
        "You are an assistant that writes concise, vivid captions for images. "
        "Describe what is in the image in one or two sentences. Avoid speculative details."
    )


def caption_image(image_path: str, model: str = DEFAULT_MODEL, max_tokens: int = 100, api_key: Optional[str] = None) -> str:
    if OpenAI is None:
        raise RuntimeError("The 'openai' package is required. Install with: pip install openai")
    key = api_key or os.getenv("OPENAI_API_KEY")
    if not key:
        raise EnvironmentError("OPENAI_API_KEY environment variable is not set.")
    data_url = _encode_image_to_data_url(image_path)
    client = OpenAI(api_key=key)
    prompt_text = _build_prompt()
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt_text},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                }
            ],
            temperature=0.4,
            max_tokens=max_tokens,
        )
    except Exception as e:
        raise RuntimeError(f"OpenAI API call failed: {e}") from e
    message = resp.choices[0].message if resp and resp.choices else None
    if not message or not getattr(message, "content", None):
        raise RuntimeError("Empty response from OpenAI API")
    return message.content.strip()


def _get_config_path() -> str:
    return os.path.join(os.path.expanduser("~"), CONFIG_FILENAME)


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
        return None
    return None


def _sanitize_api_key(key: str) -> str:
    """Cleanup for pasted API keys: trim, strip quotes, remove zero‑width chars."""
    if not key:
        return ""
    k = key.strip()
    if (k.startswith('"') and k.endswith('"')) or (k.startswith("'") and k.endswith("'")):
        k = k[1:-1]
    for ch in ("\u200b", "\u200c", "\u200d", "\ufeff"):
        k = k.replace(ch, "")
    return k.strip()


def _save_api_key_to_config(key: str) -> None:
    path = _get_config_path()
    # Empty key means remove stored config
    if not key:
        try:
            if os.path.exists(path):
                os.remove(path)
        except Exception:
            pass
        return
    data = {"openai_api_key": key}
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    try:
        os.chmod(tmp_path, 0o600)
    except Exception:
        pass
    os.replace(tmp_path, path)


def _get_api_key() -> Optional[str]:
    # Prefer environment variable; fallback to saved GUI config if present
    return os.getenv("OPENAI_API_KEY") or _load_api_key_from_config()


ALLOWED_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tiff", ".apng"}


def _allowed_file(filename: str) -> bool:
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_EXTS


app = Flask(__name__)


@app.get("/")
def index() -> Response:
    # Simple HTML/JS page with drag-and-drop and file picker
    api_status = "set" if _get_api_key() else "not set"
    html = """
<!DOCTYPE html>
<html lang=\"en\">
<head>
<meta charset=\"UTF-8\" />
<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
<title>AI Image Captioner (Web)</title>
<style>
  :root {{
    --bg: #0b0c10;
    --panel: #1f2833;
    --text: #c5c6c7;
    --accent: #66fcf1;
    --muted: #45a29e;
    --danger: #ff6b6b;
  }}
  * {{ box-sizing: border-box; }}
  body {{ background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica, Arial, sans-serif; margin: 0; }}
  header {{ padding: 16px 20px; background: #14181f; border-bottom: 1px solid #2b3945; }}
  h1 {{ margin: 0; font-size: 20px; color: var(--accent); }}
  main {{ max-width: 1100px; margin: 24px auto; padding: 0 16px; }}
  .grid {{ display: grid; grid-template-columns: 1.4fr .6fr; gap: 16px; }}
  @media (max-width: 900px) {{ .grid {{ grid-template-columns: 1fr; }} }}
  .panel {{ background: var(--panel); border: 1px solid #2b3945; border-radius: 10px; padding: 16px; box-shadow: 0 2px 10px rgba(0,0,0,0.2); }}
  .dropzone {{ border: 2px dashed var(--muted); border-radius: 12px; padding: 30px; text-align: center; color: var(--text); transition: border-color .2s, background .2s; }}
  .dropzone.drag {{ border-color: var(--accent); background: rgba(102,252,241,0.05); }}
  .dropzone:focus, .dropzone:focus-visible {{ outline: 2px solid var(--accent); outline-offset: 3px; }}
  .btn {{ display: inline-flex; align-items: center; gap: 8px; padding: 10px 14px; border-radius: 8px; border: 1px solid #2b3945; background: #253241; color: var(--text); cursor: pointer; text-decoration: none; }}
  .btn:hover {{ border-color: var(--accent); color: #eafcff; }}
  .btn:focus {{ outline: 2px solid var(--accent); outline-offset: 2px; }}
  .btn[disabled] {{ opacity: .6; cursor: not-allowed; }}
  .status {{ margin-top: 10px; min-height: 1.5em; color: var(--muted); }}
  .error {{ color: var(--danger); }}
  .row {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
  .field {{ display: grid; grid-template-columns: 110px 1fr; gap: 10px; align-items: center; margin-top: 10px; }}
  .field input[type=text], .field input[type=number] {{ width: 100%; padding: 8px 10px; border-radius: 8px; border: 1px solid #2b3945; background: #0f141b; color: var(--text); }}
  .preview {{ margin-top: 12px; max-height: 280px; display: block; border-radius: 8px; border: 1px solid #2b3945; }}
  code, pre {{ background: #0f141b; padding: 2px 6px; border-radius: 6px; border: 1px solid #293646; }}
  footer {{ opacity: .8; margin-top: 24px; font-size: 12px; }}
  .spinner {{ width: 14px; height: 14px; border: 2px solid rgba(255,255,255,.2); border-top-color: var(--accent); border-radius: 50%; animation: spin .8s linear infinite; }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
</style>
</head>
<body>
<header>
  <h1>AI Image Captioner — Web</h1>
</header>
<main>
  <div class=\"grid\"> 
    <section class=\"panel\">
      <h2>Upload or Drag & Drop</h2>
      <div id=\"dz\" class=\"dropzone\" role=\"button\" tabindex=\"0\" aria-label=\"Image drop area. Drag an image here or press Enter to browse.\">
        <p><strong>Drop an image here</strong> or <label class=\"btn\" for=\"file\">Browse…</label></p>
        <input id=\"file\" type=\"file\" accept=\"image/*\" style=\"display:none\" />
        <img id=\"preview\" class=\"preview\" alt=\"Selected image preview\" style=\"display:none\" />
        <div class=\"status\" id=\"status\" aria-live=\"polite\"></div>
      </div>
      <div class=\"panel\" style=\"margin-top:12px\">
        <h3 style=\"margin-top:0\">Settings</h3>
        <div class=\"field\"><label for=\"model\">Model</label><input id=\"model\" type=\"text\" value=\"__DEFAULT_MODEL__\" /></div>
        <div class=\"field\"><label for=\"tokens\">Max tokens</label><input id=\"tokens\" type=\"number\" min=\"10\" max=\"500\" step=\"10\" value=\"100\" /></div>
        <div class=\"row\" style=\"margin-top:10px\">
          <button id=\"go\" class=\"btn\"><span class=\"spinner\" style=\"display:none\" id=\"spin\"></span><span id=\"go-text\">Generate Caption</span></button>
          <button id=\"clear\" class=\"btn\" type=\"button\">Clear</button>
        </div>
      </div>
    </section>
    <section class=\"panel\">
      <h2>Result</h2>
      <div id=\"result\" style=\"white-space: pre-wrap;\"></div>
      <div class=\"row\" style=\"margin-top:10px\">
        <button id=\"copy\" class=\"btn\" type=\"button\">Copy</button>
      </div>
      <div class=\"panel\" style=\"margin-top:12px\">\n        <h3 style=\"margin-top:0\">API Key</h3>\n        <p style=\"margin-top:0\">Status: <code id=\"apiStatus\">__API_STATUS__</code></p>\n        <div class=\"field\"><label for=\"apiKey\">OpenAI API Key</label><input id=\"apiKey\" type=\"password\" placeholder=\"sk-...\" autocomplete=\"off\" /></div>\n        <div class=\"row\" style=\"margin-top:10px\">\n          <button id=\"saveKey\" class=\"btn\" type=\"button\">Save Key</button>\n          <button id=\"clearKey\" class=\"btn\" type=\"button\">Clear Saved Key</button>\n        </div>\n        <p class=\"status\" id=\"keyMsg\"></p>\n        <p style=\"opacity:.8; font-size:12px\">Saved keys are written to <code>~/.ai_image_captioner.json</code> on this machine. They are stored in plain text with owner-only permissions (0600). Prefer environment variables if you do not wish to store a key on disk.</p>\n      </div>\n      <footer>
        <p>Server API key: <code>__API_STATUS__</code>. Tip: set <code>OPENAI_API_KEY</code> before launching the server, or save a key via the desktop GUI to auto‑load.</p>
      </footer>
    </section>
  </div>
</main>
<script>
(function() {{
  const dz = document.getElementById('dz');
  const fileInput = document.getElementById('file');
  const status = document.getElementById('status');
  const preview = document.getElementById('preview');
  const result = document.getElementById('result');
  const go = document.getElementById('go');
  const spin = document.getElementById('spin');
  const goText = document.getElementById('go-text');
  const model = document.getElementById('model');
  const tokens = document.getElementById('tokens');
  const copyBtn = document.getElementById('copy');
  const clearBtn = document.getElementById('clear');
  const apiKeyInput = document.getElementById('apiKey');
  const saveKeyBtn = document.getElementById('saveKey');
  const clearKeyBtn = document.getElementById('clearKey');
  const keyMsg = document.getElementById('keyMsg');
  const apiStatus = document.getElementById('apiStatus');
  let currentFile = null;

  function setStatus(msg, isError=false) {{
    status.textContent = msg || '';
    status.className = 'status' + (isError ? ' error' : '');
  }}

  function showPreview(file) {{
    if (!file) {{ preview.style.display = 'none'; preview.src = ''; return; }}
    const reader = new FileReader();
    reader.onload = () => {{ preview.src = reader.result; preview.style.display = 'block'; }};
    reader.readAsDataURL(file);
  }}

  function setBusy(busy) {{
    go.disabled = !!busy; spin.style.display = busy ? 'inline-block' : 'none'; goText.textContent = busy ? 'Working…' : 'Generate Caption';
  }}

  ;['dragenter','dragover'].forEach(evt => dz.addEventListener(evt, e => {{ e.preventDefault(); e.stopPropagation(); dz.classList.add('drag'); if (e.dataTransfer) e.dataTransfer.dropEffect = 'copy'; }}));
  ;['dragleave','drop'].forEach(evt => dz.addEventListener(evt, e => {{ e.preventDefault(); e.stopPropagation(); dz.classList.remove('drag'); }}));
  dz.addEventListener('click', e => {{ if (e.target === dz) fileInput.click(); }});
  dz.addEventListener('keydown', e => {{ if (e.key === 'Enter' || e.key === ' ') {{ e.preventDefault(); fileInput.click(); }} }});
  dz.addEventListener('drop', e => {{
    const files = e.dataTransfer.files;
    if (files && files[0]) {{ currentFile = files[0]; fileInput.files = files; showPreview(currentFile); setStatus('Selected: ' + currentFile.name); result.textContent=''; }}
  });
  fileInput.addEventListener('change', e => {{
    const files = fileInput.files;
    if (files && files[0]) {{ currentFile = files[0]; showPreview(currentFile); setStatus('Selected: ' + currentFile.name); result.textContent=''; }}
  });

  go.addEventListener('click', async () => {{
    if (!currentFile) {{ setStatus('Please choose an image first.', true); return; }}
    setBusy(true); setStatus('Uploading and captioning…'); result.textContent='';
    try {{
      const form = new FormData();
      form.append('file', currentFile);
      form.append('model', model.value || '');
      form.append('max_tokens', tokens.value || '');
      const resp = await fetch('/caption', {{ method: 'POST', body: form }});
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.error || ('HTTP ' + resp.status));
      result.textContent = data.caption;
      setStatus('Done.');
    }} catch (err) {{
      setStatus('Error: ' + (err && err.message ? err.message : err), true);
    }} finally {{
      setBusy(false);
    }}
  });

  copyBtn.addEventListener('click', async () => {{
    try {{ await navigator.clipboard.writeText(result.textContent || ''); setStatus('Copied to clipboard.'); }} catch (e) {{ setStatus('Copy failed: ' + e, true); }}
  });

  clearBtn.addEventListener('click', () => {{
    currentFile = null; fileInput.value = ''; preview.src = ''; preview.style.display = 'none'; result.textContent = ''; setStatus('Cleared.');
  });

  async function refreshApiStatus() {{
    try {{
      const resp = await fetch('/api-key/status');
      const data = await resp.json();
      if (resp.ok) {{
        apiStatus.textContent = data.status + (data.source ? ` (${data.source})` : '');
        keyMsg.textContent = '';
      }} else {{
        apiStatus.textContent = 'unknown';
        keyMsg.textContent = data.error || 'Unable to fetch API key status';
      }}
    }} catch (e) {{
      apiStatus.textContent = 'unknown';
      keyMsg.textContent = 'Status check failed: ' + e;
    }}
  }}

  function sanitizeKey(k) {{
    if (!k) return '';
    let s = k.trim();
    if ((s.startsWith('"') && s.endsWith('"')) || (s.startsWith("'") && s.endsWith("'"))) s = s.slice(1, -1);
    s = s.replace(/\u200b|\u200c|\u200d|\ufeff/g, '');
    return s.trim();
  }}

  saveKeyBtn.addEventListener('click', async () => {{
    const clean = sanitizeKey(apiKeyInput.value);
    if (!clean) {{ keyMsg.textContent = 'Please paste a key first.'; return; }}
    try {{
      const resp = await fetch('/api-key', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: JSON.stringify({{ key: clean }}) }});
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.error || ('HTTP ' + resp.status));
      keyMsg.textContent = 'API key saved.';
      apiKeyInput.value = '';
      await refreshApiStatus();
    }} catch (e) {{
      keyMsg.textContent = 'Save failed: ' + e;
    }}
  }});

  clearKeyBtn.addEventListener('click', async () => {{
    try {{
      const resp = await fetch('/api-key', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: JSON.stringify({{ clear: true }}) }});
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.error || ('HTTP ' + resp.status));
      keyMsg.textContent = 'Saved key cleared.';
      await refreshApiStatus();
    }} catch (e) {{
      keyMsg.textContent = 'Clear failed: ' + e;
    }}
  }});

  // Initialize status on load
  refreshApiStatus();
}})();
</script>
</body>
</html>
"""
    # Convert doubled curly braces from template-safe syntax to real CSS/JS braces
    # This fixes an earlier issue where {{ and }} were sent to the browser literally,
    # breaking styles and scripts.
    html = html.replace("{{", "{").replace("}}", "}")
    html = html.replace("__API_STATUS__", api_status).replace("__DEFAULT_MODEL__", DEFAULT_MODEL)
    return Response(html, mimetype="text/html")


@app.get("/api-key/status")
def api_key_status():
    env = os.getenv("OPENAI_API_KEY")
    cfg = _load_api_key_from_config()
    if env:
        return jsonify({"status": "set", "source": "env"})
    if cfg:
        return jsonify({"status": "set", "source": "config"})
    return jsonify({"status": "not set", "source": "none"})


@app.post("/api-key")
def set_api_key():
    try:
        data = request.get_json(force=True, silent=True) or {}
    except Exception:
        data = {}
    # Clear request
    if data.get("clear"):
        _save_api_key_to_config("")
        return jsonify({"ok": True, "cleared": True})
    key = _sanitize_api_key(str(data.get("key", "")))
    if not key:
        return jsonify({"error": "Missing API key"}), 400
    _save_api_key_to_config(key)
    return jsonify({"ok": True})


@app.post("/caption")
def do_caption():
    if "file" not in request.files:
        return jsonify({"error": "No file part in request"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    # Allow by known image extensions OR by reported MIME type starting with image/
    mimetype = getattr(file, "mimetype", "") or ""
    if not (_allowed_file(file.filename) or mimetype.lower().startswith("image/")):
        return jsonify({"error": "Unsupported file type"}), 400

    api_key = _get_api_key()
    if not api_key:
        return jsonify({"error": "OPENAI_API_KEY not set and no saved key found"}), 400

    # Save to a temporary file on disk so we can reuse the same captioning function
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
            file.save(tmp)
            tmp_path = tmp.name
        try:
            # Optional params from client
            model = (request.form.get("model") or "").strip() or DEFAULT_MODEL
            try:
                max_tokens = int(request.form.get("max_tokens", "100"))
            except Exception:
                max_tokens = 100
            caption = caption_image(image_path=tmp_path, api_key=api_key, model=model, max_tokens=max_tokens)
        finally:
            try:
                os.unlink(tmp_path)
            except Exception:
                pass
    except FileNotFoundError as e:
        return jsonify({"error": str(e)}), 400
    except EnvironmentError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Captioning failed: {e}"}), 500

    return jsonify({"caption": caption})


if __name__ == "__main__":
    # Allow host override via environment, default to localhost
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "5000"))
    debug = bool(os.getenv("FLASK_DEBUG", "").strip())
    app.run(host=host, port=port, debug=debug)
