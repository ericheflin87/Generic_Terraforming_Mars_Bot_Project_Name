"""P0/P6: post-game archive + lightweight learning notes (Windows-safe, pathlib).

On phase==end the seat runner calls archive_game_end(). Network pulls are polite
(retries with backoff) and never create/join games. Offline helpers rebuild notes
from already-saved archives without touching the public server.
"""
from __future__ import annotations
import json, time, traceback
from pathlib import Path
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen
from .paths import ARCHIVES_DIR, HOME_ARCHIVES, BOT_ROOT, ensure_dirs

UA = {"User-Agent": "tm-bot/0.2 (private family bot; polite post-game archive)"}


def _http_get_text(url: str, retries: int = 6, timeout: int = 30) -> str:
    delay = 1.5
    last = None
    for attempt in range(retries):
        try:
            req = Request(url, headers=UA)
            with urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", errors="replace")
        except (URLError, HTTPError, TimeoutError, OSError, ConnectionError) as e:
            last = e
            time.sleep(delay)
            delay = min(delay * 1.7, 20)
    raise RuntimeError(f"GET failed after retries: {url}: {last}")


def _http_get_json(url: str, retries: int = 6, timeout: int = 30):
    txt = _http_get_text(url, retries=retries, timeout=timeout)
    return json.loads(txt)


def game_dir(game_id: str) -> Path:
    ensure_dirs()
    safe = "".join(c for c in str(game_id) if c.isalnum() or c in "-_")[:80] or "unknown"
    d = ARCHIVES_DIR / safe
    d.mkdir(parents=True, exist_ok=True)
    return d


def append_decision(game_id: str, seat_name: str, record: dict) -> Path:
    """Append one decision journal line (JSONL). Safe to call every move."""
    d = game_dir(game_id)
    path = d / "decision_journal.jsonl"
    rec = dict(record)
    rec.setdefault("ts", time.strftime("%Y-%m-%dT%H:%M:%S"))
    rec.setdefault("seat", seat_name)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return path


def _mirror(src: Path) -> None:
    """Best-effort copy into TMBOT_HOME/archives for backup."""
    try:
        if HOME_ARCHIVES.resolve() == ARCHIVES_DIR.resolve():
            return
        dest_root = HOME_ARCHIVES / src.name
        dest_root.mkdir(parents=True, exist_ok=True)
        for p in src.iterdir():
            if p.is_file():
                (dest_root / p.name).write_bytes(p.read_bytes())
    except OSError:
        pass


def archive_game_end(client, view: dict, say=print, sleep_s: float = 1.1) -> Path:
    """Download end_game_log + final player view + per-gen logs; write notes stub.

    `client` is a TMClient for this seat. Gentle: sleeps between public requests.
    """
    ensure_dirs()
    g = view.get("game") or {}
    me = view.get("thisPlayer") or {}
    pid = getattr(client, "pid", None) or me.get("id")
    base = getattr(client, "base", "").rstrip("/")
    game_id = g.get("id") or g.get("spectatorId") or (f"g_{pid}" if pid else "unknown")
    # Prefer the text-log game id when present later
    d = game_dir(game_id)
    name = me.get("name") or "seat"
    safe_name = "".join(c for c in name if c.isalnum() or c in "-_")[:40] or "seat"

    # 1) Final player snapshot (already have view; also re-fetch for freshness)
    try:
        final = client.player()
        time.sleep(sleep_s if getattr(client, "public", False) else 0)
    except Exception:
        final = view
    (d / f"final_{safe_name}.json").write_text(json.dumps(final, indent=2), encoding="utf-8")

    # 2) end_game_log text (shared per game — write once)
    log_path = d / "end_game_log.txt"
    if not log_path.exists() and base and pid:
        try:
            txt = _http_get_text(f"{base}/end_game_log?id={pid}")
            log_path.write_text(txt, encoding="utf-8")
            # Prefer server's "This game id was X" if present
            for line in txt.splitlines():
                if "game id was" in line.lower():
                    gid = line.strip().split()[-1]
                    if gid and gid != game_id:
                        new_d = game_dir(gid)
                        if new_d != d:
                            for p in d.iterdir():
                                if p.is_file():
                                    (new_d / p.name).write_bytes(p.read_bytes())
                            d = new_d
                            log_path = d / "end_game_log.txt"
                            if not log_path.exists():
                                log_path.write_text(txt, encoding="utf-8")
                            game_id = gid
                    break
            say(f"[archive {game_id}] saved end_game_log ({len(txt)} bytes)")
        except Exception as e:
            say(f"[archive {game_id}] end_game_log failed: {e}")
            (d / "end_game_log.ERR.txt").write_text(traceback.format_exc(), encoding="utf-8")

    # 3) Per-generation api/game/logs (skip if already present)
    logs_path = d / "logs_by_gen.json"
    max_gen = int((final.get("game") or g).get("generation") or g.get("generation") or 1)
    if not logs_path.exists() and hasattr(client, "logs"):
        by_gen = {}
        for gen in range(1, max_gen + 1):
            try:
                by_gen[str(gen)] = client.logs(generation=gen)
            except Exception as e:
                by_gen[str(gen)] = {"error": str(e)}
            if getattr(client, "public", False):
                time.sleep(sleep_s)
        logs_path.write_text(json.dumps(by_gen), encoding="utf-8")
        say(f"[archive {game_id}] saved logs_by_gen 1..{max_gen}")

    # 4) Meta + scoreboard
    players = final.get("players") or view.get("players") or []
    meta = {
        "game_id": game_id,
        "seat_id": pid,
        "seat_name": name,
        "generation": max_gen,
        "phase": (final.get("game") or g).get("phase"),
        "archived_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "players": [
            {
                "name": p.get("name"),
                "color": p.get("color"),
                "vp": (p.get("victoryPointsBreakdown") or {}).get("total"),
                "tr": p.get("terraformRating"),
                "tableau": len(p.get("tableau") or []),
                "mc_prod": p.get("megaCreditProduction") or p.get("megacreditProduction"),
                "victoryPointsByGeneration": p.get("victoryPointsByGeneration"),
            }
            for p in players
        ],
        "my_vp": (me.get("victoryPointsBreakdown") or {}).get("total"),
    }
    (d / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # 5) Learning-loop notes stub (P6) — fill facts; human/bot analysis later
    notes = d / "NOTES.md"
    if not notes.exists():
        lines = [
            f"# Post-game notes: {game_id}",
            "",
            f"Archived by seat **{name}** ({pid}) at gen {max_gen}.",
            "",
            "## Scoreboard",
            "",
        ]
        for p in meta["players"]:
            lines.append(
                f"- {p['name']} ({p['color']}): VP={p['vp']} TR={p['tr']} "
                f"tableau={p['tableau']} MCp={p['mc_prod']}"
            )
        lines += [
            "",
            "## Auto checklist (fill after reading end_game_log + decision_journal)",
            "",
            "- [ ] Engine: final M€ prod vs Eric target (fat engine midgame)",
            "- [ ] Patent sells: count early/mid sells (should be ~0 if solvent)",
            "- [ ] Play:buy ratio (Eric ~2.3)",
            "- [ ] Milestones claimed / awards funded wisely",
            "- [ ] Late City/Greenery/Air Scrapping cash-out",
            "- [ ] CEO once-per-game used well",
            "",
            "Refresh Eric style offline from archives:",
            "`python -m tmbot.archive --rebuild-notes` then `python -m tmbot.eric_style --rebuild-only`",
            "",
        ]
        notes.write_text("\n".join(lines), encoding="utf-8")

    # Index
    idx_path = ARCHIVES_DIR / "index.json"
    try:
        idx = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else []
    except Exception:
        idx = []
    idx = [x for x in idx if x.get("game_id") != game_id]
    idx.append(meta)
    idx_path.write_text(json.dumps(idx, indent=2), encoding="utf-8")

    _mirror(d)
    say(f"[archive {game_id}] done -> {d}")
    return d


def list_archives():
    ensure_dirs()
    return sorted(p for p in ARCHIVES_DIR.iterdir() if p.is_dir())


def rebuild_notes_from_disk(progress=print):
    """P6 offline: ensure every archive has NOTES.md from its meta/final (no network)."""
    ensure_dirs()
    n = 0
    for d in list_archives():
        meta_p = d / "meta.json"
        notes = d / "NOTES.md"
        if not meta_p.exists():
            continue
        if notes.exists():
            continue
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        lines = [f"# Post-game notes: {meta.get('game_id')}", "", "## Scoreboard", ""]
        for p in meta.get("players") or []:
            lines.append(
                f"- {p.get('name')} ({p.get('color')}): VP={p.get('vp')} TR={p.get('tr')} "
                f"tableau={p.get('tableau')} MCp={p.get('mc_prod')}"
            )
        notes.write_text("\n".join(lines) + "\n", encoding="utf-8")
        n += 1
        progress(f"notes {d.name}")
    return n


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild-notes", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    if args.list:
        for p in list_archives():
            print(p)
    elif args.rebuild_notes:
        print("wrote", rebuild_notes_from_disk(), "notes")
    else:
        ap.print_help()
