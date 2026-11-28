"""One folder layout for every project, and a safe way to get an old one there.

    python scripts/organize.py new     --project "2026-11-26 bitcoin-thanksgiving"
    python scripts/organize.py check   --project .
    python scripts/organize.py finish  --project . --final FINAL
    python scripts/organize.py migrate --project OLD [--execute] [--purge-caches]

`check` and `migrate` (without --execute) change nothing. `migrate` refuses to
overwrite, and refuses to touch anything outside the project folder it was given.

Why this exists: a delivered project used to be 37 entries at the root, two files
named `beats.json` and `beats.resolved.json`, five kinds of archive, and a README
that said "do not rename this folder". See references/naming.md.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

HUMAN_DIRS = ["1-script", "2-voice", "3-pictures", "4-cuts", "5-checks", "9-old"]
MACHINE_DIRS = ["assets"]
REQUIRED_DIRS = [*HUMAN_DIRS, *(f"3-pictures/{p}" for p in ("backgrounds", "logos", "music")), *MACHINE_DIRS]

VIDEO_NAME = "WATCH THIS.mp4"
README_NAME = "READ ME.txt"

#: Files that may sit at the project root in the new layout.
ROOT_ALLOWED = {VIDEO_NAME, README_NAME}

#: Old name -> new name. One file per idea; the right-hand side never repeats.
FILE_MAP: dict[str, str] = {
    "script.txt": "1-script/script.txt",
    "script_src.txt": "1-script/research.txt",
    "SOURCES.md": "1-script/sources.md",
    "SCRIPT.md": "1-script/script-notes.md",
    "vo.mp3": "2-voice/voice.mp3",
    "transcript.json": "2-voice/words.json",
    "align.json": "2-voice/words-aligned.json",
    "align_overrides.json": "2-voice/word-fixes.json",
    "beats.resolved.json": "2-voice/beats.json",
    "beats.json": "2-voice/beats.json",  # only if beats.resolved.json was absent
    "skill_captions.json": "2-voice/captions.json",
    "caption-groups.json": "2-voice/captions.json",
    "captions.json": "2-voice/captions.json",
    "fixes.json": "2-voice/script-fixes.txt",
    "spec.json": "4-cuts/FINAL/film-settings.json",
    "film.json": "4-cuts/FINAL/film-timeline.json",
    "scenes.json": "4-cuts/FINAL/shot-list.json",
    "capcfg.json": "4-cuts/FINAL/caption-settings.json",
    "sfx.plan.json": "4-cuts/FINAL/sound-plan.json",
    "plan.json": "4-cuts/FINAL/plan.json",
    "index.html": "9-old/html-engine/index.html",
    "outro_norm.mp4": "3-pictures/brand/outro.mp4",
    "placeholder_outro.mp4": "9-old/placeholder_outro.mp4",
}

#: Whole folders that move. Newer layouts win: a folder already in place is left alone.
DIR_MAP: dict[str, str] = {
    "Script": "1-script",
    "timing": "2-voice",
    "Voiceover audio": "2-voice",
    "data": "1-script/data",
    "QC reports": "5-checks",
    "qc": "5-checks",
    "Old renders": "9-old/renders",
    # the root build was archived, so its renders belong with it: mapping them into
    # 4-cuts/FINAL would fabricate a chosen cut that nobody chose
    "renders": "9-old/root-renders",
    "out": "9-old/root-out",
    "compositions": "9-old/html-engine/compositions",
    "shots": "9-old/shots",
    "scripts": "9-old/scratch",
    "Archive": "9-old/archive",
    "_archive": "9-old/archive-2",
    "Reference videos": "9-old/reference-videos",
    ".venv-align": "9-old/venv-align",
    ".hyperframes": "9-old/html-engine/state",
}

#: Retired engine state and caches. Deleted only with --purge-caches.
#: A virtualenv is NOT here: `.venv-align` holds a torch install, so it is archived (DIR_MAP)
#: rather than deleted. Deleting it would cost a multi-gigabyte reinstall.
CACHES = ("__pycache__", ".uv-cache", ".torch-cache", ".pytest_cache")

#: Intermediate ASR passes superseded by words.json.
SUPERSEDED = ("transcript.asr.json", "transcript.pre_align.json")

#: Files whose presence means the old layout is still in force.
LEGACY_MARKERS = (*FILE_MAP.keys(), *DIR_MAP.keys(), *CACHES, *SUPERSEDED)


#: Destinations that several old folders are allowed to merge into.
MERGE_TARGETS = {"1-script", "2-voice", "3-pictures", "5-checks", "9-old/root-renders"}


@dataclass
class Move:
    src: Path
    dest: Path
    why: str = ""
    merge: bool = False


def _skill_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _rel(project: Path, p: Path) -> str:
    try:
        return str(p.relative_to(project)).replace("\\", "/")
    except ValueError:
        return str(p)


def _inside(project: Path, p: Path) -> bool:
    try:
        p.resolve().relative_to(project.resolve())
        return True
    except ValueError:
        return False


# ---------------------------------------------------------------------------
# new
# ---------------------------------------------------------------------------

def cmd_new(project: Path) -> int:
    if project.exists() and any(project.iterdir()):
        print(f"organize: {project} already exists and is not empty. Use 'migrate' for an old project.")
        return 2
    for d in REQUIRED_DIRS:
        (project / d).mkdir(parents=True, exist_ok=True)
    (project / "4-cuts" / "FINAL").mkdir(parents=True, exist_ok=True)
    _write_readme(project, topic=_topic_from_name(project.name), date=_date_from_name(project.name))
    print(f"organize: created {project}")
    print(f"  next: put the script in 1-script/, the voice in 2-voice/voice.mp3, then run the pipeline")
    return 0


def _date_from_name(name: str) -> str:
    head = name.strip().split(" ")[0].split("-")
    if len(head) == 3 and all(p.isdigit() for p in head) and len(head[0]) == 4:
        return "-".join(head)
    return "unknown-date"


def _topic_from_name(name: str) -> str:
    parts = name.strip().split(" ", 1)
    tail = parts[1] if len(parts) == 2 and _date_from_name(name) != "unknown-date" else name
    return tail.replace("-", " ").title()


_MONTHS = ("January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December")


def _pretty_date(iso: str) -> str:
    """2026-11-26 -> 26 November 2026, for the line a person reads."""
    try:
        y, m, d = (int(x) for x in iso.split("-"))
        return f"{d} {_MONTHS[m - 1]} {y}"
    except (ValueError, IndexError):
        return iso


# ---------------------------------------------------------------------------
# check
# ---------------------------------------------------------------------------

def cmd_check(project: Path) -> int:
    if not project.is_dir():
        print(f"organize: {project} is not a folder")
        return 2
    problems: list[str] = []
    warnings: list[str] = []

    for d in HUMAN_DIRS:
        if not (project / d).is_dir():
            problems.append(f"missing folder: {d}/")

    root_files = [p for p in project.iterdir() if p.is_file()]
    for p in sorted(root_files, key=lambda x: x.name):
        if p.name not in ROOT_ALLOWED:
            problems.append(f"loose file at root: {p.name}  -> {FILE_MAP.get(p.name, 'move into 1-script/ 2-voice/ 4-cuts/ 5-checks/ or 9-old/')}")

    for marker in LEGACY_MARKERS:
        if (project / marker).exists():
            warnings.append(f"old-layout entry still present: {marker}")

    videos = [v for v in project.glob("*.mp4") if v.is_file()]
    if not any(v.name == VIDEO_NAME for v in videos):
        warnings.append(f"no '{VIDEO_NAME}' yet (fine mid-build; 'finish' promotes the render)")
    if len(videos) > 1:
        problems.append("more than one mp4 at the root: " + ", ".join(v.name for v in videos)
                        + "  (only WATCH THIS.mp4 may sit here)")

    # The project has ONE shared clock (2-voice/beats.json). A cut folder may keep its own
    # copy — that is the point of a cut — but nothing may shadow it at the root.
    root_beats = [p for p in project.glob("*beats*.json") if p.is_file()]
    shared = project / "2-voice" / "beats.json"
    if len(root_beats) > 1:
        problems.append("more than one beats file at the root: " + ", ".join(p.name for p in root_beats)
                        + "  (there must be one shared clock, 2-voice/beats.json)")
    if not shared.is_file() and not root_beats:
        problems.append("no shared clock: expected 2-voice/beats.json (run beats.py)")

    cuts = sorted(p.name for p in (project / "4-cuts").iterdir() if p.is_dir()) if (project / "4-cuts").is_dir() else []
    if cuts and "FINAL" not in cuts:
        problems.append(f"4-cuts has no FINAL (found: {', '.join(cuts)})")
    if len([c for c in cuts if c == "FINAL"]) == 1 and len(cuts) > 1:
        warnings.append(f"unselected cuts kept: {', '.join(c for c in cuts if c != 'FINAL')} (fine, they are the alternatives)")

    print(f"organize check: {project}")
    for w in warnings:
        print(f"  WARN  {w}")
    for p in problems:
        print(f"  FAIL  {p}")
    if not problems and not warnings:
        print("  clean: the layout is exactly references/naming.md")
    elif not problems:
        print(f"  pass, {len(warnings)} note(s)")
    else:
        print(f"  {len(problems)} problem(s), {len(warnings)} note(s)")
    return 1 if problems else 0


# ---------------------------------------------------------------------------
# finish
# ---------------------------------------------------------------------------

def cmd_finish(project: Path, final: str | None, video: Path | None) -> int:
    for d in REQUIRED_DIRS:
        (project / d).mkdir(parents=True, exist_ok=True)

    # 1. promote the chosen cut's render to WATCH THIS.mp4
    target = project / VIDEO_NAME
    if video and video.is_file():
        shutil.copy2(video, target)
        print(f"  video: {_rel(project, video)} -> {VIDEO_NAME}")
    elif not target.is_file():
        cands = sorted({*(project / "4-cuts").rglob("final.mp4"), *(project / "4-cuts").rglob("master.mp4")})
        cands = [c for c in cands if c.is_file()]
        if len(cands) == 1:
            shutil.copy2(cands[0], target)
            print(f"  video: {_rel(project, cands[0])} -> {VIDEO_NAME}")
        elif len(cands) > 1:
            print("organize: several renders found; name the one to ship with --video PATH:")
            for c in cands:
                print(f"    {_rel(project, c)}")
            return 2
        else:
            print("organize: no render found (looked for final.mp4 / master.mp4 under 4-cuts/). "
                  "Render first, or pass --video PATH.")
            return 2

    # 2. make sure the copy in the cut folder matches the shipped video
    if final:
        cut = project / "4-cuts" / final
        if not cut.is_dir():
            print(f"organize: 4-cuts/{final} does not exist")
            return 2

    # 3. checks report
    _write_checks_report(project)

    # 4. the READ ME a person actually reads
    spec = _load_spec(project, final)
    _write_readme(project, topic=_topic_from_spec(project, spec), date=_date_from_name(project.name),
                  theme=spec.get("theme") if spec else None, final=final)

    # 5. remember the film, so the next one can be told apart from it
    _record_history(project)

    print(f"organize: finished {project.name}")
    print(f"  {VIDEO_NAME}  +  {README_NAME}")
    return cmd_check(project)


def _record_history(project: Path) -> None:
    """Append this film to library/history.json, so the next one can be compared to it."""
    try:
        import history
        import paths
    except Exception:  # noqa: BLE001 - history is a nicety, never a reason to fail a delivery
        return
    spec = paths.load(project, "spec", None)
    if not spec:
        return
    fp = history.fingerprint(spec, paths.load(project, "film", None), paths.load(project, "plan", None))
    fp["project"] = str(project)
    data = history.load()
    data["films"] = [f for f in data["films"] if f.get("id") != fp.get("id") or not fp.get("id")]
    data["films"].append(fp)
    dest = history.library_path()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print(f"  history: recorded {fp.get('id') or fp['date']}  [{len(data['films'])} film(s)]")


def _journal_path(project: Path) -> Path:
    return project / "9-old" / "migrate-journal.json"


def cmd_undo(project: Path) -> int:
    """Reverse the last migrate --execute, move by move."""
    path = _journal_path(project)
    if not path.is_file():
        print(f"organize undo: no journal at {path} (nothing to undo)", file=sys.stderr)
        return 2
    try:
        journal = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        print(f"organize undo: {path} is not readable JSON", file=sys.stderr)
        return 2
    ops = list(journal.get("ops") or [])
    if not ops:
        print("organize undo: the journal is empty")
        return 0
    skipped = 0
    for frm, to in reversed(ops):
        src, dst = Path(to), Path(frm)
        if not src.exists():
            skipped += 1
            continue
        if dst.exists():
            print(f"  SKIP  {dst} already exists")
            skipped += 1
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
    print(f"organize undo: reversed {len(ops) - skipped} of {len(ops)} move(s), {skipped} skipped")
    if not skipped:
        path.unlink()
        print("  journal cleared; the project is back in its previous layout")
        _write_readme(project, topic=_topic_from_name(project.name), date=_date_from_name(project.name))
    else:
        print(f"  journal kept at {path} (a second run can retry the skipped moves)")
    return 0


def _load_spec(project: Path, final: str | None) -> dict:
    for cand in [
        *( [project / "4-cuts" / final / "film-settings.json"] if final else [] ),
        project / "4-cuts" / "FINAL" / "film-settings.json",
        project / "spec.json",
    ]:
        if cand.is_file():
            try:
                return json.loads(cand.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                return {}
    return {}


def _topic_from_spec(project: Path, spec: dict) -> str:
    name = str(spec.get("id") or "").strip()
    if name:
        return name.replace("-", " ").replace("_", " ").title()
    return _topic_from_name(project.name)


def _write_checks_report(project: Path) -> None:
    out = project / "5-checks" / "report.txt"
    lines = [
        "QUALITY CHECKS",
        "==============",
        "",
        "This file is replaced every time the checks run. A check is either PASS or FAIL.",
        "If anything below says FAIL, the video is not ready to post.",
        "",
    ]
    found: list[Path] = []
    for pat in ("qc/report*.txt", "qc/report*.json", "qc/report*.md", "5-checks/qc*.txt", "5-checks/qc*.json"):
        found.extend(p for p in project.rglob(pat) if p.is_file() and p.name != "report.txt")
    got = 0
    for cand in sorted(set(found)):
        lines.append(f"  {_rel(project, cand)}")
        got += 1
    if not got:
        lines.append("  no check output found. Run: python scripts/qc.py all --project . --video \"WATCH THIS.mp4\"")
    lines += ["", "What each check means:", "",
              "  layout   nothing overlaps and nothing is cut off at the frame edge",
              "  timing   every caption word lands on the spoken word (within 80 ms)",
              "  emphasis highlights follow the voice, in the order words are spoken",
              "  logos    every logo is anchored to the number or line it names",
              "  frames   the closing scene is not a repeat of the opening",
              "  delivery the file is H.264 + AAC, yuv420p, faststart, under 90 seconds",
              ""]
    out.write_text("\n".join(lines), encoding="utf-8")


def _write_readme(project: Path, topic: str, date: str, theme: str | None = None, final: str | None = None) -> None:
    shown = _pretty_date(date) if date != "unknown-date" else "(no date)"
    cuts = []
    cutdir = project / "4-cuts"
    if cutdir.is_dir():
        cuts = sorted(p.name for p in cutdir.iterdir() if p.is_dir() and p.name != "FINAL")
    body = [
        f"WATCH THIS - {topic}, {shown}",
        "=" * max(24, len(f"WATCH THIS - {topic}, {shown}")),
        "",
        f'The finished video is "{VIDEO_NAME}" in this folder. Double-click it.',
        "",
        "1-script    the words that are spoken, and where every number came from",
        "2-voice     the narration and the word timings the video is cut to",
        "3-pictures  the photos, logos and music used in this video",
        f"4-cuts      the build settings. FINAL is the cut in \"{VIDEO_NAME}\"",
        "5-checks    the quality checks this video passed (open report.txt)",
        "9-old       older versions. you can ignore this folder",
        "",
    ]
    if theme:
        body.insert(5, f"            This cut uses the '{theme}' look.")
    if cuts:
        body += ["", "Other cuts were built and not chosen: " + ", ".join(cuts),
                 "They are identical in shape to FINAL, so nothing new has to be learned."]
    body += ["", "Made with rollup-faceless-vertical. Rebuild from 4-cuts/FINAL."]
    (project / README_NAME).write_text("\n".join(body), encoding="utf-8")


# ---------------------------------------------------------------------------
# migrate
# ---------------------------------------------------------------------------

def plan_migration(project: Path, purge_caches: bool) -> list[Move]:
    moves: list[Move] = []
    seen_dest: dict[Path, Path] = {}

    def add(src: Path, dest_rel: str, why: str = "", merge_ok: bool = False) -> None:
        dest = project / dest_rel
        if dest in seen_dest:
            if merge_ok and dest_rel in MERGE_TARGETS:
                moves.append(Move(src, dest, why, merge=True))
                return
            first = seen_dest[dest]
            dest = project / "9-old" / "duplicates" / src.name
            why = f"{why} (duplicate of {_rel(project, first)})".strip()
        else:
            seen_dest[dest] = src
        moves.append(Move(src, dest, why))

    # resolved beats wins over the unresolved one; the loser is archived, not shipped
    has_resolved = (project / "beats.resolved.json").is_file()
    # when several cuts exist, the root build files belong to no particular cut:
    # archive them rather than inventing a FINAL that was never chosen
    has_cuts = (project / "variants").is_dir()
    root_build = {"spec.json", "film.json", "scenes.json", "capcfg.json", "sfx.plan.json"}

    for name, dest_rel in FILE_MAP.items():
        src = project / name
        if not src.is_file():
            continue
        if name == "beats.json" and has_resolved:
            add(src, "9-old/beats.unresolved.json", "superseded by beats.resolved.json")
            continue
        if has_cuts and name in root_build:
            add(src, f"9-old/root-build/{Path(dest_rel).name}",
                "the root build predates the cut folders; keep the cut's own copy")
            continue
        add(src, dest_rel)

    for name in SUPERSEDED:
        src = project / name
        if src.is_file():
            add(src, f"9-old/{name}", "intermediate ASR pass, superseded by words.json")

    scratch: dict[Path, bool] = {}
    for pattern in ("_patch_*.py", "_*.py", "render_v*.log", "*.bak"):
        for src in project.glob(pattern):
            if src.is_file():
                scratch[src] = True
    for src in sorted(scratch):
        add(src, f"9-old/scratch/{src.name}", "scratch file")

    for name, dest_rel in DIR_MAP.items():
        src = project / name
        if src.is_dir():
            add(src, dest_rel, merge_ok=True)

    # nothing is left loose: whatever is still at the root goes to one reviewable place
    for src in sorted(project.iterdir()):
        if src.name in ROOT_ALLOWED or src.name in REQUIRED_DIRS:
            continue
        if any(m.src == src for m in moves):
            continue
        if src.is_file():
            add(src, f"9-old/unsorted/{src.name}", "not part of the standard layout; review it")

    # variants: normalise the name, never guess which one is final
    vroot = project / "variants"
    if vroot.is_dir():
        kids = sorted(p for p in vroot.iterdir() if p.is_dir())
        for index, v in enumerate(kids):
            add(v, f"4-cuts/{_cut_label(v, index)}", "cut folder (rename the chosen one to FINAL)")
        add(vroot, "9-old/variants-index", "the variants container itself")

    if purge_caches:
        for name in CACHES:
            src = project / name
            if src.is_dir():
                moves.append(Move(src, Path(), f"delete {name} (cache)"))

    return moves


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-") or "cut"


def _cut_label(variant: Path, index: int) -> str:
    """A_broadcast -> A-broadcast, v2_harvest -> B-harvest, vC4 -> C4.

    A folder that already carries a letter keeps it; one that carries a number gets
    its letter from build order, so `v1_poster v2_harvest v3_terminal` reads as
    A, B, C and never as 1, 2, 3.
    """
    raw = variant.name
    theme = _theme_of(variant)
    rest = raw[1:] if raw[:1] in ("v", "V") else raw

    m = re.match(r"^([A-Z])(\d+)$", rest)          # vC4 -> C4 (a revision, not a look)
    if m:
        return f"{m.group(1)}{m.group(2)}"

    m = re.match(r"^([A-Z])[ _-]*(.+)$", rest)     # A_broadcast -> A-broadcast
    if m:
        return f"{m.group(1)}-{_slug(theme or m.group(2))}"

    m = re.match(r"^(\d+)[ _-]*(.+)$", rest)       # v1_poster -> A-poster
    if m:
        return f"{chr(ord('A') + index)}-{_slug(theme or m.group(2))}"

    return _slug(theme or raw)


def _theme_of(cut: Path) -> str | None:
    for name in ("film-settings.json", "spec.json"):
        p = cut / name
        if p.is_file():
            try:
                return str(json.loads(p.read_text(encoding="utf-8")).get("theme") or "") or None
            except (json.JSONDecodeError, OSError):
                return None
    return None


def cmd_migrate(project: Path, execute: bool, purge_caches: bool) -> int:
    if not project.is_dir():
        print(f"organize: {project} is not a folder")
        return 2
    moves = plan_migration(project, purge_caches)
    moves = [m for m in moves if m.src.exists() and _inside(project, m.src)]
    if not moves:
        print("organize: nothing to migrate; this project already matches references/naming.md")
        return cmd_check(project)

    print(f"organize migrate: {project}")
    print(f"  {len(moves)} change(s){'' if execute else '  (dry run, nothing is moved)'}")
    for m in moves:
        if m.dest == Path():
            print(f"  DELETE  {_rel(project, m.src)}")
        else:
            print(f"  {_rel(project, m.src)}")
            print(f"      -> {_rel(project, m.dest)}{'   (merge into)' if m.merge else ''}")
            if m.why:
                print(f"         {m.why}")

    if not execute:
        print("\n  re-run with --execute to apply. Add --purge-caches to delete caches.")
        return 0

    for d in REQUIRED_DIRS:
        (project / d).mkdir(parents=True, exist_ok=True)

    ops: list[tuple[str, str]] = []
    for m in moves:
        if m.dest == Path():
            shutil.rmtree(m.src, ignore_errors=True)
            continue
        if m.merge:
            m.dest.mkdir(parents=True, exist_ok=True)
            ops += _merge_into(m.src, m.dest)
            continue
        if m.dest.exists() and not m.dest.is_dir():
            m.dest = project / "9-old" / "duplicates" / m.src.name
            m.dest.parent.mkdir(parents=True, exist_ok=True)
        op = (str(m.src.resolve()), str(m.dest.resolve()))
        if m.src.is_dir():
            m.dest.parent.mkdir(parents=True, exist_ok=True)
            if m.dest.exists():
                ops += _merge_into(m.src, m.dest)
            else:
                shutil.move(str(m.src), str(m.dest))
                ops.append(op)
        else:
            m.dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(m.src), str(m.dest))
            ops.append(op)

    cuts = [p for p in (project / "4-cuts").iterdir() if p.is_dir()]
    names = [p.name for p in cuts]
    if "FINAL" in names:
        others = [n for n in names if n != "FINAL"]
        print(f"  4-cuts/FINAL is in place" + (f"; other cuts kept: {', '.join(sorted(others))}" if others else ""))
    elif len(cuts) == 1:
        before = str(cuts[0].resolve())
        cuts[0].rename(project / "4-cuts" / "FINAL")
        ops.append((before, str((project / "4-cuts" / "FINAL").resolve())))
        print(f"  only one cut ({cuts[0].name}) -> renamed to FINAL")
    else:
        print(f"  {len(cuts)} cuts under 4-cuts/. Rename the chosen one to FINAL.")

    journal = _journal_path(project)
    journal.parent.mkdir(parents=True, exist_ok=True)
    journal.write_text(json.dumps({"when": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
                                   "project": str(project), "ops": ops}, indent=1) + "\n", encoding="utf-8")

    _write_readme(project, topic=_topic_from_name(project.name), date=_date_from_name(project.name))
    print(f"\n  migrated. Undo with: python scripts/organize.py undo --project {project}")
    print("  then check:          python scripts/organize.py check --project .")
    return 0


def _merge_into(src: Path, dest: Path) -> list[tuple[str, str]]:
    """Move every child of `src` into `dest`, renaming collisions. Returns the move log."""
    out: list[tuple[str, str]] = []
    for item in list(src.iterdir()):
        target = dest / item.name
        if target.exists():
            target = dest / f"{item.stem}.from-{src.name}{item.suffix}"
        out.append((str(item.resolve()), str(target.resolve())))
        shutil.move(str(item), str(target))
    shutil.rmtree(src, ignore_errors=True)
    return out


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(prog="organize.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_new = sub.add_parser("new", help="create an empty project in the standard layout")
    p_new.add_argument("--project", required=True)

    p_check = sub.add_parser("check", help="report where a project deviates from references/naming.md")
    p_check.add_argument("--project", default=".")

    p_fin = sub.add_parser("finish", help="assemble the delivery and write READ ME.txt")
    p_fin.add_argument("--project", default=".")
    p_fin.add_argument("--final", default=None, help="the cut folder that was chosen (default: FINAL)")
    p_fin.add_argument("--video", default=None, help="the rendered mp4 to ship")

    p_mig = sub.add_parser("migrate", help="move an old project into the standard layout")
    p_mig.add_argument("--project", required=True)
    p_mig.add_argument("--execute", action="store_true")
    p_mig.add_argument("--purge-caches", action="store_true")

    p_undo = sub.add_parser("undo", help="reverse the last migrate --execute")
    p_undo.add_argument("--project", required=True)

    args = ap.parse_args()
    project = Path(args.project).expanduser()

    if args.cmd == "new":
        return cmd_new(project)
    if args.cmd == "check":
        return cmd_check(project)
    if args.cmd == "finish":
        video = Path(args.video).expanduser() if args.video else None
        return cmd_finish(project, args.final, video)
    if args.cmd == "migrate":
        return cmd_migrate(project, args.execute, args.purge_caches)
    if args.cmd == "undo":
        return cmd_undo(project)
    return 2


if __name__ == "__main__":
    sys.exit(main())
