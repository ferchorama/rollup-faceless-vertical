"""A tiny content-addressed cache for the two expensive QC gates.

`qc.py build` shells out to `tsc --noEmit` (~11 s here) and `qc.py overlap` re-renders ~155
stills through headless Chrome (~11 s). Both depend only on files that rarely change between
two runs of the same project, so both results are cached under a hash of exactly those files.

The key covers every input the result depends on:

  * `tsc`   — remotion/src/**, package.json, tsconfig.json
  * `audit` — the above, plus scripts/dom_audit.mjs and the project's film.json

A changed byte anywhere in those trees invalidates the entry, so a stale "PASS" cannot
survive an edit. `--no-cache` forces a real run, and the report says when a result was
cached so a reader is never misled about what was measured.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path


def _digest(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def tree_digest(paths: list[Path]) -> str:
    """sha256 over (relative name, bytes) for every file, sorted so it is stable."""
    h = hashlib.sha256()
    files: list[Path] = []
    for p in paths:
        if p.is_dir():
            files.extend(sorted(x for x in p.rglob("*") if x.is_file()))
        elif p.is_file():
            files.append(p)
    for f in sorted(files, key=lambda x: str(x).lower()):
        h.update(str(f.name).encode("utf-8"))
        h.update(b"\0")
        try:
            h.update(_digest(f).encode("ascii"))
        except OSError:
            h.update(b"unreadable")
    return h.hexdigest()


def remotion_inputs(project: Path) -> list[Path]:
    """The files a type-check or a DOM render actually depends on."""
    root = Path(__file__).resolve().parent.parent / "remotion"
    return [root / "src", root / "package.json", root / "tsconfig.json"]


def audit_inputs(project: Path) -> list[Path]:
    import paths
    return [*remotion_inputs(project), Path(__file__).with_name("dom_audit.mjs"), paths.p(project, "film")]


def key(project: Path, kind: str) -> str:
    files = audit_inputs(project) if kind == "audit" else remotion_inputs(project)
    return tree_digest(files)


class Cache:
    def __init__(self, project: Path, enabled: bool = True):
        import paths
        self.path = paths.checks_dir(project) / ".qc-cache.json"
        self.enabled = enabled
        self.data: dict = {}
        if enabled and self.path.is_file():
            try:
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self.data = {}

    def get(self, kind: str, project: Path) -> dict | None:
        if not self.enabled:
            return None
        entry = (self.data.get(kind) or {})
        if entry.get("key") and entry.get("key") == key(project, kind):
            return entry
        return None

    def put(self, kind: str, project: Path) -> None:
        if not self.enabled:
            return
        self.data[kind] = {"key": key(project, kind),
                           "at": datetime.now().isoformat(timespec="seconds")}
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.data, indent=1) + "\n", encoding="utf-8")
        except OSError:
            pass

    @staticmethod
    def when(entry: dict) -> str:
        return str(entry.get("at") or "earlier")
