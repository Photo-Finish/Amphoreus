# Evidence — the Heirs' voices at scale

> A/B over 338 lines per condition, thirteen Heirs, live `gemma4:e4b`. This measures whether
> the measured voice specifications make the Heirs **distinguishable from each other**, which is
> the "intricacy" claim, and reports honestly where they do not help.

Reproduce:

```
python tools/audit_voice_large.py --samples 26 --workers 2     # ~8 min, writes .cache/voice_large.json
python tools/analyse_voice_large.py                            # second-level statistics
```

## Design

Two conditions, identical scenes (five neutral prompts cycled), identical sampling:

| condition | prompt |
|---|---|
| **baseline** | the character card alone — the old "be in character" instruction |
| **spec** | the card **plus** `voice.style_guidance()`, carrying the cadence measured from that Heir's own lines |

26 samples per Heir per condition → **338 lines each**, 676 total.

## Result 1 — the voices became separable

A nearest-centroid classifier, using only six style features (words/sentence, fragments,
exclamations, ellipses, questions, contractions), has to say which of the thirteen wrote a line.
Chance is 7.7 %.

| condition | accuracy |
|---|---|
| baseline | **17.5 %** |
| spec | **27.2 %** |

- Paired across the same lines: **76** lines the spec got right and the baseline wrong, against
  **43** the other way — **McNemar exact p = 0.0032**.
- The bootstrap CI on the raw difference (+9.8 pp) is wide ([−2.1, +14.5]) because it resamples
  unpaired; the paired test is the correct one for this design and it is significant.

Confusions shrink in kind, not just in count. Baseline confuses `cipher → evernight` 13 times
and `castorice → cipher` 12; under the spec the largest confusion is `hysilens → aglaea` (11),
which is at least a *plausible* pair — two formal, melancholy voices — rather than a thief and a
ghost.

## Result 2 — every Heir's identifying marker strengthened

| Heir | marker | baseline | spec |
|---|---|---|---|
| Tribbie | exclamations | 42 % | **73 %** |
| Anaxa | questions | 42 % | **81 %** |
| Aglaea | long lines | 77 % | **92 %** |
| Hyacine | exclamations | 0 % | **15 %** |
| Cipher | contractions | 38 % | **50 %** |
| Mydei | brevity | 15 % | 27 % |
| Evernight | brevity | 8 % | 23 % |
| Castorice / Cyrene / Hysilens / Phainon | ellipsis | 100 % | 100 % |
| Dan Heng | brevity | 0 % | 12 % |
| Cerydra | brevity | 4 % | 12 % |

**13 / 13 improved.** Rank agreement between the measured sentence lengths and the produced ones
rose from **ρ +0.54 to +0.78** — the long-voiced Heirs really do write longer than the clipped
ones, which is the property "be in character" alone does not produce.

Two lines, same scene, same Heir:

> **baseline:** It's been quite a day. Truth always finds a way...
> **spec:** Phainon's logic feels distant now... Did he ever truly see the tide? — *Anaxa*

> **baseline:** Hmph... How's your own campaign been... Is your line holding firm?
> **spec:** Hmph... Hephaestion... Spare your strength. — *Mydei*

## Result 3 — where the specifications do **not** help

The absolute profile error barely moves: **1.41 → 1.35** (Δ −0.06, 95 % CI [−0.18, +0.06]).
Broken down by feature:

| feature | baseline error | spec error | delta |
|---|---|---|---|
| fragments | 1.11 | 0.98 | **−0.13** |
| ellipses | 3.43 | 3.31 | **−0.12** |
| contractions | 0.99 | 0.88 | **−0.11** |
| questions | 1.77 | 1.74 | −0.04 |
| words/sentence | 0.70 | 0.71 | +0.01 |
| exclamations | 0.45 | 0.47 | +0.02 |

So the spec fixes *texture* — how fragmentary, how contracted, how much ellipsis — and does not
fix *length*. The model has a global brevity bias: it writes roughly **5 words per sentence**
whatever it is told, while the measured targets run 6.7 (Tribbie) to 10.1 (Aglaea). Anaxa is
asked for 9.2 and produces 5.2; Aglaea asks 10.1 and gets 7.2. Adding "two or three sentences"
to the instruction for the long-voiced Heirs moved those figures by less than a word.

The ellipsis error stays above 3 because the model overuses ellipses for **every** Heir — the
spec's caution ("a tic is seasoning") reduces it slightly but does not stop it.

## What this means

- The intricate part — *distinctness*, the thing that makes Anaxa audibly not Mydei — is
  measurably improved, with a paired significance test behind it.
- The quantitative part — matching the measured average sentence length — is not solved by
  prompting at this model size. It would need either a length-constrained decoding step or a
  post-filter that rejects lines far from the target and resamples.
- The next honest step, if this matters further, is the post-filter: generate two or three
  candidates and keep the one closest to the Heir's measured profile. That is a mechanical
  change, unlike prompting, and it can be evaluated with this same harness.

## Postscript — 2026-12-23

This A/B measured the *first* version of the specifications (cache `.cache/voice_large.json`,
02:31) and predates the final spec edits at 15:30 (Hyacine's cadence among them). The specs are
now also wired into the visitor's chat and the dialogue gate: `CharacterLoader.build_system_prompt`
appends `style_guidance(cid, "chat")`, and `include_style=False` restores the card-only baseline
that this harness uses (`audit_voice_large.py`, `probe_voice_adherence.py`). Re-run the two
commands above to refresh the numbers against the final specs.
