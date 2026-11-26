# Engagement — earning the first second, then the next thirty

A faceless short competes with a thumb. The craft here comes from two libraries,
both worth reading in full:

- **marketing-skills** — hook formulas, the AI-tell blacklist, ad creative discipline:
  https://github.com/coreyhaines31/marketingskills
- **motion-skills** — short-form retention grammar, caption timing, pacing:
  https://github.com/iart-ai/motion-skills

Neither is a style guide. Both are lists of things that measurably lose viewers.

## The retention contract

| Window | What must be true | Failure |
|---|---|---|
| 0-1 s | frame 0 is the strongest visual and the promise, fully formed | anything still arriving reads as a slow start |
| 1-3 s | the spoken line adds a fact the text does not have | the line repeats the box and wastes the second |
| 3-8 s | the first payoff (the size of the move) | setup with no number |
| 8-50 s | a new visual every 3-5 s, one idea each | a beat that holds longer than its idea |
| 50-70 s | the counter-argument or the forecast, not more of the same | the flat middle |
| last 2-3 s | a closing "what's next" card on the final VO line: new graphic type, new photo (never a copy of the hook; SSIM <= 0.60, qc.py) | a repeat of frame 0, a fade, a title card, a CTA |

The single most common failure in this format is not a weak hook. It is the
**flat middle**: six consecutive bar charts that each say "this went down".

## Hook: one specific fact

From marketing-skills' hook formulas, the ones that survive a market story:

| Shape | Example | Why it works |
|---|---|---|
| Number, then its erasure | "up six and a half percent" / "by Wednesday, almost all of it was gone" | a fact and a reversal in two sentences |
| Question with a date | "does a selloff change the Fed's mind?" / "not yet" | an open loop with a deadline |
| Named actor, hard number | "Nvidia's thirty one percent jump" | specific, verifiable, surprising |
| Forced comparison | "one day of gains, gone in two" | the contrast is the content |

### Hook slop, never write these

- "POV:", "Stop scrolling", "Here's what nobody tells you about X"
- "It's not X, it's Y" — a contrast reveal with no new information
- "No X, no Y, no Z" — a negation list
- a self-answered question: "The result? Devastating."
- stock phrases: "say goodbye to", "X, reimagined", "unlock the power of"
- an em dash, anywhere

Every one of these is a shape that fits any topic, which is exactly why it reads as
generated. A hook earns the second by being **specific to this story**.

## The AI tells, applied to video

marketing-skills lists them for copy; the visual equivalents matter just as much.

| Copy tell | Visual equivalent |
|---|---|
| contrast reveal | a card that says "not a crash, a repricing" |
| negation list | three crossed-out labels in a row |
| trailing pile-on | a headline plus three restating subheads |
| self-answered question | "So what happened? This." |
| stock phrase | "the market that never sleeps" |
| em dash | a decorative rule under every heading |

And the video-specific ones:

- **one effect per beat** — the sound equivalent of broetry;
- **every element fading and sliding up** — the visual equivalent of the same
  sentence shape ten times;
- **three cards in a row** — a KPI grid is not a story;
- **a pulse on everything** — motion with no cause;
- **a hashtag or handle on screen** — the platform already has both.

## Pacing: the numbers

- **A new visual every 3-5 s**, uneven. A metronome of 4 s cuts reads as boredom.
- **One idea per beat.** If a beat needs two sentences to explain, it is two beats.
- **Cut on the fastest frame of a move**, not between two static frames.
- **A landed title is dead still.** The motion moves to the next element.
- **Hold a read line 0.5 s + 0.3 s per word**, minimum. `check` will flag
  `line_unread`; the fix is a shorter line, not a faster read.
- **The payoff lands before the swipe.** In a 60-90 s film that means by about 8 s.

## The loop

Frame 0 is both the thumbnail and the loop target. That means:

- every element is present at full size at t=0, with nothing arriving;
- the last beat of the VO section is the same component, pixel for pixel;
- the final VO line closes the box's sentence ("the rally is gone. Is the Fed next?").

A rewatch counts as fresh watch time, and a clean loop is the cheapest retention you
will ever buy. But a loop that *cuts* to a different frame is worse than no loop: it
reads as a mistake.

## The caption is a retention device, not a transcript

- The active word on a highlighted pill is the visual beat that keeps an eye on the
  text while the chart changes.
- 2-4 words a page. Four is the ceiling; one is fine when the word is the point.
- The page must never end on a comma: the viewer waits for the next word and the
  caption has already left.
- No captions over beat 1. The hook box carries it, and captions there would compete
  with the strongest frame in the film.

## Distribution is not this skill

This pipeline ends at the master. It does not post, schedule or upload. When the
platform copy is written, apply the same rules to it (marketing-skills' `social`
skill covers hooks and tells for captions): a specific fact in the first line, no
hashtag soup, no "thoughts?".

## The test to apply before a render

Read the beat sheet as a stranger:

1. Does each beat cause the next one, or is it a list?
2. Which beat could a viewer skip without losing the story? Cut it.
3. Is there one number the viewer will repeat out loud? If not, the story has no
   spine.
4. Does frame 0 alone make someone want the next three seconds?

If question 4 is not an immediate yes, the film is not ready, however good the rest
of it is.
