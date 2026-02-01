import os
import sys
import subprocess
import time
import threading
from pathlib import Path
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    send_from_directory,
    flash,
    jsonify,
)
from werkzeug.utils import secure_filename

# Use yt-dlp for robust format listing and downloads
try:
    import yt_dlp as ytdl
except Exception:
    ytdl = None

app = Flask(__name__)
app.secret_key = "dev-secret-key"

# Restrict downloads to a dedicated folder inside the project
ROOT = Path(__file__).resolve().parent
DOWNLOAD_ROOT = ROOT / "downloads"
DOWNLOAD_ROOT.mkdir(exist_ok=True)

# Simple in-memory job store (id -> status/info)
jobs = {}


def is_safe_subpath(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except Exception:
        return False


def list_dirs(rel_path: str = ""):
    base = (DOWNLOAD_ROOT / rel_path).resolve()
    if not is_safe_subpath(base, DOWNLOAD_ROOT):
        return []
    return [p.name for p in base.iterdir() if p.is_dir()]


@app.route("/")
def index():
    default_dir = str(DOWNLOAD_ROOT)
    return render_template("index.html", default_dir=default_dir)


@app.route("/api/formats", methods=["POST"])
def api_formats():
    data = request.get_json() or {}
    url = data.get("url")
    if not url:
        return jsonify({"error": "Missing url"}), 400
    if ytdl is None:
        return jsonify({"error": "yt-dlp not installed"}), 500

    ydl_opts = {}
    try:
        with ytdl.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            formats = info.get("formats", [])
            out = []
            for f in formats:
                out.append(
                    {
                        "format_id": f.get("format_id"),
                        "ext": f.get("ext"),
                        "resolution": f.get("resolution") or f.get("format_note") or "",
                        "note": f.get("format_note", ""),
                        "vcodec": f.get("vcodec"),
                        "acodec": f.get("acodec"),
                    }
                )
            return jsonify({"formats": out})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/list_dir")
def api_list_dir():
    base = request.args.get("base", "")
    try:
        base_path = (DOWNLOAD_ROOT / base).resolve()
        if not is_safe_subpath(base_path, DOWNLOAD_ROOT):
            return jsonify({"error": "Invalid base path"}), 400
        dirs = [p.name for p in base_path.iterdir() if p.is_dir()]
        files = [p.name for p in base_path.iterdir() if p.is_file()]
        return jsonify({"dirs": dirs, "files": files})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/create_dir", methods=["POST"])
def api_create_dir():
    data = request.get_json() or {}
    base = data.get("base", "")
    name = data.get("name", "")
    if not name:
        return jsonify({"error": "Missing folder name"}), 400
    new_path = (DOWNLOAD_ROOT / base / secure_filename(name)).resolve()
    if not is_safe_subpath(new_path, DOWNLOAD_ROOT):
        return jsonify({"error": "Invalid path"}), 400
    try:
        new_path.mkdir(parents=True, exist_ok=True)
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/browse')
def api_browse():
    """Open a system folder chooser and return the selected path (works when server runs locally)."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        # bring dialog to front on Windows
        try:
            root.attributes('-topmost', True)
        except Exception:
            pass
        selected = filedialog.askdirectory()
        try:
            root.destroy()
        except Exception:
            pass
        if not selected:
            return jsonify({'ok': False, 'path': ''})
        return jsonify({'ok': True, 'path': selected})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


def _progress_hook(d, job_id: str):
    # d contains keys like status, downloaded_bytes, total_bytes, speed, eta, filename
    try:
        status = d.get("status")
        if status == "downloading":
            downloaded = d.get("downloaded_bytes") or 0
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            percent = int(downloaded / total * 100) if total else 0
            jobs[job_id].update(
                {
                    "status": "downloading",
                    "percent": percent,
                    "downloaded": downloaded,
                    "total": total,
                    "speed": d.get("speed"),
                    "eta": d.get("eta"),
                }
            )
        elif status == "finished":
            filename = d.get("filename")
            jobs[job_id].update({"status": "finished", "percent": 100, "filename": Path(filename).name if filename else None})
    except Exception:
        # Safe-guard: don't crash the hook
        pass


def download_job(url: str, fmt: str, outdir: str, job_id: str):
    jobs[job_id] = {"status": "running", "percent": 0}

    # outdir may be an absolute path (if user picked local folder) or a relative name under DOWNLOAD_ROOT
    candidate = Path(outdir) if outdir else DOWNLOAD_ROOT
    if candidate.is_absolute():
        out_dir_path = candidate.resolve()
    else:
        out_dir_path = (DOWNLOAD_ROOT / outdir).resolve()

    # if out_dir_path is inside DOWNLOAD_ROOT or it is an absolute path that exists/creatable, allow it
    try:
        if not (is_safe_subpath(out_dir_path, DOWNLOAD_ROOT) or out_dir_path.exists() or out_dir_path.parent.exists()):
            # attempt to create parent
            out_dir_path.parent.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

    # final check: ensure writability
    try:
        out_dir_path.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        jobs[job_id] = {"status": "error", "error": f"Cannot create output dir: {e}"}
        return

    ydl_opts = {
        "format": fmt or "best",
        "outtmpl": str(out_dir_path / "%(title)s.%(ext)s"),
        "noplaylist": True,
        "progress_hooks": [lambda d: _progress_hook(d, job_id)],
    }
    try:
        with ytdl.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        # find newest file in out_dir_path
        files = [p for p in out_dir_path.iterdir() if p.is_file()]
        if files:
            newest = max(files, key=lambda p: p.stat().st_ctime)
            jobs[job_id].update({"status": "done", "filename": str(newest.name), "path": str(newest)})
        else:
            jobs[job_id].update({"status": "done", "filename": None})
    except Exception as e:
        jobs[job_id].update({"status": "error", "error": str(e)})


@app.route("/download", methods=["POST"])
def download():
    url = request.form.get("url", "").strip()
    fmt = request.form.get("format_id", "")
    outdir = request.form.get("outdir", "").strip() or ""

    if not url:
        flash("Please enter a URL", "error")
        return redirect(url_for("index"))

    # Determine if outdir is an absolute path or a relative folder under DOWNLOAD_ROOT
    is_abs_path = False
    try:
        is_abs_path = Path(outdir).is_absolute() if outdir else False
    except Exception:
        is_abs_path = False
    absolute_flag = request.form.get("absolute", "") in ("1", "on", "true", "True")

    if outdir and (is_abs_path or absolute_flag):
        # use the absolute path as-is (server must have access)
        safe_outdir = outdir
    else:
        # sanitize and keep relative to DOWNLOAD_ROOT
        safe_outdir = secure_filename(outdir) if outdir else ""

    # debug info
    app.logger.debug("Download request: url=%s, outdir=%s, is_abs=%s, safe_outdir=%s", url, outdir, is_abs_path or absolute_flag, safe_outdir)

    job_id = str(int(time.time() * 1000))

    # run in background thread for responsiveness
    thread = threading.Thread(target=download_job, args=(url, fmt, safe_outdir, job_id), daemon=True)
    thread.start()
    return redirect(url_for("job_status", job_id=job_id))


@app.route("/job/<job_id>")
def job_status(job_id):
    info = jobs.get(job_id)
    if not info:
        return render_template("job.html", job_id=job_id, info={"status": "unknown"})
    return render_template("job.html", job_id=job_id, info=info)


@app.route("/job_status/<job_id>")
def job_status_json(job_id):
    info = jobs.get(job_id) or {"status": "unknown"}
    return jsonify(info)


@app.route("/downloads/<path:filename>")
def downloads(filename):
    return send_from_directory(str(DOWNLOAD_ROOT), filename, as_attachment=True)


@app.route('/open_job_file/<job_id>', methods=['POST'])
def open_job_file(job_id):
    info = jobs.get(job_id)
    if not info or not info.get('path'):
        return jsonify({'error': 'Job or file not found'}), 404
    path = Path(info['path'])
    if not path.exists():
        return jsonify({'error': 'File does not exist on disk'}), 404
    try:
        # Open file with associated application
        if os.name == 'nt':
            os.startfile(str(path))
        else:
            import sys, subprocess
            if sys.platform == 'darwin':
                subprocess.run(['open', str(path)])
            else:
                subprocess.run(['xdg-open', str(path)])
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/open_job_folder/<job_id>', methods=['POST'])
def open_job_folder(job_id):
    info = jobs.get(job_id)
    if not info or not info.get('path'):
        return jsonify({'error': 'Job or file not found'}), 404
    path = Path(info['path'])
    if not path.exists():
        return jsonify({'error': 'File does not exist on disk'}), 404
    folder = path.parent
    try:
        # Open folder and (where possible) select file
        if os.name == 'nt':
            # explorer /select,<path>
            subprocess.run(['explorer', f'/select,{str(path)}'])
        else:
            if sys.platform == 'darwin':
                subprocess.run(['open', '-R', str(path)])
            else:
                subprocess.run(['xdg-open', str(folder)])
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/open_file_by_name', methods=['POST'])
def open_file_by_name():
    filename = request.form.get('filename')
    if not filename:
        return jsonify({'error': 'Missing filename'}), 400
    try:
        matches = list(DOWNLOAD_ROOT.rglob(filename))
        if not matches:
            return jsonify({'error': 'File not found in downloads'}), 404
        path = matches[0]
        if not path.exists():
            return jsonify({'error': 'File not found on disk'}), 404
        # open file
        if os.name == 'nt':
            os.startfile(str(path))
        else:
            if sys.platform == 'darwin':
                subprocess.run(['open', str(path)])
            else:
                subprocess.run(['xdg-open', str(path)])
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/open_folder_by_name', methods=['POST'])
def open_folder_by_name():
    filename = request.form.get('filename')
    if not filename:
        return jsonify({'error': 'Missing filename'}), 400
    try:
        matches = list(DOWNLOAD_ROOT.rglob(filename))
        if not matches:
            return jsonify({'error': 'File not found in downloads'}), 404
        path = matches[0]
        folder = path.parent
        if os.name == 'nt':
            subprocess.run(['explorer', f'/select,{str(path)}'])
        else:
            if sys.platform == 'darwin':
                subprocess.run(['open', '-R', str(path)])
            else:
                subprocess.run(['xdg-open', str(folder)])
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)
