# The Social Web — who actually talks to whom

> Why the Heirs no longer fall into conversation with whoever happens to stand nearby.

## The problem

The world engine paired Heirs purely by co-location:

```python
present = self.world.agents_at(loc)
group = [self.agents[cid] for cid in present]
random.shuffle(group)
```

Any two Heirs in the same place spoke with equal probability, so over a few days the chronicle
read as if thirteen people were all equally friendly — an even web nobody would believe. The
Heirs are not evenly connected: Tribbie has nicknames for half the council, Cerydra's court is
Hysilens and protocol for everyone else, and Evernight joins no one.

## The data

`databank/world/social_ties.json` holds the ties, derived from the "Relationships" tables in
`databank/chrysos-heirs/*.md` (which quote the quest dialogue). Every entry carries the phrase
that decides it:

| tier | weight | example | evidence |
|---|---|---|---|
| **inner** | 1.0 | Aglaea ↔ Tribbie | "Tribbie taught her"; "Called her Agy" |
| **inner** | 1.0 | Phainon ↔ Mydei | "Rival and friend"; his people entrusted to Phainon |
| **inner** | 1.0 | Hysilens ↔ Cerydra | "Dux Gladiorum"; "Her Imperator" |
| **known** | 0.45 | Aglaea ↔ Mydei | "Political tension — mutual respect" |
| **known** | 0.45 | Cipher ↔ Castorice | "Caught her hand, gave her a last reward" |
| **passing** | 0.05 | Cerydra ↔ Mydei | nothing recorded |

Unlisted pairs default to **passing**: met in council, never exchanged a word on screen.

20 inner ties and 14 known ones, out of the 78 possible pairs.

## What it does

`src/world/social.py` answers `tier(a, b)`, `closeness(a, b)`, `inner_circle(a)` and
`pick_pairs(group, rng)`. `WorldEngine._run_encounters` now draws pairs from it, at most two per
place per tick, and frames the exchange by closeness:

```
… — At Okhema, Tribbie and Phainon fell into the easy talk of old friends:
… — At Okhema, Aglaea and Mydei spoke as colleagues will:
… — At Okhema, Cerydra and Mydei exchanged a few words, near strangers:
```

The bond moves only as far as the relationship allows: `inner` +2, `known` +1, `passing` +0.
Passing exchanges still teach and still spread rumour, but they do not manufacture friendship.

## Measured effect

4,000 sampled encounter draws over all thirteen Heirs:

| tier | share of conversations |
|---|---|
| inner | **69 %** |
| known | **23 %** |
| passing | **8 %** |

Before this change every pair had the same weight, so those figures were 26 / 49 / 25 by pair
count — visually an even mesh.

## Tests

`tools/test_social_ties.py` (17 checks): tier lookups in both orders, that a rivalry which became
friendship is `inner` while political respect is `known`, that Evernight has no inner circle,
that Cerydra's is exactly Hysilens, that close friends dominate the draws, that near-strangers
almost never speak, and that a fifth of the pairs carry most of the talk.


## One person, one Heir

Dan Heng and "Dan Heng • Permansor Terrae" are the same man at two stages — Permansor Terrae is
the SP form — so the engine must hold him once, under dan-heng-permansor-terrae. An earlier
draft of the tie table used dan-heng, which would have keyed his bonds under a spelling the
engine never looks up; that is fixed, and src/core/ids.py now normalises every spelling
(dan-heng, Dan Heng, danheng, Permansor Terrae, both bullet forms) onto the one id.

Two guards keep it that way:

* WorldEngine.__init__ normalises each card id and **refuses to add a second agent for the
  same person**, printing which card was merged;
* 	ools/test_heir_identity.py (15 checks) fails if he ever has two cards, two agents, two
  state keys, a short-id key in the tie table, or a displayed duplicate name.
