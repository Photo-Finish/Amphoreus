# Evidence — the social web and the voice, measured end-to-end

> Not module tests: a real `WorldEngine` in a temporary runtime, a scripted model, thousands of
> production ticks, then statistics on what came out.
>
> `python tools/audit_social_voice.py` — full run. `--quick` for the regression size.

## Method

- A real engine is constructed with `WorldEngine(...)` against a temporary state, chronicle and
  memory root, so nothing in `world_runtime/` is touched.
- Its model is replaced by a scripted stub (deterministic text, call counting); the encounter
  and letter code paths are the production ones.
- All thirteen Heirs are placed in one location, so *every* pairing is possible on every tick —
  the hardest case for a biased sampler.
- 3,000 ticks; each tick may produce at most two conversations by design.

## A. Encounters

**6,000 conversations over 3,000 ticks.** All 78 possible pairs appeared; 0 self-pairs; at most
2 pairs per tick; 0 unparsed headers.

| tier | observed | 95 % Wilson CI | uniform pairing would give |
|---|---|---|---|
| **inner** | **69.15 %** | [67.97 %, 70.31 %] | 25.6 % |
| **known** | **23.12 %** | [22.07 %, 24.20 %] | 17.9 % |
| **passing** | **7.73 %** | [7.08 %, 8.44 %] | 56.4 % |

- χ² against the uniform-pairing null: **7224.0** on 77 df, **p < 1e-300**.
- Gini of the pair counts: **0.575** (0 would be perfectly even).
- The commonest pairs are all inner ties: Dan Heng + Hyacine 59, Aglaea + Cipher 57,
  Castorice + Hyacine 56, Cyrene + Phainon 54, Dan Heng + Mydei 51, Cerydra + Hysilens 49.

The confidence interval alone rules out the uniform model: the observed inner share is
**44 points** above what uniform pairing would produce, with an interval width under 3 points.

## B. Letters

Two scripted-model runs of 60 letters each, through `WorldEngine._compose_letter`:

| model behaviour | model calls | model text used | fallback used | `writes:` prefix | stock phrase |
|---|---|---|---|---|---|
| well-behaved | 60 | **60** | 0 | 0 | 0 |
| formulaic ("Dear friend… Warm regards.") | 60 | 0 | **60** | 0 | 0 |

So the engine does consult the model, and `accept_letter()` is genuinely in the path — a
form-letter reply never reaches the chronicle, it is replaced by the composed text.

**Live model sample** (8 letters, `gemma4:e4b`, real generation):

| measure | value |
|---|---|
| unique letters | **8 / 8** |
| distinct first-four-word openings | **8 / 8** |
| mean length | 250 characters |
| mean pairwise similarity | **0.078** |
| max pairwise similarity | 0.289 |
| `writes:` prefixes | 0 |

Pairwise similarity under 0.1 means the letters share syntax almost not at all — they are not
the same letter with substituted nouns (which is what the five templates scored: identical
strings apart from the name).

## C. Wording

- Five distinct chronicle frames observed in the engine's own output.
- Header shapes observed across 600 ticks: inner 351, known 191, passing 58 — the three
  phrasings are all in use, in proportion to their tiers.

## A bug this audit found

The voice commit added `_voice.style_guidance(...)` to `HeirAgent.react` but never imported
`_voice` in `agent.py`. Every `react()` raised `NameError`, and `_run_encounters` swallowed it
with a bare `except Exception: continue`, so **every encounter in the world silently produced
nothing** — the chronicle would simply have no conversations.

Fixed in two parts:

1. the missing import (`from ..core import voice as _voice`);
2. the silent `except` now prints the failure, so a broken voice path cannot erase a day
   without a trace.

`tools/test_social_voice_wiring.py` runs this audit in its quick mode as a normal regression
suite, so the same break fails the test run instead of quietly emptying the chronicle.

## Reproducing

```
python tools/audit_social_voice.py            # full: ~3,000 ticks + live model sample
python tools/audit_social_voice.py --quick    # regression size
python tools/audit_social_voice.py --json     # machine-readable
```
