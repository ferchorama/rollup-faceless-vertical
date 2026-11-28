"""Resolve a project file by role, so the folder layout can change without breaking a build.

A project has two possible layouts:

    new (references/naming.md)              old (anything built before it)
    4-cuts/FINAL/film-settings.json         spec.json
    2-voice/beats.json                      beats.resolved.json
    2-voice/words.json                      transcript.json

Scripts ask for a *role* ('spec', 'film', 'beats', ...), never a filename. Reads prefer
the new layout and fall back to the old one — including the case where a project has
been moved into `4-cuts/FINAL/` but its files still carry their old names, which is
what a folder migration leaves behind. Writes land on the file that was read, so nothing
is duplicated and an unmigrated project never grows a half-new tree.

    import paths
    spec = paths.load(project, "spec", {})     # JSON, or a default when absent
    film = paths.p(project, "film")            # the path to read or write
    box  = paths.checks_dir(project)           # 5-checks/ or qc/
"""
from __future__ import annotations

import json
from pathlib import Path

#: role -> new name (with its folder), old name, and any intermediate names.
ROLES: dict[str, dict[str, object]] = {
    "spec":         {"new": "4-cuts/FINAL/film-settings.json", "old": "spec.json"},
    "film":         {"new": "4-cuts/FINAL/film-timeline.json", "old": "film.json"},
    "shots":        {"new": "4-cuts/FINAL/shot-list.json", "old": "scenes.json"},
    "emphasis":     {"new": "4-cuts/FINAL/emphasis.json", "old": "emphasis.json"},
    "caption_cfg":  {"new": "4-cuts/FINAL/caption-settings.json", "old": "capcfg.json"},
    "sound_plan":   {"new": "4-cuts/FINAL/sound-plan.json", "old": "sfx.plan.json"},
    "plan":         {"new": "4-cuts/FINAL/plan.json", "old": "plan.json"},
    "words":        {"new": "2-voice/words.json", "old": "transcript.json"},
    "words_aligned": {"new": "2-voice/words-aligned.json", "old": "align.json"},
    "word_fixes":   {"new": "2-voice/word-fixes.json", "old": "align_overrides.json"},
    "beats":        {"new": "2-voice/beats.json", "old": "beats.resolved.json",
                     "alt": ["beats.json"]},
    "captions":     {"new": "2-voice/captions.json", "old": "skill_captions.json"},
    "fixes":        {"new": "2-voice/script-fixes.txt", "old": "fixes.json"},
    "script":       {"new": "1-script/script.txt", "old": "script.txt"},
    "sources":      {"new": "1-script/sources.md", "old": "SOURCES.md"},
    "voice":        {"new": "2-voice/voice.mp3", "old": "vo.mp3", "alt": ["assets/vo.mp3"]},
    "energy":       {"new": "2-voice/audio-envelope.json", "old": "audio-envelope.json"},
    "music":        {"new": "3-pictures/music/music.mp3", "old": "music.mp3",
                     "alt": ["assets/music.mp3"]},
}

#: Folders that only exist in the new layout.
NEW_MARKERS = ("1-script", "2-voice", "4-cuts", "5-checks")


def is_migrated(project: Path) -> bool:
    """True when this project already uses the numbered layout."""
    return any((project / m).is_dir() for m in NEW_MARKERS)


def _role(role: str) -> dict[str, object]:
    if role not in ROLES:
        raise KeyError(f"paths: unknown role '{role}' (have: {', '.join(sorted(ROLES))})")
    return ROLES[role]


def candidates(project: Path, role: str) -> list[Path]:
    """Every place this role could live, best first."""
    spec = _role(role)
    new_rel, old_rel = str(spec["new"]), str(spec["old"])
    new_base = Path(new_rel).name
    out = [
        project / new_rel,                                    # 4-cuts/FINAL/film-settings.json
        project / "4-cuts" / "FINAL" / new_base,              # inside the chosen cut
        project / old_rel,                                    # the pre-naming project
        project / "4-cuts" / "FINAL" / Path(old_rel).name,    # cut moved, filename not
        project / new_base,                                   # renamed, but no folders
    ]
    for alt in spec.get("alt") or []:
        out.append(project / str(alt))
    seen, uniq = set(), []
    for c in out:
        if c not in seen:
            seen.add(c)
            uniq.append(c)
    return uniq


def find(project: Path, role: str) -> Path | None:
    """The file that exists for this role, preferring the new layout."""
    for cand in candidates(project, role):
        if cand.is_file():
            return cand
    return None


def p(project: Path, role: str) -> Path:
    """Best path for a role: the existing file, else where the next write should land.

    Never raises. A caller doing `load_json(path, default)` keeps working when the file
    is absent, which is how every QC stage reports a missing input.
    """
    found = find(project, role)
    if found:
        return found
    spec = _role(role)
    return project / (str(spec["new"]) if is_migrated(project) else str(spec["old"]))


def out(project: Path, role: str) -> Path:
    """Where to write this role: the file that was read, so a rebuild overwrites it
    instead of creating a second file with the other layout's name."""
    return p(project, role)


def load(project: Path, role: str, default=None):
    """JSON for a role, or `default` when the file is missing or malformed."""
    path = find(project, role)
    if not path:
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default


def checks_dir(project: Path) -> Path:
    """'5-checks' once a project has been migrated, 'qc' before that."""
    return project / ("5-checks" if (project / "5-checks").is_dir() else "qc")


def project_of(path: Path) -> Path:
    """The project root for a file that may sit inside 4-cuts/<cut>/."""
    path = path.resolve()
    for parent in path.parents:
        if any((parent / marker).is_dir() for marker in ("4-cuts", "1-script", "2-voice")):
            return parent
        if (parent / "spec.json").is_file():
            return parent
    return path.parent


def cut_dir(project: Path, cut: str | None = None) -> Path:
    """4-cuts/FINAL (or 4-cuts/<cut>), falling back to the project root for old projects."""
    base = project / "4-cuts"
    if not base.is_dir():
        return project
    if cut:
        return base / cut
    final = base / "FINAL"
    if final.is_dir():
        return final
    cuts = sorted(d for d in base.iterdir() if d.is_dir())
    return cuts[0] if len(cuts) == 1 else base


def public_dir(project: Path) -> Path:
    """The Remotion public dir, which always sits next to film.json."""
    return p(project, "film").parent / "public"


def describe() -> str:
    """One line per role: where it lives now, where it used to."""
    return "\n".join(f"{role:<14} {str(s['new']):<40} (old: {s['old']})" for role, s in ROLES.items())


if __name__ == "__main__":
    print(__doc__)
    print("\nRoles:\n" + describe())
