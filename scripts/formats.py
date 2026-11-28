"""The shelf of script formats.

One 13-beat skeleton for every story is the reason two films share their sections. A
format is a *structure*: how many acts, in what order, and what each one has to do. The
format decides the sections; the scenes then hang off it, which is the opposite of
choosing a scene type per sentence.

This module is the machine-readable half. `references/formats.md` is the craft half; if
they drift, `qc.py`'s "format known" gate fails on the name, and `plan.py check` fails on
the section count.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Section:
    role: str          # the id a scene's "role" must carry
    label: str         # what a person calls it
    words: int         # words of script this section earns
    scenes: tuple[str, ...] = field(default=())   # scene types that serve it well
    does: str = ""     # one line: what this section is for


@dataclass(frozen=True)
class Format:
    name: str
    label: str
    when: str
    sections: tuple[Section, ...]

    @property
    def total_words(self) -> int:
        return sum(s.words for s in self.sections)


FORMATS: dict[str, Format] = {
    "anatomy": Format(
        name="anatomy",
        label="What happened, why, what's next",
        when="a single event a viewer needs decoded: a crash, a ruling, a number that moved",
        sections=(
            Section("hook", "The turn", 18, ("hook",), "the fact, with its size"),
            Section("event", "What happened", 36, ("bars", "columns", "counter"), "the move itself, quantified"),
            Section("mechanism", "Why it happened", 44, ("step", "gauge", "stack"), "the cause, one step per line"),
            Section("stake", "Who it hits", 46, ("bars", "quote", "lollipop"), "the people or firms exposed"),
            Section("next", "What to watch", 56, ("closer", "step", "prob"), "the date or level that decides it"),
        ),
    ),
    "thesis": Format(
        name="thesis",
        label="Claim, evidence, counter, verdict",
        when="the story is an argument, and the interesting part is who disagrees",
        sections=(
            Section("hook", "The claim", 20, ("hook",), "one sentence a person could argue with"),
            Section("evidence", "The evidence", 42, ("bars", "counter", "columns"), "the strongest number"),
            Section("counter", "The other side", 40, ("quote", "prob", "lollipop"), "who disagrees, with their number"),
            Section("test", "The test", 44, ("gauge", "step", "prob"), "what would settle it"),
            Section("verdict", "The verdict", 54, ("closer", "counter", "quote"), "what you would do with it"),
        ),
    ),
    "timeline": Format(
        name="timeline",
        label="Then, now, next",
        when="the change only reads as a change against its own history",
        sections=(
            Section("hook", "The contrast", 18, ("hook",), "then versus now in one line"),
            Section("then", "Then", 42, ("counter", "hero", "step"), "the starting level, dated"),
            Section("turning", "The turn", 42, ("step", "bars", "gauge"), "the moment it changed"),
            Section("now", "Now", 42, ("counter", "columns", "lollipop"), "the level today, dated"),
            Section("next", "Next", 56, ("closer", "prob", "step"), "the next date on the same rail"),
        ),
    ),
    "three-numbers": Format(
        name="three-numbers",
        label="Three numbers, one story",
        when="you have three figures that only make sense together",
        sections=(
            Section("hook", "The setup", 22, ("hook",), "the claim the three numbers prove"),
            Section("one", "Number one", 38, ("hero", "counter"), "the context number"),
            Section("two", "Number two", 38, ("hero", "counter"), "the number that surprises"),
            Section("three", "Number three", 38, ("hero", "counter"), "the number that decides"),
            Section("why", "Why they fit", 64, ("stack", "quote", "closer"), "the sentence that joins them"),
        ),
    ),
    "one-chart": Format(
        name="one-chart",
        label="One exhibit, read slowly",
        when="a single chart is genuinely the story and deserves to be read, not flashed",
        sections=(
            Section("hook", "The shape", 18, ("hook",), "what the line does before you name a number"),
            Section("build", "Build it", 60, ("columns", "gauge", "step"), "the axis, the points, the peak"),
            Section("read", "Read it", 60, ("counter", "quote"), "what the shape means, in words"),
            Section("implication", "So what", 60, ("closer", "prob"), "what follows if it continues"),
        ),
    ),
    "q-and-a": Format(
        name="q-and-a",
        label="Questions and answers",
        when="the audience arrives with obvious questions and the film should answer them in order",
        sections=(
            Section("hook", "The question that stops the scroll", 22, ("hook",), "the thing a stranger would ask first"),
            Section("a1", "The short answer", 38, ("counter", "bars"), "one number that answers it"),
            Section("q2", "The follow-up", 28, ("quote", "prob"), "the objection that follows"),
            Section("a2", "The harder answer", 44, ("step", "gauge", "stack"), "the mechanism, briefly"),
            Section("q3", "The question left", 28, ("prob", "lollipop"), "what nobody can answer yet"),
            Section("a3", "What we can say", 40, ("closer", "quote"), "the honest range"),
        ),
    ),
}

DEFAULT = "anatomy"

ROLES = tuple(s.role for f in FORMATS.values() for s in f.sections)


def word_problems() -> list[str]:
    """A format that cannot carry 195-215 words is not usable at this length."""
    out: list[str] = []
    for name, f in FORMATS.items():
        if not 190 <= f.total_words <= 215:
            out.append(f"{name} totals {f.total_words} words (want 190-215 for the 61-81s gate)")
        if len({s.role for s in f.sections}) != len(f.sections):
            out.append(f"{name} has duplicate section roles")
        if f.sections[0].role != "hook":
            out.append(f"{name} does not open on 'hook'; the triple-hook contract needs it")
    return out


def names() -> list[str]:
    return list(FORMATS)


def get(name: str) -> Format | None:
    return FORMATS.get(name)


def roles_of(name: str) -> list[str]:
    f = FORMATS.get(name)
    return [s.role for s in f.sections] if f else []


def describe(name: str) -> str:
    f = FORMATS.get(name)
    if not f:
        return ""
    lines = [f"{f.name} — {f.label}  ({len(f.sections)} sections, ~{f.total_words} words)",
             f"  when: {f.when}", ""]
    for i, s in enumerate(f.sections, 1):
        types = ", ".join(s.scenes)
        lines.append(f"  {i}. {s.role:<12} {s.words:>3}w  {s.label:<22} {s.does}")
        lines.append(f"  {'':<17}good as: {types}")
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print(describe(sys.argv[1]))
    else:
        for n in names():
            f = FORMATS[n]
            print(f"{n:<14} {len(f.sections)} sections  ~{f.total_words}w  {f.label}")
        print("\npython scripts/formats.py <name>  for one")
