"""The Control Panel — the visitor chooses how to play Amphoreus.

Everything the end user may want to steer, in one place: the experience mode
(journey / aftermath), the live black tide, the world engine, and their
mailbox. All choices persist in the world state.
"""

import os
import subprocess
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENGINE_PID_PATH = PROJECT_ROOT / "world_runtime" / "engine.pid"


# --------------------------------------------------------------------------- #
# World engine helpers (the engine itself is a separate daemon)
# --------------------------------------------------------------------------- #
def _engine_running() -> bool:
    try:
        pid = int(ENGINE_PID_PATH.read_text(encoding="ascii").strip())
        if pid <= 0:
            return False
        os.kill(pid, 0)
        return True
    except OSError:
        return False
    except Exception:
        return False


def _engine_start() -> bool:
    """Launch the world engine fully detached (survives Streamlit restarts).
    Refuses to double-start: if an engine is already alive, nothing is spawned.
    The base interval is one real day (1x); the Control Panel's time flow
    multiplies it linearly.
    """
    if _engine_running():
        return False
    try:
        runtime = PROJECT_ROOT / "world_runtime"
        runtime.mkdir(parents=True, exist_ok=True)
        from src.world.world_engine import REAL_DAY_SECONDS
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        creation = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
        log = open(runtime / "engine.log", "a", encoding="utf-8")
        err = open(runtime / "engine.log.err", "a", encoding="utf-8")
        subprocess.Popen(
            [sys.executable, "-m", "src.world.world_engine",
             "--interval", str(REAL_DAY_SECONDS)],
            cwd=str(PROJECT_ROOT),
            stdout=log,
            stderr=err,
            env=env,
            creationflags=creation,
        )
        return True
    except Exception:
        return False


def _engine_stop() -> bool:
    """Ask the engine to rest (it notices the flag within seconds now)."""
    try:
        (PROJECT_ROOT / "world_runtime" / "stop.flag").write_text("stop", encoding="ascii")
        try:
            from src.world.world_state import WorldState
            from src.world import rest_catchup as _rc
            _rc.record_rest(WorldState())
        except Exception:
            pass
        return True
    except Exception:
        return False


def _engine_stopping() -> bool:
    """A stop has been requested but the engine is still finishing up."""
    try:
        return (PROJECT_ROOT / "world_runtime" / "stop.flag").exists()
    except Exception:
        return False


def _queue_1x_catchup(ws, start_after: bool, offer: dict | None = None) -> bool:
    """Remember a 1x catch-up question for the operator. True if one is shown."""
    from src.world import rest_catchup as _rc
    _rc.sync_calendar_to_gmt8(ws)
    offer = offer or _rc.make_offer(ws)
    if int(offer.get("days") or 0) <= 0:
        return False
    st.session_state.ctl_catchup_offer = {
        "days": offer["days"],
        "generate": offer["generate"],
        "skipped": offer["skipped"],
        "from_label": offer["from_label"],
        "to_label": offer["to_label"],
    }
    st.session_state.ctl_start_after_catchup = bool(start_after)
    return True


def _begin_1x_or_start(ws) -> bool:
    """Start the engine, or pause for the 1x rest-catch-up question."""
    from src.world import rest_catchup as _rc
    scale = float(getattr(ws, "time_scale", 1.0) or 1.0)
    if scale <= 1.0:
        _rc.sync_calendar_to_gmt8(ws)
        offer = _rc.make_offer(ws)
        if int(offer.get("days") or 0) > 0:
            _queue_1x_catchup(ws, start_after=True, offer=offer)
            return False
        _rc.clear_rest(ws)
    return _engine_start()


def _run_catchup_generation(ws, manager) -> None:
    from src.world import rest_catchup as _rc
    from src.world.world_engine import WorldEngine
    offer = _rc.make_offer(ws)
    clocks = offer.get("clocks") or []
    if not clocks:
        _rc.clear_rest(ws)
        st.session_state.ctl_catchup_offer = None
        return
    n = len(clocks)
    with st.spinner(
        f"The world is catching up — living {n} missed day(s). "
        "This can take a while; each day the Heirs speak for themselves."
    ):
        engine = WorldEngine(
            llm_model=getattr(manager, "voice_model_active", None)
            or getattr(manager, "llm_model", None)
            or "gemma4:e4b",
            llm_base_url=getattr(manager, "llm_base_url", None),
            llm_api_key=getattr(manager, "llm_api_key", None),
        )
        _rc.generate_missed_days(
            engine, clocks, skipped=int(offer.get("skipped") or 0)
        )
    st.session_state.ctl_catchup_offer = None
    if st.session_state.get("ctl_start_after_catchup") and not _engine_running():
        _engine_start()
    st.success(
        f"Caught up {n} day(s) on the Light Calendar"
        + (f" ({offer['from_label']} → {offer['to_label']})" if offer.get("from_label") else "")
        + "."
    )


def _render_1x_catchup(ws, manager, running: bool) -> None:
    offer = st.session_state.get("ctl_catchup_offer")
    if not offer:
        return
    n = int(offer.get("days") or 0)
    gen = int(offer.get("generate") or n)
    skipped = int(offer.get("skipped") or 0)
    span = ""
    if offer.get("from_label") and offer.get("to_label"):
        span = f" ({offer['from_label']} → {offer['to_label']})"
    extra = ""
    if skipped:
        extra = (
            f" The last {gen} of those days can be lived in full; "
            f"{skipped} quieter day(s) will be noted in the chronicle."
        )
    st.warning(
        f"While Amphoreus rested, **{n} Light-Calendar day(s)** passed{span}. "
        "The calendar is synced to GMT+8. Generate the events and stories "
        f"of those days?{extra}"
    )
    y, nbtn = st.columns(2)
    with y:
        if st.button("Yes — generate those days", type="primary",
                     key="ctl_catchup_yes"):
            _run_catchup_generation(ws, manager)
            st.rerun()
    with nbtn:
        if st.button("No — leave those days unwritten", key="ctl_catchup_no"):
            from src.world import rest_catchup as _rc
            _rc.decline_missed(ws)
            st.session_state.ctl_catchup_offer = None
            if (st.session_state.get("ctl_start_after_catchup")
                    and not running and not _engine_running()):
                _engine_start()
            st.rerun()


# --------------------------------------------------------------------------- #
# Checkpoints — the administrator's door
# --------------------------------------------------------------------------- #
def render_checkpoints() -> None:
    """Save the world, or restore a checkpoint.

    Restoring is deliberately fenced: it overwrites the live world and memory, it has
    never been round-trip tested, and the interface says so before the button rather
    than after the mistake.
    """
    try:
        from src.world import checkpoints as ck
    except Exception as exc:  # pragma: no cover - import guard
        st.caption(f"(checkpoints unavailable: {exc})")
        return

    with st.expander("Checkpoints — save the world, or restore one", expanded=False):
        st.caption(
            "Restoring overwrites the live world and the Heirs' memories. It has "
            "**never been verified** — no lock, no integrity check — so take a "
            "checkpoint immediately before you restore, and expect to go back.")
        snaps = ck.list_checkpoints()
        left, right = st.columns([3, 2])
        with left:
            st.markdown(f"**{len(snaps)} checkpoint(s)**")
            for d in list(reversed(snaps))[:5]:
                st.markdown(f"- `{d.name}`")
        with right:
            if st.button("Take a checkpoint now", key="ckpt_take",
                         use_container_width=True):
                try:
                    path = ck.take(keep=10)
                    st.success(f"Saved {path.name}")
                except Exception as exc:
                    st.error(f"Could not save: {exc}")
        if snaps:
            names = [d.name for d in reversed(snaps)]
            pick = st.selectbox("Restore a checkpoint", names, key="ckpt_pick")
            sure = st.checkbox("I understand this overwrites the live world",
                               key="ckpt_sure")
            if st.button("Restore", key="ckpt_go", disabled=not sure):
                try:
                    info = ck.restore(pick)
                    st.success(f"Restored {info['restored']} files from {pick}.")
                except Exception as exc:
                    st.error(f"Restore failed: {exc}")


# --------------------------------------------------------------------------- #
# The panel
# --------------------------------------------------------------------------- #
def render_control_panel(manager, characters):
    from src.ui_role import is_visitor
    if is_visitor():
        # Read-only visitors see the state, never the controls.
        st.title("Control Panel")
        st.info("Read-only view — the Control Panel is for the operator only.")
        try:
            from src.world.world_state import WorldState
            from src.world import living_world as lw
            from src.core.visitor_mode import current_mode
            ws = WorldState()
            st.markdown(f"- **Experience mode:** {current_mode()}")
            st.markdown(f"- **Black tide enabled:** {bool(ws.black_tide_enabled)}")
            st.markdown(f"- **World engine:** "
                        f"{'running' if _engine_running() else 'stopped'}")
            st.markdown(f"- **Mailbox unread:** "
                        f"{int(lw.unread_count(ws, 'visitor') or 0)}")
            st.markdown(f"- **Time flow:** "
                        f"×{float(getattr(ws, 'time_scale', 1.0) or 1.0):g}")
            _hv = getattr(ws, "heir_voice", None)
            _chain = ("gemma4:e4b",)
            try:
                from src.core.agent_manager import AgentManager
                _chain = getattr(AgentManager, "_VOICE_CHAIN", _chain)
            except Exception:
                pass
            if _hv and _hv in _chain:
                st.markdown(f"- **Heir voice:** {_hv}")
            else:
                _eff = _chain[0] if _chain else "gemma4:e4b"
                _note = (f" (stored '{_hv}' is not installed — using the default)"
                         if _hv else " (default)")
                st.markdown(f"- **Heir voice:** {_eff}{_note}")
            try:
                from src.core.voice_path import get_voice_path, label as _vp_label
                st.markdown(f"- **Voice path:** {_vp_label(get_voice_path())}")
            except Exception:
                pass
            try:
                from src.ui_world_stage import render_world_stage
                render_world_stage(ws, manager, key_prefix="ctl_vis_stage")
            except Exception as _e:
                st.caption(f"(living world status unavailable: {_e})")
        except Exception as e:
            st.caption(f"(status unavailable: {e})")
        return
    st.title("Control Panel")
    st.caption("Choose how you play Amphoreus. Changes take effect immediately and persist.")
    render_checkpoints()

    from src.world.world_state import WorldState
    from src.world import living_world as lw
    from src.core.visitor_mode import current_mode
    from src.core.agent_manager import AgentManager
    from src.core import voice_path as _vp
    from src.core import oplora_client as _oc

    ws = WorldState()
    # Today's reach-outs materialize here (idempotent, deduped per Heir per day)
    # so the mailbox stays alive even when the world engine is not running.
    try:
        lw.materialize_reach_outs(ws)
        ws.save()
    except Exception:
        pass

    # ---------------- 0. Voice path (RAG / Online API / OPLoRA) ----------------
    st.markdown("### Voice path — RAG, Online API, or OPLoRA")
    st.caption(
        "**RAG** — local Ollama Heir voice + Chroma scripture. "
        "**Online API** — a remote OpenAI-compatible model; conversations "
        "leave this machine's GPU alone. The key is stored only in "
        "`secrets/online_llm.json` (gitignored). "
        "**OPLoRA** — local Qwen2.5-7B + per-Heir LoRA. On 8 GB VRAM do not "
        "run RAG and OPLoRA together."
    )
    _cur_path = _vp.get_voice_path()
    _path_choice = st.radio(
        "Which avenue speaks for the Heirs?",
        [_vp.PATH_RAG, _vp.PATH_ONLINE, _vp.PATH_OPLORA],
        index=(
            [_vp.PATH_RAG, _vp.PATH_ONLINE, _vp.PATH_OPLORA].index(_cur_path)
            if _cur_path in (_vp.PATH_RAG, _vp.PATH_ONLINE, _vp.PATH_OPLORA)
            else 0
        ),
        format_func=lambda p: (
            "RAG — Ollama + Chroma (local GPU)"
            if p == _vp.PATH_RAG
            else (
                "Online API — remote LLM (no local GPU)"
                if p == _vp.PATH_ONLINE
                else "OPLoRA — Qwen2.5-7B + Heir adapter (local)"
            )
        ),
        key="ctl_voice_path",
    )
    _ad = _vp.adapters_status()
    st.caption(
        f"Adapters ready: **{_ad['ready_count']}/{_ad['total']}** · "
        f"OPLoRA venv: {'yes' if _ad['venv_exists'] else 'missing'} · "
        f"infer :{_oc.DEFAULT_PORT} {'up' if _oc.is_up() else 'down'} "
        f"(status page stays on :8765)"
    )
    if _path_choice != _cur_path:
        if st.button(
            f"Switch to {_vp.label(_path_choice)}",
            type="primary",
            key="ctl_voice_path_btn",
        ):
            if _path_choice == _vp.PATH_OPLORA:
                with st.spinner("Starting OPLoRA infer server (unload large Ollama models if VRAM is tight)…"):
                    try:
                        import subprocess as _sp
                        _sp.run(
                            ["ollama", "stop", "gemma4:e4b"],
                            capture_output=True, timeout=60,
                        )
                    except Exception:
                        pass
                    _start = _oc.start_server()
                if not _start.get("started") and not _start.get("already"):
                    st.error(_start.get("error") or "Could not start OPLoRA infer server.")
                else:
                    _vp.set_voice_path(_vp.PATH_OPLORA)
                    st.success("Voice path: **OPLoRA**. Visit an Heir to speak through the adapters.")
                    st.rerun()
            else:
                if _cur_path == _vp.PATH_OPLORA:
                    with st.spinner("Stopping OPLoRA infer server…"):
                        _oc.stop_server()
                _vp.set_voice_path(_path_choice)
                if _path_choice == _vp.PATH_ONLINE:
                    st.success(
                        "Voice path: **Online API**. Save a key below; "
                        "Visit chat uses the remote model."
                    )
                else:
                    st.success("Voice path: **RAG**. Heirs speak through Ollama + Chroma again.")
                st.rerun()
    else:
        st.success(f"Active: **{_vp.label(_cur_path)}**.")
        if _cur_path == _vp.PATH_OPLORA:
            c_a, c_b = st.columns(2)
            with c_a:
                if st.button("Start OPLoRA server", key="ctl_oplora_start"):
                    st.write(_oc.start_server())
                    st.rerun()
            with c_b:
                if st.button("Stop OPLoRA server", key="ctl_oplora_stop"):
                    st.write(_oc.stop_server())
                    st.rerun()

    from src.core import online_llm as _ol
    _ol_st = _ol.status()
    st.markdown("#### Online API key")
    st.caption(
        "OpenAI-compatible chat completions. Saved only in "
        f"`{_ol_st['path']}` — never in git or world_state. "
        "Copy `online_llm.example.json` if you prefer to edit the file by hand."
    )
    _prov = st.selectbox(
        "Provider",
        list(_ol.PROVIDERS.keys()),
        index=list(_ol.PROVIDERS.keys()).index(_ol_st["provider"])
        if _ol_st["provider"] in _ol.PROVIDERS else 0,
        format_func=lambda p: _ol.PROVIDERS[p]["label"],
        key="ctl_online_provider",
    )
    _preset = _ol.PROVIDERS[_prov]
    _key_in = st.text_input(
        "API key",
        value="",
        type="password",
        placeholder=("saved: " + _ol_st["key_masked"] if _ol_st["configured"] else "sk-…"),
        key="ctl_online_key",
        help="Leave blank to keep the saved key. Save with an empty field after checking Clear to wipe.",
    )
    _url_in = st.text_input(
        "Base URL",
        value=_ol_st["base_url"] or _preset["base_url"],
        key="ctl_online_url",
    )
    _model_in = st.text_input(
        "Model id",
        value=_ol_st["model"] or _preset["model"],
        key="ctl_online_model",
    )
    c_save, c_clear = st.columns(2)
    with c_save:
        if st.button("Save online API", type="primary", key="ctl_online_save"):
            key_to_store = _key_in.strip() or _ol.load().get("api_key") or ""
            if not key_to_store:
                st.error("Paste an API key first.")
            else:
                _ol.save(
                    key_to_store,
                    provider=_prov,
                    base_url=_url_in,
                    model=_model_in,
                )
                _vp.set_voice_path(_vp.PATH_ONLINE)
                if _cur_path == _vp.PATH_OPLORA:
                    _oc.stop_server()
                st.success(
                    f"Saved. Conversations will use **{_model_in}** at {_url_in} "
                    f"({_ol.mask_key(key_to_store)})."
                )
                st.rerun()
    with c_clear:
        if st.button("Clear saved key", key="ctl_online_clear"):
            _ol.clear_key()
            st.warning("Online API key cleared.")
            st.rerun()
    if _ol_st["configured"]:
        st.caption(f"Saved key: **{_ol_st['key_masked']}** · model **{_ol_st['model']}**")
    else:
        st.caption("No key saved yet — Visit chat will keep waiting.")

    # Optional Cursor-skills aid (RAG path) — default OFF
    st.markdown("### Skills aid (optional)")
    try:
        from src.core import amp_skills as _ask
        _skills_cur = _ask.skills_enabled()
        st.caption(
            "When **ON**, RAG chat injects Amphoreus skill guidance "
            "(`.cursor/skills/`) — voice-first retrieval discipline, not a "
            "lore-bot rewrite. Default **OFF**. Env override: `AMP_SKILLS=1|0`."
        )
        _skills_choice = st.radio(
            "Apply Amphoreus skills in RAG mode?",
            [False, True],
            index=1 if _skills_cur else 0,
            format_func=lambda on: (
                "ON — skills aid (voice + retrieval)"
                if on
                else "OFF — classic RAG (default)"
            ),
            key="ctl_amp_skills",
            disabled=(_cur_path != _vp.PATH_RAG),
        )
        if _cur_path != _vp.PATH_RAG:
            st.info("Skills aid applies only on the **RAG** voice path.")
        elif _skills_choice != _skills_cur:
            if st.button(
                f"Set skills aid {'ON' if _skills_choice else 'OFF'}",
                key="ctl_amp_skills_btn",
            ):
                _ask.set_skills_enabled(bool(_skills_choice))
                st.success(_ask.label())
                st.rerun()
        else:
            st.success(f"Active: **{_ask.label()}**.")
    except Exception as e:
        st.caption(f"Skills aid unavailable ({e}).")

    # Visitor emotion (BERT DistilRoBERTa) — default ON
    st.markdown("### Visitor emotion")
    try:
        from src.core import visitor_emotion as _vem
        _emo_cur = _vem.emotion_enabled()
        st.caption(
            "When **ON**, each Visit line is read for tone (DistilRoBERTa when "
            "installed; lexicon fallback otherwise) and the Heir receives a short "
            "Amphoreus-native cue — colour, not diagnosis. Default **ON**. "
            "Env: `AMP_VISITOR_EMOTION=1|0`. Model: "
            "`python tools/download_visitor_emotion_model.py`."
        )
        _emo_choice = st.radio(
            "Let Heirs sense the visitor's tone?",
            [True, False],
            index=0 if _emo_cur else 1,
            format_func=lambda on: (
                "ON — DistilRoBERTa / lexicon (default)"
                if on
                else "OFF — no tone cue"
            ),
            key="ctl_visitor_emotion",
        )
        if _emo_choice != _emo_cur:
            if st.button(
                f"Set visitor emotion {'ON' if _emo_choice else 'OFF'}",
                key="ctl_visitor_emotion_btn",
            ):
                _vem.set_emotion_enabled(bool(_emo_choice))
                st.success(_vem.backend_label())
                st.rerun()
        else:
            st.success(f"Active: **{_vem.backend_label()}**.")
            if _emo_cur and not _vem.model_on_disk():
                st.info(
                    "Local model folder empty — using lexicon until you run "
                    "`python tools/download_visitor_emotion_model.py` "
                    "(needs `transformers` + CPU `torch`)."
                )
    except Exception as e:
        st.caption(f"Visitor emotion unavailable ({e}).")

    st.markdown("---")

    # ---------------- 1. Experience mode ----------------
    st.markdown("### Experience mode")
    mode = current_mode()
    st.caption(
        ("**Aftermath** — the Heirs remember you as a war-companion."
         if mode == "aftermath" else
         "**Journey** — you are newly arrived; the Heirs do not know you yet.")
    )
    choice = st.radio(
        "Choose how the Heirs know you",
        ["journey", "aftermath"],
        index=0 if mode == "journey" else 1,
        format_func=lambda m: ("Journey — a new arrival"
                               if m == "journey" else "Aftermath — a war-companion"),
        key="ctl_mode",
    )
    if choice != mode:
        st.warning(
            "Switching mode **reseeds every Heir's bond and rewrites their "
            "campaign memories**: Journey makes everyone a stranger; Aftermath "
            "makes everyone a best friend with the shared Flame-Chase Journey."
        )
        if st.button(f"Switch to {choice}", type="primary", key="ctl_mode_btn"):
            res = manager.switch_mode(choice)
            if res.get("switched"):
                st.success(f"Now in **{choice}** mode — {res['heirs']} Heirs reseeded.")
                st.rerun()
            else:
                st.error(res.get("error", "The switch failed."))

    st.markdown("---")

    # ---------------- 2. Live black tide ----------------
    st.markdown("### Live black tide")
    st.caption(
        "**On** — the tide can stir along the edge cities: travel into a surged "
        "city takes an extra day, and the Heirs there grow weary. **Off** — the "
        "world rests at peace (an active surge winds down)."
    )
    bt = st.toggle("Live black tide", value=bool(ws.black_tide_enabled), key="ctl_bt",
                   help="Turning it off also clears any active surge and its darkened skies.")
    if bt != bool(ws.black_tide_enabled):
        ws.set_black_tide(bt)
        st.rerun()

    st.markdown("---")

    # ---------------- Heir voice ----------------
    st.markdown("### Heir voice")
    _voices = list(AgentManager._VOICE_OPTIONS)
    _current_voice = manager.voice_model()
    _labels = {
        "gemma4:e4b": "gemma4:e4b — the Heir voice (gate 5/5, style 88, ~55 tok/s)",
    }
    st.caption(
        "**gemma4:e4b** speaks for the Heirs: it passed the voice gate on a subset "
        "(style 88), runs at roughly 55 tok/s and fits entirely in VRAM. It also serves "
        "as the eye; **gemma3n** keeps the ear. Only installed models are offered, so a "
        "choice can never fail to load."
    )
    _voice = st.radio(
        "Who speaks for the Heirs?",
        _voices,
        index=_voices.index(_current_voice) if _current_voice in _voices else 0,
        format_func=lambda v: _labels.get(v, v),
        key="ctl_voice",
    )
    if _voice != _current_voice:
        _res = manager.set_heir_voice(_voice)
        st.success(f"The Heirs will now speak in {_res['voice']}.")
        st.rerun()

    st.markdown("---")

    # ---------------- 3. Your whereabouts (physical movement) ----------------
    st.markdown("### Your whereabouts")
    st.caption(
        "You are physically in Amphoreus. Move from city to city — the road "
        "takes whole in-game days, and it advances while the world runs "
        "(pausing only while you are mid-conversation with an Heir)."
    )
    vp = ws.visitor_place()
    if vp["kind"] == "traveling":
        st.info(f"You are on the road to **{vp['to']}** — **{vp['remaining']}** day(s) left.")
        _here = vp["from"]
        if st.button(f"Cancel journey (return to {vp['from']})", key="ctl_cancel"):
            ws.visitor_cancel_travel()
            st.success(f"You turn back and return to {vp['from']}.")
            st.rerun()
    else:
        st.success(f"You are in **{vp['at']}**.")
        _here = vp["at"]
    try:
        from src.world import map_data as _md
        _dests = [l for l in _md.ALL_POS
                  if l != _here and _md.travel_time_for(_here, l, "trailblazer") < 999]
    except Exception:
        _dests = []
    if _dests:
        _dest = st.selectbox("Where will you set out for?", _dests, key="ctl_dest")
        _days = _md.travel_days(_here, _dest)
        try:
            from src.world.living_world import surge_travel_penalty as _stp
            _surge_days = _stp(ws, _dest)
        except Exception:
            _surge_days = 0
        if _surge_days:
            _days += _surge_days
            st.caption(f"The road takes **{_days}** in-game day(s) — the black tide "
                       f"adds **{_surge_days}** onto the way into {_dest}.")
        else:
            st.caption(f"The road takes **{_days}** in-game day(s).")
        if st.button("Set out", key="ctl_setout"):
            ws.visitor_set_out(_dest, _days)
            if _days == 0:
                st.success(f"You are already there — welcome to {_dest}.")
            else:
                st.success(f"You set out for {_dest} — {_days} day(s) on the road.")
            st.rerun()

    st.markdown("---")

    # ---------------- Living world (ambient + entities) ----------------
    try:
        from src.ui_world_stage import render_world_stage
        render_world_stage(ws, manager, key_prefix="ctl_stage")
    except Exception as _e:
        st.caption(f"(living world status unavailable: {_e})")

    st.markdown("---")

    # ---------------- 4. World engine + time flow ----------------
    st.markdown("### World engine")
    running = _engine_running()
    stopping = _engine_stopping()
    if not running:
        try:
            from src.world import rest_catchup as _rc
            _rc.record_rest(ws)
        except Exception:
            pass
    if running and stopping:
        st.warning("A stop is in progress — the engine rests as soon as its current "
                   "moment's work allows (a few seconds now).")
    elif running:
        st.success("The world engine is running — Amphoreus lives while you are away.")
    else:
        st.info("The world engine is not running — the Heirs wait for you. Start it to "
                "let the world move on its own. On **Online API**, conversation "
                "leaves this machine's GPU; the world machine still uses local RAM.")

    _render_1x_catchup(ws, manager, running)

    c1, c2 = st.columns(2)
    with c1:
        if st.button("Start the world", disabled=running, key="ctl_eng_start"):
            if _begin_1x_or_start(ws):
                st.success("The world engine is starting… (give it a minute to load)")
                st.rerun()
            elif st.session_state.get("ctl_catchup_offer"):
                st.rerun()
            else:
                st.error("Could not start the engine.")
    with c2:
        if st.button("Stop the world", disabled=not running, key="ctl_eng_stop"):
            _engine_stop()
            st.success("A stop is requested — the engine will rest within seconds.")
            st.rerun()

    st.markdown("### Time flow")
    st.caption(
        "How fast the world elapses while the engine runs, measured linearly "
        "against real time. **1x** follows GMT+8 on the sanctuary Light Calendar "
        "(Hours from midnight). Each Light-Calendar period (~4.8 real hours) "
        "gets one world-machine tick: Entry and Curtain-Fall stay rest; Lucid, "
        "Action, and Parting live. Starting **1x** after a rest syncs that "
        "calendar and asks whether to generate the days the world missed. "
        "**2x–60x** keep the original sim timestamp (Year 4932…) and scale that "
        "clock: **60x** = 24 real minutes per in-game day (each day still needs "
        "a little time to be lived — every Heir decides for themselves when a "
        "voice model is loaded)."
    )
    _scales = [("1x", 1), ("2x", 2), ("5x", 5), ("10x", 10), ("30x", 30), ("60x", 60)]
    _cur_scale = float(ws.time_scale or 1.0)
    _cur_idx = min(range(len(_scales)), key=lambda i: abs(_scales[i][1] - _cur_scale))
    _chosen = st.radio("How fast should the world move?", _scales, index=_cur_idx,
                       format_func=lambda s: s[0], key="ctl_time")
    if float(_chosen[1]) != _cur_scale:
        ws.set_time_scale(_chosen[1])
        if float(_chosen[1]) <= 1.0 and not running:
            _queue_1x_catchup(ws, start_after=False)
        st.rerun()

    st.markdown("---")

    # ---------------- 3c. Compute (GPU) ----------------
    st.markdown("### Compute (GPU)")
    st.caption(
        "Which processor carries the Heirs' **conversation**. The world machine "
        "(hours, hearths, streets, eco, Keeper fallback) always ticks on CPU "
        "and does not need NVIDIA. **NVIDIA CUDA** uses the RTX GPU for talk — "
        "fast, but the 10 GB model is split 62/38 with the CPU because of 8 GB "
        "VRAM. **Integrated (Intel) GPU** uses Vulkan. **CPU only** keeps Ollama "
        "off the NVIDIA device (GPU offline / driver missing). "
        "The **Online API** voice path ignores this."
    )
    try:
        from src.core import compute_mode as _cm
        _cur_cm = _cm.get_compute_mode()
        _cm_opts = ["nvidia", "intel", "cpu"]
        if _cur_cm not in _cm_opts:
            _cur_cm = "nvidia"
        _cm_choice = st.radio(
            "Which processor for the Heirs?",
            _cm_opts,
            index=_cm_opts.index(_cur_cm),
            format_func=lambda m: _cm.MODES[m]["label"],
            key="ctl_compute",
        )
        _cm_changed = _cm_choice != _cur_cm
        if st.button("Apply & restart the AI engine",
                     disabled=not _cm_changed, key="ctl_compute_apply"):
            with st.spinner("Restarting the AI engine with the new compute mode…"):
                _r = _cm.restart_ollama(_cm_choice)
                _cm.set_compute_mode(_cm_choice)
            if _r.get("up"):
                st.success(f"The AI engine is back on **{_r['label']}**.")
            else:
                st.error(f"Could not confirm the server on {_r['label']} — "
                         "check it manually (tools/start_ollama.ps1).")
            st.rerun()
        if _cm_changed:
            st.info(f"Active now: **{_cm.MODES[_cur_cm]['label']}** — "
                    f"pending: **{_cm.MODES[_cm_choice]['label']}** "
                    "(restart above to apply).")
        else:
            st.success(f"Active: **{_cm.MODES[_cur_cm]['label']}**.")
    except Exception as _e:
        st.caption(f"Compute settings unavailable: {_e}")

    st.markdown("---")

    # ---------------- 4. Mailbox ----------------
    st.markdown("### Your mailbox")
    unread = lw.unread_count(ws, "visitor")
    notes = lw.mailbox_for(ws, "visitor")
    st.caption(f"{len(notes)} note(s), **{unread} unread** — also shown in the Gazette.")
    if st.button("Mark all read", disabled=unread == 0, key="ctl_mail"):
        lw.mark_all_read(ws, "visitor")
        ws.save()
        st.rerun()
    if notes:
        with st.expander("Show notes"):
            for n in notes[-8:][::-1]:
                st.markdown(f"- **{n.get('from')}** — {n.get('text')} *({n.get('ts')})*")

    st.markdown("---")
    st.caption("Everything here persists in the world state and is safe to change any time.")
