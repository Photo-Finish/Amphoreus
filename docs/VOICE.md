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

`tools/test_voice.py` (21 checks): every Heir has a distinct register, the guidance names it and
forbids stock openings and lists, form letters are rejected while real ones pass, the fallback
never emits "writes:" and gives a different letter per pair, titled projects do not produce
"The the", and the chronicle frame varies while still naming Heir and place.

`tools/test_world_vividness.py` was updated where it asserted the old framing ("Mydei" inside
the letter text); it now asserts letters are in the sender's own voice with no `writes:` prefix.
