# Voice — why the Heirs stopped sounding like a template

> Letters, chronicle lines and encounters used to be assembled from fixed frames. This is what
> replaced them.

## What was wrong

Three separate sources of machine cadence:

1. **Letters were five hard-coded templates**, and all five began `"{sender} writes: …"`. Every
   letter in the world was one of five sentences with a name substituted.
2. **The prompts asked for a shape**, not a voice: *"Reply with 1–2 short sentences"*,
   *"1–3 sentences"*. Uniform instructions produce uniform sentences.
3. **Chronicle lines had one frame**: `"{time} — {name} at {loc}: {action}"`, every entry, all
   day, every day.

## What the voice module does

`src/core/voice.py` holds:

- **a register per Heir** — how their sentences actually move. Mydei is clauses of iron, Anaxa
  stacks subordinate conditions, Tribbie jumps mid-thought, Castorice leaves silence where
  reassurance would go, Evernight answers a question with an observation.
- **`style_guidance(cid, medium)`** — appended to the decision, encounter and letter prompts:
  vary length, allow a fragment or a silence, never open with "I think / I feel", no lists, no
  summary, no closing line that explains the scene, prefer a concrete thing to an abstraction.
- **`accept_letter()`** — rejects model output that arrives as a form letter: greeting
  formulas, sign-offs, "I am writing to you", self-description ("Here is a letter…"), or
  anything under six words.
- **`letter_fallback()`** — used when no model is available: fragments chosen by bond tier,
  place, hour and the sender's own life, seeded per pair and day. It never says "writes:".
- **`action_line()`** — five chronicle frames, so a day of entries does not read as a table
  while still always naming the Heir, the place and the act.

## The result, in order

Model-written letters (Mydei to Tribbie, Hysilens to Cerydra):

> The chill metal feels heavy. This silence is a trap. Let the others handle the chaos. The
> watch never ends, Tribbie.

> The deep indigo of the hour settles like velvet dust upon the tuning pegs. Evernight hums a
> minor chord beneath the salt air. A bow drawn across the empty strings—a single, perfect,
> wounded note—is all that remains of the last piece. The sea demands its cadence.

Composed fallback letters, no model needed:

> I keep meaning to write and keep not writing. A cat has taken up residence where I work and
> will not be moved. I have been at the spear that guards most of the entry hour. I am out of
> words now, and the rest would be decoration.

> Do not trouble yourself over this letter; it is only a knock on the door. Kremnos is quiet. I
> do not trust quiet. I would rather you were here, but I am not asking.

Chronicle lines, varied frame:

```
Year 4933 · … — Aglaea at Okhema: I measure the loom.
Year 4933 · … — Aglaea, in Okhema: I measure the loom.
Year 4933 · … — Okhema — Aglaea: I measure the loom.
```

## Tests

`tools/test_voice.py` (32 checks): every Heir has a distinct register, the guidance names it and
forbids stock openings and lists, form letters are rejected while real ones pass, the fallback
never emits "writes:" and gives a different letter per pair, titled projects do not produce
"The the", and the chronicle frame varies while still naming Heir and place.

`tools/test_world_vividness.py` was updated where it asserted the old framing ("Mydei" inside
the letter text); it now asserts letters are in the sender's own voice with no `writes:` prefix.


## The measured voice specifications

The first version of the register list was written from the character profiles: true, but thin.
It could not distinguish arrogance from stiffness, or childishness from cheerfulness, because
those are not facts about a role — they are habits of speech.

So the voices were mined instead. tools/analyse_heir_voice.py parses every speaker-tagged line
in databank/missions/chapter-*.md (all eight chapters) and measures, per Heir: words per
sentence, fragment share, question, exclamation and ellipsis rates, contraction rate, address
habits, and the words statistically characteristic of them against the rest of the cast
(log-odds). The resulting measurements:

| Heir | words/sentence | fragments | exclaims | ellipsis | strongest tells |
|---|---|---|---|---|---|
| Tribbie | **6.7** | 41 % | **18 %** | 32 % | stutters (Wh—What), nicknames (Agy, Snowy, Cas), "our heart" |
| Mydei | 8.3 | 30 % | 8 % | 25 % | imperatives, "Hmph", refuses intimacy |
| Aglaea | **10.1** | 24 % | **0 %** | 20 % | thread metaphors, conditionals, never raises her voice |
| Anaxa | 9.2 | 30 % | 3 % | 21 % | rhetorical questions, "Thus, I hereby", condescension |
| Castorice | 7.6 | 38 % | **1 %** | **44 %** | trailing off, death stated plainly |
| Cerydra | 9.0 | 31 % | 3 % | 29 % | orders, law/empire, no hedging |
| Cipher | **7.2** | 38 % | 14 % | 32 % | "tsk", haggling, 39 % contractions |
| Cyrene | 8.1 | 32 % | 6 % | 34 % | small objects, gentle address |
| Dan Heng | 7.5 | 37 % | 1 % | 27 % | "Hmm...", qualifications, records |
| Evernight | **3.6** | 60 % | 0 % | 40 % | one or two words, silence |
| Hyacine | 9.0 | 29 % | 9 % | 32 % | nicknames (Grayie, Cassie), protocols, urgency |
| Hysilens | 7.6 | 36 % | 2 % | 29 % | fish/sea self-images, declamation |
| Phainon | 7.8 | 36 % | 6 % | 30 % | plain warmth, counted cycles |

Each spec in src/core/voice_specs.py then carries: the cadence figures, three or more
syntactic habits, the lexical field, the emotional **stance**, the tells that make it that
person, the **anti-tells** of other voices leaking in, and two short exemplars from their actual
lines (kept for reference; not copied into the prompt, because models imitate the tic and lose
the person).

voice.style_guidance() now emits the spec — target sentence length, habits, stance, lexicon,
tells, anti-tells — plus the anti-formula rules and a warning that the tic is seasoning: one per
reply, never in every clause.

The block is wired where the Heirs actually speak: the world's decisions and encounters
(`src/world/agent.py`), the letters (`voice.letter_prompt`), **and the visitor's chat** —
`CharacterLoader.build_system_prompt` appends `style_guidance(cid, "chat")` (sampled per call),
so the dialogue gate and the live chat test the same specification. `include_style=False` keeps
the card-alone baseline for the A/B harnesses (`audit_voice_large.py`, `probe_voice_adherence.py`).


## Behavioural check

tools/probe_voice_adherence.py asks the live model for a reply in a neutral scene for each
Heir, with the card and the spec in the prompt, and tests for that Heir's distinguishing markers
(a childlike exclamation for Tribbie, ellipsis for Castorice, contractions for Cipher, brevity
for Evernight) plus rank agreement on sentence length across all thirteen.

Run of 3 samples per Heir:

- **12 / 13 Heirs showed their distinguishing markers**
- **Spearman rho +0.80** between the measured sentence lengths and what the model wrote — the
  longer-voiced Heirs really do write longer, which is the property that "be in character" alone
  does not produce.

Example outputs from that run (one line each):

> Snowy~! We've seen so much today... — **Tribbie**
> The threads hum a steady song across the loom... — **Aglaea**
> The tide feels low today... a slow gray drift... Little golden trout, where does the tide pull
> you now... — **Hysilens**
> Just passing through the dark tides... Anything much to see there? ♭ — **Evernight**

## The bug this exposed

The probe first returned **empty replies for six Heirs**. The cause was not the voice work: the
OpenAI-compatible endpoint (/v1/chat/completions) **ignores `think: false`**, so gemma4 wrote a
long reasoning block, exhausted max_tokens, and returned content: "" with
finish_reason: length. Every caller received an empty string.

LLMClient now uses Ollama's native /api/chat for local models, where `think` is honoured, and
keeps the SDK path for remote endpoints. This also explains the earlier incident where Heir lines
arrived blank and the chronicle recorded Aglaea:  with nothing after the colon.


## Anti-formula: nothing fires every time

A specification that is recited in full on every prompt becomes a caricature — every line uses
every tic. The guidance is therefore **sampled**, and says so:

- **two** of the Heir's habits per call, chosen at random, introduced with *"and only if this
  moment calls for them"*;
- **one** tell, framed as *"a tell that might show, once"*;
- the address is stated as *"Most messages carry no vocative at all. When one occurs, it is
  Grayie…"* rather than as a standing habit;
- the nicknames appear in roughly half the prompts, with *"not in every line"*;
- one or two message habits out of four, not the whole list;
- and an explicit licence: *"most lines use none of the habits above; at most one"*, plus
  *"a tic repeated in every line is a caricature"*.

The letter prompt likewise draws **two of the three** message examples rather than printing all
three every time, so the same three sentences do not become a template.

Measured over 240 draws per Heir: no habit line appears in 100 % of prompts (the highest is
53 %), while every habit is reachable across seeds. The only invariant lines are *constraints*
("vary the length", "no lists"), which are meant to hold always.

The desktop pet's period routine is jittered too: the Entry-hour stretch window is offset by a
few seconds per cycle, so the gesture does not land on the same second every time.

	tools/test_non_formula.py (16 checks) enforces all of it: habit rates below 90 %, optional tell
and nickname lines, hedged address, rotating letter examples, and a routine that is sometimes
absent and never on an exact metronome.


## Letters must be about something

The screenshot that prompted this showed two faults at once.

**Old letters were still on display.** Thirty letters in world_runtime/world_state.json were
written by the removed template system ("Mydei writes: They say the distance between us is only a
road…"). The Monitor's Life tab now hides them — world_events.is_legacy_letter() recognises the
"Name writes:" frame and the stock openings — and says how many it hid, so old output is never
mistaken for the current engine's voice.

**New letters had no subject.** The composed fallback strung a stock opener, a random detail, a
project line and a closing together: each sentence grammatical, the whole meaningless. It is now
built from the sender's real situation — letter_anchors() collects their project, their place
and the last thing the chronicle saw them doing — in one of three coherent shapes:

- a report and a question ("The wall drill ran long and I am still filthy. … Tell me one true
  thing, even a small one.");
- a memory and an offer;
- an answer to something the recipient asked.

The model path gets the same anchors and is told the letter must name one concrete thing and ask
or say something to the recipient; output that names nothing is rejected and the anchored
fallback is used instead. The engine also refuses to write the same pair twice within its recent
letters, or to store a duplicate text — the screenshot showed Cipher→Castorice twice with
identical wording.

The anecdote fallback got the same treatment: instead of "Ask me again after I have had a look at
it", it names the obstacle and answers it ("The gold leaf on the seal is flaking." / "Leave it
with me; I will deal with this first.").

	tools/test_meaningful_text.py (36 checks) enforces: legacy detection and Monitor filtering, every
letter naming a concrete anchor, no templates, several sentences, different pairs producing
different letters, and the anecdote fallback answering the obstacle.

## Measured after wiring — 2026-12-23

Same gate configuration as the examiner's run (limit 4, best-of 1, temp 0.4; `gemma4:e4b` as
generator and judge):

- the five weakest Heirs: **6/20 → 11/20** (Aglaea 0→2, Castorice 1→2, Cyrene 2→2, Evernight 2→2,
  Hysilens 1→3);
- all thirteen: **22/52 (42 %) → 26/52 (50 %)** (Castorice 2→3, Dan Heng 2→4, Evernight 2→3;
  Mydei 3→1 on the sample).

Still below the style ≥ 85 bar. With the specs in the prompt, the remaining gap is the model and
the judge (the judge is the generator), plus the length bias measured above — the best-of-N
profile filter is the next honest step, not more card rules.
