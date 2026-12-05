# In-game event material — what was logged, and how it feeds the anecdotes

> The Heirs' dialogues were mined from the main story. The game also has a **comedy register** —
> limited-time events, mini-games, a restaurant, a chimera staffing agency — which the world
> engine had no access to. This records what was obtained, what was not, and how it is used.

## What was logged

| file | contents | provenance |
|---|---|---|
| `databank/missions/events/chimera-and-restaurant-2026-12-05.md` | 5 chimera personality lines, 4 Cipher/Anaxa banter lines, the restaurant event's five sub-stories, the Awoo Awoo Agency and the "Chimera Argues About Work" event | **operator-provided in-game screenshots** (verbatim Chinese, transcribed) + public wiki outline pages |
| `databank/missions/events/golden-realm-restaurant.md` | the restaurant event's mission outline as published by `wiki.biligame.com` | wiki, retrieved 2026-12-05 |
| `databank/missions/events/chimera-events.md` | the Simulated Universe "Paradise Notes" (乐园漫记) event page skeleton | wiki, retrieved 2026-12-05 |

`tools/fetch_event_text.py` is the fetch-and-clean tool used for the wiki pages: it strips
navigation and scripts, keeps prose lines, and writes the source URL and retrieval date into the
file, so provenance travels with the text.

## What could not be obtained

- **The official BBS wiki pages render their dialogue client-side** (`bbs.mihoyo.com/sr/wiki/content/5837`
  is an 8 KB shell; the content arrives from an API that is not publicly documented). Three
  candidate endpoints returned 404.
- The biligame mirrors of the *individual* restaurant missions (`命路歧图/谁做的馅饼最好吃` and
  similar) do not exist as separate pages — only the event outline does.
- Fandom and HoYoLAB are unreachable from this machine (established earlier).

So the corpus of event *dialogue* is the operator's screenshots; the event *structure* is the
wiki. Nothing was invented to fill the gap, and the file says which is which.

## How it feeds anecdote generation

`src/world/anecdotes.py` now carries:

- **`COMEDY_EXAMPLES`** — the chimera lines and the Cipher/Anaxa banter, translated, attributed to
  the logged file;
- **`COMEDY_RULES`** — the register in words: full short sentences (6–14 words, *not* fragments
  like the phone register), a straight-faced claim, a self-serving proof or one concrete
  grievance, no moral, no self-pity;
- a **`tone: "light"`** field honoured by `compose()`: a light scene gets the comedy rules and
  examples *instead of* the phone-conversation rules, and its deterministic fallback is deadpan
  too ("That is not laziness. That is method.");
- three authored light entries — Aglaea's two contradictory wool inventories, Mydei's squad
  asleep standing in perfect formation, Cipher's debtor who insists on paying twice.

The register is deliberately kept out of the ordinary decks: a solemn scene must not be turned
into a joke by contamination.

## Observed output

With the live model, a light scene now reads:

> Two clerks counted this wool incorrectly, clearly. Clerk Theron insists the total is exactly
> twelve hundred bales. — *Aglaea*

> This formation requires unwavering wakefulness, obviously. They are still perfectly rigid, not
> one muscle twitches. Unit Three did not slump near the pastry display. — *Mydei*

> This double payment constitutes a clear financial error. The ledger shows your initial
> settlement totaling four silver pieces. — *Cipher*

That is the event register: absurd content, bureaucratic form, complete sincerity.

## Tests

`tools/test_event_material.py` (17 checks): the logged files exist and contain the persona lines
and the Cipher/Anaxa banter with provenance; light entries exist across several Heirs; a light
scene's prompt carries the comedy rules and examples while an ordinary scene does not; the light
fallback is deadpan and the ordinary fallback is unchanged; the examples are marked as
translations from the game's own text rather than presented as our writing.
