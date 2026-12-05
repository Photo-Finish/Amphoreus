"""
World Engine — the daemon of the little Amphoreus.

It is a pure host: it advances the Light Calendar, wakes the Heirs according
to the rhythms of the day, and lets each Heir decide — spontaneously, in their
own voice — what they do. Encounters between Heirs who choose to be together
unfold as free dialogue. The engine never authors an action or an outcome.

Usage:
    python -m src.world.world_engine --interval 900     # run continuously
    python -m src.world.world_engine --once             # run a single day
    python -m src.world.world_engine --stop             # stop the daemon
    python -m src.world.world_engine --status           # show state
"""

import argparse
import os
import re
import random
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

# The Chronicle and status lines use emoji / non-ASCII text; make sure they
# print correctly regardless of the Windows console codepage.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
ENGINE_PID_PATH = PROJECT_ROOT / "world_runtime" / "engine.pid"


def write_engine_pid() -> None:
    try:
        ENGINE_PID_PATH.parent.mkdir(parents=True, exist_ok=True)
        ENGINE_PID_PATH.write_text(str(os.getpid()), encoding="ascii")
    except Exception:
        pass


def clear_engine_pid() -> None:
    try:
        if not ENGINE_PID_PATH.is_file():
            return
        if ENGINE_PID_PATH.read_text(encoding="ascii").strip() == str(os.getpid()):
            ENGINE_PID_PATH.unlink()
    except Exception:
        pass


def _pid_alive(pid: int) -> bool:
    """Is this pid a live process? Never signal it.

    os.kill(pid, 0) is NOT a probe on Windows — it calls TerminateProcess, so a
    liveness check written that way can kill the very engine it is asking about.
    OpenProcess + GetExitCodeProcess is read-only.
    """
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        handle = ctypes.windll.kernel32.OpenProcess(0x1000 | 0x00100000, False, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_ulong(0)
            ok = ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            return bool(ok) and code.value == 259  # STILL_ACTIVE
        finally:
            ctypes.windll.kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _live_engine_pid() -> Optional[int]:
    """The pid in engine.pid **if that process is alive**, else None.

    A stale file must not block a start, and a live one must not be ignored: ten
    engines once ran at the same time, all writing one chronicle, because nothing
    checked.
    """
    try:
        if not ENGINE_PID_PATH.is_file():
            return None
        pid = int(ENGINE_PID_PATH.read_text(encoding="ascii").strip() or 0)
    except Exception:
        return None
    if not pid or pid == os.getpid():
        return None
    return pid if _pid_alive(pid) else None


from src.core.character_loader import CharacterLoader
from src.core.llm_client import LLMClient
from src.core.memory_store import MemoryStore
from src.world.world_state import (
    WorldState,
    PERIODS_PER_DAY,
    GUEST_HEIRS,
    guest_is_present,
)
from src.world import map_data as _md
from src.world import world_events as wev
from src.world import living_world as _lw
from src.world.agent import HeirAgent
from src.world.ambient import AmbientDirector
from src.world import power_mode as _power
from src.world.chronicle import Chronicle
from src.world.sanctuary_clock import (
    REAL_DAY_SECONDS,
    overlay_period_key,
    seconds_until_next_period,
)

# The base pace of the world: at 1x, GMT+8 overlay periods (~4.8 h) each get
# one tick (rest hours stay rest; working hours live). At 2x–60x the Control
# Panel multiplier divides a real day linearly, so 60x = a whole in-game day
# every 24 real minutes.


class WorldEngine:
    """Hosts the little Amphoreus."""

    def __init__(
        self,
        characters_dir: str = "src/characters",
        llm_model: str = "gemma4:e4b",
        llm_base_url: str | None = None,
        llm_api_key: str | None = None,
        ambient_model: str | None = None,
        memory_root: str = ".",
        state_path: str = "world_runtime/world_state.json",
        chronicle_path: str = "world_runtime/chronicle",
        stop_path: str = "world_runtime/stop.flag",
        seed: int | None = None,
    ):
        self.loader = CharacterLoader(characters_dir)
        # AMP_BACKFILL_QUIET=1: skip the 13 Heir per-action model calls. The Keeper still
        # writes the day's line and the city still keeps its routines, so a backfilled
        # day is thin in dialogue but not empty.
        self._quiet_heirs = os.environ.get("AMP_BACKFILL_QUIET", "") == "1"
        self.llm = LLMClient(
            model=llm_model,
            base_url=llm_base_url,
            api_key=llm_api_key,
            temperature=0.9,
            max_tokens=160,
        )
        # The Keeper of Amphoreus — optional local LLM for weather/errands/news.
        # World ticks themselves are CPU (deterministic fallback) when NVIDIA
        # is offline, CUDA is wedged, or AMP_WORLD_CPU=1. Do not default to
        # the 32B distill: that load aborts the machine on 8 GB VRAM / no GPU.
        self.director = AmbientDirector(
            model=ambient_model
            or os.environ.get("AMP_KEEPER_MODEL")
            or "gemma4:e4b",
            base_url=llm_base_url,
            api_key=llm_api_key,
        )
        self.memory = MemoryStore(memory_root)
        self.world = WorldState(state_path)
        self.chronicle = Chronicle(chronicle_path)
        self.stop_path = stop_path
        from src.core.ids import normalise as _normalise

        self.agents: Dict[str, HeirAgent] = {}
        for cid in self.loader.list_characters():
            canonical = _normalise(cid)
            if canonical in self.agents:
                # one person, one agent: a second card for the same Heir is merged, loudly
                print(f"[world] '{cid}' is the same person as '{canonical}'; not adding a "
                      f"second Heir")
                continue
            self.agents[canonical] = HeirAgent(cid, self.loader, self.llm, self.memory,
                                               self.world)
        if seed is not None:
            random.seed(seed)
        self._catchup = False
        self._voice_ok: Optional[bool] = None
        self._voice_ok_ts: float = 0.0

    # ------------------------------------------------------------------ #
    def _name_of(self, character_id: str) -> str:
        try:
            return self.agents[character_id].name
        except Exception:
            try:
                return self.loader.load(character_id)["meta"]["name"]
            except Exception:
                return character_id

    def _title_of(self, character_id: str) -> str:
        """A short role/title for the Ambient Director's errand grounding."""
        try:
            card = self.loader.load(character_id)
            titles = (card.get("identity") or {}).get("titles") or []
            if titles:
                return titles[0]
            return (card.get("meta") or {}).get("name", character_id)
        except Exception:
            return character_id

    # ------------------------------------------------------------------ #
    # Life of one day
    # ------------------------------------------------------------------ #
    def run_day(self) -> List[str]:
        """Advance one day and let the Heirs live it. Returns chronicle lines."""
        # Advance a full day + one period, so the hour of the day cycles.
        # 1x follows GMT+8 and must not move the persisted 4932… sim timestamp.
        if float(getattr(self.world, "time_scale", 1.0) or 1.0) > 1.0:
            self.world.clock.advance(PERIODS_PER_DAY + 1)
        clock = self.world.clock
        time_str = clock.format_short()
        lines: List[str] = []

        # A stop may be requested at any moment (Control Panel) — the engine
        # checks between every step so it rests within seconds, not after the
        # whole day's work.
        if self._stop_requested():
            self.world.save()
            return lines

        # Travellers advance one day on the road; arrivals are logged. A shared
        # journey with the star-stranger ends at the destination.
        for cid, dest, accompanied in self.world.advance_travel():
            name = self._name_of(cid)
            tail = " The star-stranger walks beside them." if accompanied else ""
            arrived = f"{time_str} — {name} arrives in {dest} after days on the road.{tail}"
            lines.append(arrived)
            self.chronicle.append({"time": time_str, "text": arrived})
            self.world.add_event(arrived)
            self.agents[cid].remember(
                f"{time_str} — I arrived in {dest} after a long journey.", importance=2
            )

        # The star-stranger's own road advances with the world: one in-game
        # day per day, until they arrive at the city they set out for.
        try:
            _arrived = self.world.advance_visitor_travel()
            if _arrived:
                _vnote = f"{time_str} — the star-stranger arrives in {_arrived}."
                lines.append(_vnote)
                self.chronicle.append({"time": time_str, "text": _vnote})
                self.world.add_event(_vnote)
        except Exception:
            pass

        if self._stop_requested():
            self.world.save()
            return lines

        # The Keeper sets the day's stage — weather, errands, news (cached by
        # date, so this is one LLM call per in-game day at most).
        heirs_info = {
            cid: {
                "name": self._name_of(cid),
                "home": self.world.location_name(cid),
                "title": self._title_of(cid),
            }
            for cid in self.agents
        }
        if _power.heavy_work_allowed():
            ambient = self.director.daily(self.world.clock, heirs_info)
            self.world.set_ambient(ambient)
        else:
            # Low power: keep yesterday's stage instead of spending the model on it.
            ambient = self.world.ambient or {}
            lines.append(f"{time_str} — The Keeper keeps the day it already set.")
        news = (ambient or {}).get("news", "")
        if news:
            board = f"{time_str} — The Keeper sets the day: {news}"
            lines.append(board)
            self.chronicle.append({"time": time_str, "text": board, "kind": "ambient"})
            self.world.add_event(board)

        # Stage-2 lived day: mechanisms mutate vivid.lived, then residents
        # take their hour from those flags — before rest-early-return so
        # Curtain-Fall still writes facts. Copilot texture (surge / stroll /
        # letters) follows, gated by the flags.
        lived_flags: dict = {}
        try:
            from src.world import lived_mechanisms as _lm
            from src.world import resident_npcs as _rn
            _lived = _lm.apply_tick(self.world)
            lived_flags = _lived.get("flags") or {}
            for _ln in _lived.get("lines") or []:
                lines.append(_ln)
                self.chronicle.append({"time": time_str, "text": _ln, "kind": "lived"})
                self.world.add_event(_ln)
            _res = _rn.apply_tick(self.world, flags=lived_flags)
            for _ln in _res.get("lines") or []:
                lines.append(_ln)
                self.chronicle.append({"time": time_str, "text": _ln, "kind": "npc"})
                self.world.add_event(_ln)
            # Ecosystem — living non-human presence (chimeras, herds, fields…)
            from src.world import ecosystem as _eco
            _eco_tick = _eco.apply_tick(self.world, flags=lived_flags)
            for _ln in _eco_tick.get("lines") or []:
                lines.append(_ln)
                self.chronicle.append({"time": time_str, "text": _ln, "kind": "eco"})
                self.world.add_event(_ln)
        except Exception:
            pass

        # The living texture: a black-tide surge may stir (journey mode), the
        # cities' named residents go about their days, and a letter may travel
        # between distant Heirs.
        lines.extend(self._world_texture(time_str, flags=lived_flags))

        # The Heirs go about their usual routines — the map reflects where they
        # actually are right now, not just where they live. Travellers stay on
        # the road (their location is only updated on arrival). The Trailblazer's
        # companions are not residents — when beyond Amphoreus they don't move.
        # Heirs who crossed a Titan border into the Dawn era or the Nether are
        # in the other era: their weekly routine is paused there.
        for cid in self.agents:
            if self.world.is_traveling(cid):
                continue
            if cid in GUEST_HEIRS and not guest_is_present(cid, clock):
                continue
            if _md.is_cross_era(self.world.location_name(cid)):
                continue
            try:
                self.world.agent_location[cid] = self.world.scheduled_place(cid)
            except Exception:
                pass

        if clock.is_rest_time():
            night = (
                f"{time_str} — The city settles for the night. Only the Thief Star "
                "wanders the sky. Most keep to their rooms; a few do not."
            )
            self.chronicle.append({"time": time_str, "text": night})
            self.world.add_event(night)
            lines.append(night)
            # Rest is a TENDENCY, not a restriction. The Heirs are asked what they do
            # with the hour and may work, wander, or sleep; the engine does not decide
            # for them and does not forbid them. The dry test (tools/
            # test_activity_spontaneity.py) measured them deciding for themselves -
            # 8.8 in character, 7.9 hour-aware - before this gate was loosened.
            if _power.heavy_work_allowed() and not self._quiet_heirs:
                lines.extend(self._night_choices(time_str))
            self.world.save()
            self._note_lived()
            return lines

        # Active hour — every Heir decides freely (unless they are on the road).
        # Conversation models are optional: the world machine (Keeper fallback,
        # hearths, streets, eco) already wrote this hour. Skip Heir speech when
        # no voice model is loaded — do not 404-spam or fake a pause line.
        voice = self._heir_voice_ready()
        order = list(self.agents.keys())
        random.shuffle(order)
        for cid in order:
            if self._stop_requested():
                break
            agent = self.agents[cid]
            try:
                if cid in GUEST_HEIRS and not guest_is_present(cid, clock) \
                        and not self.world.is_traveling(cid):
                    # beyond Amphoreus today — the sanctuary does not see them
                    continue
                if self.world.is_traveling(cid):
                    info = self.world.travel_info(cid)
                    companion = ""
                    if self.world.is_accompanied(cid):
                        companion = " The star-stranger walks beside them."
                    line = (
                        f"{time_str} — {agent.name} is on the road to {info['to']}, "
                        f"{info['remaining_days']} day(s) of travel remain."
                        f"{companion}"
                    )
                    lines.append(line)
                    self.chronicle.append({"time": time_str, "text": line})
                    continue
                if not voice or self._quiet_heirs:
                    # quiet backfill (AMP_BACKFILL_QUIET=1): the day still gets its Keeper
                    # line and the city's routines, but the 13 Heir calls are skipped.
                    continue
                decision = agent.decide()
                self._witness(cid, decision.get("action", ""))
                agent.act(decision)
                if self.world.is_traveling(cid):
                    # a blessed Heir crossing the Veil / the Nether — into OR
                    # out of the other era — carries any companion who shares
                    # their city across the borderline of time.
                    _ti = self.world.travel_info(cid)
                    if _ti and (_md.is_cross_era(_ti["to"])
                                or _md.is_cross_era(_ti.get("from", ""))):
                        for _carried in self.world.carry_across(cid, _ti["to"]):
                            _cname = self._name_of(_carried)
                            c_line = (f"{time_str} — carried by {agent.name} across "
                                      f"the borderline of time: {_cname} steps "
                                      f"into {_ti['to']} with them.")
                            lines.append(c_line)
                            self.chronicle.append({"time": time_str, "text": c_line})
                    info = self.world.travel_info(cid)
                    companion = ""
                    if self.world.is_accompanied(cid):
                        companion = " The star-stranger travels with them."
                    line = (
                        f"{time_str} — {agent.name} sets out for {info['to']} "
                        f"({info['remaining_days']} day(s) on the road): {decision['action']}"
                        f"{companion}"
                    )
                    agent.remember(
                        f"{time_str} — I set out for {info['to']}. {decision['action']}",
                        importance=2,
                    )
                else:
                    loc = self.world.location_name(cid)
                    from src.core import voice as _voice

                    line = (f"{time_str} — " + _voice.action_line(
                        agent.name, loc, decision["action"], random))
                    agent.remember(
                        f"{time_str} — I was at {loc}. {decision['action']}", importance=1
                    )
                lines.append(line)
                self.chronicle.append({"time": time_str, "text": line})
            except Exception as e:
                # Operator noise, not a chronicle day.
                print(f"[failsafe] {agent.name} could not decide ({e})")

        # Encounters: Heirs who chose to be together may speak — freely.
        if self._stop_requested():
            self.world.save()
            return lines
        if voice and _power.heavy_work_allowed() and not self._quiet_heirs:
            lines.extend(self._run_encounters(time_str))

        # Long-term work: the Heirs' life projects advance, milestones logged.
        for milestone in wev.advance_projects(self.world):
            mline = f"{time_str} — {milestone}"
            lines.append(mline)
            self.chronicle.append({"time": time_str, "text": mline, "kind": "project"})
            self.world.add_event(milestone)

        self.world.save()
        self._note_lived()
        return lines

    def _night_choices(self, time_str: str) -> List[str]:
        """Let each Heir decide what to do with a night hour.

        Rest is a tendency, not a rule: the Heir is asked the same question they are
        asked by day - decide freely, you may also rest - and the engine records the
        answer. Nothing forbids work after dark; most simply choose not to, because
        the hour and their own character say so. AMP_NIGHT_ACTIVITY=0 restores the
        old silence for a night.
        """
        if os.environ.get("AMP_NIGHT_ACTIVITY", "1") in {"0", "off", "false", "False"}:
            return []
        if not self._heir_voice_ready():
            return []
        out: List[str] = []
        _dbg = os.environ.get("AMP_NIGHT_DEBUG") == "1"
        if _dbg:
            print(f"[night] entering with {len(self.agents)} agents")
        for cid in list(self.agents.keys()):
            if self._stop_requested():
                break
            if self.world.is_traveling(cid):
                continue
            if cid in GUEST_HEIRS and not guest_is_present(cid, self.world.clock):
                continue
            agent = self.agents[cid]
            try:
                decision = agent.decide()
                action = re.sub(r"\s+", " ", str(decision.get("action") or "")).strip()
                if not action:
                    continue
                if re.match(r"^(i|we)\s+(sleep|rest|am resting|will sleep|retire)",
                            action.lower()):
                    continue  # they chose rest, which is not an event
                self._witness(cid, action)
                agent.act(decision)
                line = f"{time_str} — {agent.name}: {action}"
                out.append(line)
                self.chronicle.append({"time": time_str, "text": line, "kind": "night"})
                self.world.add_event(line)
            except Exception as _exc:
                if _dbg:
                    print(f"[night] {cid} raised {type(_exc).__name__}: {_exc}")
                continue
        return out

    def _world_texture(self, time_str: str, flags: Optional[dict] = None) -> List[str]:
        """Surges, city residents, and letters — the daily texture of the world."""
        lines: List[str] = []
        flags = flags or {}
        # 1) The black tide may stir along the edge cities (journey mode only).
        surge = wev.maybe_surge(self.world)
        if surge:
            sline = f"{time_str} — ⚠️ {wev.surge_text(self.world)}"
            lines.append(sline)
            self.chronicle.append({"time": time_str, "text": sline, "kind": "surge"})
            self.world.add_event(sline)
            # the surge darkens the Keeper's weather ONCE (idempotent across
            # the surge's days and across restarts mid-surge)
            weather = self.world.ambient.setdefault("weather", {})
            for city in surge.get("cities", []):
                cur = weather.get(city) or "clear"
                if "black tide" not in cur:
                    weather[city] = cur + ", and the black tide darkens the sky"
            # and it weighs on the Heirs who stand in the surged cities.
            for _cid in self.agents:
                if self.world.location_name(_cid) in surge.get("cities", []):
                    _lw.set_mood(self.world, _cid, -1, "the black tide weighs on you")
                    # a stir so strange raises a quiet "why?" in their own minds
                    try:
                        from src.core import curiosity as _cur
                        if _cur.consider(self.world, _cid, wev.surge_text(self.world)):
                            self.world.save()
                    except Exception:
                        pass
        wev.advance_surge(self.world)
        # the Keeper's news-flash holds only today's word of the visitor
        today = self.world.clock.format_short()
        flash = self.world.ambient.get("news_flash") or []
        if flash:
            self.world.ambient["news_flash"] = [f for f in flash if f.get("ts") == today]
        # 2) A named resident is seen about their city (alive NPCs only).
        #    Stage-2: skip the stroll when the city is at rest / not gathering.
        stroll_ok = True
        if flags:
            stroll_ok = bool(flags.get("gathering")) and not bool(flags.get("resting"))
        if stroll_ok and random.random() < 0.5:
            npc = self._pick_npc()
            if npc:
                fline = (f"{time_str} — In {npc['city']}, {npc['name']} is about — "
                         f"{npc['flavor']}")
                lines.append(fline)
                self.chronicle.append({"time": time_str, "text": fline, "kind": "flavor"})
        # 3) Sometimes a letter travels between distant Heirs.
        #    Stage-2: Parting/carrying raises the chance; rest lowers it.
        #    No extra duplicate roll on top of this existing compose.
        letter_p = 0.3
        if flags:
            try:
                from src.world.lived_mechanisms import letter_chance as _lc
                letter_p = _lc(flags, int(self.world.clock.period))
            except Exception:
                letter_p = 0.3
        if random.random() < letter_p:
            letter = self._compose_letter(time_str)
            if letter:
                lline = (f"{time_str} — A letter travels from {letter['from_name']} "
                         f"to {letter['to_name']}: \"{letter['text'][:120]}\"")
                lines.append(lline)
                self.chronicle.append({"time": time_str, "text": lline, "kind": "letter"})
                self.world.add_event(lline)

        # 4) The second layer of life: an Heir may leave a note for the visitor
        #    unprompted; the residents' small arcs advance; moods settle a little.
        for cid in self.agents:
            if _lw.reach_out(self.world, cid):
                note = (f"{time_str} — {self._name_of(cid)} leaves a note for the "
                        f"visitor, unprompted.")
                lines.append(note)
                self.chronicle.append({"time": time_str, "text": note, "kind": "reach-out"})
        # Copilot small arcs wait with the city; they are not "about" at rest.
        if stroll_ok:
            for ml in _lw.advance_npcs(self.world):
                mline = f"{time_str} — {ml}"
                lines.append(mline)
                self.chronicle.append({"time": time_str, "text": mline, "kind": "flavor"})
        _lw.advance_moods(self.world)
        return lines

    def _pick_npc(self):
        """A named resident whose city has Heirs present (else any alive NPC)."""
        with_heirs = [n for n in wev.NPCS if self.world.agents_at(n["city"])]
        pool = with_heirs or list(wev.NPCS)
        return random.choice(pool) if pool else None

    def _witness(self, cid, text):
        """The witness: notice, passively, if an Heir's own words reach toward
        understanding what they are. Writes nothing unless they do."""
        try:
            from src.core import realization as _rz
            res = _rz.note(self.world, self.memory, cid, text)
            if res.get("advanced"):
                self.world.save()
        except Exception:
            pass

    def _compose_letter(self, time_str: str) -> Optional[dict]:
        """A letter between two Heirs who are apart (canon-bond or drifted)."""
        import random as _r
        ids = list(self.agents)
        _r.shuffle(ids)
        for a in ids:
            for b in ids:
                if a == b:
                    continue
                if self.world.location_name(a) == self.world.location_name(b):
                    continue  # they can just talk
                if wev.relationship_delta_of(self.world, a, b) == 0 and \
                        not wev.canon_bond(self.world, a, b):
                    continue  # no bond worth a letter yet
                # do not write the same pair twice in a short span, and never repeat a text
                recent = [l for l in self.world.letters[-12:]
                          if {l.get("from"), l.get("to")} == {a, b}]
                if recent:
                    continue
                text = wev.letter_text(
                    self.world, a, b,
                    llm=self.llm if self._heir_voice_ready() else None,
                )
                if any(l.get("text") == text for l in self.world.letters[-12:]):
                    continue
                entry = wev.compose_letter(self.world, a, b, text)
                # both remember it
                self.agents[a].remember(
                    f"{time_str} — I wrote to {self._name_of(b)}.", importance=2)
                self.agents[b].remember(
                    f"{time_str} — A letter arrived from {self._name_of(a)}.", importance=2)
                wev.adjust_relationship(self.world, a, b, 1)
                return entry
        return None

    def _run_encounters(self, time_str: str) -> List[str]:
        """Conversations follow the social web, not co-location alone.

        Two Heirs in the same place do not automatically talk. Pairs are drawn from
        `social.ties()` — weighted by whether they are close friends, colleagues, or barely
        acquainted — and the chronicle says which it was.
        """
        from src.world import social

        lines: List[str] = []
        ties = social.ties()
        locations = set(self.world.agent_location.values())
        for loc in locations:
            present = self.world.agents_at(loc)
            if len(present) < 2:
                continue
            for a_id, b_id in ties.pick_pairs(present, random, limit=2):
                a = self.agents.get(a_id)
                b = self.agents.get(b_id)
                if a is None or b is None:
                    continue
                tier = ties.tier(a_id, b_id)
                transcript: List[str] = []
                for speaker in (a, b, a, b):
                    if len(transcript) >= 4:
                        break
                    try:
                        reply = speaker.react(transcript[-2:])
                    except Exception as exc:
                        # a broken voice path must not silently erase the day
                        print(f"[encounter] {speaker.character_id} could not speak: "
                              f"{type(exc).__name__}: {exc}")
                        continue
                    if not str(reply).strip():
                        continue
                    transcript.append(f"{speaker.name}: {reply}")
                    self._witness(speaker.character_id, reply)
                if len(transcript) < 2:
                    continue
                if tier == "inner":
                    header = (f"{time_str} — At {loc}, {a.name} and {b.name} fell into "
                              f"the easy talk of old friends:")
                elif tier == "known":
                    header = (f"{time_str} — At {loc}, {a.name} and {b.name} spoke as "
                              f"colleagues will:")
                else:
                    header = (f"{time_str} — At {loc}, {a.name} and {b.name} exchanged a "
                              f"few words, near strangers:")
                lines.append(header)
                self.chronicle.append({"time": time_str, "text": header, "kind": "encounter"})
                for turn in transcript[:4]:
                    lines.append(f"    {turn}")
                    self.chronicle.append({"time": time_str, "text": turn, "kind": "encounter"})

                # the bond moves only as far as the relationship allows
                warmth = {"inner": 2, "known": 1, "passing": 0}.get(tier, 0)
                for agent, other in ((a, b), (b, a)):
                    try:
                        wev.spread_rumors(self.world, agent.character_id, other.character_id)
                        if warmth:
                            wev.adjust_relationship(self.world, agent.character_id,
                                                    other.character_id, warmth)
                        for item in wev.learned_items(self.world, agent.character_id, limit=2):
                            wev.record_learning(self.world, other.character_id, item["topic"],
                                                source=agent.name, secondhand=True)
                        mine = [t for t in transcript if not t.startswith(agent.name + ":")]
                        if mine:
                            agent.remember_encounter(other.name, " | ".join(mine)[:240])
                            agent.remember(
                                f"{time_str} — I spoke with {other.name} at {loc}. "
                                f"{'We are close.' if tier == 'inner' else ''}".strip(),
                                importance=2 if tier == "inner" else 1,
                            )
                    except Exception:
                        continue
        return lines

    # ------------------------------------------------------------------ #
    # Daemon loop
    # ------------------------------------------------------------------ #
    def _time_scale(self) -> float:
        try:
            from src.world.world_state import WorldState as _WS
            return float(getattr(_WS(), "time_scale", 1.0) or 1.0)
        except Exception:
            return 1.0

    def _heir_voice_ready(self) -> bool:
        """True when a conversation model can answer (Ollama tags, not just a URL).

        The world machine does not need this. Cached briefly so a tick does not
        hammer /api/tags.
        """
        now = time.time()
        if self._voice_ok is not None and (now - self._voice_ok_ts) < 60:
            return self._voice_ok
        ok = False
        try:
            from src.core.voice_path import is_online
            from src.core import online_llm as _ol
            if is_online():
                ok = _ol.apply_to_client(self.llm)
                self._voice_ok = ok
                self._voice_ok_ts = now
                return ok
            _ol.restore_local(self.llm)
        except Exception:
            pass
        try:
            from src.core.local_compute import heir_voice_may_use_local
            if not heir_voice_may_use_local():
                self._voice_ok = False
                self._voice_ok_ts = now
                return False
        except Exception:
            pass
        try:
            if getattr(self.llm, "configured", False):
                models = self.llm.list_models(timeout=3.0) or set()
                want = str(getattr(self.llm, "model", "") or "")
                ok = bool(models) and (
                    want in models
                    or any(want.split(":")[0] and want.split(":")[0] in m for m in models)
                )
        except Exception:
            ok = False
        self._voice_ok = ok
        self._voice_ok_ts = now
        return ok

    def _already_ticked_this_period(self) -> bool:
        if getattr(self, "_catchup", False):
            return False
        if self._time_scale() > 1.0:
            return False
        try:
            from src.world import rest_catchup as _rc
            last = _rc._bucket(self.world).get("last_lived") or {}
        except Exception:
            return False
        if not isinstance(last, dict) or not last:
            return False
        now = overlay_period_key(self.world.clock)
        return (
            int(last.get("year") or 0) == now["year"]
            and int(last.get("month") or 0) == now["month"]
            and int(last.get("week") or 0) == now["week"]
            and int(last.get("day") or 0) == now["day"]
            and int(last.get("period") or 0) == now["period"]
            and (last.get("uncounted") or None) == now["uncounted"]
        )

    def _sleep_seconds(self, base_interval: int) -> int:
        """1x waits for the next GMT+8 overlay period; 2x–60x divide a real day."""
        scale = self._time_scale()
        if scale <= 1.0:
            # A day arrives when its overlay period does, but not on the same
            # minute each time: jitter keeps the calendar honest and stops the
            # world marching to a metronome. Uneventful days are allowed -- the
            # point is to live them, not to fill them.
            base = seconds_until_next_period()
            spread = float(os.getenv("AMP_WORLD_JITTER", "1.8"))
            return max(30, int(base * random.uniform(1.0, max(1.0, spread))))
        return max(10, int(REAL_DAY_SECONDS / max(1.0, scale)))

    def _current_interval(self, base_interval: int) -> int:
        """The engine's current pace. 1x follows overlay periods, not the argv."""
        return self._sleep_seconds(base_interval)

    def run_loop(self, interval_seconds: int = 900, once: bool = False):
        """Run the world continuously (or a single period/day with once=True).

        The world machine keeps turning even when no conversation model is
        loaded (Keeper fallback, lived hour, streets, eco). Heir decide/talk
        waits for a tagged Ollama/OPLoRA voice.
        """
        self._clear_stop()
        print(f"🌍 The little Amphoreus awakens — {self.world.clock.format()}",
              flush=True)
        try:
            voice_ready = self._heir_voice_ready()
        except Exception:
            voice_ready = False
        if not voice_ready:
            print(
                "World engine: conversation model not loaded — "
                "the world machine still runs on CPU "
                "(weather, hearths, streets, eco). "
                "Heir speech waits for a tagged Ollama model, OPLoRA, "
                "or an Online API key.",
                flush=True,
            )

        failed_days = 0
        while True:
            if self._stop_requested():
                print("🌙 The little Amphoreus rests. (stop requested)")
                break
            if self.world.visitor_present():
                # Yield GPU to Visit chat; world machine resumes when you leave.
                time.sleep(min(self._sleep_seconds(interval_seconds), 60))
                continue
            if self._already_ticked_this_period() and not once:
                time.sleep(min(self._sleep_seconds(interval_seconds), 60))
                continue
            try:
                lines = self.run_day()
                if lines:
                    print(lines[0])
                failed_days = 0
            except Exception as e:
                # FAILSAFE: one bad day must never kill the world. Record the
                # pause in the chronicle, persist state, and keep going. If a
                # whole run of days keeps failing, back off so we do not spin.
                failed_days += 1
                print(f"[failsafe] a day failed ({e}) — the world holds its breath and continues.")
                try:
                    self.chronicle.append({
                        "time": self.world.clock.format_short(),
                        "text": "The world held its breath for a moment, then went on.",
                    })
                    self.world.save()
                except Exception:
                    pass
                if failed_days > 5:
                    print("[failsafe] several days failed in a row — resting a while.")
                    time.sleep(60)
                    failed_days = 0
            if once:
                break
            if self._rest_sleep(self._sleep_seconds(interval_seconds)):
                print("🌙 The little Amphoreus rests. (stop requested)")
                break

    # ------------------------------------------------------------------ #
    # Stop / status
    # ------------------------------------------------------------------ #
    def _note_lived(self):
        """Stamp the last day the engine actually wrote (1x catch-up)."""
        try:
            from src.world import rest_catchup as _rc
            _rc.mark_lived(self.world, self.world.clock)
        except Exception:
            pass

    def _rest_sleep(self, seconds: float) -> bool:
        """Sleep in short slices so a --stop is noticed within seconds, not hours.

        At 1x the loop sleeps until the next GMT+8 period, which can be hours away. A
        single long sleep meant --stop was only seen when the world next woke.
        """
        import time as _time
        end = _time.time() + max(0.0, float(seconds))
        while _time.time() < end:
            if self._stop_requested():
                return True
            _time.sleep(min(5.0, max(0.0, end - _time.time())))
        return False

    def _stop_requested(self) -> bool:
        if getattr(self, "_catchup", False):
            return False
        return os.path.exists(self.stop_path)

    def _clear_stop(self):
        try:
            if os.path.exists(self.stop_path):
                os.remove(self.stop_path)
        except Exception:
            pass

    def stop(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.stop_path)), exist_ok=True)
        with open(self.stop_path, "w") as f:
            f.write("stop")
        try:
            from src.world import rest_catchup as _rc
            _rc.record_rest(self.world)
        except Exception:
            pass

    def status(self) -> dict:
        return {
            "clock": self.world.clock.format(),
            "llm_configured": self.llm.configured,
            "model": self.llm.model,
            "agents": len(self.agents),
            "chronicle_entries": self.chronicle.count(),
            "visitor_present": self.world.visitor_present(),
        }


def main():
    parser = argparse.ArgumentParser(description="Run the little Amphoreus.")
    parser.add_argument("--interval", type=int, default=REAL_DAY_SECONDS,
                        help="real seconds between in-game days at 1x (default = one real day)")
    parser.add_argument("--once", action="store_true", help="run a single day then exit")
    parser.add_argument("--stop", action="store_true", help="request the engine to stop")
    parser.add_argument("--status", action="store_true", help="show world status")
    parser.add_argument("--catch-up", action="store_true",
                        help="at 1x, generate days missed while the world rested, then run")
    parser.add_argument("--model", default="gemma4:e4b")
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--ambient-model", default=None,
                        help="separate model for the Ambient World Director "
                             "(weather, errands, news); defaults to --model")
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    engine = WorldEngine(
        llm_model=args.model,
        llm_base_url=args.base_url,
        ambient_model=args.ambient_model,
        seed=args.seed,
    )

    if args.stop:
        engine.stop()
        print("Stop requested — the little Amphoreus will rest.")
        return
    if args.status:
        for k, v in engine.status().items():
            print(f"  {k}: {v}")
        return
    # One writer per chronicle. Ten copies at --interval 86400 accumulated once
    # because nothing refused to start while another engine was alive — and the
    # pid file was holding a stale pid at the time. Refuse now; --force if the
    # operator really means to run two.
    if not getattr(args, "force", False) and not args.once:
        living = _live_engine_pid()
        if living:
            print(f"Another engine is already running (pid {living}) — refusing to start.")
            print("  --status to look at it, --stop to end it, --force to run anyway.")
            return 1
    if args.catch_up:
        try:
            from src.world import rest_catchup as _rc
            if float(getattr(engine.world, "time_scale", 1.0) or 1.0) <= 1.0:
                _rc.sync_calendar_to_gmt8(engine.world)
            offer = _rc.make_offer(engine.world)
            if offer.get("clocks"):
                print(
                    f"Catch-up: generating {offer['generate']} day(s) "
                    f"the world missed at rest "
                    f"({offer['from_label']} → {offer['to_label']}).",
                    flush=True,
                )
                _rc.generate_missed_days(
                    engine, offer["clocks"], skipped=int(offer.get("skipped") or 0)
                )
            else:
                _rc.clear_rest(engine.world)
                print("Catch-up: no missed days.", flush=True)
        except Exception as e:
            print(f"Catch-up could not run ({e}) — starting the world as it is.",
                  flush=True)

    write_engine_pid()
    try:
        engine.run_loop(interval_seconds=args.interval, once=args.once)
    finally:
        clear_engine_pid()


if __name__ == "__main__":
    main()
