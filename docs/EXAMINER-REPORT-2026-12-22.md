# Examiner report — 2026-12-22

**Author:** the second Amphoreus session (test examiner). **Subject:** the refinements the
working session made from 2026-10-28 to 2026-12-05. **Method:** an independent offline-suite run,
live-state forensics, targeted re-measurement, and reading the code — nothing in this report is
copied from the handoff or changelog. **No project code was changed by this examination.**

The working session was idle throughout; the only files this examination wrote are
`world_runtime/examiner_*` (logs), `world_runtime/activity_spontaneity.json` (written by the
project's own test), and this report. One side effect: the project's own `test_astronomy.py`
appended a `"note": "test"` row to the production astronomy log (see §7). The working session's
own `test_activity_spontaneity` also rewrote `world_runtime/activity_spontaneity.json`.

---

## Verdict in one paragraph

The measured ground of the voice work is real (the voice figures reproduce from the transcripts),
the social web and the new corpora hold up, and the world is alive, current and calendar-aligned.
But **the headline refinements are not acting as they should**: the letter rework rejects its own
good model output and substitutes ungrammatical, repetitive fallback text; the pet's routine
jitter made its test flaky; the pet's auto-heal has never once started the world; and the dialogue
gate — the acceptance bar for the voice work — **fails: 22/52 cases (42 %) pass in the full
13-Heir run** (it was 45/51, 88 %, on the last full run). The suite is not green either, and its
runner hides part of the failure count.

---

## 1. The suites are not green — and the runner's total is not trustworthy

`python tools/run_all_tests.py` (PYTHONIOENCODING=utf-8), 2026-12-21 23:55 → 2026-12-22 00:04:

```
TOTAL: 2489 passed, 5 failed across 42 suites
no summary from: test_activity_spontaneity, test_amp_skills, test_daybook,
  test_event_material, test_heir_identity, test_meaningful_text, test_mission_memories,
  test_non_formula, test_place_refinement, test_resident_memory, test_sill_identity,
  test_social_ties, test_vivid_stage2, test_voice, test_world_vividness
```

The 5 counted failures come from three suites:

| suite | result | reading |
|---|---|---|
| `test_social_voice_wiring` | 4 passed, 1 failed | deterministic — see §2. The guard for the very bug it was built for is red. |
| `test_pet_mood` | 42 passed, 3 failed | flaky — §3. |
| `test_desktop_status` | 75 passed, 1 failed | passes 76/0 on four standalone runs — intermittent (contention/timing). |

Two more failures are hidden in the "no summary" bucket:

- **`test_activity_spontaneity` exits 1.** In the suite run and again standalone it printed
  `cases: 8  in-character 8.9–9.0  spontaneous 3.9–4.1  hour-aware 9.1–9.2` and
  `VERDICT: they do not yet decide convincingly` (its own bar is spontaneous ≥ 6). The changelog
  recorded `in-character 8.8, spontaneous 6.1, hour-aware 7.9` on 2026-12-04. It is an LLM
  measurement, not an offline suite, but it is run by the offline runner and writes
  `world_runtime/activity_spontaneity.json`.
- **`test_meaningful_text` exits 1 on a default Windows console**: the labels contain `→` and the
  test does not reconfigure stdout, so `print()` raises
  `UnicodeEncodeError: 'charmap' codec can't encode character '\u2192'`. It passes only when
  `PYTHONIOENCODING=utf-8` is set (as in my suite run).

Why the runner hides these:

1. `tools/run_all_tests.py` parses only `(\d+) passed, (\d+) failed`. The seven new Dec-5 suites
   (`test_meaningful_text`, `test_non_formula`, `test_place_refinement`, `test_event_material`,
   `test_social_ties`, `test_heir_identity`, `test_voice`) print `N failure(s)` instead, so they
   are reported `??? no summary` and **excluded from the totals** (as are the older vivid/daybook
   suites).
2. `return 1 if total_fail else 0` (line 67) ignores the exit code when there is no summary, so a
   suite that exits 1 without the magic line does not make the runner fail. "0 failed" therefore
   does not mean the suites passed.

The new suites themselves pass when run individually and counted directly:
test_voice 32 checks (doc says 21), test_non_formula 16 (doc 14), test_meaningful_text 24 (doc 22),
test_place_refinement 49 (doc 32), test_event_material 26 (doc 24), test_social_ties 17 ✓,
test_heir_identity 15 ✓. `test_social_voice_wiring` fails 1 of 5.

---

## 2. Letters (b07ac91) — the model path is rejected and the fallback is broken

This is the most serious functional defect found.

**a) Valid model letters are thrown away.** `src/world/world_events.py::letter_text()` now requires
both `accept_letter(text)` and `_meaningful(text, anchors)`. `_meaningful()` (line 348) wants a
literal anchor substring — the full project title (e.g. `The spear that guards`), the place, or the
last chronicled act. A letter that says "the loom" or "the wall" but not the full title fails.

- `tools/audit_social_voice.py --quick --live 0`: **B1 well-behaved model — 9 letters, 9 model
  calls, model text used 0, fallback 9.** That is why `test_social_voice_wiring` fails
  ("letters use the model") on every run.
- Reproduced directly: `accept_letter(reply)` is `True` for the audit's well-behaved reply, but
  `_meaningful(reply, anchors)` is `False` for mydei→tribbie, cipher→castorice and aglaea→cerydra,
  and `letter_text(..., llm=stub)` returns the fallback after one model call.
- Live state: of the 14 new (non-legacy) letters, **11 are fallback** and only 3 are model-written
  (Dan Heng→Cyrene, Phainon→Aglaea, Cipher→Tribbie).

**b) The fallback fails its own meaningfulness check, every time.** Across all 156 ordered pairs,
only 27 fallback letters (17 %) pass `_meaningful()`; the other 129 get the safety-net clause
appended in `letter_text()`:
`I keep coming back to <anchor> — that is where my days have gone.`
In the live state every one of the 11 fallback letters carries that clause (e.g. Mydei→Dan Heng:
`… Write when you can. Do not write if you cannot. I keep coming back to the spear that guards —
that is where my days have gone.`).

**c) Article stripping produces ungrammatical prose.** `src/core/voice.py:363` strips `the/a/an`
from the project title for `What I am at is {work}` (line 391). Of the 54 fallback letters that use
that frame, **49 are ungrammatical**:
- `What I am at is thousand questions` (Tribbie, live)
- `What I am at is spear that guards` (Mydei, live — twice)
- `What I am at is song for the sea` (Hysilens, live)
- `What I am at is story kept alive` (Cyrene, live)
- `What I am at is unbroken loom` (Aglaea)

**d) The formula is still a formula.** In the 14 new live letters:
`Whether you are still in X I cannot tell from here` appears 7×; `I have only myself to blame` 3×;
`I have made a little progress on my work` 2×; `What I am at is …` 5×. One punctuation join is
wrong: `Do you remember the bread at the gate? It is still bad!, and it made me think of you.`

**e) The Monitor's "hidden" note is unreachable.** `src/desktop/app.py:940` has
`if not letters and hidden:` nested inside `if letters:`; the `(N older template letters hidden…)`
line can never print. `test_meaningful_text` checks only that the string appears in the source.
(There are 16 legacy letters and 14 new ones in the live state.)

**What the tests miss:** `test_meaningful_text` passes because `letter_text()` appends the anchor
clause — the assertion cannot distinguish "the letter is about something" from "the safety net
fired" — and because it runs with a UTF-8 console, while a plain Windows run crashes (see §1).

---

## 3. The pet's routine jitter (0855664) broke `test_pet_mood`

`src/desktop/mood.py::routine_pose()` now offsets the window with
`hash((period_name, int(now) // every)) % 17 - 8`. `hash()` is randomised per process, and
`test_pet_mood.py` asserts poses at epoch `now=1` where the window is usually closed
(hold/every = 8/60, 4/75, 10/120, 7/90). Measured with `PYTHONHASHSEED`:

| seed | Entry | Lucid | Action | Parting |
|---|---|---|---|---|
| 1 | — | look_right | happy | look_left |
| 2 | — | — | — | look_left |
| 3 | dangle | look_right | — | — |
| 4 | — | — | — | look_left |

So the assertions pass or fail at random: 42/3 in the suite run, 43/2 standalone, and the failing
set changes. Use a stable hash or assert against a computed in-window time, and keep the jitter
test in `test_non_formula` (which already checks "not always on" / "window moves").

---

## 4. The dialogue gate fails: 22/52 (42 %) with gemma4:e4b

The handoff says the 13-Heir gate is owed and that a five-case subset scored style 88. I ran the
gate's own instrument with the same configuration as the last full run (2026-10-28: even sample
limit 4, best-of 1, temp 0.4). Generator and judge are both `gemma4:e4b` now — the only voice model
installed — so part of the drop from Oct 28's `gemma3:27b` is the instrument; the standard is still
not met.

**Full run, all thirteen (2026-12-22 00:12–00:20): 22/52 cases pass (42.3 %), mean avg style 77.8.**

| Heir | 2026-10-28 (gemma3:27b) | 2026-12-22 (gemma4:e4b) |
|---|---|---|
| Aglaea | 3/4, 72 | **1/4, 73** |
| Anaxa | 4/4, 88 | **2/4, 82** |
| Castorice | 2/3, 70 | **2/4, 82** |
| Cerydra | 4/4, 88 | **2/4, 82** |
| Cipher | 4/4, 88 | **2/4, 82** |
| Cyrene | 3/4, 86 | **1/4, 66** |
| Dan Heng | 4/4, 88 | **2/4, 82** |
| Evernight | 3/4, 82 | **2/4, 79** |
| Hyacine | 4/4, 88 | **1/4, 76** |
| Hysilens | 2/4, 83 | **1/4, 66** |
| Mydei | 4/4, 88 | **3/4, 85** |
| Phainon | 4/4, 89 | **2/4, 79** |
| Tribbie | 4/4, 89 | **1/4, 78** |
| **total** | **45/51 (88 %)** | **22/52 (42 %)** |

A scoped run of the five weakest voices just before the full run (same configuration, 20 cases)
gave 6/20 (30 %); the full run gives 7/20 for those five, so the result is consistent and not a
fluke of a single run. (The Oct 28 report had 4 cases per Heir, 3 for Castorice; the cases are
otherwise comparable.)

The failing scores land on a few buckets (`88` pass; `75 / 65 / 55 / 35` fail) — the judge is the
generator judging itself, so absolute numbers are not precise. Content is mostly ≥ 60; the blocker
is style, and 58 % of cases miss it. Failing examples:

- Aglaea: `How can I trust your words now...` (style 75); `Does this thread still feel true to the
  whole design...` (55); `You let the gold threads shift.` (75).
- Hysilens: `My violin sings for the quiet sea...` (35); `Just a small sea lion, then... is that
  all?` (65).
- Cyrene: `Want to see a little pink thing for you ♪` (35/40).
- Evernight: `Don't fret about the past... we can still move on ♭.` (65).

Two structural reasons the gate cannot vouch for the Dec-5 work:

1. **The gate tests a prompt production does not use.** It builds
   `loader.build_system_prompt(heir_id)` and then appends its own `SPEECH (measured …)` block, six
   canon lines and ten `HARD STYLE RULES` (including "REPLY IN ONE SHORT SENTENCE — usually under
   14 words", which contradicts the measured cadence: Aglaea 10.1 words/sentence, Anaxa 9.2).
2. **`style_guidance` is not in the chat prompt or in the gate.** It is wired only into
   `src/world/agent.py` (decisions, encounters) and `voice.letter_prompt()` (letters). The visitor's
   chat gets the older `speech.style_measured` guide + voice digest + `contact_block` (address,
   message habits, nicknames), not the measured spec (cadence, syntax, stance, anti-tells). So the
   gate result is about the chat prompt, and the Dec-5 specs have never been measured at the gate.

Reports: `world_runtime/examiner-gate-full-2026-12-22.md` (full) and
`world_runtime/examiner-gate-2026-12-22.md` (scoped). The report header hard-codes
`Generated: 2026-08-10` (`tools/test_dialogue_style.py:520`).

The A/B evidence itself is sound: I recomputed `tools/analyse_voice_large.py` from
`.cache/voice_large.json` and it reproduces exactly (17.5 % → 27.2 %, McNemar exact p = 0.0032,
+9.8 pp CI [−2.1, +14.5], ρ +0.78), and `tools/analyse_heir_voice.py` reproduces the cadence figures
(Aglaea 10.1 w/s / 24 % fragments / 0 % exclaims; Anaxa 9.2 / 30 %). Caveat: that cache predates the
final spec edits (`EVIDENCE-VOICE-LARGE.md` is 02:43; `voice_specs.py` changed again at 15:30,
including Hyacine's cadence line), so the A/B was not re-measured on the final spec.

---

## 5. Auto-heal has never started the world

`world_runtime/pet.log`: `start_world -> ok` = **0**; `start_world -> failed` = **10**
(8 × `Out-File IOException`, 2 × `TimeoutExpired` at 120 s). Every actual start in
`autostart.log` was done by the Startup VBS's `autostart_world.ps1`, not the pet.

Causes, all in code:

- `supervisor.start_world()` runs `tools/start_world.ps1`, which runs the engine **in the
  foreground** (`& $py -m src.world.world_engine … | Tee-Object …`) and first appends
  `engine_run.log`. `_run(..., timeout=120)` therefore times out on any successful foreground
  start (the two `TimeoutExpired` rows) and can kill what it started.
- The Startup VBS (`Amphoreus World.vbs`) launches `autostart_world.ps1` and `start_pet.ps1`
  **concurrently**. The pet's supervisor then races the autostart for `engine_run.log`
  (`Out-File IOException`), or reports a failure while the autostart is already bringing the world
  up. The pet is left with a false "failed" verdict and a 5-minute cooldown.

A single detached start path (or having the supervisor defer to `autostart_world.ps1` / wait for
ownership) would fix both. Note the engine pid guard itself works (engine.log shows refusals).

---

## 6. Stale state: the deleted voice model is still persisted

`world_runtime/world_state.json` says `"heir_voice": "qwen2.5:14b-instruct"`, a model that was
deleted on 2026-12-04. The manager ignores it (`_VOICE_CHAIN = ("gemma4:e4b",)`), so chat falls
back correctly; but the Control Panel prints `**Heir voice:** qwen2.5:14b-instruct`
(`src/ui_control_panel.py:263`). Sweep the persisted value (and any UI/state reads) as part of the
model-trim work.

---

## 7. Astronomy works — but its test writes to the live log

The nightly Thief Star fired on the desktop at 19:12 on 12-18..12-21 (`astronomy_log.jsonl`,
"played on the desktop"), and the Sky tab/Sky scheduler files are in place.

But `tools/test_astronomy.py:109` calls `astronomy.log_event(...)` against the **production**
`world_runtime/astronomy_log.jsonl`. There are now **6 `"note": "test"` rows** in that log (one
appended by my suite run at 23:56:21), and the Monitor's Sky tab (`astronomy.read_log(8)`) shows the
newest one as an ordinary event — no note, indistinguishable from a real one. Point the test at a
temp log or clean up after it.

Also for the record: `lore_gap.py` reports `missing_days 0, missing_anecdote_days 19`. That is
expected — anecdotes are recorded only when an Heir is visited, and the last anecdote is 12-01; it
is a report, not a bug.

---

## 8. Docs and repo hygiene

- **Tab-escape corruption in docs.** `docs/VOICE.md` lines 80, 115, 138, 143, 173, 208 and
  `docs/SOCIAL-WEB.md` line 87 contain literal tabs and lost the leading `t`: e.g.
  `	ools/analyse_heir_voice.py`, `**ignores 	hink: false**`, `	ools/test_heir_identity.py`.
  (A Python non-raw string with `\t` was written to the file.)
- **Control characters in source docstrings.** `src/desktop/supervisor.py:101` is
  `"""\x1bngine | \x08ackfill | …` and `src/desktop/mood.py:32` has `\x1bvery` — ESC/BS where
  "engine | backfill" and "every … seconds" were meant. Harmless at runtime, but the docstrings
  are unreadable.
- **Stale check counts in `docs/VOICE.md`**: test_voice says 21 (actual 32), test_non_formula 14
  (16), test_meaningful_text 22 (24), test_place_refinement 32 (49), test_event_material 24 (26).
- **Uncommitted since Dec 5** (standing rule: commit every coherent change):
  `tools/fetch_amphoreus_texts.py` (parser accepts any `:` line) and `tools/gen_mem_states.py`
  (CPU fallback for SD-Turbo). Plus six untracked `docs/RESEMBLANCE-STYLE-REPORT-*.md`.
- `test_dialogue_style.py` report header hard-codes `Generated: 2026-08-10`.

---

## 9. What was verified working

- **Canon / cards**: `tools/audit_heir_claims.py` → 0 missing structural claims, all thirteen.
- **Voice basis**: `analyse_heir_voice.py` reproduces the documented metrics; `test_voice` (32
  checks), `test_non_formula` (16), `test_place_refinement` (49) and `test_event_material` (26) pass;
  address proof lines are in the databank (two quotes are stripped of their inner quotation marks —
  substance verified); social web: inner 69 % in the audit; `test_social_ties` 17/17.
- **Corpora**: `databank/missions/events/amphoreus-messages.md` (51 KB) and the interactive-texts
  corpus exist and are tested; `test_mission_memories` OK; `test_sill_identity` 13/13.
- **World**: engine alive (pid 22364 + parent 19188); overlay = GMT+8 (Year 4933 · Membrance ·
  Week 3 · Day 6 · Entry Hour at 00:0x); chronicle current to 12-21 19:22, 0 missed days; 0 blank
  Heir lines in the last 7 days; night activity wired (`_night_choices`, `AMP_NIGHT_ACTIVITY`);
  lorebook wired (`context_builder`, 23 checks); checkpoints 4 (last 2026-11-01).
- **Desktop**: Mem running (pid 16476), pet_state sane; 26 "played on the desktop" sky rows;
  `test_desktop_status` 76/0 standalone; `test_pet_mood` passes when the hash seed lands in-window.
- **Big green suites**: test_sanctuary_live 163 (the Oct-28 relational-clock fix holds),
  test_ecosystem 298, test_eternal_page 395, test_anecdotes 187, test_matte_q_faces 129,
  test_cyrene_cycle 97, test_group_chat 79, test_society_life 71, test_eternal_sill 32,
  test_rest_catchup 15, test_sanctuary_boot 26, test_sanctuary_calendar 34, test_lorebook 23,
  test_power_mode 38, test_status_guard 15, test_style_gate 20.

---

## 10. Communication with the working session

This session could not reach `session-f2a2d909-7800-487d-9f3f-b4648ff271b8` directly:

- `send_message` returned `subagent "session-f2a2d909-…" has no supported continuation state and
  cannot be resumed; choose a different target` — it addresses only one's own subagent tree
  (`list_agents` shows only `lead`).
- The cross-session tool, `session_send_message`, is **not registered in this profile**: the
  web-app bundle's `tool-session-control` row (`include:tool-session-control`, package
  `@deepseek-ai/dsh-tool-session-control`) is `inactive`. The documented way to enable it is to
  append this to `C:\Users\17501\.dsh\profiles\desktop\cordis.patch.yml`:

  ```yaml
  - id: tool-session-control
    disabled: false
  ```

  and restarting the profile. Agent teamwork (the Team task board) is per subagent tree and does
  not bridge two ordinary Sessions.

So the fixes above are for the working session; it should be told to read this file.

---

## Evidence index

| what | where |
|---|---|
| full offline suite log | `world_runtime/examiner_suites_2026-12-21.log` |
| scoped gate (5 Heirs, limit 4, best-of 1, temp 0.4) | `world_runtime/examiner_gate_2026-12-22.log`, `world_runtime/examiner-gate-2026-12-22.md` |
| full 13-Heir gate (same config) | `world_runtime/examiner_gate_full_2026-12-22.log`, `world_runtime/examiner-gate-full-2026-12-22.md` |
| social-voice audit quick | `python tools/audit_social_voice.py --quick --live 0` |
| voice large analysis | `python tools/analyse_voice_large.py` (recomputed) |
| auto-heal evidence | `world_runtime/pet.log` (`start_world -> ok` 0, `failed` 10), `world_runtime/autostart.log` |
| astronomy log pollution | `world_runtime/astronomy_log.jsonl` (6 `note: test` rows) |
| live letters | `world_runtime/world_state.json` → `letters` (30 = 16 legacy + 14 new; 11 fallback) |

---

## Addendum — 2026-12-23: what was enacted

After the operator's instruction to enact the refinements, the defects above were fixed with
minimal changes to existing assets (no art or asset file was touched; historical reports and the
archive were not rewritten). Commits: `bd1a72c` (letters + harness), `d0dab18` (voice wiring +
gate), `1ac5db3` (auto-heal), `7ac3f73` (astronomy, heir_voice, docstrings), `cef2028` (model
lists), `48df2f7` (working-session leftovers), `31a5768` (runner UTF-8); the license and dialogue
record are in `fabb205` and `34da25c`.

| § | Defect | What changed | Evidence after |
|---|---|---|---|
| 2 | letters: model path rejected; fallback grammar/repetition; Monitor note unreachable | `_meaningful()` matches anchors by content words; the fallback keeps the article, normalises punctuation, puts the project in every non-passing shape, and varies the "where are you" line (35 %, three forms); the audit's well-behaved model names the prompt's project; the Monitor note is reachable; tests grew to 36 checks | 156/156 fallback letters pass `_meaningful` without the safety net; audit B1 9/9 model text; `test_social_voice_wiring` 5/5; stub-reproduced model letters accepted |
| 1 | runner hides failures; summaries; cp1252 crashes; `test_pet_mood` flake; `test_activity_spontaneity` in the offline suite | exit-1-no-summary counts as a failure; failing checks are printed; six suites print `X passed, Y failed`; activity moved to `NEEDS_BACKEND`; pet-mood test searches the jittered cycle; runner sets UTF-8 for itself and children (a second crash it exposed: `U+FFFD` on cp1252) | `python tools/run_all_tests.py` on a plain console: **2688 passed, 0 failed across 49 suites**; pet mood 46/0 across 5 hash seeds; desktop status 76/0 |
| 4 | gate prompt not production; specs not in chat; gate date; gate failing | `build_system_prompt` appends `style_guidance(cid, "chat")`; gate Rule 1 aligned; report dated; A/B baseline preserved via `include_style=False` | scoped five Heirs 6/20 → **11/20**; full 13-Heir 22/52 (42 %) → **26/52 (50 %)**; still below the style ≥ 85 bar |
| 5 | auto-heal never started the world | `_run` captures by temp file (the engine inherited the pipe and blocked a 97 s "start"); `start_world()` → `autostart_world.ps1`; `start_world.ps1` wrapper; start lock | engine stopped, Mem restarted: `pet.log` 00:52:56 `start_world -> ok: engine start requested`, `autostart.log` 00:52:56 engine started, guard `engine` |
| 7 | astronomy test wrote the live log | test points `astronomy.LOG` at a temp file; six `"note":"test"` rows removed | `test_astronomy` 30/0; production log 36 real rows |
| 6 | stale `heir_voice` | cleared; `AgentManager` forgets an uninstalled saved voice; Control Panel shows the effective voice | `world_state.json` `heir_voice: null`, loaded by the restarted engine |
| 8 | docs/encoding; uncommitted files | control chars removed (scan clean); counts updated; README/ATTRIBUTIONS name only the installed models; working-session fixes and dated reports committed | `py_compile` clean; `test_power_mode` 38/0; `test_place_refinement` 49/0 |
| 9 | evidence staleness; README models | postscript added to `EVIDENCE-VOICE-LARGE.md`; model lists refreshed | — |

### Still open (honest)

- **The voice gate is still below its bar** — 26/52 (50 %), 11/20 on the five weakest — even with
  the measured specs now in the prompt. The judge is the generator itself (`gemma4:e4b`), and the
  remaining failures cluster on the same `75/65/35` scores; the next honest step is the best-of-N
  profile filter recommended in `EVIDENCE-VOICE-LARGE.md`, not more card rules.
- **`test_activity_spontaneity` still reports `spontaneous 4.1`** (`in-character 9.0`,
  `hour-aware 9.1`) — "they do not yet decide convincingly" by its own bar. It is now a
  `NEEDS_BACKEND` measurement, not an offline regression suite; the request behind it (T050) is
  the one the judge says is not yet met.
- The 14 letters already in `world_state.json` (11 old-style fallback) remain as history; only new
  letters use the fixed path. Legacy template letters stay hidden in the Monitor.
- `CHANGELOG`'s `2026-10-28 — the world kept running` section still groups Oct 29 / Nov 1 / Dec 1
  work under one date heading (a dated split would rewrite the record; not done).
- `test_desktop_status` failed once under load on 2026-12-22 and passed 76/0 today; the runner now
  prints failing checks, so a recurrence will name the check.
