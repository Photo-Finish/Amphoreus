# -*- coding: utf-8 -*-
"""Anecdotes: small authored events the Heirs are caught in the middle of.

Design study: `docs/ANECDOTE-DESIGN.md`. The shape, in one sentence: a Heir is already
somewhere doing something, the visitor interrupts, one concrete thing is slightly wrong,
and the Heir answers it in the way only they would — leaving a stamp, a memory, and
sometimes a mark on the world.

Division of labour (operator's decision, 2026-12-01):
  * the **decks** below are authored by hand — canon control lives here;
  * the **text** of a scene is generated, in the phone register measured in
    `docs/STYLE-IN-GAME-MESSAGES.md` (short lines, one question, a concrete object);
  * **stamps** are the public surface; the full archive is an administrator view;
  * every anecdote writes a **bond memory**, so the relationship system sees it;
  * **traces** fade, weighted by significance — weight 9+ never fades.
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path
from typing import Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "world_runtime"
ANECDOTES_FILE = RUNTIME / "anecdotes.jsonl"
TRACES_FILE = RUNTIME / "traces.json"

# weight: 1..10 — how strongly the moment impresses itself on the Heir and the world.
# 9+ never fades; below that a trace fades over (18 + weight * 12) in-world days.
PERMANENT_WEIGHT = 9

DECKS: Dict[str, List[dict]] = {
    "aglaea": [
        {"title": "Gold leaf", "task": "weaving a thread for a merchant's petition",
         "obstacle": "the gold leaf on the seal is flaking, and the petition is due at noon",
         "trace": "a re-sealed petition on the council table", "weight": 4},
        {"title": "The inspection that was not", "task": "inspecting a warehouse of wool that "
         "nobody has counted since the war",
         "obstacle": "the wool has been counted twice, by two clerks, with two different answers",
         "trace": "two contradictory inventories, both sealed", "weight": 3,
         "tone": "light"},
        {"title": "A thread that will not take", "task": "dyeing a length of thread for a wedding",
         "obstacle": "the dye will not hold, and the bride is waiting in the next room",
         "trace": "a wedding thread in the wrong shade, kept in a drawer", "weight": 7},
        {"title": "Two letters", "task": "answering a letter from Kremnos",
         "obstacle": "the letter says one thing and the envoy says another",
         "trace": "a second letter, unsent, in her desk", "weight": 8},
        {"title": "The weaver's hands", "task": "teaching a novice to hold the shuttle",
         "obstacle": "the novice's hands shake, and Aglaea's own are tired",
         "trace": "a crooked practice square pinned to the loom", "weight": 5},
        {"title": "A name for the thread", "task": "naming a new weave",
         "obstacle": "every name she tries sounds like a promise she cannot keep",
         "trace": "a name chalked on the loom frame", "weight": 6},
    ],
    "mydei": [
        {"title": "The drill that did not start", "task": "drilling a squad that has not slept",
         "obstacle": "the squad is asleep standing up, in perfect formation",
         "trace": "a squad sleeping upright, in ranks", "weight": 3, "tone": "light"},
        {"title": "A recruit who flinches", "task": "drilling the Kremnos guard",
         "obstacle": "the youngest flinches from every raised blade",
         "trace": "a training yard with one post pulled from the ground", "weight": 5},
        {"title": "The lion in the yard", "task": "trying to move a lion out of the gate",
         "obstacle": "the lion has decided the gate is its own",
         "trace": "a gate half-blocked by a sleeping lion", "weight": 6},
        {"title": "A nicked blade", "task": "sharpening his own sword in the evening",
         "obstacle": "the edge is chipped, and there is no smith awake",
         "trace": "a chipped sword left on the whetstone", "weight": 4},
        {"title": "The wall's weak stone", "task": "walking the Kremnos wall",
         "obstacle": "one stone is loose, and nobody will admit who set it",
         "trace": "a new stone, badly matched, in the wall", "weight": 7},
        {"title": "Ask the guard", "task": "hearing a complaint against his own officer",
         "obstacle": "the complaint is true, and the officer is his friend",
         "trace": "an officer's sash hanging from a nail", "weight": 8},
    ],
    "castorice": [
        {"title": "Name misspelt", "task": "tending the shrine's tablets",
         "obstacle": "one name is misspelt, and the family is coming at dusk",
         "trace": "a tablet with the stone ground back and recut", "weight": 7},
        {"title": "Flowers that wilt", "task": "bringing flowers to the shrine",
         "obstacle": "they wilt overnight, every night, whatever she does",
         "trace": "a jar of water and stems at the shrine step", "weight": 4},
        {"title": "What dying is", "task": "sitting with a child who asked the question",
         "obstacle": "the child wants an answer and she has only an honest one",
         "trace": "a small bunch of flowers tied with grass", "weight": 9},
        {"title": "The last candle", "task": "keeping the shrine lit",
         "obstacle": "the last candle is too short for the night",
         "trace": "a candle stub on the step", "weight": 5},
        {"title": "A butterfly in the hall", "task": "sweeping the shrine hall",
         "obstacle": "a butterfly keeps returning to the same corner",
         "trace": "a corner left unswept", "weight": 6},
    ],
    "phainon": [
        {"title": "The gate stays shut", "task": "talking down a crowd at the lower gate",
         "obstacle": "they want a promise he is not sure he can keep",
         "trace": "the lower gate, barred from the inside", "weight": 7},
        {"title": "A lamp gone out", "task": "walking the chapel lamps",
         "obstacle": "one lamp will not light, and it is the one they watch",
         "trace": "a cold lamp in the chapel row", "weight": 5},
        {"title": "The promise list", "task": "keeping a list of promises",
         "obstacle": "one promise was made to someone who has since left",
         "trace": "a list with one line struck through", "weight": 8},
        {"title": "Too much light", "task": "carrying a message through the market",
         "obstacle": "everyone wants to stop him, and the message is late",
         "trace": "a dropped message ribbon in the square", "weight": 4},
        {"title": "What the Light says", "task": "listening to someone who hears the Light",
         "obstacle": "the voice tells them something he would rather not repeat",
         "trace": "a burned message in the chapel grate", "weight": 9},
    ],
    "tribbie": [
        {"title": "Tally that disagrees", "task": "counting pilgrims at the Century Gate",
         "obstacle": "the tally disagrees with itself, twice",
         "trace": "a counting board with two totals", "weight": 4},
        {"title": "The gate that sticks", "task": "opening the Century Gate",
         "obstacle": "it sticks halfway, and someone is waiting outside",
         "trace": "a gate left ajar", "weight": 6},
        {"title": "A pilgrim with no name", "task": "registering a pilgrim",
         "obstacle": "the pilgrim cannot remember their name",
         "trace": "a blank line in the pilgrim roll", "weight": 8},
        {"title": "Do we knock", "task": "waiting outside a closed door",
         "obstacle": "the door is closed and the person inside is not answering",
         "trace": "chalk marks on the doorframe", "weight": 3},
        {"title": "The small bell", "task": "ringing the hour bell",
         "obstacle": "the bell rings one too many times",
         "trace": "a bell rope tied off short", "weight": 5},
    ],
    "cipher": [
        {"title": "The honest errand", "task": "collecting a debt the debtor has already paid",
         "obstacle": "the debtor insists on paying again, cheerfully, to prove a point",
         "trace": "a debt paid twice, recorded once", "weight": 3, "tone": "light"},
        {"title": "The wrong pocket", "task": "making change for a customer",
         "obstacle": "the change is short, and she is sure the customer knows",
         "trace": "a coin left on the counter", "weight": 5},
        {"title": "A mask with no eyes", "task": "repairing a mask for the guild",
         "obstacle": "the mask has no eye holes, and the buyer asked for none",
         "trace": "a finished mask on the guild table", "weight": 6},
        {"title": "The guild's cut", "task": "counting the guild's takings",
         "obstacle": "the takings are short by exactly one coin",
         "trace": "a scratched tally on the strongbox", "weight": 7},
        {"title": "Who was watching", "task": "shadowing a stranger",
         "obstacle": "the stranger is shadowing her back",
         "trace": "a chalk mark on a tavern wall", "weight": 8},
        {"title": "The good knife", "task": "sharpening a knife she keeps",
         "obstacle": "the knife is better than her work and she knows it",
         "trace": "a knife left with a new edge", "weight": 4},
    ],
    "hyacine": [
        {"title": "The wrong herb", "task": "mixing a remedy in the clinic",
         "obstacle": "the herb jar is mislabelled, and the patient has already taken one dose",
         "trace": "a relabelled jar on the shelf", "weight": 8},
        {"title": "A fever that breaks", "task": "sitting with a child through a fever",
         "obstacle": "the fever breaks at dawn and she has not slept",
         "trace": "a folded blanket by the cot", "weight": 6},
        {"title": "The price of medicine", "task": "arguing with a merchant over a price",
         "obstacle": "the merchant's price is fair and the patient is poor",
         "trace": "a ledger with one entry unpaid", "weight": 7},
        {"title": "A needle too dull", "task": "stitching a wound",
         "obstacle": "the needle is dull and there is no time to reforge it",
         "trace": "a bent needle kept in a tin", "weight": 5},
        {"title": "Where it hurts", "task": "asking a patient where it hurts",
         "obstacle": "the patient says \u201ceverywhere\u201d, and means it",
         "trace": "a chart with too many notes", "weight": 4},
    ],
    "cerydra": [
        {"title": "A law with a hole", "task": "reading a statute aloud",
         "obstacle": "the statute has a hole in it, and a case depends on the hole",
         "trace": "a statute book with the margin scored", "weight": 8},
        {"title": "Two witnesses", "task": "hearing two accounts",
         "obstacle": "both are telling the truth and they contradict",
         "trace": "two statements, both kept", "weight": 7},
        {"title": "The gavel cracks", "task": "closing a hearing",
         "obstacle": "the gavel splits on the last strike",
         "trace": "a split gavel on the bench", "weight": 3},
        {"title": "A child in the gallery", "task": "deciding whether a child may speak",
         "obstacle": "the child is the only one who saw",
         "trace": "a small stool placed in the gallery", "weight": 9},
        {"title": "Ordering the queue", "task": "settling who goes first",
         "obstacle": "the queue has decided its own order",
         "trace": "a rope strung to hold a line", "weight": 4},
    ],
    "cyrene": [
        {"title": "A memory on the stair", "task": "sitting on the temple stair",
         "obstacle": "someone left a keepsake there and will come back for it",
         "trace": "a keepsake under the stair rail", "weight": 7},
        {"title": "The star that moved", "task": "watching a star over the courtyard",
         "obstacle": "the star has moved, and no one else has noticed",
         "trace": "a mark on the courtyard floor", "weight": 6},
        {"title": "A name in the dust", "task": "writing names in the dust",
         "obstacle": "the wind erases them faster than she can write",
         "trace": "a cleared patch of dust", "weight": 5},
        {"title": "What she forgets", "task": "recalling a face",
         "obstacle": "the face slips away every time she reaches for it",
         "trace": "a sketch with no features", "weight": 9},
        {"title": "Flower for the gate", "task": "bringing a flower to the gate",
         "obstacle": "the gatekeeper says no flowers past the threshold",
         "trace": "a flower left on the threshold", "weight": 4},
    ],
    "hysilens": [
        {"title": "Ink in the damp", "task": "keeping the tide records",
         "obstacle": "the ink runs in the damp and the last page is lost",
         "trace": "a tide ledger with one drowned page", "weight": 6},
        {"title": "A bell beneath the water", "task": "listening for a bell at sea",
         "obstacle": "the bell rings at the wrong hour",
         "trace": "a half-heard note noted at the margin", "weight": 8},
        {"title": "Half a song", "task": "teaching a song to the ferrymen",
         "obstacle": "she remembers only half of it",
         "trace": "a song with a missing verse on the harbour post", "weight": 5},
        {"title": "Salt on the charts", "task": "mending sea charts",
         "obstacle": "salt has eaten a whole coastline off the chart",
         "trace": "a chart with a redrawn edge", "weight": 4},
        {"title": "The tide against the market", "task": "warning the market of the tide",
         "obstacle": "the market says the tide is early every year",
         "trace": "a market row moved inland", "weight": 7},
    ],
    "evernight": [
        {"title": "A lamp at the night market", "task": "walking the night market",
         "obstacle": "a lamp is burning where no one lit it",
         "trace": "a lamp left burning at the empty stall", "weight": 7},
        {"title": "The count of stars", "task": "counting stars for a wager",
         "obstacle": "the count changes every time, and someone is cheating",
         "trace": "a tally scratched on a wall", "weight": 5},
        {"title": "Someone's shadow", "task": "watching the alley mouths",
         "obstacle": "a shadow follows her home",
         "trace": "a chalk line across the alley", "weight": 9},
        {"title": "The quiet stall", "task": "buying a late supper",
         "obstacle": "the stall is closed and the keeper is asleep in the back",
         "trace": "coins left on the counter", "weight": 3},
        {"title": "Black water, still", "task": "checking the blackest spring",
         "obstacle": "the water is still when it should be moving",
         "trace": "a stone dropped in the black water", "weight": 8},
    ],
    "anaxa": [
        {"title": "A student's test", "task": "marking a student's test",
         "obstacle": "the test is brilliant and wrong at the same time",
         "trace": "a marked test left on the desk", "weight": 6},
        {"title": "The grove's catalogue", "task": "cataloguing the grove's specimens",
         "obstacle": "one specimen is in the wrong drawer, twice",
         "trace": "a drawer relabelled", "weight": 4},
        {"title": "Question too good", "task": "answering a question in the hall",
         "obstacle": "the question is better than his answer",
         "trace": "the question chalked on the board", "weight": 8},
        {"title": "A borrowed book", "task": "chasing a borrowed book",
         "obstacle": "the borrower has lent it onward",
         "trace": "a book returned with a new note", "weight": 5},
        {"title": "Where the truth is boring", "task": "arguing a point with a colleague",
         "obstacle": "the truth is the boring answer and nobody accepts it",
         "trace": "a discarded draft in the bin", "weight": 7},
    ],
    "dan-heng-permansor-terrae": [
        {"title": "The archive's dust", "task": "dusting the archive's oldest shelf",
         "obstacle": "one volume was filed upside down, decades ago",
         "trace": "a volume turned right way up", "weight": 4},
        {"title": "Missing page", "task": "restoring a damaged chronicle",
         "obstacle": "the missing page is quoted in three other books",
         "trace": "a chronicle with a page in a different hand", "weight": 7},
        {"title": "What the river took", "task": "sorting the river's leavings",
         "obstacle": "something in the leavings should not have been in the river",
         "trace": "a find set aside on the sorting table", "weight": 8},
        {"title": "The young scholar", "task": "answering a young scholar's query",
         "obstacle": "the answer is written somewhere he cannot reach",
         "trace": "a note left for the scholar", "weight": 5},
        {"title": "Loose thread", "task": "mending a binding",
         "obstacle": "the thread keeps snapping, and it was the last of the spool",
         "trace": "a rebound book, slightly wrong, on the shelf", "weight": 3},
    ],
}

STYLE_RULES = (
    "Write one small moment as a phone conversation. Rules: short lines (most under 12 "
    "words), sentence fragments allowed, at most one question, one concrete object named, "
    "no travel narration (never 'I head to', 'I walk to', 'I go to'), do not restate the "
    "scene, 2 to 4 short lines, and no stage directions."
)


COMEDY_EXAMPLES = """\
Examples of this register, from the game's own event text (translated):

  "There is no hard work, only brave chimeras. Go on! You can do it!"
  "I have great perseverance — I slack off every single day."
  "Even a chimera flat on its face lifts its head at the thought of Okhema's prosperity!"
  "The early gardener gets a meal; the early chimera only gets grief."
  "By Sesius — do none of these chimeras work?"
  "Tch — do you Dolosians have no greeting other than theft?"
  "Listen, Grove boy — when did you get the idea you could beat me? Heh."

The shape: a straight-faced claim, a self-serving proof, one concrete grievance, no self-pity,
no moral. The joke is that the speaker believes every word.
Source: databank/missions/events/chimera-and-restaurant-2026-12-05.md
"""

COMEDY_RULES = (
    "This scene is light, not mythic. Write it deadpan in 2 to 4 FULL short sentences of 6 to 14 "
    "words each — not fragments, not a list of phrases. The speaker treats a small absurdity as "
    "a serious matter: state the claim, then defend it with a self-serving proof or one concrete "
    "grievance (a number, an object, a name). No moral, no epigram, no self-pity. The joke is "
    "that they believe every word."
)

def day_key(clock) -> str:
    """Stable in-world date key: Y-M-W-D."""
    return f"{clock.year}-{clock.month}-{clock.week}-{clock.day}"


def _ensure() -> None:
    RUNTIME.mkdir(parents=True, exist_ok=True)


def entries_for(heir_id: str) -> List[dict]:
    return DECKS.get(heir_id, [])


def played_ids() -> set[str]:
    """Anecdote ids already met, as `heir:title`."""
    out = set()
    if ANECDOTES_FILE.is_file():
        for line in ANECDOTES_FILE.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except Exception:
                continue
            if row.get("id"):
                out.add(str(row["id"]))
    return out


def pick(heir_id: str, rng: Optional[random.Random] = None) -> Optional[dict]:
    """The next unplayed entry for this Heir, or None when the deck is exhausted.

    Deterministic by default (first unplayed, in deck order). Randomness here broke the
    UI: a fresh random entry on every Streamlit rerun gave the button a different key
    than the one the visitor clicked, so the click was orphaned and nothing was saved.
    """
    done = played_ids()
    todo = [e for e in entries_for(heir_id)
            if f"{heir_id}:{e['title']}" not in done]
    if not todo:
        return None
    return rng.choice(todo) if rng is not None else todo[0]


def _fallback_lines(entry: dict, heir_name: str) -> List[str]:
    """Deterministic text when no model is available. Still follows the register rules."""
    task = entry["task"]
    obstacle = entry["obstacle"]
    if entry.get("tone") == "light":
        return [
            f"{obstacle[0].upper() + obstacle[1:]}.",
            "That is not laziness. That is method.",
        ]
    # answer the obstacle itself: name the thing, then say what will be done about it
    thing = obstacle.split(",")[0].strip()
    first = f"{thing[0].upper() + thing[1:]}."
    if len(first.split()) > 18:
        first = f"{thing.split(' ')[0].capitalize()} — yes, I see it."
    return [first, f"Leave it with me; I will deal with {'it' if len(thing.split()) < 4 else 'this'} first."]
    thing = obstacle.split(",")[0].strip()
    first = f"{thing[0].upper() + thing[1:]}."
    if len(first.split()) > 16:
        first = thing.split(",")[0].strip().capitalize() + "."
    answer = ("I will deal with it before noon." if "noon" in obstacle
              else "Leave it with me; I will see to it.")
    return [first, answer]


def compose(entry: dict, heir_name: str, place: str, hour: str,
            chat_fn=None) -> List[str]:
    """Generate the scene's lines. `chat_fn(prompt) -> str` is optional (the model)."""
    if chat_fn is not None:
        light = entry.get("tone") == "light"
        prompt = (
            (f"{COMEDY_RULES}\n\n{COMEDY_EXAMPLES}\n\n" if light else f"{STYLE_RULES}\n\n")
            + f"Who: {heir_name}, in {place}, during the {hour}.\n"
            f"What they were doing: {entry['task']}.\n"
            f"What is wrong: {entry['obstacle']}.\n"
            f"You are the visitor who has just walked up. Reply only as {heir_name}, "
            f"one line per utterance, no names in front of the lines."
        )
        try:
            raw = (chat_fn(prompt) or "").strip()
        except Exception:
            raw = ""
        lines = [re.sub(r"^[\-\*\d\.\s]+", "", ln).strip()
                 for ln in raw.splitlines() if ln.strip()]
        lines = [ln for ln in lines if len(ln.split()) <= 26]
        if lines:
            return lines[:4]
    return _fallback_lines(entry, heir_name)


def record(heir_id: str, entry: dict, lines: Iterable[str], clock,
           place: str) -> dict:
    """Save a met anecdote, return its row (also used by the stamp board)."""
    _ensure()
    row = {
        "id": f"{heir_id}:{entry['title']}",
        "heir": heir_id,
        "title": entry["title"],
        "task": entry["task"],
        "obstacle": entry["obstacle"],
        "trace": entry.get("trace", ""),
        "weight": int(entry.get("weight", 5)),
        "place": place,
        "hour": getattr(clock, "period_name", ""),
        "day": day_key(clock),
        "day_label": clock.format_short(),
        "lines": list(lines),
        "ts": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
    }
    with ANECDOTES_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    if entry.get("trace"):
        add_trace(row)
    return row


def all_anecdotes() -> List[dict]:
    if not ANECDOTES_FILE.is_file():
        return []
    out = []
    for line in ANECDOTES_FILE.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except Exception:
            continue
    return out


# ---------------------------------------------------------------- stamps

def stamp_board() -> Dict[str, dict]:
    """Per Heir: how many anecdotes have been met, and how many the deck holds."""
    met: Dict[str, int] = {}
    for row in all_anecdotes():
        met[row.get("heir", "")] = met.get(row.get("heir", ""), 0) + 1
    board = {}
    for heir, entries in DECKS.items():
        board[heir] = {"met": met.get(heir, 0), "total": len(entries)}
    return board


# ---------------------------------------------------------------- traces

def _load_traces() -> List[dict]:
    if not TRACES_FILE.is_file():
        return []
    try:
        return json.loads(TRACES_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def add_trace(row: dict) -> None:
    _ensure()
    traces = _load_traces()
    traces.append({
        "id": row["id"],
        "heir": row["heir"],
        "place": row.get("place", ""),
        "what": row.get("trace", ""),
        "weight": int(row.get("weight", 5)),
        "set_day": row.get("day", ""),
    })
    TRACES_FILE.write_text(json.dumps(traces, indent=1, ensure_ascii=False),
                           encoding="utf-8")


def trace_lifetime_days(weight: int) -> Optional[int]:
    """In-world days a trace survives; None means forever.

    Weight 9+ is permanent. Below that the lifetime grows with weight, so a trifle fades
    within a season and a real moment lasts years.
    """
    w = max(1, min(10, int(weight)))
    if w >= PERMANENT_WEIGHT:
        return None
    return 18 + w * 12


def _days_between(day_a: str, day_b: str) -> int:
    """Crude but monotone day index: count 6-day weeks and the day within."""
    def idx(s: str) -> int:
        try:
            y, m, w, d = (int(x) for x in s.split("-"))
        except Exception:
            return 0
        return ((y * 12 + m) * 6 + w) * 6 + d
    return abs(idx(day_a) - idx(day_b))


def live_traces(clock) -> List[dict]:
    """Traces still visible at the current in-world day, heaviest first."""
    if clock is None:
        return []
    today = day_key(clock)
    out = []
    for t in _load_traces():
        life = trace_lifetime_days(t.get("weight", 5))
        age = _days_between(str(t.get("set_day", today)), today)
        if life is None or age <= life:
            out.append({**t, "age": age, "permanent": life is None})
    out.sort(key=lambda t: (-int(t.get("weight", 0)), t.get("age", 0)))
    return out


# ---------------------------------------------------------------- bond/memory

def remember(manager, row: dict, heir_name: str) -> None:
    """Write the anecdote into the Heir's memories, so the bond system sees it."""
    try:
        manager.memory.add_memory(
            row["heir"],
            mtype="anecdote",
            content=(f"{row['day_label']} — {heir_name} and I, at {row['place']}: "
                     f"{row['title']}. {row['obstacle']}"),
            importance=max(1, min(10, int(row.get("weight", 5)))),
        )
    except Exception:
        pass
