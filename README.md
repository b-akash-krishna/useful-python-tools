# Useful Python Tools

This repository contains two small Python utilities:

- Password Generator
  - `password_generator.py` — CLI password generator
  - `password_gui.py` — Tkinter GUI that imports `generate_password`
  - `password_gui_flask.py` — optional Flask web UI

- YouTube Video Downloader
  - `YT_Video_Downloader/yt_video_downloader.py` — CLI diagnostic downloader using `pytube`
  - `YT_Video_Downloader/yt_downloader_flask.py` — Flask UI using `yt-dlp` for format selection and downloads
  - `YT_Video_Downloader/templates/` and `YT_Video_Downloader/static/` — web UI templates and assets

Getting started
---------------
- Create and activate a virtual environment (recommended):
  ```powershell
  python -m venv venv
  .\venv\Scripts\Activate.ps1
  pip install -r YT_Video_Downloader/requirements.txt
  pip install -r requirements.txt || true
  ```

- Run the password GUI:
  ```powershell
  python password_gui.py
  ```

- Run the downloader web app:
  ```powershell
  cd YT_Video_Downloader
  python yt_downloader_flask.py
  # open http://127.0.0.1:5000/
  ```

Notes
-----
- The YT downloader uses `yt-dlp` for robustness. Running on the same desktop as the UI is required for the native file picker and "Open file/folder" features.
- This repository is intended as example and personal tools. Do not deploy the web UI to a public server without appropriate security measures.

License
-------
MIT — see LICENSE
