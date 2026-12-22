# -*- coding: utf-8 -*-
"""Voice: keep the Heirs' writing from sounding like a template engine.

The chronicle, the letters and the post used to be produced by fixed sentence frames
("`{sender} writes: I think of you often.`") and prompts that asked every Heir for "1–2 short
sentences". Both push every voice toward the same shape. This module supplies

* a register per Heir — how they speak when nobody is watching;
* `style_guidance()` — the instructions that stop a model from summarising, listing or
  opening every line the same way;
* `letter_fallback()` — a composed letter for when no model is available, built from
  fragments that depend on the bond, the place and the hour rather than one fixed frame;
* `accept_letter()` — a filter so a model's formulaic output is rejected rather than shown.

Nothing here invents canon; it only varies the shape of what is already true.
"""
from __future__ import annotations

import random
from typing import Dict, Optional

# cid -> how the Heir's sentences actually move
REGISTER: Dict[str, dict] = {
    "aglaea": {
        "voice": "measured, weaving; speaks in images of thread and gold; never hurried",
        "tells": "a clause that arrives after a pause; a metaphor she does not explain",
    },
    "tribbie": {
        "voice": "quick, bright, childlike; nicknames everyone; jumps between ideas",
        "tells": "an exclamation; a nickname; a thought that turns on itself mid-sentence",
    },
    "mydei": {
        "voice": "clipped and martial; short declaratives; contempt for padding",
        "tells": "one hard sentence; a challenge; no apology",
    },
    "phainon": {
        "voice": "plain, warm, tired; says the true thing plainly",
        "tells": "a small concrete memory; a joke that lands flat on purpose",
    },
    "aglaea_placeholder": {"voice": "", "tells": ""},
    "anaxa": {
        "voice": "precise, scholarly, faintly superior; subordinate clauses stack",
        "tells": "a condition; a correction; a fact offered instead of a feeling",
    },
    "castorice": {
        "voice": "sparse, cool, funereal; leaves silence where others put reassurance",
        "tells": "a sentence that stops early; death mentioned without drama",
    },
    "hyacine": {
        "voice": "warm and clinical at once; asks after symptoms and hearts alike",
        "tells": "a practical instruction; an endearment; a herb or a meal",
    },
    "cipher": {
        "voice": "slangy, sly, deflecting; jokes to avoid sincerity, then is sincere anyway",
        "tells": "a swindle; a food; a joke that hides a confession",
    },
    "hysilens": {
        "voice": "formal, musical, melancholy; speaks as if a performance has ended",
        "tells": "an image of sound; a bow; a note of grief",
    },
    "cerydra": {
        "voice": "imperious, economical; gives orders even in affection",
        "tells": "a command; a judgement; no hedging",
    },
    "cyrene": {
        "voice": "gentle, deliberate, carrying too much; speaks of small things to mean large",
        "tells": "a card, a leaf, a promise; a kindness that costs her",
    },
    "evernight": {
        "voice": "distant, quiet, watching; answers a question with an observation",
        "tells": "a near-silence; a reference to light or dark; no claim to be understood",
    },
    "dan-heng-permansor-terrae": {
        "voice": "terse, careful, archival; says exactly what he means and then stops",
        "tells": "a record; a correction of a rumour; brevity that is not coldness",
    },
}

# sentences a model reaches for when it is not thinking
STOCK_PHRASES = (
    "i hope this letter finds you well",
    "i hope you are doing well",
    "i am writing to you",
    "take care of yourself",
    "thank you for your time",
    "words passed between",
    "it is important to note",
    "in conclusion",
    "rest assured",
    "warm regards",
)


def register_of(cid: str) -> dict:
    return REGISTER.get(cid, {"voice": "plain, unadorned", "tells": "one concrete detail"})


def _sample(pool, count: int, rng=None):
    """Take `count` items from `pool` at random. Never all of them."""
    import random as _random

    pool = list(pool)
    if not pool:
        return []
    count = max(1, min(count, len(pool) - 1 if len(pool) > 2 else len(pool)))
    return _random.Random(rng).sample(pool, count) if rng is not None else _random.sample(pool, count)


def style_guidance(cid: str, medium: str = "encounter", rng=None) -> str:
    """The prompt block for this Heir.

    Deliberately partial: two of their habits and one or two tells per call, chosen at random,
    with an explicit licence to use none of them. A voice that performs its whole specification
    every time is a caricature, not a person.
    """
    from src.core.voice_specs import ADDRESS, MESSAGE_TELLS, NICKNAMES, spec

    reg = register_of(cid)
    measured = spec(cid)
    lines = [f"\n\nHOW THIS PERSON SPEAKS — {reg['voice']}."]
    if measured:
        target = measured["metrics"]["words_per_sentence"]
        low, high = max(3, round(target * 0.7)), round(target * 1.3)
        lines.append(f"Cadence (measured from their own lines): {measured['cadence']}.")
        if target >= 8:
            count = "two or three sentences"
        elif target >= 6:
            count = "two sentences"
        else:
            count = "one or two sentences"
        lines.append(f"Aim for about {low}-{high} words per sentence, in {count} total. "
                     f"That is a target, not a style to exaggerate.")
        chosen = _sample(measured["syntax"], 2, rng)
        if chosen:
            lines.append("Two of their habits — and only if this moment calls for them:")
            lines.extend(f"- {rule}" for rule in chosen)
        lines.append("Their stance: " + measured["stance"] + ".")
        lines.append("Words they reach for: " + "; ".join(measured["lexicon"]) + ".")
        tell = _sample(measured["tells"], 1, rng)
        if tell:
            lines.append("A tell that might show, once: " + tell[0] + ".")
        lines.append("Never let them sound like this: " + "; ".join(measured["anti"]) + ".")

        addr = ADDRESS.get(cid)
        if addr and medium in ("message", "chat"):
            caveat = "" if addr.get("verified") else " — approximate English rendering"
            lines.append(f"Most messages carry no vocative at all. When one occurs, it is "
                         f"{addr['form_en']} ({addr['note']}){caveat}.")
        nick = NICKNAMES.get(cid)
        if nick and _sample([True, False], 1, rng) == [True]:
            lines.append("You sometimes call the others by their nicknames: " + "; ".join(
                f"{other} is '{name}'" for other, name in nick.items())
                + " — not in every line.")
        tells = MESSAGE_TELLS.get(cid)
        if tells and medium in ("message", "chat"):
            picked = _sample(tells, 2, rng)
            lines.append("Of your message habits, one or two may appear: "
                         + "; ".join(picked) + ".")
    else:
        lines.append(f"Characteristic move: {reg['tells']}.")
    lines.append(
        "Write like a person, not a narrator of yourself:\n"
        "- vary the length. One short sentence is allowed. A fragment is allowed. "
        "Silence is allowed.\n"
        "- most lines use none of the habits above. At most one, unless it would be strange.\n"
        "- never open with 'I think', 'I feel', or by restating what was just said.\n"
        "- no lists, no summaries, no moral, no closing line that explains the scene.\n"
        "- use a concrete thing (an object, a smell, a name, a small action) instead of an "
        "abstraction.\n"
        "- do not announce your emotions; let the sentence carry them.\n"
        f"- {medium_advice(medium)}\n"
        "- never write in the shape of a form letter or an announcement.\n"
        "- a tic repeated in every line is a caricature. If this line would need two habits to "
        "sound like them, drop one."
    )
    return "\n".join(lines)


def medium_advice(medium: str) -> str:
    if medium == "letter":
        return ("a letter is a fragment of a person, not a document: no greeting formula, no "
                "sign-off formula, no 'I am writing to tell you'")
    if medium == "decision":
        return ("describing what you do: one action, maybe two; do not explain why in detail")
    if medium == "chronicle":
        return "a single line of report, as if seen from outside: action and place, no reflection"
    return ("replying aloud: answer, deflect, or say something adjacent — whatever you would "
            "actually say; do not summarise the conversation")


def looks_formulaic(text: str) -> bool:
    low = (text or "").lower().strip()
    if not low:
        return True
    if any(p in low for p in STOCK_PHRASES):
        return True
    if low.startswith(("dear ", "to whom", "greetings")):
        return True
    if low.endswith(("warm regards", "sincerely", "yours truly", "best wishes")):
        return True
    if len(low.split()) < 6:
        return True
    return False


def accept_letter(text: str, limit: int = 420) -> bool:
    clean = (text or "").strip()
    if not clean or len(clean) > limit:
        return False
    if looks_formulaic(clean):
        return False
    # a letter that is only its own meta-description is not a letter
    if clean.lower().startswith(("here is", "this letter", "in this letter")):
        return False
    return True


def letter_prompt(cid: str, from_name: str, to_name: str, tier: str, place: str,
                  period: str, project: str, detail: str) -> str:
    """The user message for a model-written letter."""
    closeness = {
        "inner": "You are close. There is no need to explain yourself or to be polite.",
        "known": "You are colleagues, courteous but not intimate. Keep some distance.",
        "passing": "You barely know them. The letter is short and perhaps awkward.",
    }.get(tier, "You barely know them.")
    return (
        f"You are {from_name}. You are in {place}, during the {period}. "
        f"You are writing a short letter to {to_name}.\n"
        f"{closeness}\n"
        f"Something of your own life at the moment: {detail}. "
        f"Your work: {project}.\n"
        f"{style_guidance(cid, 'letter')}\n\n"
        "The register of the messages these people actually send — one or two of them, not a "
        "template (match the shape, not the words):\n"
        + "\n".join(f"- {line}" for line in _sample(MESSAGE_EXAMPLES, 2)) + "\n\n"
        "Write the letter itself — 2 to 5 sentences, no greeting, no signature, no date, "
        "no explanation of what the letter is. Begin in the middle of a thought."
    )



# The Heirs' own in-game text messages. Short, unfinished, no greeting, no sign-off — the
# closest register the game has to the letters the world writes. Logged from
# databank/missions/events/amphoreus-messages.md.
MESSAGE_EXAMPLES = (
    "The signal is bad, so I will keep this short. The watch is quiet. Do not come tonight.",
    "I have been thinking of the swing under the big tree. Nothing else happened today.",
    "You asked whether I was angry. I am not. I am tired, which looks similar from outside.",
)

# ---------------------------------------------------------------- fallback
_OPEN_CLOSE = [
    "I keep meaning to write and keep not writing.",
    "The hour is late and I am still awake.",
    "I have been thinking about the last thing you said.",
    "There is nothing new here, which is its own kind of news.",
    "I saw something today that you would have noticed before I did.",
    "Do not trouble yourself over this letter; it is only a knock on the door.",
]
_OPEN_KNOWN = [
    "A short note, since we spoke of this and I did not answer properly.",
    "I am told one should keep in touch. This is me keeping in touch, badly.",
    "The thing we disagreed about turns out to matter less than I thought.",
    "You asked a question I have only now found the shape of.",
]
_OPEN_PASSING = [
    "You may not remember me.",
    "We met once, in the hall, when the rain had stopped.",
    "I write without right to, and will not write again.",
]
# what this Heir would actually mention, first (falls back to the general pool)
_OWN_DETAIL = {
    "mydei": ["The wall drill ran long and I am still filthy.",
               "I have been fighting men who are not there. It is good practice.",
               "Kremnos is quiet. I do not trust quiet."],
    "tribbie": ["I found a beetle with a gold shell and I am keeping it.",
                 "Do you remember the bread at the gate? It is still bad!",
                 "Agy\'s thread got into my sleeve again."],
    "anaxa": ["The index of the Grove\'s fourth shelf was wrong, and I have corrected it.",
               "A student argued with me and was right about a small thing.",
               "I am reading something I disagree with, slowly, on purpose."],
    "cipher": ["I lifted a coin from a man who had three to spare.",
                "The fish here is decent if you do not ask what it is.",
                "I dreamed of a door and woke up annoyed."],
    "hyacine": ["The fever in the lower ward has broken.",
                 "I have been drying lavender and the whole room smells of it.",
                 "Someone left a bird with a broken wing at my door and did not knock."],
    "hysilens": ["I played until my fingers ached and then played a little more.",
                  "The hall has no echo tonight, which makes the notes sound bare.",
                  "I have been thinking of the last song I will ever sing."],
    "cerydra": ["The court wastes my hours and I let them, for now.",
                 "I have been reading reports on grain and finding them restful.",
                 "Someone tested my patience today and survived it."],
    "castorice": ["I walked where the dead are buried and did not linger.",
                   "The flowers on the graves are late this year.",
                   "I held a hand that was already cold and stayed."],
    "evernight": ["The dark was kind tonight. It usually is.",
                   "I watched a light go out across the water.",
                   "Nothing happened. I noticed it."],
    "phainon": ["I trained until the sword felt like a part of me again.",
                 "There are wheat seeds in my pocket I keep forgetting to plant.",
                 "I slept badly and dreamed of a card being dealt."],
    "aglaea": ["The loom is half-woven and will not finish itself.",
                "I measured a thing today and found it three fingers short.",
                "I have been thinking about the shape of a thread that breaks."],
    "cyrene": ["I found a leaf pressed in a book I did not leave there.",
                "The clock in the square is four minutes slow and nobody minds.",
                "I have been practicing saying goodbye in a gentler way."],
    "dan-heng-permansor-terrae": ["I have been copying an old record that contradicts itself.",
                                   "The archive has a draught and my notes keep moving.",
                                   "I did not sleep. The work is better for it."],
}
_DETAIL = [
    "The {place} shutters are open tonight and the cold comes in.",
    "A cat has taken up residence where I work and will not be moved.",
    "The bread here is bad, which is somehow comforting.",
    "Someone has been singing in the next room for an hour.",
    "The light on the water this evening was almost worth the walk.",
    "I have been sleeping badly, and the mornings are long.",
    "There is a bird that arrives at my window at the same hour every day, and I have begun to expect it.",
]
_CLOSE = [
    "That is all. It is not a request.",
    "I would rather you were here, but I am not asking.",
    "Answer or do not; I will know you read it.",
    "I am out of words now, and the rest would be decoration.",
    "If you come this way, the door is unlatched.",
]
_CLOSE_KNOWN = [
    "I will not keep you.",
    "There. It is said.",
    "Perhaps we will speak of it, or perhaps not.",
]
_CLOSE_PASSING = [
    "That is all I wanted to say.",
    "I will not trouble you again.",
]


def letter_fallback(world, from_cid: str, to_cid: str, tier: str,
                    seed=None) -> str:
    """A composed letter with a subject.

    It is built from the sender's own life — their project, their place, the last thing they were
    seen doing — and it says something to the recipient: a report and a question, a memory and an
    offer, or an answer. Bond tier decides how much is assumed; the Heir's own detail supplies the
    concrete object.
    """
    import random as _random

    nonce = len(getattr(world, "letters", []) or [])
    rng = _random.Random(seed if seed is not None else
                         (hash((from_cid, to_cid, world.clock.day, nonce)) & 0xFFFF))
    place = world.location_name(from_cid) or "the city"
    period = (getattr(world.clock, "period_name", "") or "hour").lower()
    project = ""
    try:
        from src.world.world_events import PROJECTS

        project = (PROJECTS.get(from_cid) or {}).get("title", "")
    except Exception:
        project = ""
    # Keep the title's article. Stripping it turned "What I am at is the spear that guards"
    # into "What I am at is spear that guards"; only the first letter is lowered so the title
    # reads mid-sentence.
    work = project[0].lower() + project[1:] if project else ""

    own = _OWN_DETAIL.get(from_cid) or ["The day went as days go."]
    detail = rng.choice(own).format(place=place, period=period).strip()
    # Normalise the sentence end so the joins below cannot produce "bad!, and ...".
    detail = detail.rstrip(".!?…") + "."
    try:
        their_place = world.location_name(to_cid) or "wherever you are"
    except Exception:
        their_place = "wherever you are"

    if tier == "passing":
        body = (f"{detail} I do not know whether this reaches you in {their_place}, and I have "
                f"no claim to make of you. If it does: the roads near {place} are passable.")
        return body

    opener = rng.choice([
        detail,
        f"{detail} It made me think of you.",
        f"You asked how things stand here. {detail}",
    ])

    middle = []
    if work:
        middle.append(rng.choice([
            f"What I am at is {work}; it is still unfinished, and I will not pretend otherwise.",
            f"I have made a little progress on {work}, which is more than last week.",
            f"I keep returning to {work}; it is not finished.",
            f"I have been working on {work} all {period}; it goes slowly.",
            f"My work on {work} has taken the whole {period}, and I have only myself to blame.",
        ]))
    if rng.random() < 0.35:
        middle.append(rng.choice([
            f"Whether you are still in {their_place} I cannot tell from here.",
            f"I do not know if this finds you in {their_place}.",
            f"I cannot tell from here whether you are still in {their_place}.",
        ]))

    if tier == "inner":
        closing = rng.choice([
            "Write when you can. Do not write if you cannot.",
            "I would rather hear one dull fact from you than nothing.",
            "If you come this way, the door is unlatched.",
            "Tell me one true thing, even a small one.",
        ])
    else:
        closing = rng.choice([
            "I will not keep you.",
            "There is nothing you owe me in reply.",
            "Send word if the road changes.",
        ])
    return " ".join([opener] + middle + [closing])


# ---------------------------------------------------------------- chronicle lines
# Same content every time — the Heir, the place, the act — but not the same frame, so a day of
# entries does not read as a generated table.
_ACTION_SHAPES = (
    "{name} at {place}: {action}",
    "{name}, in {place}: {action}",
    "{place} — {name}: {action}",
    "{name} ({place}): {action}",
    "{name} is at {place}. {action}",
)


def action_line(name: str, place: str, action: str, rng: random.Random) -> str:
    shape = _ACTION_SHAPES[rng.randrange(len(_ACTION_SHAPES))]
    return shape.format(name=name, place=place, action=action.strip())


def contact_block(cid: str) -> str:
    """How this Heir addresses the Trailblazer, and the habits of their messages."""
    from src.core.voice_specs import ADDRESS, MESSAGE_TELLS

    addr = ADDRESS.get(cid)
    if not addr:
        return ""
    caveat = "" if addr.get("verified") else " (approximate English rendering)"
    lines = [f"When you address the Trailblazer — which is not in every line — you call them "
             f"{addr['form_en']} ({addr['note']}){caveat}."]
    tells = MESSAGE_TELLS.get(cid)
    if tells:
        lines.append("Your messages have a few habits, but none of them every time: "
                     + "; ".join(tells[:2]) + ".")
    return "\n".join(lines)
