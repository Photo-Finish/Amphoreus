"""world_events.py — the living texture of the little Amphoreus.

Everything that makes the world feel *vivid* without scripting the Heirs:

- **Rumors & the visitor's echo** — the world notices you. When the star-stranger
  talks with a Heir, a rumor forms and spreads to adjacent Heirs (co-located),
  degrading as it travels ("Phainon told me the stranger spoke of strange
  knowledge…").
- **Teaching that spreads** — when one Heir is taught something from beyond the
  stars and accepts it, adjacent Heirs hear a *degraded* version secondhand, and
  may raise it in their next meeting with the visitor.
- **Dynamic relationships** — Heir↔Heir bonds drift with time, encounters and
  letters (a small per-pair delta overlay on the static canon registry).
- **Letters** — Heirs who are far apart may write to each other.
- **Life projects** — each Heir pursues a long-term, canon-grounded project that
  advances day by day and is logged at milestones.
- **Canon-checked NPCs** — named, *alive* figures (dead characters are never
  added) who colour each city's daily flavour and the Keeper's errands.
- **Black-tide surges** — a journey-mode-only world event: for a few days the
  tide stirs near the edge cities, darkening weather and the news.

All of this is pure data + logic. Nothing here authors an Heir's action.
"""

import random
import re
from typing import Dict, List, Optional

# --------------------------------------------------------------------- #
# Life projects — canon-grounded, long-term, per Heir.
# --------------------------------------------------------------------- #
PROJECTS: Dict[str, Dict] = {
    "aglaea": {"title": "The unbroken loom", "goal": "weave the city's threads back into a single pattern", "steps": 5},
    "anaxa": {"title": "A treatise on what is", "goal": "set down the Grove's truths before they are forgotten", "steps": 6},
    "castorice": {"title": "The garden of the still", "goal": "tend the graves and the mourning places of Aidonia", "steps": 5},
    "cerydra": {"title": "The scale rebalanced", "goal": "reaffirm the law of Okhema after the war", "steps": 5},
    "cipher": {"title": "One last locked door", "goal": "find the one vault even she has never opened", "steps": 4},
    "cyrene": {"title": "A story kept alive", "goal": "tell the old tales so the children remember", "steps": 4},
    "dan-heng-permansor-terrae": {"title": "The Archiver's record", "goal": "record Amphoreus as it truly was, and as it is now", "steps": 6},
    "evernight": {"title": "The garden of recollection", "goal": "gather the memories the world almost forgot", "steps": 5},
    "hyacine": {"title": "The healer's path", "goal": "teach the Twilight Courtyard's healing to a new generation", "steps": 5},
    "hysilens": {"title": "A song for the sea", "goal": "compose the requiem of the drowned city", "steps": 4},
    "mydei": {"title": "The spear that guards", "goal": "forge a new order of guardians for Kremnos", "steps": 5},
    "phainon": {"title": "A world at peace", "goal": "make sure the peace he fought for truly holds", "steps": 6},
    "tribbie": {"title": "A thousand questions", "goal": "collect the people's questions and carry them to the gates", "steps": 5},
}

# --------------------------------------------------------------------- #
# Canon-checked NPCs — ONLY characters who are alive and present in the
# sanctuary's era. (e.g. Gorgo and Krateros are NOT here: Mydei slew his
# father, and his mother died challenging Eurypon — dead characters never
# appear. Trianne is likewise absent.) Each has a home city and a flavour.
# --------------------------------------------------------------------- #
NPCS = [
    {"name": "Bartholos", "city": "Okhema", "role": "a merchant of odd goods and secrets",
     "flavor": "Bartholos trades in what others overlook, and pays his debts in information."},
    {"name": "Seliose", "city": "Grove of Epiphany", "role": "a gentle scholar of the Grove",
     "flavor": "Seliose keeps Hyacine's old notes and tends the Grove's quiet corners."},
    {"name": "Noldus", "city": "Janusopolis", "role": "a keeper of the gates",
     "flavor": "Noldus knows every threshold in Janusopolis and greets every traveler by name."},
    {"name": "Researcher Eikura Shuu", "city": "Okhema", "role": "a visiting researcher",
     "flavor": "Eikura Shuu studies Amphoreus' ruins and fills notebooks with tireless questions."},
    {"name": "Mem", "city": "Aedes Elysiae", "role": "a small companion who remembers for others",
     "flavor": "Mem drifts at the village's edge, holding memories the world has dropped."},
    {"name": "Theodosia", "city": "Styxia", "role": "a quiet undertaker's apprentice",
     "flavor": "Theodosia lays the departed to rest and speaks to them as she works."},
]

# --------------------------------------------------------------------- #
# Rumors & the visitor's echo
# --------------------------------------------------------------------- #
def add_rumor(world, character_id: str, text: str, source: str = ""):
    """Record a rumor in a Heir's ledger (freshest first, capped)."""
    ledger = world.rumors.setdefault(character_id, [])
    if len(text) > 220:
        text = text[:217] + "..."
    ledger.insert(0, {"text": text, "source": source, "fidelity": 1.0,
                      "ts": world.clock.format_short()})
    del ledger[6:]  # keep the six most recent


def rumors_for(world, character_id: str, limit: int = 3) -> List[str]:
    """The freshest rumors this Heir currently believes (fidelity >= 0.35)."""
    out = []
    for r in world.rumors.get(character_id, []):
        if r.get("fidelity", 1.0) >= 0.35 and len(out) < limit:
            out.append(r["text"])
    return out


def _nest_depth(text: str) -> int:
    """How many hands a rumor has passed through ('told me' hops)."""
    return text.count("told me:")


def spread_rumors(world, from_cid: str, to_cid: str):
    """One Heir tells another what they've heard; the telling degrades it.
    Nested tellings are capped at two hops so chains cannot grow forever."""
    if from_cid == to_cid:
        return
    for r in world.rumors.get(from_cid, [])[:3]:
        fidelity = r.get("fidelity", 1.0) * 0.7
        if fidelity < 0.35:
            continue
        text = r["text"]
        if _nest_depth(text) < 2:
            text = f"{world.name_of(from_cid)} told me: {text}"
        else:
            text = text[:160]
        add_rumor(world, to_cid, text, source=from_cid)
        # keep fidelity from the original rumor, not reset
        for rr in world.rumors.get(to_cid, []):
            if rr["text"] == text:
                rr["fidelity"] = fidelity
                break


def visitor_echo(world, character_id: str, note: str) -> str:
    """After the star-stranger talks with a Heir, the world notices.
    At most one echo per Heir per day — the world does not gossip about
    every word — and repeated flashes are deduped."""
    today = world.clock.format_short()
    if world.visitor_echo_ts.get(character_id) == today:
        return ""
    world.visitor_echo_ts[character_id] = today
    rumor = (f"The star-stranger met with {world.name_of(character_id)} — {note}")
    add_rumor(world, character_id, rumor, source="the star-stranger")
    # the Keeper's news catches it
    flash = world.ambient.setdefault("news_flash", [])
    if len(flash) < 5 and not any(f.get("text") == rumor for f in flash):
        flash.append({"text": rumor, "ts": today})
    return rumor


def teaching_rumor(world, character_id: str, topic: str):
    """A taught-and-accepted thing spreads (degraded) to adjacent Heirs."""
    rumor = (f"the star-stranger taught {world.name_of(character_id)} something "
             f"of the world beyond the stars — {topic}")
    add_rumor(world, character_id, rumor, source="the star-stranger")
    record_learning(world, character_id, topic, source="the star-stranger")
    for other in adjacent(world, character_id):
        spread_rumors(world, character_id, other)
        record_learning(world, other, topic,
                        source=world.name_of(character_id), secondhand=True)


def record_learning(world, character_id: str, topic: str, source: str = "",
                    secondhand: bool = False):
    """A thing the Heir has been taught or told of the world beyond the stars.
    It persists (no decay) so it can surface again weeks later — firsthand
    knowledge outranks secondhand, and a repeated hearing refreshes it. The
    same learning also widens the Heir's knowledge bank (src/core/horizons.py)."""
    try:
        from src.core import horizons as _hz
        _hz.record(world, None, character_id, topic, source=source,
                   kind=("shared" if secondhand else "taught"))
    except Exception:
        pass
    ledger = world.learned.setdefault(character_id, [])
    for item in ledger:
        if item["topic"].lower() == topic.lower():
            if not item.get("secondhand"):
                return  # already holds it firsthand — nothing to improve
            if not secondhand:
                item["secondhand"] = False
            item["ts"] = world.clock.format_short()
            item["source"] = source
            return
    ledger.insert(0, {"topic": topic, "source": source,
                      "secondhand": secondhand,
                      "ts": world.clock.format_short()})
    del ledger[8:]  # keep the eight most recent


def learned_items(world, character_id: str, limit: int = 3) -> List[Dict]:
    """Raw ledger entries (for spreading during encounters)."""
    return world.learned.get(character_id, [])[:limit]


def learned_for(world, character_id: str, limit: int = 3) -> List[str]:
    """Readable lines for the Heir's perception / chat context."""
    out = []
    for item in world.learned.get(character_id, []):
        if len(out) >= limit:
            break
        if item.get("secondhand"):
            src = f" from {item['source']}" if item.get("source") else ""
            out.append(f"You were told of {item['topic']}{src} — secondhand, not fully")
        else:
            out.append(f"You were taught {item['topic']} by the star-stranger")
    return out


def adjacent(world, character_id: str) -> List[str]:
    """Heirs physically in the same city as `character_id` (not travelling)."""
    loc = world.location_name(character_id)
    return [c for c in world.agents_at(loc) if c != character_id
            and not world.is_traveling(c)]


# --------------------------------------------------------------------- #
# Dynamic relationships (a small drift overlay on the canon registry)
# --------------------------------------------------------------------- #
def adjust_relationship(world, a: str, b: str, delta: int):
    key = "|".join(sorted([a, b]))
    cur = world.relationship_delta.get(key, 0)
    world.relationship_delta[key] = max(-3, min(3, cur + delta))


def relationship_delta_of(world, a: str, b: str) -> int:
    return world.relationship_delta.get("|".join(sorted([a, b])), 0)


def relationships_block(world) -> str:
    """A compact 'how your bonds stand' block for the chat (drift overlay)."""
    lines = []
    for key, delta in world.relationship_delta.items():
        if delta == 0:
            continue
        a, b = key.split("|")
        na, nb = world.name_of(a), world.name_of(b)
        if delta > 0:
            lines.append(f"- You and {nb} have grown closer of late (bond +{delta}).")
        else:
            lines.append(f"- You and {nb} have drifted apart of late (bond {delta}).")
    if lines:
        return "# How your bonds stand\n" + "\n".join(lines)
    return ""


# --------------------------------------------------------------------- #
# Letters
# --------------------------------------------------------------------- #
def compose_letter(world, from_cid: str, to_cid: str, text: str):
    """A letter between Heirs — logged, kept, remembered by both."""
    entry = {
        "from": from_cid, "to": to_cid,
        "from_name": world.name_of(from_cid), "to_name": world.name_of(to_cid),
        "text": text, "ts": world.clock.format_short(),
    }
    world.letters.append(entry)
    del world.letters[:-30]
    return entry


def _norm(name: str) -> str:
    return "".join(ch for ch in (name or "").lower() if ch.isalnum())


def canon_bond(world, a: str, b: str) -> bool:
    """Do these two Heirs share a bond in the canon registry? (read-only —
    the static registry itself is never modified.)"""
    try:
        from src.core.relationships import HEIR_RELATIONSHIPS
    except Exception:
        return False
    na, nb = _norm(world.name_of(a)), _norm(world.name_of(b))
    for e in HEIR_RELATIONSHIPS.get(a, []):
        if _norm(e.get("name")) == nb:
            return True
    for e in HEIR_RELATIONSHIPS.get(b, []):
        if _norm(e.get("name")) == na:
            return True
    return False


def is_legacy_letter(text: str) -> bool:
    """True for a letter produced by the removed template system.

    Those five templates all began "`Name writes: …`" with a stock aphorism. They are still in
    the persisted state; the Monitor must not present them as the current engine's voice.
    """
    low = (text or "").lower()
    return " writes: " in low or low.startswith(("i think of you often", "there is a quiet i have been keeping"))


def letter_text(world, from_cid: str, to_cid: str, llm=None) -> str:
    """A letter in the sender's own voice.

    A model writes it when one is available — with the register, the bond and the hour in
    front of it — and the composed fallback takes over otherwise. Either way there is no
    fixed sentence frame: the old version had five templates and prefixed every one with
    "`{sender} writes:`", which is exactly the machine cadence this avoids.
    """
    from src.core import voice as _voice
    from src.world import social as _social

    tier = _social.ties().tier(from_cid, to_cid) if from_cid != to_cid else "inner"
    project = (PROJECTS.get(from_cid) or {}).get("title", "")
    place = world.location_name(from_cid) or "the city"
    period = getattr(world.clock, "period_name", "") or "hour"
    if llm is not None:
        try:
            detail = _voice_detail(world, from_cid)
            anchors = letter_anchors(world, from_cid, to_cid)
            prompt = _voice.letter_prompt(
                from_cid, world.name_of(from_cid), world.name_of(to_cid), tier,
                place, period, project or "work I cannot put down", detail)
            prompt += (
                "\n\nThe letter must be *about* something: name one concrete thing from the "
                "sender's life — " + "; ".join(anchors[:3]) + " — and say what you think or ask "
                "about the recipient. No aphorisms, no generic comfort, no sentence that could be "
                "sent to anyone.")
            text = llm.chat(
                [{"role": "system", "content": "You write as one person to another."},
                 {"role": "user", "content": prompt}],
                temperature=0.95, max_tokens=220).strip()
            text = " ".join(text.split())
            if _voice.accept_letter(text) and _meaningful(text, anchors):
                return text
        except Exception:
            pass
    fallback = _voice.letter_fallback(world, from_cid, to_cid, tier)
    anchors = letter_anchors(world, from_cid, to_cid)
    if not _meaningful(fallback, anchors):
        # a composed letter that names nothing is not a letter; anchor it in the real situation
        anchor = anchors[0] if anchors else "the work on my table"
        fallback = (f"{fallback.rstrip()} I keep coming back to {anchor.lower()} — that is where "
                    f"my days have gone.")
    return fallback


def letter_anchors(world, from_cid: str, to_cid: str) -> list[str]:
    """Concrete things a real letter would be about: the sender's work, place and last act."""
    anchors = []
    project = (PROJECTS.get(from_cid) or {}).get("title", "")
    if project:
        anchors.append(project)
    place = world.location_name(from_cid)
    if place:
        anchors.append(place)
    try:
        rows = world.recent_events_text(limit=6).splitlines()
    except Exception:
        rows = []
    for row in reversed(rows):
        name = world.name_of(from_cid)
        if name and name in row and len(row) > 20:
            anchors.append(row.split("—")[-1].strip()[:90])
            break
    seen, ordered = set(), []
    for a in anchors:
        if a.lower() not in seen:
            seen.add(a.lower())
            ordered.append(a)
    return ordered


# Words that do not make a letter "about" anything on their own. Used when matching an anchor
# by its content words instead of requiring the whole title verbatim.
_ANCHOR_STOP = frozenset("""
a an and are as at be been but by did do does for from had has have he her him his how i if in
into is it its me my no nor not of on or our ours out over she so some such than that the their
theirs them then there these they this those to too under up us was we were what when where which
while who whom why will with would you your yours still just also only more most very much many
any all each every other another own same both few one last
""".split())


def _anchor_tokens(anchor: str) -> set:
    """The distinctive content words of one anchor (a project title, place or last act)."""
    toks = set()
    for word in re.findall(r"[a-z][a-z'\-]{2,}", (anchor or "").lower()):
        word = word.strip("'-")
        if word.endswith("'s"):
            word = word[:-2]
        if len(word) >= 3 and word not in _ANCHOR_STOP:
            toks.add(word)
    return toks


def _meaningful(text: str, anchors: list[str]) -> bool:
    """A letter must touch a concrete thing from its own situation.

    An anchor matches verbatim or by its distinctive content words: a letter that says "I keep
    returning to the loom" is about *The unbroken loom* even though it does not repeat the title,
    and the audit's well-behaved model is allowed to paraphrase instead of quoting.
    """
    low = (text or "").lower()
    if len(low.split()) < 12:
        return False
    for anchor in anchors or []:
        a = (anchor or "").lower().strip()
        if len(a) > 3 and a in low:
            return True
        toks = _anchor_tokens(anchor)
        if toks and any(t in low for t in toks):
            return True
    return False


def _voice_detail(world, cid: str) -> str:
    """One true thing from the sender's own life, to give the letter a floor."""
    try:
        loc = world.location_name(cid)
        here = [world.name_of(a) for a in world.agents_at(loc) if a != cid][:2]
        if here:
            return f"{' and '.join(here)} {'is' if len(here) == 1 else 'are'} here at the moment"
        return f"the {getattr(world.clock, 'period_name', 'hour').lower()} is quiet and I am alone in {loc}"
    except Exception:
        return "the day has been long"


# --------------------------------------------------------------------- #
# Life projects — canon-grounded, long-term, per Heir.
# --------------------------------------------------------------------- #
PROJECTS: Dict[str, Dict] = {
    "aglaea": {"title": "The unbroken loom", "goal": "weave the city's threads back into a single pattern", "steps": 5},
    "anaxa": {"title": "A treatise on what is", "goal": "set down the Grove's truths before they are forgotten", "steps": 6},
    "castorice": {"title": "The garden of the still", "goal": "tend the graves and the mourning places of Aidonia", "steps": 5},
    "cerydra": {"title": "The scale rebalanced", "goal": "reaffirm the law of Okhema after the war", "steps": 5},
    "cipher": {"title": "One last locked door", "goal": "find the one vault even she has never opened", "steps": 4},
    "cyrene": {"title": "A story kept alive", "goal": "tell the old tales so the children remember", "steps": 4},
    "dan-heng-permansor-terrae": {"title": "The Archiver's record", "goal": "record Amphoreus as it truly was, and as it is now", "steps": 6},
    "evernight": {"title": "The garden of recollection", "goal": "gather the memories the world almost forgot", "steps": 5},
    "hyacine": {"title": "The healer's path", "goal": "teach the Twilight Courtyard's healing to a new generation", "steps": 5},
    "hysilens": {"title": "A song for the sea", "goal": "compose the requiem of the drowned city", "steps": 4},
    "mydei": {"title": "The spear that guards", "goal": "forge a new order of guardians for Kremnos", "steps": 5},
    "phainon": {"title": "A world at peace", "goal": "make sure the peace he fought for truly holds", "steps": 6},
    "tribbie": {"title": "A thousand questions", "goal": "collect the people's questions and carry them to the gates", "steps": 5},
}

# --------------------------------------------------------------------- #
# Canon-checked NPCs — ONLY characters who are alive and present in the
# sanctuary's era. (e.g. Gorgo and Krateros are NOT here: Mydei slew his
# father, and his mother died challenging Eurypon — dead characters never
# appear. Trianne is likewise absent.) Each has a home city and a flavour.
# --------------------------------------------------------------------- #
NPCS = [
    {"name": "Bartholos", "city": "Okhema", "role": "a merchant of odd goods and secrets",
     "flavor": "Bartholos trades in what others overlook, and pays his debts in information."},
    {"name": "Seliose", "city": "Grove of Epiphany", "role": "a gentle scholar of the Grove",
     "flavor": "Seliose keeps Hyacine's old notes and tends the Grove's quiet corners."},
    {"name": "Noldus", "city": "Janusopolis", "role": "a keeper of the gates",
     "flavor": "Noldus knows every threshold in Janusopolis and greets every traveler by name."},
    {"name": "Researcher Eikura Shuu", "city": "Okhema", "role": "a visiting researcher",
     "flavor": "Eikura Shuu studies Amphoreus' ruins and fills notebooks with tireless questions."},
    {"name": "Mem", "city": "Aedes Elysiae", "role": "a small companion who remembers for others",
     "flavor": "Mem drifts at the village's edge, holding memories the world has dropped."},
    {"name": "Theodosia", "city": "Styxia", "role": "a quiet undertaker's apprentice",
     "flavor": "Theodosia lays the departed to rest and speaks to them as she works."},
]

# --------------------------------------------------------------------- #
# Rumors & the visitor's echo
# --------------------------------------------------------------------- #
def add_rumor(world, character_id: str, text: str, source: str = ""):
    """Record a rumor in a Heir's ledger (freshest first, capped)."""
    ledger = world.rumors.setdefault(character_id, [])
    if len(text) > 220:
        text = text[:217] + "..."
    ledger.insert(0, {"text": text, "source": source, "fidelity": 1.0,
                      "ts": world.clock.format_short()})
    del ledger[6:]  # keep the six most recent


def rumors_for(world, character_id: str, limit: int = 3) -> List[str]:
    """The freshest rumors this Heir currently believes (fidelity >= 0.35)."""
    out = []
    for r in world.rumors.get(character_id, []):
        if r.get("fidelity", 1.0) >= 0.35 and len(out) < limit:
            out.append(r["text"])
    return out


def _nest_depth(text: str) -> int:
    """How many hands a rumor has passed through ('told me' hops)."""
    return text.count("told me:")


def spread_rumors(world, from_cid: str, to_cid: str):
    """One Heir tells another what they've heard; the telling degrades it.
    Nested tellings are capped at two hops so chains cannot grow forever."""
    if from_cid == to_cid:
        return
    for r in world.rumors.get(from_cid, [])[:3]:
        fidelity = r.get("fidelity", 1.0) * 0.7
        if fidelity < 0.35:
            continue
        text = r["text"]
        if _nest_depth(text) < 2:
            text = f"{world.name_of(from_cid)} told me: {text}"
        else:
            text = text[:160]
        add_rumor(world, to_cid, text, source=from_cid)
        # keep fidelity from the original rumor, not reset
        for rr in world.rumors.get(to_cid, []):
            if rr["text"] == text:
                rr["fidelity"] = fidelity
                break


def visitor_echo(world, character_id: str, note: str) -> str:
    """After the star-stranger talks with a Heir, the world notices.
    At most one echo per Heir per day — the world does not gossip about
    every word — and repeated flashes are deduped."""
    today = world.clock.format_short()
    if world.visitor_echo_ts.get(character_id) == today:
        return ""
    world.visitor_echo_ts[character_id] = today
    rumor = (f"The star-stranger met with {world.name_of(character_id)} — {note}")
    add_rumor(world, character_id, rumor, source="the star-stranger")
    # the Keeper's news catches it
    flash = world.ambient.setdefault("news_flash", [])
    if len(flash) < 5 and not any(f.get("text") == rumor for f in flash):
        flash.append({"text": rumor, "ts": today})
    return rumor


def teaching_rumor(world, character_id: str, topic: str):
    """A taught-and-accepted thing spreads (degraded) to adjacent Heirs."""
    rumor = (f"the star-stranger taught {world.name_of(character_id)} something "
             f"of the world beyond the stars — {topic}")
    add_rumor(world, character_id, rumor, source="the star-stranger")
    record_learning(world, character_id, topic, source="the star-stranger")
    for other in adjacent(world, character_id):
        spread_rumors(world, character_id, other)
        record_learning(world, other, topic,
                        source=world.name_of(character_id), secondhand=True)


def record_learning(world, character_id: str, topic: str, source: str = "",
                    secondhand: bool = False):
    """A thing the Heir has been taught or told of the world beyond the stars.
    It persists (no decay) so it can surface again weeks later — firsthand
    knowledge outranks secondhand, and a repeated hearing refreshes it. The
    same learning also widens the Heir's knowledge bank (src/core/horizons.py)."""
    try:
        from src.core import horizons as _hz
        _hz.record(world, None, character_id, topic, source=source,
                   kind=("shared" if secondhand else "taught"))
    except Exception:
        pass
    ledger = world.learned.setdefault(character_id, [])
    for item in ledger:
        if item["topic"].lower() == topic.lower():
            if not item.get("secondhand"):
                return  # already holds it firsthand — nothing to improve
            if not secondhand:
                item["secondhand"] = False
            item["ts"] = world.clock.format_short()
            item["source"] = source
            return
    ledger.insert(0, {"topic": topic, "source": source,
                      "secondhand": secondhand,
                      "ts": world.clock.format_short()})
    del ledger[8:]  # keep the eight most recent


def learned_items(world, character_id: str, limit: int = 3) -> List[Dict]:
    """Raw ledger entries (for spreading during encounters)."""
    return world.learned.get(character_id, [])[:limit]


def learned_for(world, character_id: str, limit: int = 3) -> List[str]:
    """Readable lines for the Heir's perception / chat context."""
    out = []
    for item in world.learned.get(character_id, []):
        if len(out) >= limit:
            break
        if item.get("secondhand"):
            src = f" from {item['source']}" if item.get("source") else ""
            out.append(f"You were told of {item['topic']}{src} — secondhand, not fully")
        else:
            out.append(f"You were taught {item['topic']} by the star-stranger")
    return out


def adjacent(world, character_id: str) -> List[str]:
    """Heirs physically in the same city as `character_id` (not travelling)."""
    loc = world.location_name(character_id)
    return [c for c in world.agents_at(loc) if c != character_id
            and not world.is_traveling(c)]


# --------------------------------------------------------------------- #
# Dynamic relationships (a small drift overlay on the canon registry)
# --------------------------------------------------------------------- #
def adjust_relationship(world, a: str, b: str, delta: int):
    key = "|".join(sorted([a, b]))
    cur = world.relationship_delta.get(key, 0)
    world.relationship_delta[key] = max(-3, min(3, cur + delta))


def relationship_delta_of(world, a: str, b: str) -> int:
    return world.relationship_delta.get("|".join(sorted([a, b])), 0)


def relationships_block(world) -> str:
    """A compact 'how your bonds stand' block for the chat (drift overlay)."""
    lines = []
    for key, delta in world.relationship_delta.items():
        if delta == 0:
            continue
        a, b = key.split("|")
        na, nb = world.name_of(a), world.name_of(b)
        if delta > 0:
            lines.append(f"- You and {nb} have grown closer of late (bond +{delta}).")
        else:
            lines.append(f"- You and {nb} have drifted apart of late (bond {delta}).")
    if lines:
        return "# How your bonds stand\n" + "\n".join(lines)
    return ""


# --------------------------------------------------------------------- #
# Letters
# --------------------------------------------------------------------- #
def compose_letter(world, from_cid: str, to_cid: str, text: str):
    """A letter between Heirs — logged, kept, remembered by both."""
    entry = {
        "from": from_cid, "to": to_cid,
        "from_name": world.name_of(from_cid), "to_name": world.name_of(to_cid),
        "text": text, "ts": world.clock.format_short(),
    }
    world.letters.append(entry)
    del world.letters[:-30]
    return entry


def _norm(name: str) -> str:
    return "".join(ch for ch in (name or "").lower() if ch.isalnum())


def canon_bond(world, a: str, b: str) -> bool:
    """Do these two Heirs share a bond in the canon registry? (read-only —
    the static registry itself is never modified.)"""
    try:
        from src.core.relationships import HEIR_RELATIONSHIPS
    except Exception:
        return False
    na, nb = _norm(world.name_of(a)), _norm(world.name_of(b))
    for e in HEIR_RELATIONSHIPS.get(a, []):
        if _norm(e.get("name")) == nb:
            return True
    for e in HEIR_RELATIONSHIPS.get(b, []):
        if _norm(e.get("name")) == na:
            return True
    return False



# --------------------------------------------------------------------- #
# Life projects
# --------------------------------------------------------------------- #
def project_progress(world, character_id: str) -> int:
    return world.project_progress.get(character_id, 0)


def project_info(world, character_id: str) -> Optional[Dict]:
    p = PROJECTS.get(character_id)
    if not p:
        return None
    return {
        "title": p["title"], "goal": p["goal"],
        "steps": p["steps"],
        "progress": project_progress(world, character_id),
    }


def advance_projects(world) -> List[str]:
    """Advance each Heir's project by one step now and then. Returns milestone
    lines for the Chronicle (a completed project restarts at a new stage)."""
    milestones: List[str] = []
    for cid, p in PROJECTS.items():
        if random.random() < 0.6:  # not every day — life is uneven
            continue
        cur = world.project_progress.get(cid, 0)
        cur += 1
        world.project_progress[cid] = cur
        if cur >= p["steps"]:
            milestones.append(
                f"{world.name_of(cid)} reaches a milestone in \"{p['title']}\" — "
                f"{p['goal']}."
            )
            world.project_progress[cid] = 0  # the work continues, renewed
    return milestones


# --------------------------------------------------------------------- #
# Black-tide surges — journey mode only (the aftermath is at peace)
# --------------------------------------------------------------------- #
SURGE_DAYS = 3
EDGE_CITIES = ["Castrum Kremnos", "Styxia", "Aidonia", "Vortex of Genesis"]


def surges_enabled() -> bool:
    """Surges are a journey-mode option: in the aftermath the world is at peace."""
    import os
    return os.environ.get("SANCTUARY_MODE", "journey") != "aftermath"


def maybe_surge(world, chance: float = 0.12) -> Optional[Dict]:
    """Roll whether the black tide stirs today (journey mode only, and only
    when the visitor-mode toggle for the live tide is switched on)."""
    if not surges_enabled():
        return None
    if not getattr(world, "black_tide_enabled", True):  # A2 — optional toggle
        return None
    if surge_active(world):
        return world.surge
    if random.random() >= chance:
        return None
    cities = random.sample(EDGE_CITIES, k=random.randint(1, 2))
    world.surge = {"active": True, "remaining": SURGE_DAYS, "cities": cities}
    return world.surge


def surge_active(world) -> bool:
    return bool(world.surge and world.surge.get("active"))


def surge_text(world) -> str:
    if not surge_active(world):
        return ""
    cities = ", ".join(world.surge["cities"])
    return (f"The black tide stirs along {cities}. The sky darkens; the Keeper "
            f"calls the Heirs to be wary. {world.surge['remaining']} day(s) remain.")


def advance_surge(world):
    if not surge_active(world):
        return
    world.surge["remaining"] -= 1
    if world.surge["remaining"] <= 0:
        world.surge = {"active": False, "remaining": 0, "cities": []}
