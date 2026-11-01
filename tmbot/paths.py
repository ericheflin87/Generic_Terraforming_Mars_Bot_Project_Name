"""Windows-safe paths for tmbot state and game archives.

Priority for TMBOT_HOME:
  1. env TMBOT_HOME
  2. Windows: %LOCALAPPDATA%\\tmbot
  3. else: ~/.local/share/tmbot

Archives live under <bot_root>/archives/ (portable with the C:\\tm-bot install)
and are also mirrored under TMBOT_HOME/archives when that differs.
"""
from __future__ import annotations
import os
from pathlib import Path

# tmbot/ -> package root (folder containing tmbot/, README.md, data/, ...)
BOT_ROOT = Path(__file__).resolve().parent.parent


def default_home() -> Path:
    env = os.environ.get("TMBOT_HOME")
    if env:
        return Path(env)
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home())
        return Path(base) / "tmbot"
    return Path.home() / ".local" / "share" / "tmbot"


HOME = default_home()
ARCHIVES_DIR = Path(os.environ["TMBOT_ARCHIVES"]) if os.environ.get("TMBOT_ARCHIVES") else BOT_ROOT / "archives"  # bench games go elsewhere
HOME_ARCHIVES = HOME / "archives"


def ensure_dirs() -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    ARCHIVES_DIR.mkdir(parents=True, exist_ok=True)
    try:
        HOME_ARCHIVES.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
