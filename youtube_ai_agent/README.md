# YouTube AI Agent Pro

A premium, native **Windows Desktop Application** (built with Python + CustomTkinter)
that automates the entire early production pipeline for YouTube creators:

- 🔎 **Research** competitor videos and extract winning patterns
- 📝 **Generate** full video scripts with Groq AI (hook, story, facts, CTA)
- 🚀 **Generate** SEO metadata (title, description, keywords, tags, hashtags)
- 🎬 **Download** royalty-free HD images and videos from Pexels
- 📁 **Save** everything as a reusable Project
- ⚡ **Run** the entire pipeline end-to-end with one click

This is a native desktop app — **not** a website, not Flask/Django, not React.
The UI is built entirely with CustomTkinter.

---

## 1. Tech Stack

| Layer            | Technology                          |
|-------------------|--------------------------------------|
| UI Framework       | CustomTkinter 6                     |
| Language           | Python 3.12 - 3.14                  |
| AI Text Generation | Groq API (openai/gpt-oss-120b by default) |
| Research Data      | YouTube Data API v3                  |
| Stock Assets       | Pexels API                           |
| Persistence        | SQLite (projects), .env (API keys), settings.json (preferences) |
| Packaging          | PyInstaller                          |
| Auto-Update        | GitHub Releases                      |

---

## 2. Project Structure

```
youtube_ai_agent/
│
├── main.py                  # Application entry point (splash, session, backup)
├── launcher.py               # Friendly launcher w/ dependency checks
├── build_exe.py               # PyInstaller build script
├── config.py                  # Paths, .env, settings.json, theme tokens
├── requirements.txt
├── README.md
├── CHANGELOG.md
├── .env.example
├── .gitignore
│
├── ui/                         # All CustomTkinter pages & widgets
│   ├── app.py                    # Main window, sidebar navigation
│   ├── splash.py                  # Startup splash screen
│   ├── theme.py                   # Fonts & appearance setup
│   ├── components.py               # Card, SidebarButton, Toast, ProgressCard, etc.
│   ├── dashboard_page.py
│   ├── research_page.py
│   ├── script_page.py
│   ├── seo_page.py
│   ├── assets_page.py
│   ├── projects_page.py
│   ├── settings_page.py            # API keys, AI model, theme, updates
│   ├── logs_page.py
│   └── about_page.py
│
├── core/                        # Business logic / API clients
│   ├── groq_client.py               # Script + SEO + research analysis AI calls
│   ├── youtube_client.py             # YouTube Data API v3 search & stats
│   ├── pexels_client.py               # HD image/video downloading
│   ├── script_generator.py
│   ├── seo_generator.py
│   ├── asset_downloader.py
│   ├── project_manager.py
│   ├── pipeline.py                     # "Run Full Pipeline" orchestration
│   ├── updater.py                       # GitHub Releases auto-update
│   ├── session.py                        # Auto-save / crash recovery
│   ├── backup.py                          # Local backup snapshots
│   ├── logger.py                        # Rotating file + live UI logging
│   └── utils.py                          # Retry decorator, formatting, keywords
│
├── database/
│   └── db.py                    # SQLite project storage
│
├── assets/icons/                # Place your custom .ico / .png icons here
├── logs/                        # Rotating daily log files
├── output/
│   ├── script.txt
│   ├── title.txt
│   ├── description.txt
│   ├── keywords.txt
│   ├── hashtags.txt
│   ├── analysis.txt
│   ├── videos/
│   └── images/
├── videos/                      # Mirror of downloaded HD videos
├── images/                      # Mirror of downloaded HD images
└── projects/                    # Saved project JSON files
```

---

## 3. Setup Instructions (PyCharm or any IDE)

1. **Open the folder** `youtube_ai_agent/` directly in PyCharm — it is a
   complete, self-contained project.

2. **Create a virtual environment** (PyCharm will usually prompt you):
   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

   > On Windows, if `PyAudio` fails to install (needed only for the optional
   > voice input button), run:
   > ```bash
   > pip install pipwin
   > pipwin install pyaudio
   > ```
   > Voice input is optional — everything else works without it.

4. **Install FFmpeg** (required by MoviePy for any video assembly features):
   - Download from https://ffmpeg.org/download.html
   - Add the `bin` folder to your Windows `PATH` environment variable.

5. **Copy the environment template:**
   ```bash
   copy .env.example .env
   ```
   Then either edit `.env` directly, or simply launch the app and enter
   your keys in the **Settings** page — they're saved automatically.

6. **Get your free API keys:**
   - **Groq API Key** → https://console.groq.com/keys
   - **YouTube Data API v3 Key** → https://console.cloud.google.com/apis/library/youtube.googleapis.com
   - **Pexels API Key** → https://www.pexels.com/api/

7. **Run the app:**
   ```bash
   python main.py
   ```
   or, for dependency-checked startup:
   ```bash
   python launcher.py
   ```

---

## 4. Using the App

1. Open **Settings** and paste in your three API keys. Click **Save** on
   each, then **Validate All Connections** to confirm they show
   **Connected**.
2. Go to the **Dashboard**, type (or speak, via the 🎙 button) a video
   topic.
3. Click **Run Full Pipeline** to automatically: research → analyze →
   write a script → generate SEO → download HD assets → save a project.
4. Or use the individual pages (**YouTube Research**, **Script
   Generator**, **SEO Generator**, **Assets Downloader**) for full manual
   control, editing, and re-generation.
5. Everything is written to the `output/` folder as plain text files plus
   downloaded media, ready to drop into your video editor.
6. Save your work permanently via **Project Manager** → reopen anytime.

---

## 5. Building the Windows .exe

With your virtual environment active and all dependencies installed:

```bash
python build_exe.py
```

This runs PyInstaller in **onedir** mode (recommended: faster startup,
easy to inspect files) and produces:

```
dist/YouTube AI Agent Pro/YouTube AI Agent Pro.exe
```

Distribute the entire `dist/YouTube AI Agent Pro/` folder — the `.exe`
depends on the other files PyInstaller places alongside it.

> To bundle a custom icon, place an `.ico` file at
> `assets/icons/app_icon.ico` before running the build script.

---

## 5b. Auto-Update Setup (GitHub Releases)

Auto-updates are implemented in `core/updater.py` and surfaced in
**Settings → Updates** and the **About** page, but they need two things
configured before they'll do anything:

1. Open `config.py` and set:
   ```python
   GITHUB_OWNER = "your-real-github-username"
   GITHUB_REPO = "your-real-repo-name"
   ```
2. Build with `python build_exe.py` (onedir), zip the contents of
   `dist/YouTube AI Agent Pro/`, and attach that zip to a GitHub Release
   whose **tag** is a semantic version, e.g. `v2.1.0`.

With that in place, "Check for Updates" will compare the running
`config.APP_VERSION` against the latest release tag, and "Download &
Install" will download the zip, back up the current install folder into
`backups/pre_update_backup_<version>/`, and swap in the new files —
without touching `.env`, `settings.json`, `database/`, `projects/`,
`output/`, `videos/`, `images/`, `logs/`, or `backups/`. If the owner/repo
are left as placeholders, the app tells you plainly that updates aren't
configured instead of silently failing.

---

## 5c. Appearance & Session Recovery

- **Settings → Appearance** switches between Dark and Light. The choice
  is saved to `settings.json` and applied on the next restart (the app
  will offer to restart immediately).
- The Dashboard's topic field auto-saves what you're typing to
  `database/session.json`. If the app is closed unexpectedly (crash,
  power loss), it's restored automatically the next time you open the
  Dashboard.
- Every startup takes a lightweight backup snapshot of the database and
  `projects/` folder into `backups/`, keeping the 10 most recent.

---

## 6. Logging & Error Handling

- All actions are logged to `logs/app_YYYYMMDD.log` (rotating, 5MB per
  file, 5 backups kept).
- The **Logs** page shows a live-updating tail of the current log file.
- Every API call is wrapped in try/except with automatic retry
  (exponential backoff, 3 attempts) for transient network failures.
- The app never crashes on a missing/invalid API key — it shows a clear
  toast notification and status indicator instead.

---

## 7. Notes on API Quotas

- The **YouTube Data API v3** free tier has a daily quota (10,000 units).
  Each search costs ~100 units, so budget your research calls
  accordingly.
- The **Pexels API** free tier allows 200 requests/hour and 20,000/month.
- **Groq** offers a generous free tier suitable for extensive script/SEO
  generation during development. The default model is
  `openai/gpt-oss-120b` (Groq deprecated `llama-3.3-70b-versatile` on
  2026-06-17); if you've hardcoded a different model that later gets
  retired, `core/groq_client.py` will automatically retry once against
  `openai/gpt-oss-20b` before giving up. You can change the active model
  anytime in **Settings → AI Model**.

---

## 8. License

This project was generated as a custom deliverable. Adapt and license it
as you see fit for your own use.
