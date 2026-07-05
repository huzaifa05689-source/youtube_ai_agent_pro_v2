# Changelog

All notable changes to YouTube AI Agent Pro are documented here.

## [2.0.0] - 2026-07-05

### Fixed (critical)
- **Default Groq model was pointing at a deprecated model.** Groq
  announced deprecation of `llama-3.3-70b-versatile` and
  `llama-3.1-8b-instant` on 2026-06-17. The app's default (in `config.py`
  and `.env.example`) is now `openai/gpt-oss-120b`, Groq's recommended
  replacement. `core/groq_client.py` also now **auto-detects and falls
  back** to `openai/gpt-oss-20b` at runtime if any configured model
  starts returning a decommission/deprecation error, so future Groq
  model retirements degrade gracefully instead of hard-failing every
  script/SEO/research request.
- `core/utils.safe_filename()` left a trailing underscore when a name
  ended in stripped punctuation (e.g. `"Hello World!"` →
  `"Hello_World_"`). Fixed and covered by a regression check.

### Added
- **AI model selector** in Settings — switch between current Groq models
  without editing `.env` by hand.
- **Auto-update system** (`core/updater.py`): checks GitHub Releases,
  compares semantic versions, downloads the release asset, and swaps it
  into the current install while preserving `.env`, `settings.json`,
  `database/`, `projects/`, `output/`, `videos/`, `images/`, `logs/`, and
  `backups/`. Keeps a timestamped backup for rollback. Wired into the
  Settings page ("Check for Updates") and About page.
- **Light / Dark theme toggle** in Settings, persisted to `settings.json`
  and restored on next launch (`config.Theme.apply_mode`).
- **Startup splash screen** (`ui/splash.py`) shown while the main window
  and its 9 pages are constructed.
- **Session recovery** (`core/session.py`): the Dashboard's topic field
  auto-saves as you type and restores itself if the app didn't close
  cleanly last time.
- **Crash reporting**: unhandled startup exceptions now also write a
  timestamped `logs/crash_*.log` report in addition to the existing
  error dialog.
- **Local backup system** (`core/backup.py`): snapshots the database and
  `projects/` folder into `backups/` on every startup, rotating out
  anything beyond the 10 most recent snapshots.
- `VERSION` file is now embedded into PyInstaller builds so the running
  version is always traceable regardless of what `config.py` said when it
  was compiled.

### Changed
- `requirements.txt` moved from hard `==` pins to floor (`>=`) version
  ranges for actively-maintained packages, and split out `moviepy` /
  `opencv-python` as commented-out "future feature" extras since nothing
  in the current codebase imports them — this removes ~200MB of unused
  native dependencies from the default install.
- `build_exe.py` now passes `--collect-all customtkinter` to PyInstaller,
  a fix for CustomTkinter's theme JSON/asset files sometimes not being
  bundled in frozen builds.
- About page's "Technology Stack" chips updated to match what's actually
  in `requirements.txt`.

### Known limitations (see README "Auto-Update Setup")
- The auto-updater requires you to (1) set `config.GITHUB_OWNER` /
  `config.GITHUB_REPO` to a real repository and (2) publish a onedir
  build zip as a GitHub Release asset. Out of the box, with placeholder
  repo values, the updater correctly reports "not configured" rather than
  silently failing.

## [1.0.0] - Initial release
- Dashboard, YouTube Research, Script Generator, SEO Generator, Assets
  Downloader, Project Manager, Settings, Logs, and About pages.
- Groq-powered script/SEO/research generation, YouTube Data API v3
  research, Pexels HD asset downloads, SQLite project persistence.
