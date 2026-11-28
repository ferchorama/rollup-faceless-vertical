# library/ — what persists across films

| File | Written by | What it is |
|---|---|---|
| `history.json` | `scripts/history.py record` | one entry per delivered film: format, theme, scenes, treatments, arrangements, photographs, mean shot length |

`history.json` is what `qc.py` reads to answer "is this film a rerun of the last one?".
It ships empty. Deleting it resets the anti-repeat memory, which is occasionally the right
thing to do (a new series) and never the right thing to do quietly.

Logos and sound effects keep their own manifests next to their files (`logos/`, `assets/sfx/`).
