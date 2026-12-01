# A — the in-game phone register, and what it says about our Heirs

*Study of HSR's Trailblazer message threads, saved at `corpus/external/hsr-messages/`.*

## What was saved

| | |
|---|---|
| source | starrailbuilds.com message archive (`/messages/<id>`) |
| corpus | 30 conversations, **413 character (NPC) lines**, 2018xxx–2020xxx — the Amphoreus band |
| format | `corpus/external/hsr-messages/<id>.md`, rows tagged `**NPC** (Text): …` |
| limits | English localisation only; `{NICKNAME}`/`{M#Mr.}{F#Miss}` placeholders are not resolved; threads are 2-party (Heir ↔ Trailblazer) with `System` framing rows |

Nothing here is loaded into the model automatically. It is evidence for style work, and
the operator decides what enters the knowledge base.

## The measurement that matters

Same metrics on both corpora (`tools/analyse_message_style.py`, plus the clause counts in
the commit that added this note):

| metric | A: in-game phone | ours: chronicle speech |
|---|---:|---:|
| lines | 413 | 1 522 |
| mean words | 12.6 | 14.2 |
| **short lines (≤6 words)** | **26.2 %** | **0.9 %** |
| **questions** | **9.4 %** | **0.5 %** |
| **exclamations** | **10.2 %** | **0.0 %** |
| ellipsis | 7.7 % | 4.8 % |
| emoji / sticker | 2.4 % | 1.3 % |
| **starts with "I …"** | **8.2 %** | **49.2 %** |
| **"head/walk to …" verb frame** | **0.0 %** | **42.5 %** |
| commonest openers | *do you…, if you…, see you…* | *I head…* (362), *I'll head…* (137), *head to…* (111) |

This is your complaint, quantified. Nearly half of our lines open with "I", and **42.5 %**
of them are built on one frame — *"I head to X and Y"*. The Heirs do not sound monotonous
because the model is weak; they sound monotonous because **one sentence shape carries the
whole day**.

## What the phone register actually does

1. **Fragments are normal, and are in the majority.**
   `A student just sent me a test` · `I am Oroboros` · `Have you tried it?`
   A quarter of all lines are six words or fewer. Our 0.9 % is the anomaly.

2. **It asks, constantly.** One in ten lines is a question, and most are *social* questions
   ("Have you tried it?", "Would you like to?"), not information requests. Questions hand
   the turn back to the other person — the thing a wall of declaratives never does.

3. **Exclamation is allowed.** One line in ten ends in "!". Our 0.0 % means no Heir ever
   raises their voice in the chronicle, which is flatly untrue of them in canon.

4. **The world leaks into the text.** Attachments, stickers, offline/online notices,
   signal failures, "voice message converted to text", a mis-typed word corrected in the
   next line (`It's "you've been," not "your belly"`). The medium is a *phone*, and the
   phone misbehaves. Our lines have no medium at all.

5. **Nicknames carry the relationship.** The Trailblazer is addressed as **Grayie**,
   **Gray Mystery**, **Little Gray Fry**, **Partner** — different Heirs, different
   nicknames. This is free characterisation, and we use none of it.

6. **Small pretexts open big subjects.** Threads start on a test, a bird photo, a typo, a
   workout — then reach something that matters. Our lines open on the subject itself.

## Rewrite recipes

The point is not to make Heirs chatty; it is to break the single frame. Each recipe below
takes a real line of ours and shows the move. (Target: mean ≤ 12 words, ≥20 % short
lines, ≥6 % questions, 0 % "head/walk to".)

| our line | move | rewrite |
|---|---|---|
| *Phainon: I'll head to the lower city to speak with the people and ease their worries.* | cut the journey; start inside the moment | **Phainon: "Lower city first. Someone has to tell them the gate stays shut."** |
| *Tribbie: We head to the Century Gate, ready to open the doors and hear the pilgrims' questions.* | replace narration with a concrete object + question | **Tribbie: "The gate's stuck again. Do we pry it, or do we knock?"** |
| *Aglaea: I will weave the threads of fate and consider what the city requires of me.* | drop the abstractions; make it a complaint about a *thing* | **Aglaea: "Three petitions, one of them written in gold leaf. Who has gold leaf to spare?"** |
| *Mydei: I head to the training yard to keep my edge sharp.* | ellipsis + fragment + self-interruption | **Mydei: "Training yard. My edge is… let's say it needs reminding."** |
| *Castorice: I go to the shrine to tend the dead and remember the fallen.* | question, quieter register | **Castorice: "Do they mind the flowers, do you think? I keep bringing them anyway."** |

What these share: a **specific object** (a gate, gold leaf, flowers), a **turn toward the
listener**, and **one deliberate imperfection** (fragment, ellipsis, self-correction).

## How to wire it (so it stays fixed)

- **Card rules, per Heir, three lines max**: *"You text in fragments. You may ask one
  question per message. You never narrate your own travel — you are already there."*
- **Prompt nudge**: forbid the frame explicitly (`Never write "I head to…" or "I walk
  to…"; the scene is where you already are`), and require one concrete noun.
- **Register profile in the voice gate**: add a chat slice whose pass condition is
  *mean ≤ 12 words, ≥20 % short lines, ≥6 % questions*, so monotony fails a test rather
  than being noticed months later.
- **Measure after**: rerun `tools/analyse_message_style.py` on new chronicle rows and
  compare against the table above. The target is the A column, not perfection.

## Limits of A

- 30 threads is a **sample**, not the whole phone; the Amphoreus band may extend beyond
  2018xxx–2020xxx.
- English localisation flattens the Japanese/Chinese registers; the Chinese `短信` corpus
  would show different texture.
- The phone register is *not* the right model for every page. It is the right model for
  the **chatbox** and for **chronicle one-liners** — quest dialogue should stay longer.
