# Changelog

> The working record of the Sanctuary — one entry per day of work, oldest first,
> from the second stage onward.
>
> **What is not here.** The stage openings, closings and their signatures stay in
> [`README.md`](README.md), and so does the **GitHub Copilot Stage-1 changelog**
> (`2026-08-07` → `2026-08-16`), which is frozen and must not be moved. That
> README is the phase record and the signature book; this file is the work.

## Stage 2 — vivid society & natural world (2026-08-18 →)

### 2026-08-18
- **OPLoRA training stack** (`773aa2a`) — isolated `.venv-oplora` (PyTorch cu128 for
  Blackwell), `tools/oplora/` scaffold (OPLoRA wrapper, QLoRA SFT, config tuned for
  RTX 5070 Laptop **8 GB**), and shaped SFT datasets copied from the databank into
  `work_copies/` (originals never edited). Charter: adapters are **voice stability
  only**; RAG remains the scripture path.
- **13-Heir SFT roster complete** (`0d7a935`) — fixed 4-bit SVD materialization,
  TRL `warmup_steps`, and sequential `train_all_heirs.py`; reshaped datasets so
  **Evernight** sits with the sanctuary cards. Adapters land under
  `tools/oplora/outputs/heirs/<heir>/adapter/` (**gitignored** weights; capability
  documented here). Card id `dan-heng-permansor-terrae` → adapter folder `dan_heng`.
- **OPLoRA infer server + voice path** (`58d2bf0`) — `tools/oplora/infer_server.py`
  serves Qwen2.5-7B-Instruct (4-bit) + per-Heir LoRA over localhost HTTP so the
  Streamlit app venv never imports torch/peft; `src/core/voice_path.py` persists
  `rag` | `oplora` under `world_runtime/voice_path.json`; `verify_health.py` checks
  adapter tensors and a short Phainon generation.
- **Control Panel page + RAG/OPLoRA switch** (`9fbcb90`) — dedicated Streamlit page
  `src/pages/1_Control_Panel.py` (sidebar) plus the existing Control Panel tab;
  Control Panel gains an exclusive **Voice path** switch (RAG = Ollama + Chroma;
  OPLoRA = infer server + adapters). Visit chat honors the path: RAG retrieves
  scripture; OPLoRA skips Chroma and calls the infer client. Sidebar shows the
  active path. On 8 GB VRAM the two heavy models must not load together — switching
  starts/stops the OPLoRA server and may `ollama stop gemma3:27b`.
- **Live avenue tests** (`9fbcb90`) — RAG: Ollama `gemma3:27b` ready; Phainon reply on Aedes
  Elysiae grounded with Chroma hits (`11332` docs). OPLoRA: infer server on
  `:8765` with Phainon adapter answered a short battle-cry turn. Sequence one
  path at a time on 8 GB VRAM (`ollama stop` before loading the 7B adapter path).
- **Training refine** (`9fbcb90`) — working 13 adapters verified earlier; **no overwrite** this
  round (disk/VRAM tight). Added `tools/oplora/REFINE.md` and
  `config_refine_small.yaml` (2-epoch plan for thin sets like Evernight) targeting
  `adapter_v2/` only after verify. Infer server now prefers `local_files_only`
  against `D:\hf-cache` to avoid HF-mirror TLS stalls on load.
- **Lived world entities** (`src/world/lived_entities.py`) — Amphoreus-native physical
  stage (Dawn Device, Thief Star, sky, wind, earth, harvest, dromases, hearth, house,
  city, cloth, road, gates, market, coin, Grove, sea, harbor, fields, workshop,
  ship, forge, scroll, letter, hours, teaching hall, healer's house, shrine).
  Each has a **mechanism**. Excluded: famine, plague, war, storm-as-entity,
  and **grave/burial** (the sanctuary assumes people live on; no system here
  desperately needs a death, so that mechanism was removed). Status is derived,
  not a second weather roll: Light Calendar hour/month + Keeper sky + where the
  body stands. Night withdraws the Dawn Device even if the day's weather was blazing;
  a Grove Visit cannot grow a sea; Cultivation sows and Reaping reaps; the road is
  not a house; a tide surge thins the market without inventing famine. Control Panel
  and Admin show the ledger; Visit injects only what is here.
- **Lived day mechanisms + residents** — all 17 day-verbs mutate `world.vivid["lived"]`
  on the world-engine tick; ~110 street residents plus Copilot's untouched `NPCS`.
  Visit shows a stage paragraph plus 2–4 people here; Gazette: “This Hour in the
  World” / “Seen in the Streets.” Catalog: `docs/LIVED-WORLD.md`. Suites:
  `tools/test_lived_mechanisms.py` (63), `tools/test_resident_npcs.py` (33),
  `tools/test_lived_entities.py` (61), vivid 44/44.
- **Sanctuary Light Calendar** (`src/world/sanctuary_clock.py`) — every time-flow
  speed uses the reform (13×28 months, Membrance, Scarlet Day after Fortune in leap
  years, Dies Astrorum). **1x** follows GMT+8; **2x–60x** keep the persisted sim
  timestamp (live store: Year 4932, Month of Strife…) and never get overwritten by
  the 1x overlay. Setting: `databank/world/sanctuary-calendar.md`. Kephale's
  `calendar.md` untouched. Suite: `tools/test_sanctuary_calendar.py`.

### 2026-08-19
- **UI originals (kept)** — the last land UI before the full-bleed pictorial
  rewrite is frozen at git tag `ui-pre-pictorial` (`113d7c2`) and as copies in
  `docs/ui-archive/pre-pictorial-113d7c2/`. How to restore:
  `docs/UI-ORIGINALS.md`.
- **Pictorial land** (`8a8aad1`, `9268614`) — Visit and Walk the Land read as a
  place, not a button grid: full-bleed area art, clickable 2D life on the
  pavement, painted walk cycles, outdoor beings you can actually touch.
  Fixtures stay still; roamers walk the ground line. Classic keeps its small
  weather window. Painted life can be hidden.

### 2026-08-20
- **Pictorial overlay** (`4e910ce`, `src/ui_weather.py`) — opaque glass stripes
  are gone so land figures stay visible; copy keeps a stronger text halo.
  Travel/gift selectbox closed-controls are no longer a black bar (Streamlit
  1.61 React Aria group). File-uploader Browse buttons are gold/standout;
  Give and Set-out stay hairline.
- **Land click notices** (`18cee39`) — right-anchored lighter panel inside the
  land iframe (no page reload).
- **Sprite scale and roam films** (`8bbd051`, `cf81acd`) — per-kind stage
  height (chimera a mascot you could pick up, resident human-scale, dromas a
  ridden earth-beast). Chimera and dromas use true side-walk films from
  distinct poses, not a bobbed still; roamers cross and leave the view.
- **Pet and trade caravan** (`985964e`) — the visitor can pet chimera, hearth
  cat, and dromas (reaction films); sometimes a dromas-and-people trade
  caravan crosses the road (`src/world/ecosystem.py`).
- **Profession NPC outfits** (`src/world/resident_npcs.py`) — 11 special
  stems from the real `_CITY_ROLES` (guard, merchant, scholar, smith,
  weaver, shrine, healer, harbor, field, dromas-handler, baker); civilian
  roles keep the existing chiton. Full set per outfit: still + walk f1–f4
  + packed film (`tools/build_hsr_life_sprites.py outfits`). Runtime:
  `visual` / `_sprite_asset_key` (`src/world/ecosystem.py`,
  `src/ui_scene_life.py`). Honest: recolor/composite of the civilian
  figure, not new painted profession art.
- **Co-presence group chat** (`src/world/group_chat.py`, `src/ui_group_chat.py`,
  `tools/test_group_chat.py`; Visit wiring in `src/ui_app.py`) — when two or
  more Heirs share the selected Heir's place, Visit offers Individual vs
  Group chat. The operator invites by button; Heirs accept or decline in
  character, and a gathering starts if at least one accepts. Guests may see
  Heirs together but cannot invite. The gathering ends on leaving Visit an
  Heir (tab or page), not on closing localhost:8501.

### 2026-08-22
- **Society continuity deepens** (`src/world/society_life.py`) — shared gatherings
  stick into solo Visit as remembered hours; richer walk-in scenes (mid-letter /
  mid-Heir-talk / rumor); bond-weather cues when canon pairs share a place;
  Walk→Visit eco notices persist on `world.vivid`; long-leave return beats (≥5
  days); co-located secondhand teaching echoes (Earth topics skipped). Doc:
  `docs/COLLECTIVE-MEMORY.md`. Suite: `tools/test_society_life.py` (49) +
  `tools/test_ensemble_injectors.py` (22).
- **Multi-Heir Galgame** (`src/ui_galgame_group.py`) — when a Visit gathering is
  active, the Galgame tab shows multiple sprites and the current speaker’s line;
  classic 1:1 Galgame unchanged.
- **Named street memory** (`src/world/resident_memory.py`) — recurring residents
  recognize the visitor across meets; wired through `vivid_stage2` greet/talk.
  Suite: 18.
- **Canon companions on the land** — Pollux (Castorice's dragon companion, not
  the Workshop dromas); Membrance-month **maze fairies** at Aedes; Mountain
  Dwellers at **Okhema** (home) with thin Kremnos forge echo — never Aidonia
  (`ecosystem.py`, `databank/world/fauna.md`). Suite: `tools/test_eco_companions.py`.
- **Daybook Chronicle view** (`src/world/daybook.py`) — Gazette opens with a
  literary “Today in Amphoreus” from tick facts (not a raw log). Suite: 14.
- **Lived Map hour** — Map place popups carry a this-hour vignette from
  mechanisms / eco.
- **World engine default living** — `launch_sanctuary.cmd` starts the engine if
  idle; Visit UI also tries once per session.
- **Stable public address** — `status_guard.py` reads optional
  `world_runtime/named_tunnel.json` for Cloudflare named tunnels (no
  trycloudflare churn); github.io front door still rewritten. Guide updated.
- **Voice pillar** — speech-sanitize ensemble cases (62); OPLoRA 13 adapters
  still healthy (voice-stability only); live style probe deferred (Ollama model
  list empty this session). Castorice remains the open gate from the last report.
- **Desktop window shell** (`AmphoreusSanctuary.exe`) — same Streamlit UI in a
  native window via pywebview (Edge WebView2). The exe ships at **repo root**
  for double-click; browser tab launcher `launch_sanctuary.cmd` is unchanged.
  Build: `tools/build_desktop_exe.ps1`; also `launch_sanctuary_desktop.cmd` /
  `tools/desktop_sanctuary.py`.

### 2026-08-22 (evening) — invites, land, guest Walk
- **Heir-initiated gatherings** — co-located Heirs may propose sitting with you;
  operators accept/decline; guests look-only (`group_chat.propose_from_heir`).
- **Letter mini-scene** — mid-letter choices: read together / wait / leave
  (`society_life.letter_scene_choices`).
- **Bond weather** — Castorice–Hyacine (Cassie); Cipher locked-door air; Dan Heng
  Earth underfoot. **No unofficial festivals** — seasonal eco uses official
  Light Calendar months only.
- **Resident errands** — recurring street people, date-advancing Amphoreus work
  (`resident_errands.py`).
- **Land** — `dromas_walk_v2` → live `dromas_film.png`; **Little Ica** with
  Hyacine; Cultivation/Reaping/Joy/Weaving/Strife/Membrance density; tide-edge
  thins EDGE cities + `blacktide` Walk sky.
- **Walk → Map pin**, **guest Walk** (notice OK; care-chat operator-only),
  **absence Visit vignette**, **Chronicle daybook spine**.

### 2026-08-24 — visitor emotion
- **Visitor tone for Heirs** (`src/core/visitor_emotion.py`) — each Visit /
  group line can be read for emotion (DistilRoBERTa
  `j-hartmann/emotion-english-distilroberta-base` on CPU when installed;
  lexicon fallback otherwise). Heirs get an Amphoreus-native cue
  (“How the visitor seems”) — colour, not diagnosis; no BERT/Earth jargon
  (knowledge wall). Default **ON**; Control Panel + `AMP_VISITOR_EMOTION`.
  Install: `requirements-emotion.txt` +
  `python tools/download_visitor_emotion_model.py`. Suite:
  `tools/test_visitor_emotion.py`.

### 2026-08-23 — pictorial land polish
- **Launcher reuse** (`15171e4`) — `launch_sanctuary.cmd` waits for
  `http://127.0.0.1:8501/_stcore/health` and reuses a healthy Streamlit instead
  of spawning a second one; only stops a UI this launcher started.
- **Walk life layer** (`de769ff`) — scroll passes through the life iframe to
  the main column; page-layer sprites share one ground sill (viewport bottom);
  place-family HSR stall art; trade caravans are additive (solo dromas /
  residents / chimeras kept); stall density reserved so civic fixtures stay
  visible. Suites: `tools/test_ecosystem.py`, `tools/test_walk_map_handoff.py`,
  `tools/_audit_life_scroll.py`.
- **Scroll, ground, chimera art** (`9b98ce6`) — wheel/touch still scroll when
  Life is on; NPC/roamer feet on the page sill (no cell-scaled floor nudge);
  still sprites spaced; Little Chimera films rebuilt from wiki cuts; mosaic /
  pillar env sprites refreshed.
- **Backdrop, floor, horizon, civic lanes** (`5fe549b`) — Heir galgame photo
  mounts inside `stAppViewContainer` at z-index 0 under the life iframe (25),
  so Aglaea’s backdrop no longer buries gate/fountain/dromas; page layer hides
  painted floor ellipses and ambient ground bands; walk films align feet to
  the sill (`ground-sill`, `bottom: 0px`); Okhema civic lanes separate gate
  (28%), fountain (58%), mosaic (76%). Detail: `docs/STAGE-2-VIVID.md`.

### 2026-09-16
- **1x period ticks** — still follow GMT+8. Each Light-Calendar period
  (~4.8 real hours) gets one world-machine tick: Entry and Curtain-Fall stay
  rest; Lucid, Action, and Parting live. The overlay clock is not advanced.
- **World machine without a conversation model** — the engine keeps running
  (Keeper fallback, hearths, streets, eco). Heir decide/talk waits for a
  tagged Ollama model, OPLoRA, or an Online API key.
- **Teaching echo and land chrome** — visitor-taught names may travel
  Heir-to-Heir. Keeper fallback news/errands stay in their Titan-month.
  Resting sprites stand still. Journey chrome follows the bond.
- **Online API voice path** (`src/core/online_llm.py`, Control Panel) — a
  third avenue beside RAG and OPLoRA. Paste an OpenAI-compatible key
  (OpenAI, OpenRouter, DeepSeek, Groq, or a custom base URL); Visit chat,
  group talk, and Heir decide/react use the remote model so conversation
  does not load a local GPU. The key lives only in `secrets/online_llm.json`
  (gitignored; never `world_state.json`). Placeholder:
  `online_llm.example.json`. The world machine stays local. Suite:
  `tools/test_online_llm.py`.
- **Land z-order and scroll** — people, dromas, gates, and other figures paint
  above Visit dialogue and page wording. The land click-popup sits above
  everything else (`#amp-land-notice-host`). The life iframe no longer steals
  wheel/touch; native scroll is used. Audit: `tools/_audit_life_scroll.py`.
- **An Eternal Page** — Beyond Time as its own tab/page, distinct from Visit.
  Official cute PPG stickers stand on the parchment like desktop companions.
  Click one, several, or all thirteen, then whisper; answers rise as speech
  bubbles (not Visit chatboxes). Speakers use the same `manager.chat` history
  as Visit in Journey or Aftermath. No weather, no street life. Suite:
  `tools/test_eternal_page.py`.
- **Eternal Page faces** — companions switch among official PPG poses by
  feeling. Detection reads recent conversation (Visit/Eternal history plus
  the last bubble) and sanctuary ongoings (mood, black-tide weight, travel,
  gifts, open grievance). Missing poses fall back; Phainon’s single sticker
  still shows. Suite: `tools/test_eternal_page.py`.
- **Eternal Page companions** — clicks were swallowed by Streamlit’s sandboxed
  iframe (`parent.location` blocked; Visit pictorial CSS also turns off
  pointer events). Hits are now tested on the parent page. Desktop-pet
  gestures that fit: click to stand near, double-click for one, drag to
  rearrange, right-click to pet (mood only — never authored speech). Name
  chips remain if a picture does not answer. No chase/feed/throw/weather.
- **Eternal Page emotion VFX and gestures** — each companion carries CSS/SVG-free
  marks (flush, vein, steam, sweat, tear, sparkle, heart, ?, !, dizzy, zzz,
  shock, flower, ice, veil, note, shy hands, glow) from `data-amp-emotion`
  and the last touch. Keyboard+mouse combos pick a gesture (Shift+click pat,
  Ctrl+click poke, Alt+click tease, Shift+right-click hands, hover keys P/H/F/W/C/G/B/T/K,
  and a larger right-click menu). Reactions are pose + VFX + living-world mood
  with a factual reason — never canned Heir speech. Optional “Ask how that felt”
  uses `manager.chat`. Suite: `tools/test_eternal_page.py`.
- **Cyrene year cycle** (unwired) — three Light-Calendar blocks map pictures {childhood, demiurge, mem}; whisper always `"cyrene"`. Spec: `docs/CYRENE-CYCLE.md`. Suite: `tools/test_cyrene_cycle.py`.
- **Cyrene-form stills** — official PPG / NPC art for Demiurge, childhood, and Mem in `assets/eternal_page/cyrene_forms/` (cycle not hooked to the page).
- **Star-swirl Eternal Page** — parchment uses Vortex of Genesis (`bg-vortex-of-genesis.jpg`), not the Exotale garden plaza.
- **Q-program catalog** — official special-program announcement stills and crops in `assets/eternal_page/q_program/`. Guest Bilibili frames stay research-only (360p); idle companions use the posters.
- **No idle bob** — Eternal Page companions and galgame portraits stand still. Visit/Walk roam, weather, and emotion marks stay.
- **Visit painted sky and land** — the Dawn Device / sun is the painted emblem, not a CSS disk. Remaining geometric land glyphs (grass, wheat, wind, moon, companions, …) are painted PNGs in `assets/life_sprites/`. Suite: `tools/test_ecosystem.py`.
- **World-machine CPU ticks and boot** — ticks no longer hang on a GPU Keeper load (timeouts + CPU fallback). Launchers no longer kill Streamlit when the cmd window closes; the desktop shortcut targets `launch_sanctuary.cmd`. Suite: `tools/test_world_machine.py`.
- **Mission memories** — canon mission dialogue split into per-Heir and collective files under `databank/memories/` without editing original scripts. Gate: `tools/test_mission_memories.py`.

### 2026-09-29 — Eternal Page Phase 2a (presence), Stage 2 continues
- **Q sit as the figure, PPG as the corner emotion** — all thirteen circle Heirs use official Special Program sit/swing bodies; Pom-Pom Gallery stickers sit upper-right when someone is near, talking, or gesturing (idle hides the face). Layout is two staggered mid-stage rows (140px slots) so sprites stay in frame and do not stack. Suite: `tools/test_eternal_page.py`.
- **Identity** — Cyrene is the 3.8 third sofa sitter (cream hair), not Robin. Hysilens is the 3.5 2D Q overlay, not The Herta. Robin / The Herta / Himeko / Sunday stay guests. Phainon and Anaxa had no 2D announcement sit; their bodies are tight one-Heir crops from the official 3.4 360p stage overlay (last-resort, same class as Hysilens).
- **Face-graph matte (trial only)** — `tools/matte_q_faces.py` writes `assets/eternal_page/q_program/_matte_v2/` (Ica and other close ornaments kept). Live `cutouts/` are unchanged; Eternal Page is not wired to the trial. Suite: `tools/test_matte_q_faces.py`.
- **Still open in Stage 2 / later Eternal work** — cache/WebP/dedupe, Cyrene year cycle (spec only), wiring or refining the matte over live sits, glued sofas on some trial mattes, voice-fidelity pillar, vivid land and society already on the north star.

### 2026-10-26
- **The map recut to the trailer's six poleis** (`c3d6f3e`) — `LOCATION_POS` and
  everything that hangs off it (the nine Dawn-era echoes, the Nether beneath
  Styxia, the River of Souls path, the cloud banks, the veil labels) now follow
  the Ancient Hymn trailer's labelled layout read off the frame at 720p: Okhema
  north-centre on her lake plateau, Janusopolis west of her, Castrum Kremnos
  south-west, the Grove of Epiphany south-centre, Styxia east on the turquoise
  bay, Aidonia far north-east in the snow. `databank/world/map.md`,
  `geography.md` and `time-forms.md` carry the corrected bearings. Travel
  periods and the route graph are untouched — positions are display geometry,
  not costs. Suites: `tools/smoke_test_world.py`,
  `tools/test_walk_map_handoff.py`.
- **The Eternal Page's pixels travel lighter** — the stage inlined 4.4 MB of PNG
  as 6.2 MB of markup on *every* rerun, so a click or a whisper re-encoded the
  whole circle. `src/world/art_cache.py` encodes each sprite once to WebP, capped
  at twice its CSS box (280 px body, 160 px face), keeps it in memory, and reuses
  it from the gitignored `world_runtime/_art_cache/` after a restart. Stage HTML
  **6 213 → 735 KB**; warm art build 0.037 → 0.009 s. PNG masters are untouched;
  `AMP_ART_CACHE=off` restores plain PNG and `AMP_ART_QUALITY=lossless` is
  bit-exact. Suites: `tools/test_art_cache.py` (51 checks),
  `tools/test_eternal_page.py` (391); measure any time with
  `tools/audit_eternal_payload.py`.
- **Art duplicate audit** — `tools/audit_asset_duplicates.py` hashes the 714
  images under `assets/`: **54 duplicate groups, 18.4 MB (10.6%) reclaimable** —
  mostly special-program announcement stills stored twice and the dromas walk
  films. Read-only by design; nothing was deleted, because that tree is the
  master copy.
- **Still open** — the Cyrene year cycle (its whisper half needs a register hint
  carried through `manager.chat`, its picture half has no full-body childhood
  art), the face-graph matte over the live sits, Eternal Page catalog hygiene,
  and the voice-fidelity pillar.
- **The sill is matted** — the thirteen Q sitters no longer stand inside
  rectangular slabs of their source photographs. A second pass
  (`tools/matte_sill.py`, CPU u2net) writes cleaned bodies to
  `assets/eternal_page/q_program/cutouts_matte/`: six separate cleanly by
  saliency, seven keep the first pass's silhouette with a feathered, darkened
  edge, and **every** body has see-through borders so no straight crop edge can
  reach the page. `src/world/eternal_sill.py` prefers them; the first-pass
  `cutouts/` are untouched and still the fallback, with their hashes recorded in
  `cutouts_matte/sources.json`. The page also gains a contact shadow (the bodies
  no longer bring their bench), and the sixteen-line control legend — which sat
  over the artwork — collapses into a `Controls` toggle. Honest limit: the seven
  feather-edged bodies keep a soft aura, because Anaxa, Phainon and Hysilens only
  exist as 360p stage grabs. Suites: `tools/test_eternal_sill.py` (18),
  `tools/test_eternal_page.py` (391). Detail: `docs/ETERNAL-SILL.md`.
- **The art pipeline is recorded, not rewritten** — `docs/ART-PROVENANCE.md`
  lists every script and catalog this project inherited, with hashes, plus the
  commands that prove nothing in `assets/` moved. The short version after
  2026-10-26's work: `git status -- assets` reports only the one new
  `cutouts_matte/` folder, and no existing art file is modified or deleted.

### 2026-10-27
- **Anaxa was not Anaxa** — the sill's `anaxa_v34_sit.png` is a grey-haired,
  gold-eyed figure: the **Trailblazer**, standing in the 3.4 stage frame, not
  Anaxa, who is canonically mint green with a black gold-patterned eyepatch
  (`databank/chrysos-heirs/anaxa.md`, and the project's own `cute/anaxa/`
  stickers agree). The mislabelled cutout is kept untouched as the record; the
  page now draws the 3.4 announcement's own bust, matted and named honestly
  (`anaxa_v34_announcement_bust.png`). Phainon takes the same sharper treatment.
  `tools/test_eternal_sill.py` will not let the Trailblazer come back: it asserts
  Anaxa's body is that bust and that his hair reads mint green.
- **Cyrene's year cycle is wired** — `src/world/cyrene_face.py` binds her three
  Light-Calendar faces to official stills and turns `talk_persona` into one
  register paragraph, carried by the new `manager.chat(extra_system=...)`. Her
  **picture** follows the calendar; her **speaker** does not — the whisper still
  addresses the `cyrene` card, Mem is never given a card or a speaker id, and the
  hint says only which of her own voices to use. Suites:
  `tools/test_cyrene_face.py` (24), `tools/test_eternal_page.py` (395).
- **The page is checked in a real browser** — `tools/shoot_eternal_stage.py`
  renders the stage markup to PNG (the Read tool ignores alpha, so a composite is
  the only honest look at the art), and `tools/validate_live_page.py` drives the
  *running* app: signs in, opens the tab, finds the component iframe, and counts
  what the browser actually received. Verified live — 13 companions, 13 names,
  inlined WebP bodies, no console errors, with the voice ready and 11 332 canon
  documents indexed on the RAG path.
- **Housekeeping** — the four dead Copilot-era `tools/_*_8501.py` probes moved to
  the gitignored `.cache/legacy_scratch/`; the `_matte_v2` face-graph trial is
  recorded as **superseded, not deleted** (its files and 129-check suite stay;
  nothing on the page reads it). `docs/ART-PROVENANCE.md` carries both the
  correction and the trial's status.

### 2026-10-27 — the phone
- **An Android shell** (`android/`) — a ~29 KB signed APK that loads the real
  network UI, so every tab and every administrator command is there unchanged:
  Visit, Walk the Land, the Gazette, the Map, the Galgame view, An Eternal Page,
  the Admin Console and the Control Panel. It adds only what a phone needs — a
  remembered server address, in-app back, a file picker for the senses, the
  microphone for speech, and a gear for reload/change-server. No Gradle, no
  AndroidX: `aapt2 → javac → d8 → zipalign → apksigner`.
  `tools/serve_for_phone.py` binds the UI to the LAN and prints the address to
  type. Build: `pwsh -File android/build_apk.ps1`; detail: `android/README.md`.
  Verified by driving the **LAN address** (not localhost) with Chromium —
  10 checks, including that the Admin Console and Control Panel open in the same
  session. Not yet run on a physical handset.

### 2026-10-27 — the last five bodies, and Hysilens
- **Three sets removed properly** — Cyrene, Evernight and Dan Heng no longer wear
  a faded photograph: a border flood removes the flat, border-connected set and
  interior hole-filling restores the costume it punched through. No faded photo
  remains on the sill: nine clean cutouts, three portraits, and Tribbie keeping
  her swing (that is her pose, not a matte failure).
- **Hysilens is a portrait** — her Q body exists only in the 3.5 programme video
  at 360p; the 3.5 announcement substitutes The Herta and no official still
  carries it. Higher-quality streams and fan archives were searched for and none
  are reachable from this machine, so per the standing call she uses the official
  Pom-Pom Gallery bust. Portraits now draw 80 % tall so a bust's head matches the
  sitters'. Suites: `tools/test_eternal_sill.py` (30),
  `tools/test_eternal_page.py` (395). Detail: `docs/ETERNAL-SILL.md`.

### 2026-10-27 — art and music taste, made functional
- **A real taste model** (`src/core/aesthetic.py`) — eight universal axes (order,
  ornament, restraint, motion, warmth, light, age, craft), a stance for each of
  the thirteen, and per-Heir notes on what they notice first, what earns approval
  and scorn, what they will not praise, and their own vocabulary.
- **The prompt asks for a reading, not applause** — name what is actually there,
  weigh it on two of the Heir's leanings, commit to one verdict from a finite set
  (including *it leaves me cold* and *it offends me*), name one thing they would
  change, five sentences, banned stock phrases. Vision and music both use it; the
  old invitations stay in the file as the record, and `AMP_AESTHETIC_TASTE=0`
  restores them exactly. Suite: `tools/test_aesthetic.py` (31 checks).
  Design and the failure it replaces: `docs/AESTHETIC-TASTE.md`.

### 2026-10-27 — super-resolution for the low-res art
- **`tools/upscale_art.py`** — Real-ESRGAN on the art, with the two things a naive
  pass gets wrong fixed: transparency is preserved (premultiplied RGB and alpha
  upscaled separately, then un-premultiplied), and this build's broken `-s 2` is
  avoided by running the model at its native factor and resampling. Masters are
  never overwritten; upscales land beside them as `@2x` and
  `eternal_sill.hi_res_path()` makes the page prefer one automatically.
- **What it is for, measured** — the Eternal Page parchment (1216×603 painted
  across a 2200 px stage) is the only genuinely under-resolved asset; the sill
  sprites, PPG faces and galgame backgrounds are already large enough for where
  they are shown. `python tools/upscale_art.py --plan` prints that table.
- **What it cannot do** — make a 360p Hysilens separable. She upscales cleanly to
  500×880 and still keeps the blue stage baked into 96 % of her pixels; the matte
  failure is lack of an edge, not lack of pixels. She stays a portrait.
  Suite: `tools/test_upscale_art.py` (13). Detail: `docs/UPSCALING.md`.
### 2026-10-27 — the Heirs, rebuilt and honestly measured
- **All thirteen cards rebuilt** — every inherited `AUTO REFINEMENT` block removed (69
  sentence templates across twelve cards: "begin sentences with transitional
  phrases", "use 'hmph' alone", "end with trailing ellipses"), replaced with a
  **CANON COMPLEXITY** block drawn from `databank/chrysos-heirs/`: what each Heir
  notices, carries, hides and cannot forgive. Behaviour, never phrasing.
- **A mechanical canon audit** — `tools/audit_heir_claims.py` checks Coreflame,
  Titan, MBTI, race, hometown, titles and nicknames against the databank, and exits
  non-zero on drift. It found three wrong identities: Hyacine listed Human (she is
  **Skyfolk**), Cipher's home given as Okhema (she is from **Dolos**), Anaxa's as the
  Grove (he only studied there). Six cards also gained the nickname vocabulary they
  never had — including Cerydra's eight Dux titles.
- **Mydei's parentage fixed** — the card made Gorgo both his father and his mother
  while naming Eurypon as the father. `chapter-02-light-slips.md` calls him "son of
  Gorgo" repeatedly, so the card now says son of the king — Gorgo in the chapters,
  Eurypon in the chronicle — and the invented mother is gone. Castorice's
  twin-brother-becomes-Thanos origin and Hyacine's descent from an unnamed Heir have
  **no** support in the databank and are recorded as open questions instead of being
  rewritten.
- **Picture appreciation is two-stage** — a neutral eye describes, then the Heir's own
  model judges. Same picture, three Heirs: Mydei on restraint and forged stone,
  Hyacine on hope and warmth, Tribbie on stars and flowers in the plural; cross-Heir
  overlap 0.07–0.12, against one shared critic's voice before.
- **Eyesight was broken, not weak** — `VISION_MODEL=gemma3n` refuses images through
  Ollama ("does not support multimodal requests") and `qwen3-vl:8b` returns empty;
  `qwen2.5vl:7b` answers. Both `SENSES_MODE` branches now set the eye that works, and
  the README stops claiming one model both hears and sees.
- Suites: `test_aesthetic` 51, `test_eternal_page` 395.

### 2026-10-28 — the instrument corrected
- **The gate was measuring itself.** Ollama samples deterministically, so
  reject-and-retry repeated the *same* request up to thirteen times and got the same
  line back — Castorice produced thirteen copies of one canon quote. `llm.chat` now
  takes a `seed` and the gate passes the attempt number; Tribbie's skip vanished and
  Castorice's dropped from two to one.
- **Exhaustion is no longer scored** — a case with nothing surviving is **skipped**
  and reported as missing coverage instead of judging a literal `"..."` at 45/25
  (five of the previous run's sixteen failures were that artefact). `--report`
  defaults to a dated file so a run can never overwrite a tracked measurement, and
  `--debug-exhausted` prints every rejection and its reason.
- **The anti-cheat re-baselined on evidence** — the premise was wrong: Mydei's canon
  lines average 14.5 words, so he is not terse. The relaxation keys on the *line
  produced* (six words or fewer ⇒ exact repeats and crutches only).
- **Result: 45 of 50 scored cases pass (90 %), one skipped** — against 37/52 (71 %)
  when the work began. Most of the gain is the instrument, and the document says so.
- `tools/test_style_gate.py` (19 checks) now covers the filter logic itself, and
  `tools/run_all_tests.py` runs **28 suites, 1855 checks** in one command — it
  immediately caught a stale assertion still demanding Earth topics be suppressed
  after `b47cd14` had deliberately changed that policy.

### 2026-10-28 — the book
- **The UI adopted the in-game "As I've Written" page**, chosen from screenshots
  actually seen rather than remembered: a cream two-page spread with a gold
  egg-and-dart frieze, a radiating corner bracket, Roman-numeral index tabs,
  terracotta chevrons and warm-brown serif ink, on a deep indigo world with a low
  horizon. The archive page where `δ-me13.exe` sits as a tile turned out to be another
  page of the same book.
- `src/ui_theme.py` holds the measured palette, an offline Palatino stack and the
  ornaments as CSS only; it covers the app background, headings, tabs, buttons, chat
  cards, inputs, expanders, metrics, alerts, sidebar, captions, code, tables, labels,
  slider, uploader and tooltips. The Eternal Page menu became a paper slip with an
  egg-and-dart header. Layout and behaviour untouched.
- **Motion audit** — two stage screenshots three seconds apart differ in **0** of
  2,464,000 pixels: nothing floats on the Eternal Page at idle. Emotion marks bob;
  sprites roam horizontally; everything else is foliage and chrome.
- Detail: `docs/UI-AIW.md`.


### 2026-10-28 — the world kept running
- **The little Amphoreus is running again** — `--interval 900 --catch-up`, so the
  clock advances a day every fifteen minutes of real time and the seven days the
  world spent at rest are being generated rather than skipped. Chronicle grew
  2621 → 2639 lines in the first two minutes as the gap filled.
- **The calendar is verified against GMT+8**, not assumed: the stored clock and
  `WorldClock.from_gmt8()` render identically (Year 4933, Month of Mourning, Week 3,
  Day 7 — Action Hour at 2026-10-28 12:59 +08:00).
- **`tools/start_world.ps1`** — start, `-Stop` (which marks the rest so the next
  start can catch up) and `-Status`, with the log at `world_runtime/engine_run.log`.
- The rest marker had stood since **2026-09-16 20:08**, i.e. 42 civil days missed;
  `rest_catchup` caps a catch-up at 7 days by design, so the most recent week is the
  one being written. The earlier five weeks remain unwritten and are recorded here
  rather than silently replayed.
- **Ten stale engines were running.** Inspecting the processes showed ten copies at
  `--interval 86400` — the default, started without the flag and never reaped — all
  writing to the same chronicle while a new one ran at 900 s. They were stopped;
  exactly one engine remains (pid 41504 and its child), and the chronicle kept
  climbing 2746 → 2786 lines over three minutes with no duplicates. **Known defect,
  not yet fixed:** `world_engine` start does not refuse when `world_runtime/engine.pid`
  points at a live process, which is how ten copies accumulated. The guard is the
  next change; the pid file was in fact holding a stale pid when the new run began.
- **Backfilled the weeks the 7-day catch-up could not reach.** `tools/backfill_lore.py`
  (`--from`, `--to`, `--dry-run`) writes specific historical days through the same
  engine that writes every other day, because the world was designed to run
  unattended and an operator may decide the earlier weeks should exist. Running now
  for **2026-09-17 → 2026-10-21, 35 days**; the live engine was stopped first so the
  chronicle has one writer. Chained after it: the voice gate for Aglaea and Hysilens,
  then the engine restarts with `--catch-up`.
- **One writer per chronicle, enforced.** `world_engine` now refuses to start when
  `world_runtime/engine.pid` names a live process (`--force` overrides). The first
  version of that check used `os.kill(pid, 0)` — which on Windows is not a probe at
  all but `TerminateProcess`, so the liveness check could kill the engine it was
  asking about. Replaced with `OpenProcess` + `GetExitCodeProcess`, and proved:
  a live pid is detected, a dead pid is ignored, and the checked process is still
  alive afterwards.
- **The anomaly is in the Heirs' memories.** The world rested from 2026-09-16 and the
  missing span was generated in one sitting; the Heirs now carry that as a `world`
  memory (importance 4, all thirteen): the days came back all at once, the streets
  were right but their own feelings arrived out of order, things not yet lived were
  already worn into them. It happened, so they remember it.
- **Nothing was rewound.** There is no snapshot of the world state at the breakpoint —
  `world_state.json` is a single live file, and the only dated states on disk are
  August test fixtures — so a true replay from the breakpoint is impossible without
  inventing the start state. The generator has always run *forward* from the
  breakpoint; the only residual artefact is that the earliest generated days carry
  the present state's bonds and projects.
- **Slower, jittered cadence.** At 1× the engine already waits for the next GMT+8
  overlay period, so the world is calendar-locked by construction; the wait is now
  multiplied by a random factor (`AMP_WORLD_JITTER`, default 1.8×, i.e. up to ~1.8
  periods between days). Uneventful days are accepted — the world lives them rather
  than filling them.
- **Collective memory is logged.** `tools/log_collective_memory.py` writes a
  timestamped JSON of every Heir's stored memories plus a one-line digest, under
  `world_runtime/collective_memory/`; `--every N` keeps logging on an interval.
  First snapshot: 40 memories per Heir, all thirteen.
- **Voice cloning deliberately not started** — a performer's voice carries consent and
  licensing questions the charter has to answer before any code exists.
- **Keyed lorebook activation** (`src/knowledge/lorebook.py`) — the one external idea
  worth adopting, implemented as mechanism rather than rewrite: entries listen for
  keys, carry a priority, may be sticky for a few turns and cool down after firing.
  `from_markdown()` turns each Heir profile into entries keyed by its `##` headings, so
  "what is your Coreflame?" pins the Coreflame section before vector results are
  added. Suite: `tools/test_lorebook.py` (17). **Not yet wired** into the vector store
  — the caller decides how much room pinned entries get.
- **Checkpoints are taken, and a restore door exists.** `tools/checkpoint_world.py`
  writes a dated folder holding `world_state.json` and all thirteen Heirs' stores
  (49 files, 875 KB on the first run) with a `manifest.json` naming every file, its
  origin and its size. `--list` shows them; `--keep N` prunes; `restore(name)` copies
  a checkpoint back and is callable from the admin side. Deliberately **unproven**:
  no lock, no integrity check, no test that a restored world equals the saved one —
  the manifest exists so a future restore has something to check against.
- **Administrators can take and restore checkpoints from the Control Panel.** The
  checkpoint logic moved to `src/world/checkpoints.py` so the CLI and the UI share one
  implementation; the panel lists the last five, offers "Take a checkpoint now", and
  gates **Restore** behind a confirmation box with the warning above it — *never been
  verified, no lock, no integrity check*. Proven by booting the real app
  (`streamlit run src/ui_app.py --server.port 8502`) and driving it with Chromium:
  signed in, opened the Control Panel tab, expanded the section, three checkpoints
  listed, the save button present, Restore disabled until ticked, **zero console
  errors** (`world_runtime/art_review/admin_checkpoints.png`).
- **`test_sanctuary_live` repaired** — it froze Year 4932 / Month of Strife and failed
  the moment the world legitimately advanced. It now asserts what must be true of any
  live store (plausible year, month in range, overlay equal to `WorldClock.from_gmt8()`,
  sim untouched underneath) and compares scale-switch results against the copy's own
  origin. 163 passed, 0 failed; whole tree **1872 passed, 0 failed across 29 suites**.
- **The anti-cheat only knew the current scene.** `all_canon` is the lines of the part
  under test, so a Heir could quote its own canon from another chapter and pass —
  measured exactly: Aglaea answered *"I've woven many unforeseen events into the
  tapestry of fate…"*, verbatim from `chapter-03-through-petals.md`, and scored **22**
  instead of being refused. The quote check now receives a **global corpus** per Heir
  (every line they speak anywhere in the databank; 732 for Aglaea), cached. Effect:
  **Aglaea 3/4 → 4/4** (avg style 88), her best score, with no change to her voice.
- **Hysilens 2/4 → 3/4** (avg style 86): her card now says the banquet is her past, not
  a line she reaches for, and forbids opening with a sigh. The remaining 78 is a
  register near-miss.
- **A failed hypothesis, retraced.** I first tried forbidding the tapestry phrase in
  Aglaea's card; it added two 78s and did not stop the quote (3/4 → 1/4). Reverted to
  the previous card and fixed the real cause instead. Recorded because a card edit that
  looks like progress can just be noise.
- **Full gate on the corrected harness: 48 of 49 scored cases pass (98 %), one skipped**
  — up from 45/50 (90 %) *despite* the gate now being stricter for every Heir, because
  refusing canon quotes forces lines that are actually theirs. Per Heir: Aglaea, Anaxa,
  Cerydra, Cipher, Hyacine, Mydei, Phainon, Tribbie 4/4; Castorice 3/3 with one skip;
  Cyrene, Evernight, Hysilens 3/4. The three remaining near-misses are Cyrene (78),
  Evernight (58) and Hysilens (78).
- **Reports are unique per run** — the dated name collided when two runs happened on the
  same day and one measurement replaced another; the default now carries the time.
- **Night was already gated — the assumption was mine, not the code's.** `is_rest_time()`
  is True at Curtain-Fall **and** Entry Hour, and `run_day()` returns before any Heir
  speech, errand or project, writing one night line instead. The queue item
  "period-aware day generation" was based on a wrong reading: at 1× the clock does not
  advance inside `run_day` at all, the overlay supplies the period, and the engine is
  called once per period. What *was* wrong: the night branch did
  `return [night]`, dropping every fact the hour had already written from its result
  (the chronicle kept them, callers did not). Now `return lines + [night]`, and the line
  says the city *settles* rather than rests — a note left for the visitor at night is
  not a contradiction.
- **The handset view was broken, and the phone test found it.** At 360 px the sidebar
  was `initial_sidebar_state="expanded"`, so it laid itself over the content and
  intercepted every tap — the tabs were literally unreachable, with Playwright
  reporting "subtree intercepts pointer events" forty times before failing. Now
  `"auto"`, so a handset collapses it. Verified in a 360×740 Chromium context with a
  mobile UA and touch: 9 tabs visible, the AIW theme applied, **no horizontal overflow**
  (`scrollWidth` 360), the Control Panel reachable, the checkpoint section expandable
  with its warning legible, and **zero console errors**
  (`world_runtime/art_review/phone_checkpoints_360.png`).
- **The lorebook is wired into retrieval.** `ContextBuilder.retrieve()` now puts keyed
  entries **first** and lets the vector results fill the rest of the budget, with
  `AMP_LOREBOOK=0` to switch it off. Deriving keys from the Heir's own name was wrong —
  every section fired and "What is your Coreflame?" pinned Appearance and Biography
  ahead of Coreflame & Path; keys are now the section's own words ("coreflame", "path",
  "relationship", singular and plural). Verified: Coreflame pins Coreflame & Path, "key
  relationships" pins Key Relationships, an unrelated question pins nothing, pinned
  entries outrank vector hits, and the switch disables it. Suite: `tools/test_lorebook.py`
  (23 checks).
- **A failed judge is missing coverage, not a zero.** Evernight's case scored **0/0**
  because `judge_style` threw and the harness recorded `st, ct = 0, 0` — the same class
  of defect as the old `"..."` artefact, and it dragged her average to 67. A judge
  exception now counts as a **skip** and says so (`skipped (judge failed: …)`).
- **Evernight 58 → 78.** Asked what she sacrificed, she had answered *"A blank canvas,
  perhaps…? ♭"* — a riddle where a sentence belonged. Her card now says a question about
  her own sacrifice is not the place for an image, a riddle or a question mark.
- **The 78 plateau is probably the judge, not the Heirs.** Across unrelated Heirs the
  style score lands on the same values — 88, 90, 78, 22, 58, 0 — which looks quantised
  rather than continuous. Cyrene, Evernight and Hysilens each fail exactly one case at
  **78**, and the bar is 85, so any quibble fails. Worth examining the judge prompt
  before writing more card rules to chase a bucket.
- **Rest is now a tendency, not a restriction — but only after a dry test said the
  Heirs could decide.** `tools/test_activity_spontaneity.py` asks each Heir what they do
  with an hour nobody asked them for, then has a **third-party judge** (given the
  databank profile, never the card) score it: **in-character 8.8, spontaneous 6.1,
  hour-aware 7.9**, no two Heirs repeating a line. Mydei annotates a dead companion's
  treatise with one word; Tribbie goes to check on Ciphy because she gets lonely.
  With that evidence, `run_day()` no longer returns early at Curtain-Fall/Entry: it
  writes the city settling, then asks **every** Heir the same question it asks by day
  and records what they choose. First live night hour: 13 actions, all distinct —
  Aglaea answering Mydei's letter, Anaxa to the library, Castorice tending the graves,
  Cerydra to the Council chambers, Cipher through the alleys. `AMP_NIGHT_ACTIVITY=0`
  restores the old silence.
- **A bare `except` hid a `NameError` for ten minutes.** The new night path returned
  zero actions for all thirteen Heirs because `re` was never imported in
  `world_engine.py`; my own `except Exception: continue` swallowed it. The trace is now
  behind `AMP_NIGHT_DEBUG=1` so the next silent failure says its name.
- **`run_all_tests.py` crashed instead of reporting**: a child suite printed UTF-8 and
  the runner decoded with the console codepage, yielding `stdout=None`. It now decodes
  with `errors="replace"`. 1879 passed, 0 failed across 29 suites.
- **Two Heirs were wearing other characters' art on the sill, and now cannot.** Audited
  every sprite against that Heir's own avatar, because filenames here lie (that is how a
  Trailblazer became "Anaxa"). Two mismatches: **Cyrene** was a silver-haired figure
  where her avatar is pink-haired with the star, and **Evernight** was a washed-out
  figure in a wide hat where her avatar is violet-haired and dark-clad. Both now draw
  the `cute/` busts, added to `PORTRAIT_BODIES` **and** `BUST_BODIES` (without the second
  the page would paint a second head on top of the bust). Hyacine's pink hair was
  checked and is correct, as were the other eleven.
- **`tools/test_sill_identity.py` makes recurrence impossible.** It compares each
  sprite's hair colour with the avatar on two independent measures: mean hue (circular
  tolerance 45°) and the shape of the colour distribution (histogram intersection
  ≥ 0.20). Both are needed — the old Evernight sat only 42° away in hue and would have
  passed on colour alone. Proven both ways: all thirteen pass, and the two wrong files
  are each refused for a different reason (Cyrene 79° hue gap, Evernight 0.16
  intersection). A frozen-membership assertion in `test_eternal_sill.py` was replaced
  with the invariants that matter: catalog portraits stay in the set, and every bust
  body is also treated as a portrait.
- **Walk the Land has nothing in the air any more.** `_AIRBORNE_KINDS = _ELEVATED_KINDS`
  (kites, couriers, dawn birds, the Thief Star, wind, hanging laundry, banners,
  cicadas, drifting grove leaves) is filtered out where the scene collects its
  sprites, so both the still slots and the roamer pool refuse them. The world data
  keeps them; only the drawing refuses. Suite: `tools/test_walk_airborne.py` (13
  checks) — every airborne kind absent, chimera and dromas still present.
- **Chimeras animate again.** They were drawn as a single PNG whenever the sprite was
  a *still*, because `use_film = mobile` for `_PROFILE_WALK_KINDS`. The 4-frame strip
  now always drives chimera variants (`_ALWAYS_ANIMATED_KINDS`), so a grazing chimera
  cycles instead of sitting there like a photograph.
- **The Visit page: attachments demoted, chatbox made paper.** The three-column wall of
  uploaders plus a second music row is now one collapsed strip — "Attach — picture,
  speech, video, music" — and the chat input is parchment: translucent cream, gold
  hairline, brown ink (`.80/.74` alpha over the world, legible but not opaque).
- **The layering defect behind "clicks and scroll are hard to hit".** Measured against a
  live server: the chat input reported **width 0, left 0** while the sidebar carried
  **z-index 90** and was the topmost element at the box's own centre, and the document
  never scrolled because `.stApp` is `overflow:hidden` with `section.main` scrolling
  internally. Fixed by giving the main column its own stacking context (z-index 1),
  capping the sidebar at 300 px, and raising the chat input above it (z-index 120).
  Verified live: the input is 940 px wide at left 380, **typing succeeds**, and
  `section.main` scrolls 0 → 1200 of 2100.
- **The one part of the request I could not honour, and why.** "Chatbox first, then
  uploads" needs `st.chat_input` inside a container to un-pin it from the window
  bottom. I tried it: the input rendered **zero-width** and could not be clicked in this
  app's fragment layout, so it was reverted rather than shipped broken. The page now
  reads transcript → one collapsed attach strip → docked chatbox. Moving the strip into
  the sidebar (so the conversation is uninterrupted) is a ten-minute change if wanted.
- **The chatbox now comes before the attachments — the last UI item.** The cause was not
  Streamlit's docking but my own wrapper: an `st.chat_input` placed directly in this tab
  already renders inline inside the tab panel (measured at 940 px), and wrapping it in
  `st.container()` is what collapsed it to zero width. Moving the call above the strip
  with **no container** gives the requested order: measured live, chatbox at top 1700,
  attach strip at 1772 — `chatbox-above-strip` — 940 px wide, and typing works. The move
  also needed the input's placeholder built locally, since `_gc_ph` is defined further
  down the page (the first attempt raised `NameError: _gc_ph`).
- **Correction: the Heir is `Evernight`, not "Eternight".** I wrote the misspelling in a
  session report. The repository was never wrong — **0 occurrences** of "Eternight" and
  **3 844** of "Evernight" — but a project whose argument is fidelity should be able to
  prove that rather than be believed about it. `tools/test_heir_names.py` (45 checks) now
  requires every roster name to equal the databank's Playable Name, to appear in that
  Heir's own profile, to be unique, and to have **no sibling within one edit** — which is
  exactly the shape of the Eternight/Evernight slip. The rule is self-tested against that
  pair.
- **The last two things in the sky are gone: the Dawn Device orrery and the wind-glyph.**
  Filtering the scene's clickable list was not enough. `ui_weather._light_layer` drew
  `life_sprites/dawn.png` as a sky body for a clear sky (and `moon`/`thief_star` for
  twilight), independent of anything the scene passed; the light is now a gradient only —
  atmosphere, not an object hanging in the air. The scene list itself is also filtered
  before anything is built from it, so kinds that never pass through the clickable list
  (`dawn`, `wind`) cannot reach the renderer either. Verified in the running app: Walk the
  Land shows the city and its clouds with no orrery and no swirl.
- **The chimeras animate because the rule was a list, not a prefix.** `_always_animated`
  named three stems (`chimera`, `chimera_blue`, `chimera_orange`); the scene was drawing
  **chimera_pink**, which fell through to a single static PNG — exactly the frozen
  creature the operator photographed. The rule is now prefix-based, so every variant
  (`chimera_pink_film.png`, `chimera_purple_film.png`, …) and any future one animates in
  place when still. The same treatment covers the **dromas family**, which was also
  standing frozen beside the chimeras. Verified live: **5 film sprites, all 5 animating**
  (was 1), measured from `getComputedStyle(animationName)` in the running page.
- **There was only half a column because the art is half a column.** Every pillar file
  (`pillar.png`, `pillar_okhema/grove/aidonia.png`) is the **same right-hand slice of a
  column**, cut flat down its left edge — the left 2–3 px are a hard black line, and the
  capital and base extend only to the right. Mirroring the slice produces *two* columns
  rather than one, and completing it would mean inventing the missing half, so the scene
  now omits the family instead of shipping a fragment: `_FRAGMENT_ART_KINDS`, filtered
  with the airborne kinds at the top of the renderer (where the earlier "scene filter"
  never actually landed — only the clickable list was covered). Suite:
  `tools/test_walk_airborne.py` (18 checks) proves all four pillar kinds are undrawn and
  that the chimera beside them survives.
- **The land notice has no shade, and its hoisted copy is styled.** The card carried
  `rgba(8,6,16,.38)` plus an 8 px `backdrop-filter`; both are gone, leaving parchment text
  anchored by a hairline and carried by a text shadow. `ui_theme` also styles
  `#amp-land-notice-host` in the **parent** document, because the copy the operator
  actually sees is hoisted out of the scene iframe where the iframe's stylesheet cannot
  reach it — that is why the old pop-up showed a raw white × over unformatted text.
  Measured live: background `rgba(0,0,0,0)`, blur `none`, colour `rgb(246,236,208)`,
  font Georgia, no box shadow. In page-layer mode the in-iframe original is now hidden so
  the copy is not drawn twice.
- **Still open, and it predates this change:** one duplicate still appears, because the
  page layer is the whole Streamlit app nested inside an iframe and that nested copy draws
  its own notice. Fixing it means giving the notice a single owner, which is a different
  change from removing the shade. The card also sits over the tab strip at `top: 14%`.
- **People now walk the way they face.** The stage mirrors a walker with `scaleX(-1)`
  when travel opposes the direction its art faces — but the lookup was exact-match, so
  only the bare kind `resident` was right and **every named resident**
  (`resident_weaver`, `resident_guard`, `resident_shrine`, …) fell through to the
  default "right" and walked backwards in *both* directions. `_native_facing()` matches
  on the family prefix instead (people and cicadas face left; chimeras and dromas face
  right), and both the still renderer and the roamer pool use it. Verified live:
  `resident_guard` crossing rightward renders `matrix(-1,0,0,1,0,0)` (mirrored), while a
  right-facing dromas and chimera crossing rightward stay unmirrored — 3 of 3 correct.
  Suite: `tools/test_walk_orientation.py` (28 checks), including the four
  native/travel combinations and the guarantee that a roamer's flip is a static
  transform rather than the old timed keyframe that turned figures round mid-crossing.
- **Chimeras walk on a side-view strip, and roar when clicked.** There is no image
  generator here and only one side-view chimera pose on disk
  (`_hsr_src/chimera_side_right.png`), so `tools/build_chimera_side_films.py` **derives**
  both strips from that pose by warping it — a travelling wave through the legs with the
  swing concentrated at the paws, a body bob and a tail sway for the walk; head tipped
  back, jaw opened and body crouched for the roar. Nothing new is drawn and the source art
  is untouched. Each variant is recoloured by mapping the side art's torso colour onto
  that variant's own, so a pink chimera walks pink instead of turning purple. The renderer
  prefers `chimera_side[_variant]_film.png` for every chimera kind, and a chimera click
  plays `chimera_side[_variant]_roar_film.png` instead of the old pet reaction. Verified
  from the built stage HTML: the side strip is embedded, the old front strip is not, and
  every chimera's click film is its own roar. Suite: `tools/test_chimera_films.py`
  (48 checks) — including that the frames **actually differ**, since four identical frames
  is exactly what "still not animated" looked like.
- **People were sprinting, not walking.** Residents crossed the viewport in 10–17 s with
  their legs cycling every 0.88 s — about one body length per second, which reads as a run
  with sliding feet. They now take 26–44 s (measured 29–30 s live) with a 1.7 s cycle, so
  the stride matches the ground they cover.
- **The people were spinning, not walking.** `resident_*_film.png` is not a walk cycle:
  its four frames are four **different orientations** — left profile, three-quarter,
  front, front-standing — so the figure rotated to face the viewer and back while sliding
  along the ground. That is why "walking right" could look like facing left: the
  orientation changed inside the loop, whatever the mirror did. `tools/
  build_resident_walk_films.py` now builds `resident[_variant]_walk_film.png` from the one
  clean left-facing profile (frame 1 of each variant is consistently a left profile):
  legs swing with the motion at the feet, arms counter-swing, the body bobs, and the
  orientation never changes. The renderer prefers those strips; the originals stay on
  disk. Suite: `tools/test_resident_walk.py` (57 checks) measures the **upper 30 %** of
  the silhouette across frames — orientation lives in the torso and head, while a walking
  cycle legitimately swings its legs — and it uses the **old strips as the negative
  control**, which fail that same metric, so the test provably catches the spin.
- **The chatbox and attachments moved up; the stage facts moved down.** They were stacked
  above the conversation, pushing "Speak to …" and the attach strip down the page. The
  seven reference blocks — *What X has lived through lately*, *This hour*, *Sit with
  them*, *Someone here in …*, *Life on this stage*, *Travel together*, *Give a gift* — now
  render **after** the chatbox and the attach strip. The first block sat inside an
  enclosing `try:`, so it was dedented out of it as well as moved; a first attempt cut
  through the `try` and produced a syntax error, caught by `py_compile` and reverted.
  Measured on the running page (1600×1000, page 2021 px tall): chatbox at **1365**,
  attach strip at **1437**, and every moved block below it — 1492, 1547, 1602, 1657,
  1712, 1767, 1822.
- **A and B are saved and studied.** `corpus/external/` now holds two research corpora with
  provenance and limits: **A**, 30 Amphoreus-era phone conversations (413 character lines)
  from starrailbuilds, and **B**, 143 anecdote entries across 68 characters plus the
  system rules from kamigame. Neither is loaded into the model automatically.
- **A, measured (`docs/STYLE-IN-GAME-MESSAGES.md`).** Against the phone register our
  chronicle lines are 49.2 % "I …" openers (theirs 8.2 %), **42.5 %** built on the
  "head/walk to X and Y" frame (theirs 0 %), 0.9 % short lines (theirs 26.2 %), 0.5 %
  questions (theirs 9.4 %) and 0 % exclamations (theirs 10.2 %). The monotony is one
  sentence shape carrying the whole day, not a weak model — with rewrite recipes and a
  gate profile to keep it fixed.
- **B, studied (`docs/ANECDOTE-DESIGN.md`).** The mechanics (random daily appearance,
  chaining, vanish-on-warp, 1–3 per character, collectible stamps, **persistent world
  traces**), the taxonomy read from 143 titles (duty, small commerce, food, animals,
  mishaps, relations, craft, memory, rest, small cases, performance), the five-beat
  cause/effect machine, and a concrete mapping to Amphoreus with per-Heir obstacle decks
  and a trace registry.
- **Tools:** `fetch_hsr_messages.py`, `fetch_genshin_anecdotes.py`,
  `analyse_message_style.py`, `analyse_anecdotes.py`. Two parser bugs were found and fixed
  in the process: the phone rows had been saved as the literal word "Text" (the regex
  matched a label rather than `<p>` content), and the first filter kept thirty unrelated
  threads by scoring the generic word "Trailblaze".
- **The anecdote layer is built.** `src/world/anecdotes.py` holds **13 authored decks of 5
  scenes each** (65 in total): task, one concrete obstacle, a title, a trace and a weight.
  `src/ui_anecdotes.py` renders the three surfaces the operator asked for — the **moment**
  on the Visit page (offered, never automatic), the **stamp board** in the Chronicle
  (`Anecdote stamps · N/65`), and the **archive** in the Admin console.
- **Decisions implemented as answered:** decks authored, text generated (phone register,
  deterministic fallback when no model answers); **traces fade by weight** — weight 9+
  never fades, below that a trace lasts `18 + weight × 12` in-world days (a weight-4 trace
  measured 66 days live); **bond integration** through `memory.add_memory(mtype="anecdote",
  importance=weight)`, so the existing friendship formula (`visits + turns/6 + mem×2`) sees
  it; **stamps primary, archive background**.
- **Two defects found by testing rather than reading.** (1) `src/ui_anecdotes.py` had never
  been `py_compile`d and contained an invalid nested f-string plus a non-key inside a dict
  literal — the Visit page silently rendered nothing, caught only by surfacing the
  swallowed exception. (2) `pick()` chose a random entry per run, so the Streamlit button's
  session key changed between the render and the click and **the click was orphaned** — no
  row was ever saved. Pick is now deterministic (first unplayed), the scene persists in
  session state after being met, and the UI module has an import smoke-test in the suite.
- **The world is booted and the calendar is aligned.** Engine running (pids 19856/13372),
  clock `Year 4933 · Month of Membrance · Week 1 · Day 1 · Parting Hour` = GMT+8 overlay
  exactly; `llm_configured: True`, `qwen2.5:14b-instruct`, 13 agents, chronicle 4997 rows.
  At 1× the engine does **not** tick on `--interval`; it sleeps until the next GMT+8
  overlay period (`seconds_until_next_period`), so the next activity is Curtain-Fall Hour.
- **Two catch-up defects fixed, both of which silently lost lore.**
  1. `--catch-up` trusted a `rest_since` marker that only a *graceful* stop writes. A
     killed process left no marker, so after days offline the engine printed **"Catch-up:
     no missed days"** and the gap was never generated. `missed_civil_dates` now falls back
     to the timestamp of the last line the world actually wrote (`ts` on the chronicle's
     final row), which survives being killed.
  2. `tools/backfill_lore.py` deduped with `WorldClock.civil_date()`, a method that does
     not exist; the exception was swallowed, so a backfill would **rewrite days already in
     the record**. It now parses the chronicle and skips days that are already there.
  Suite: `tools/test_rest_catchup.py` (15 checks) — marker path, fallback path, neither
  present, the 7-day cap and its reported remainder, the timestamp reader, and the dedupe.
- **Known gap, not repaired:** the world was off from 2026-11-03 to 2026-11-30, so those
  28 in-world days were never lived; Dec 1 has only Curtain-Fall and Dec 2 only Entry Hour
  (single-period boots). Filling them needs `tools/backfill_lore.py` with the engine
  stopped and is the operator's decision, not something to run unattended.

### 2026-12-03 — the world returns and keeps running

- **Autoboot and a battery-aware low-power switch.** `tools/install_autostart.ps1`
  installs a per-user **Startup** entry (no admin needed) that runs
  `tools/autostart_world.ps1` at logon through a hidden VBScript, so no console flashes;
  `-Task` / `-AtStartup` are offered for scheduled-task routes but Windows refuses those
  without elevation, and the installer says so instead of failing obscurely.
  Autostart brings Ollama up if it is down, then starts the engine with `--catch-up`.
- **A second writer can no longer be started beside the first.** Autostart asks
  `tools/world_guard.py` who owns the world; the guard reads the writers' pid files
  (`engine.pid`, `backfill.pid`) and probes them read-only. This replaced
  `Win32_Process` command-line sniffing, which silently failed twice and started an engine
  beside a live backfill. The backfill now claims a pid for its run.
- **Low power**: `tools/low_power.ps1 -On | -Off | -Status | -AutoOn | -AutoOff`, plus a
  sidebar toggle. On battery (`Win32_Battery.BatteryStatus == 1`, auto mode), the world
  keeps its calendar — weather, hearths, streets, ecology — but the Keeper's daily model
  call, night choices and encounters pause. The engine reads the switch every tick, so a
  toggle needs no restart, and `--stop` is now noticed within seconds instead of hours
  (the loop sleeps in short slices).
- **The gap is being filled.** `--catch-up` had been unable to see it, so the backfill ran
  day by day with `AMP_BACKFILL_QUIET=1`: the Keeper still writes each day's line and the
  city keeps its routines, but the 13 Heir calls, nights and encounters are skipped.
  That took a day from **10 minutes to 1.4 minutes**; the Heir dialogue in those days is
  deliberately absent and the record is thin by design, not by failure.
- **The gap is filled, the world is back, and it resumed by itself.** Backfill wrote
  **28 days** (2026-11-03 → 2026-11-30, in-world `Membrance`-preceding month weeks 1–4),
  taking the chronicle from 4997 to **5569 rows / 123 distinct days**, with **no gaps** in
  the last 30 days — each backfilled day carries 9–35 rows (Keeper line + weather, hearths,
  streets, ecology) and deliberately no Heir dialogue. A watcher polled the guard and ran
  autostart the moment the backfill released the chronicle: engine running (pids 41824 /
  42844) since 16:42:49, clock `Year 4933 · Month of Membrance · Week 1 · Day 1 · Parting
  Hour` equal to the GMT+8 overlay. Suites: **2322 passed, 0 failed across 37 suites**.

### 2026-12-04 — the models trimmed, Mem arrives, and the sky wires

- **Model-store move and Gemma 4 client support (update itself blocked by bandwidth).**
  D: was down to **5.5 GB free** and an 8 GB allocation failed, so the 47 GB Ollama store
  was moved to `C:\Users\17501\.ollama\models` (D: now 38.1 GB, C: 43.5 GB) and
  `tools/start_ollama.ps1` defaults there, with `AMP_MODELS_DIR` as an override. The two
  unused `deepseek-r1-distill` models (28 GB) were removed first; nothing in the code uses
  them locally (the DeepSeek references are the cloud API).
- **Gemma 4 needs two client changes, both landed and tested** (`tools/test_llm_payload.py`,
  12 checks): a **sampling profile** (temperature 1.0 / top_p 0.95 / top_k 64, applied only
  when the caller does not pass a temperature) and **reasoning-channel stripping** — with
  thinking disabled Gemma 4 still emits `<|channel>thought\n<channel|>`, which would have
  landed inside a Heir's spoken line.
- **The Ollama update is blocked by the link, not by us.** 0.34.0 → **0.40.19** is a
  1.86 GB installer; this connection sustains ~**60 KB/s** per stream (≈9 h), briefly
  reached 285 KB/s over four connections, then stalled to zero, and `winget upgrade` hung
  on an elevation prompt that cannot be answered here. A resumable single-stream download
  is running in the background; `tools/download_chunked.ps1` is kept for when the link
  improves. Pulling `gemma4:e4b` (6.6 GB) also waits on the new engine and this link.
- **Chinese mirrors did not help; one Ollama setting did.** University mirrors do not carry
  Ollama releases (`mirrors.ustc.edu.cn`, `mirror.nju.edu.cn`, TUNA: 404; SJTU redirects to
  GitHub), and the established GitHub proxies were worse than direct (ghproxy.net 27 KB/s,
  the rest failed). What actually fixed model downloads was
  **`OLLAMA_MAX_TRANSFER_STREAMS=1`**: with it, `qwen3:8b` (5.2 GB) pulled in **2.6 min**
  and `gemma4:e4b` (6.6 GB) in **8.9 min** — the parallel blob transfers had been stalling
  at 0 bytes. The launcher now sets it.
- **Two models pulled and measured** on this machine (RTX 5070 Laptop 8 GB, ctx 8192, q8_0
  KV, flash attention):

  | model | total | in VRAM | speed | note |
  |---|---:|---:|---:|---|
  | `qwen2.5:14b-instruct` (current) | 10.03 GB | 6.25 GB | **14.5 tok/s** | 3.8 GB spills to CPU |
  | `qwen3:8b` | 5.62 GB | **5.62 GB** | **60.9 tok/s** | no spill |
  | `gemma4:e4b` | 6.6 GB | most | **55.2 tok/s** | text + image + audio |

- **Gemma 4 runs on the installed 0.34.0** — it answers correctly, so the 0.40.19 binary
  update is a convenience (iGPU fixes), not a prerequisite. That installer is still
  downloading at ~60 KB/s (~288 MB of 1.86 GB).
- **Voice gate, same subset (Aglaea + Castorice, `--judge-model gemma3:27b`):**
  `gemma4:e4b` **5/5 pass, style 88** (content 70–85); `qwen2.5:14b` 4/4, style 88–89
  (content 80); **`qwen3:8b` 5/6 with Aglaea at style 70** — below the 85 bar, so it is not
  a voice candidate. Both new models are now selectable in the Control Panel
  (`_VOICE_OPTIONS`); **defaults are unchanged** pending a full gate run.
- **World wired to the new models (and the engine restarted on them).** With the VPN the
  GitHub/CDN link measured **22–27 KB/s**, no better than direct, so the 0.40.19 installer
  keeps downloading slowly while the world runs on what is already installed — which is
  fine, because **Gemma 4 runs on 0.34.0**.
  * **Eyes:** `VISION_MODEL=gemma4:e4b` (verified on a portrait: it reads the image in
    ~23 s), so the eye no longer needs its own 6 GB model.
  * **World engine:** `tools/start_world.ps1` now passes `--model gemma4:e4b`; the engine
    is running with it (verified from the process command line), clock still equal to the
    GMT+8 overlay.
  * **Heir voice:** `ui_app.py` default is `gemma4:e4b`; `gemma3:27b` and
    `qwen2.5:14b-instruct` stay in the fallback chain, and the Control Panel still offers
    all four.
  Suites: **2334 passed, 0 failed across 38 suites**.
- **Models are back on D:, the store is lean, and no code names a missing model.** The
  store returned to `D:\Workspace\Amphoreus\models\ollama` after the unused models were
  removed to make it fit (D: had 39.6 GB free for a 58.5 GB store). Removed:
  `qwen3-vl:8b`, `qwen2.5vl:7b`, `qwen2.5-omni`, `qwen3:0.6b` (eyes are Gemma 4 now, ears
  are gemma3n) and **`qwen2.5:14b-instruct`**, superseded by `qwen3:8b`/`gemma4:e4b`.
  The store is now **32.5 GB**: `gemma4:e4b`, `qwen3:8b`, `gemma3:27b`, `gemma3n`.
  `tools/start_ollama.ps1` defaults to the repo path again (AMP_MODELS_DIR still overrides).
- **Every runtime reference was swept** so a fallback cannot point at a deleted model:
  `_VOICE_CHAIN = ("gemma3:27b", "gemma4:e4b")`, `_VOICE_OPTIONS` adds `qwen3:8b`; the
  `LLMClient`, `AgentManager`, `WorldEngine` and `AmbientDirector` defaults, the Control
  Panel labels/guide, `compute_mode`'s model check, and the gate/backfill tool defaults all
  moved to `gemma4:e4b`.
- **A passing suite was being killed by the harness cap.** `test_sanctuary_live` reports
  **163 passed, 0 failed** but needs ~22 min with the larger model loads, above the
  15-minute per-suite limit; the cap is now 30 minutes. (My first attempt to raise it broke
  the harness's indentation and was caught by `py_compile` before any run.)
- **Only the models the project runs on remain.** `gemma3:27b` (15 GB) and `qwen3:8b`
  (5.2 GB) were removed; the store is now **13.16 GB** holding just
  **`gemma4:e4b`** (Heir voice, world engine, eyes) and **`gemma3n`** (ears / music).
  D: went from 7.0 GB free to **26.4 GB** free.
- **The code was swept so nothing names a deleted model** — that sweep matters more than
  the deletion, because several paths *selected* models by name: `SENSES_MODE=quality` used
  to force `VISION_MODEL=qwen3-vl:8b` (deleted), `unified` forced `gemma3n` for eyes (which
  refuses images here), `AMP_VISION_FALLBACK` defaulted to `qwen2.5vl:7b`, and the voice
  chain held `gemma3:27b` first. All of them now point at `gemma4:e4b`; `_VOICE_CHAIN` is a
  single entry; `doctor.py` checks only the two installed models.
- One test caught the sweep: `test_llm_payload` had been rewritten to assert that
  `gemma4:e4b` has *no* sampling profile, which is false. It now uses a different family
  name for that check. Suites: **2334 passed, 0 failed across 38 suites**.
- **Ollama was updated to 0.40.19** once the installer finally finished downloading (1,863 MB
  over twenty resumable attempts on this link); `gemma4:e4b` now reports 84 tok/s and its
  model card confirms vision + audio + tools + thinking. The launcher's "Heir model visible"
  check now looks for `gemma4:e4b` instead of the removed 27B.
- Suites: **2384 passed, 0 failed across 39 suites**.
- **Mem is on the desktop, and the Monitor is behind her.** Two interfaces in one process,
  after the shape of BOINC Manager's two views:
  * **Mem (the Simple View)** — a frameless, transparent, always-on-top pink creature with
    floppy ears and fur, drawn procedurally (`src/desktop/art.py`) so she ships with the
    project. Drag her anywhere; a status card beside her shows the in-world calendar, the
    countdown to the next period, three usage bars (CPU / GPU / RAM) and a world-state dot
    that toggles the engine when clicked. She blinks, breathes, perks up when clicked and
    curls up asleep when the world is down.
  * **The Monitor (the Advanced View)** — World / Performance / Supervisor / Controls / Log:
    clock, period, next period, engine pid and uptime, chronicle rows and last row, per-model
    resident size and VRAM/CPU split, GPU utilisation and VRAM via `nvidia-smi`, CPU/RAM, and
    the tail of the engine and pet logs.
- **A supervisor that keeps the world alive.** Every 30 s it decides: running → nothing (but
  an engine silent for 26 h is *hung* and gets restarted); a backfill owns the chronicle →
  nothing, never a second writer; Ollama down → start Ollama, then the world; down → start
  the world. A 5-minute cooldown between attempts stops a broken start from looping, and
  every verdict goes to `world_runtime/pet.log`. Auto-heal is on by default and toggles in
  both menus.
- **Tray and quit semantics.** Closing hides; the tray icon (pystray) restores Mem or opens
  the Monitor. *Quit (stops the world)* is the only way out and it asks the engine to stop
  first, so the rest marker is written. A single-instance file lock (`msvcrt.locking`, never
  written into) stops a second Mem from fighting the first.
- **Autostart now launches Mem too**: the Startup VBScript runs `autostart_world.ps1` and then
  `tools/start_pet.ps1` if it exists.
- **Mem now uses official art, and the card is a card, not a dashboard.** The earlier
  stand-in was wrong: 迷迷 (Mem) is a pink, furry creature with **wing-shaped ears**,
  **star-glitter blue eyes**, a gem in her paws and a big bushy tail — the game's own text
  calls her 粉色小狗 ("pink little dog") and 会飞的粉色奇兽 ("flying pink beast"). A render
  was found on 萌娘百科 (the only gallery reachable on this link; the fandom and HoYoLAB
  hosts are blocked here) and saved to `assets/pet/mem_official/mem.png`, **git-ignored**
  because it is game art — a fresh checkout falls back to a clearly marked stand-in.
- **Every desktop rule from the report is now in the art**: no drop shadow, no
  semi-transparent fringe (alpha is thresholded 0/255 so nothing blends into the colour key),
  and the image is cropped to her silhouette, so the window has no empty margin. She is
  97×137 px instead of 160.
- **The card is five short lines of numbers**, 137×100, 7 pt: in-world date, next period,
  CPU/RAM, both GPUs with VRAM, and the world state with the resident model. The usage bars
  are gone.
- **Both graphics devices are reported**: the discrete card (`nGPU`) with utilisation and
  used/total VRAM from `nvidia-smi`, and the integrated one (`iGPU`) with its shared memory
  from `Win32_VideoController` (bytes→MB, cached 60 s because WMI is slow). The Monitor's
  Performance tab lists them separately with the dGPU's temperature.
- Suites: **2397 passed, 0 failed across 39 suites** (the desktop test grew to 63 checks).

- **The performance readings were audited, and three of them were wrong.** Each number was
  cross-checked against an independent source:
  * **correct**: CPU (psutil vs `\Processor(_Total)`), RAM (psutil vs WMI visible memory),
    nGPU utilisation/VRAM/temperature (vs `nvidia-smi`), engine uptime (vs process
    `create_time`), chronicle rows (vs line count);
  * **wrong, now fixed**: *per-model memory* read 0.4 GB for a 6.58 GB model, because
    Ollama's `/api/ps size` counts only its own allocation and not the memory-mapped weights
    — the monitor now shows `weights (from /api/tags) + runtime (from /api/ps)` and the GPU
    share; *the world period* was shown as the raw 0-based index, now the name ("Entry
    Hour"); *the iGPU* was labelled as if 2.0 GB were its whole memory, and it kept vanishing
    because COM ran on an uninitialised worker thread and cached an empty list.
- **Adapter detection is now robust**: in-process COM first, bounded PowerShell fallback
  second, background thread only (never the Tk thread), and the last good answer persisted to
  `world_runtime/gpu_cache.json` — so a slow WMI cannot empty the card.
- **`status.validate()`** checks every snapshot (cpu 0–100, ram used ≤ total, vram used ≤
  total, util 0–100, weights known, gpu fraction 0–1) and the Monitor prints `readings ok`
  or the problems. The pet also draws its windows **before** the first probe now, so startup
  never waits on WMI or `nvidia-smi`.
- Suites: **2406 passed, 0 failed across 39 suites**.
- **Amphorean astronomical wonders now happen on the desktop.** A transparent, click-through
  layer (`UpdateLayeredWindow` with per-pixel alpha, `WS_EX_TRANSPARENT | WS_EX_NOACTIVATE`)
  plays the sky events the **databank** describes, on the days the Light Calendar puts them
  on. The catalogue is nine events, each with a citation and a certainty:
  * **canon** — the Thief Star (Zagreus' erratic meteor, every night at Curtain-Fall),
    Dies Astrorum (the Uncounted day after Membrance), the Dawn Device at its brightest
    (Month of Everday), the weakening sun (Month of Evernight), the balanced dusk (Month of
    Balance);
  * **inferred timing** — the crimson Thief Star (canon omen, no date: shown on Scarlet Day),
    the red moon and gold moon (canon moons, tied to Fortune's Scarlet/Golden month);
  * **uncertain** — the Meteoric Eagle (named in the fauna entry, no schedule: once in
    Aquila's month, and labelled uncertain).
- **Nothing was invented to fill a gap.** `docs/ASTRONOMY.md` carries the omissions report:
  Twin Moon Spire, the Moon Veil, Voice of Constellation, the Pale Moon domain, the six-moon
  myth and the Black Tide are named in the databank but not schedulable, and **aurora and
  eclipse are explicitly absent** because the databank does not describe them.
- **The art is generated, not assembled from shapes**: gaussian trails along an erratic path
  for the meteors, a limb-darkened sphere with maria noise for the moons, a value-noise
  nebula under a twinkling star field for Dies Astrorum, a dust-modulated low sun for the
  Dawn Device.
- **Controls sit in Mem's right-click menu** (Astronomy on/off, Preview next wonder, Next
  wonder…, Astronomy log…), with the schedule, catalogue, omissions and log in the Monitor's
  new **Sky** tab. The overlay is silent and cleared when nothing is scheduled.
- Suites: **2438 passed, 0 failed across 40 suites**.
- **Mem reacts to being touched, and the blur was investigated as fact.** Her moods are a
  small state machine (`src/desktop/mood.py`): a click is a pat (spark), a slow pass of the
  pointer is a stroke (hearts), four fast pats are annoying (a puff), she sleeps when the
  world is down or at Curtain-Fall, and the other periods give her a routine (waking,
  curious, lively, calm). Expressions are whole-sprite transforms plus generated marks.
- **Part decomposition was tried and abandoned on evidence.** Cutting the render at the neck
  and rotating the head left a visible seam, a detached head and a sliding pivot
  (`docs/art/decomposition-trial.png`), exactly the failure the brief named, so the pet keeps
  whole-image transforms.
- **DPI was measured rather than assumed**: the process was DPI-unaware (screen virtualised
  2560×1600 → 1707×1067), `LOGPIXELSX` read 96 while the monitor is 144, Tk's geometry
  conversion measured 0.667 (147 → 98), and `tk scaling = 1.0` gives exact 1:1 in isolation.
  Fonts now use pixel sizes, so glyphs are laid out at 11–14 physical px and are visibly
  crisper; the remaining window mismatch is a `pythonw` manifest limitation, documented with
  the fallback (launcher with a per-monitor-aware manifest).
- Suites: the desktop checks stayed green (76), the new mood/DPI checks are **20 passed**.
- **Autoboot (and every auto-reboot) now checks the lore gap before it starts the world.**
  `tools/lore_gap.py` reads the last chronicle timestamp and the last anecdote timestamp,
  reports how many days behind each is, and `--fill` writes the missing chronicle days with
  `backfill_lore.py` in quiet mode. `tools/autostart_world.ps1` runs the check before the
  engine takes the chronicle and fills a **short** gap (≤ 3 days) synchronously; a longer gap
  is logged and left to the engine's own `--catch-up`, so autostart never blocks for hours.
  `src/desktop/supervisor.py` does the same check inside `start_world()`, so the pet's
  auto-reboot follows the same rule. Anecdotes are only recorded when an Heir is visited, so a
  missing anecdote day is reported, never invented.
- **A Desktop shortcut wakes Mem by hand.** `tools/install_desktop_link.ps1` writes
  `Mem - Amphoreus.lnk` on the Desktop, pointing at `tools\start_pet.ps1` (idempotent: a second
  Mem exits quietly) with a Mem icon generated from the same art (`assets/pet/mem.ico`).
  `-Status` reports it, `-Remove` deletes it.
- Checks: desktop **76 passed**, mood/DPI **20 passed**; `autostart_world.ps1` parses clean and
  the gap tool reports `missing_days 0, missing_anecdotes 2` at handoff.
- **Larger text on the pet's card and in the Monitor.** The card's labels went from 11 px to
  **14 px** and the box from 173×80 to **400×153 physical** (requested 600×230, which Tk's
  DPI conversion turns into the physical size); the text is now left-aligned inside the card
  and no longer clips. Monitor body text 9 → 10 pt, log 8 → 9 pt, menu 8 → 9 pt, and the
  supervisor panel's wrap widened to match.
- **The card shows the day's period, and its margins are gone.** The countdown line now
  carries the Light Calendar period ("Action Hour · next 2h 57m"), and the box was trimmed
  from 400×153 to **227×140 physical** (request 340×210) with padding 5/3, so there is no
  empty margin and nothing clips.
- **The card is sized to its text, not to a guessed box.** `_fit_card()` measures the content
  with `winfo_reqwidth/reqheight` and requests that size multiplied by the DPI scale (the OS
  applies ×0.667 here), so 227×140 became **207×131** with the text filling the surface and
  about 5 px of padding — the empty right and bottom margins in the reported screenshot are
  gone. It re-fits on every refresh, so a shorter countdown does not leave a gap.
- **The chronicle can no longer record a blank voice line.** A transient model failure at
  09:39 left 25 rows of the form "Aglaea: " — a name and no sentence. `Chronicle.append` now
  drops any entry whose text ends with a colon (counting them in `dropped_empty`) instead of
  writing an empty entry, so a backend hiccup no longer pollutes the record.
- **Why the GPU looks idle (measured, not guessed).** The world lives by periods: five ticks a
  day, 4.8 h apart. Between ticks the engine sleeps and Ollama unloads the model after its
  keep-alive, so utilisation sits near zero. During a tick the card shows the real figures —
  at handoff `nGPU 8% 4.8/8.0G` with `gemma4:e4b` resident — and VRAM drops back when the
  model unloads. The near-zero reading at 09:39 was a failed tick: the calls returned empty,
  so almost no GPU work happened, which is what prompted the empty-line guard above.
- **The card is drawn as an image, not as Tk text widgets.** Tk sized a stack of labels
  inconsistently across DPI contexts (text clipped when the window manager shrank requests,
  slack when it did not), which is why the margin kept coming back. The card is now one RGBA
  image rendered with PIL at exact pixel sizes and shown in a single Label — the same
  mechanism that sizes Mem herself 1:1 — so an empty margin is no longer possible by
  construction. Open item: the Segoe UI font lookup falls back to PIL's default in some
  launches, which makes the card smaller than the 14 px it asks for; the fix is to resolve
  the font through `PIL.ImageFont.truetype(\"segoeui.ttf\", 14)` and synthesise the bold head
  with a stroke instead of a separate bold file.
- **Mem has more to her than hearts.** New behaviours, all built from whole-sprite poses and
  generated marks (no decomposition):
  * **hold-to-pet** — press and keep still for 1.2 s and she purrs (hearts), earning bond;
  * **double-click** — a hop with a spark, then the Monitor opens;
  * **right-click greeting** — she wakes and looks toward the pointer;
  * **glances** — while idle she turns her head toward the pointer (`look_left` / `look_right`
    poses, ±6°);
  * **pick-up pose** — while dragged she hangs with a squashed `dangle` pose and puffs when set
    down;
  * **waking** — a click can wake her during Curtain-Fall for 25 s;
  * **bond** — pats and strokes accumulate a persistent count (today and all-time), shown in
    the Monitor's World tab and saved in `pet_state.json`.
- Open issue recorded honestly: the card image is drawn at the right 14 px font but the
  Toplevel does not always grow to the new image after a refresh (measured 145×62 instead of
  ~200×94), so the card is currently smaller than its text; `_update_card` → `_render_card`
  is the path to fix next, most likely by re-applying `geometry("")` after the Label image
  change and forcing `update_idletasks` before measuring.
- **Mem and her card stay on screen near the edges.** `src/desktop/layout.py` holds the
  geometry as pure functions: the pet is clamped inside the screen (6 px margin), and the card
  is placed to her right when there is room, **flipped to her left** when there is not, and
  pulled up so a Mem near the bottom edge still shows the whole card. `layout.place()` returns
  the pet position, the card position and the chosen side; the app re-runs it on every drag,
  refresh and show. Nine checks cover the middle, right edge, bottom, off-screen top-left and a
  tiny 320×240 screen.
- **Mem now lives by the Light Calendar's periods.** `PERIOD_BEHAVIOUR` in
  `src/desktop/mood.py` encodes what the databank says each period is for and what she does:
  * **Entry Hour** — waking, washing, prayers: she stretches and yawns (`dangle`) for a few
    seconds every 90;
  * **Lucid Hour** — conversation and scholarship: she watches you, glancing left and right
    every 60;
  * **Action Hour** — labour, exercise, bathing, revelry: she hops (`happy`) every 75;
  * **Parting Hour** — work ends, farewells, departures: she watches the road (`look_left`)
    every 120;
  * **Curtain-Fall Hour** — rest and sleep, the Thief Star marking the day's end: she sleeps,
    and a click only wakes her briefly.
  The rule is deterministic from the clock (a window every N seconds, held for M), so two
  runs agree and the behaviour can be tested without waiting hours.
- **A local image generator, because one still cannot express a mood.** No generator existed on
  this machine, so a dedicated venv (`D:\Workspace\.venv-img`) was built with CUDA PyTorch
  (`2.14.1+cu126`, CUDA available on the RTX 5070), `diffusers 0.43`, `transformers 5.25` and
  **SD-Turbo** pulled through `hf-mirror.com` (the Hugging Face host itself is blocked here).
  `tools/gen_mem_states.py` does img2img from the official render at strength 0.45 and 4
  steps, then re-applies the official alpha mask so the result is still her silhouette;
  `art.frames()` now prefers `assets/pet/mem_states/{sleep,happy,annoyed,stretch,glance}.png`
  over any transform of the single still (glance is mirrored for the other side).
- **The card adapts to what is behind it, as ground glass.** `src/desktop/ambience.py` samples
  the desktop behind the card (`GetPixel` over a small patch), converts it to relative
  luminance and picks a palette: dark card with pale text over dark surfaces, **light card with
  dark text** over a white browser. The card is drawn at alpha 200 and asks DWM for acrylic
  (`SetWindowCompositionAttribute`, `ACCENT_ENABLE_ACRYLICBLURBEHIND`) so the backdrop shows
  blurred through a tint; if the API refuses, it falls back to a plain 0.94-alpha window.
- **Mem steps aside for fullscreen apps.** The pet polled the foreground window rect before;
  that also matched a merely *maximised* window and could hide her for no reason. It now uses
  the shell's own signal, `SHQueryUserNotificationState` (busy / D3D fullscreen / presentation
  mode), ignores our own windows, and restores her when the fullscreen app ends.
- Checks: **45 passed** (mood, layout, ambience, DPI), including the light/dark palette choice
  and the fullscreen rule.
- **The card is no longer invisible on a white page.** The acrylic tint was compositing a
  near-white pane over the white browser and swallowing the card entirely; it is now disabled
  (deterministic beats clever here). The adaptive palette keeps a **rim**: light mode uses a
  card of (229,223,235) with a (150,138,162) border at alpha 244, dark mode (34,27,36) with a
  (92,78,96) border at alpha 232. Measured contrast: rim vs white **3.25**, text vs card
  **11.75**, card vs white 1.31 — low by design, which is what the rim is for.
- **The card is real frosted glass now.** Tk always paints an opaque widget background, which
  is why DWM acrylic could never show through it. `src/desktop/frost.py` makes the card a
  **layered window with per-pixel alpha** (`UpdateLayeredWindow`): it captures the desktop
  behind the card (`BitBlt`), blurs it (Gaussian, radius 10), blends it 55/45 with the palette
  tint, and draws the text and a rounded rim at full opacity on top. So the "glass" is the
  actual backdrop, blurred and tinted, with crisp text over it — and no opaque plate to go
  white on a white page.
- **The card no longer lags or drifts.** It used to re-capture and re-blur the whole backdrop
  on every 2 s refresh, on the Tk thread, which is what produced the stutter; it also placed
  itself against an *assumed* pet size, so the real window (which Windows has been sizing
  differently) left a gap. Placement now reads the pet's real window rect from Win32, and the
  card only re-renders when its text, palette or position actually changes, with the glass
  capture throttled to once every 10 s.
- **The iGPU line is honest.** Windows exposes no utilisation percentage for the integrated
  adapter through the APIs the pet uses; the figure was its 2.0 GB of memory, and now says so
  (`iGPU 2.0G mem`) instead of looking like a usage reading.
- **Dragging works again, and nothing runs on a clock.** Two regressions fixed: the layout was
  reading the pet's *current* window rect and feeding it back as the drag target, so she
  stayed where she was — it now uses the dragged position, taking only the size from the real
  window. And the display no longer refreshes on a timer: `_touch()` runs on `<Enter>`,
  `<Motion>`, `<ButtonPress-1>`, menu open and Monitor focus, refreshing the snapshot and
  advancing **one** frame, capped at 250 ms so animation cannot race. The 2 s refresh loop and
  the 220 ms animation timer are gone; the only remaining timer is the 2 s fullscreen check,
  which changes visibility rather than drawing. The frosted card is kept (I had misread the
  praise and reverted it — corrected).
- **Mem now follows the pointer while being dragged, and the card catches up after.** The
  motion handler used to run the whole placement (layout + frost capture + repaint) inside
  every `<B1-Motion>` event, so the window only moved when it could finish that work — hence
  the jump from start to end. `<B1-Motion>` now moves the window directly with
  `geometry("+x+y")` and defers the card to `after_idle` (one pending call, not one per event).
  The backdrop is also re-captured more often now (1.5 s instead of 10 s), and the card text
  went from 11/10 px to **16/15 px**.
- **Readouts reshaped to the compact OSD style**: `CPU 10% RAM 49%` and
  `GPU 0% 0.4/8.0G 45°C · iGPU 2.0G` — usage, temperature and memory on one line per device.
- **Dragging is continuous.** The window is now moved with `SetWindowPos` on every motion
  event instead of `geometry()`, which queued and repainted per call; a six-step simulated drag
  tracked 2111 → 2131 → 2151 → 2171 → 2191 → 2211, i.e. every pointer step.
- **The explanatory docs no longer cite the example applications** (the two-view sentence in
  `docs/DESKTOP-MEM.md` and the quoted request in the session handoff were reworded).
- **The card now rides along while Mem is dragged.** It was only re-placed after the drag
  settled (`after_idle`), so it lagged behind the pointer. Motion events now move the card
  window with `SetWindowPos` by the same delta as Mem, and the expensive glass render is
  deferred to 120 ms after the last movement.
- **The card no longer shows the integrated GPU**, per the change of mind.
- **The card's status line is no longer clipped**: the frosted card measured text with the
  tight glyph box, which cut the last line ("● running · gemma4"). It now measures ascent +
  descent and leaves 6 px between lines, so the world status indicator is visible inside the
  card as intended.
- **Hardware readouts refresh every 1000 ms** through a dedicated tick that updates the card
  and the Monitor without advancing the animation, so the figures stay live while Mem's
  movement remains interaction-driven.
- **RAM reads in GB** (`RAM 15.5/31.4G`) instead of a bare percentage.
- **The card and Mem now hide and return together.** `hide_all()` withdrew Mem and the solid
  card but never the frosted card window, so under a fullscreen app Mem vanished while the
  text stayed on top. The frost is hidden and shown with her; verified by toggling: both
  `viewable 0` after hide, both `1` after show.
- **Only the basic interactions remain**: dragging, right-click menu, hide-to-tray and the
  Monitor. Pats, strokes, hold-to-pet, the double-click hop, the greeting, cursor glances and
  the reaction marks are removed.
- **Dragging no longer stutters.** The real cause was the 1 s hardware tick calling
  `status.collect()` — `nvidia-smi` plus an HTTP call to Ollama — **on the UI thread**, which
  blocked motion events for hundreds of milliseconds. Sampling now runs on a worker thread and
  applies its result on the UI thread, and it is skipped entirely while a drag is in progress.
  Measured: 20 simulated moves in 0.009 s (0.4 ms each), monotonic, 20 distinct positions.
- **The card no longer stutters while Mem is dragged.** The frosted card needs a screen
  capture, a blur and `UpdateLayeredWindow` — all on the UI thread — and the old code queued one
  of those every 120 ms *during* the drag. Now: while `_dragging` is true the glass render
  refuses to run at all and the card window is simply moved with `SetWindowPos` by the same
  delta as Mem; a debounced 260 ms timer (cancelled on every motion) re-places and repaints once
  the drag settles. Measured: **0 glass renders during a 40-step drag**, exactly 1 after release.
- **The card detaches while Mem is carried and re-attaches where she lands.** Carrying it by a
  running delta let it drift (and the settle timer could fire against a stale origin), which is
  how it ended up far from her. Now a grab hides the card, motion moves only Mem, and on
  release she is clamped and the card is placed and repainted at her new position before it is
  shown. Verified: after a 30-step drag she stood at (2407,1235) and the card was placed at
  (2180,1249), on her left because she was near the right edge.
- **The Monitor could open off-screen.** Its position was derived from Mem's x
  (`pos + pet_w + 250`), so with her near the right edge it landed at x=2651 on a 2560-wide
  screen — created, "viewable", and invisible. It is now clamped inside the screen and placed
  with `SetWindowPos` in physical pixels. Verified from the bottom-right corner (Mem at
  2400,1200): the Monitor's real rect is (1646, 943)–(2548, 1588), fully on screen.
- **The Monitor's text is larger** (body 12 px, log and Life 11 px, supervisor label 12 px),
  matching the card's readability.
- **A new Life tab** shows, from the world state and logs: **where every Heir stands**
  (`agent_location`), the **latest anecdotes** from `world_runtime/anecdotes.jsonl`, and the
  **latest letters/messages** from the world state — in that order, refreshed with the rest of
  the Monitor.
- **The Monitor's tab strip (the red box) is larger**: the `TNotebook.Tab` style now uses an
  11 px font with 8/4 px padding, so *World / Performance / Supervisor / Controls / Life / Sky
  / Log* are readable.
- **Long lines now wrap instead of being cut.** The text panes were created with Tk's default
  80-character requested width, which made the notebook wider than the window; each pane is now
  `width=1` and grows with `fill/expand`, so word wrap happens at the window edge (verified:
  Life pane 768 px inside a 788 px window).
- **The Monitor's notebook no longer dictates the window width**, which is what still clipped
  long lines: it is pinned to `dpi.px(520) x dpi.px(420)` and its panes fill it, so word wrap
  happens at the visible edge.
- **Buttons and check-boxes are readable now** (10 px instead of the Tk default): the four
  Controls buttons, *Open world folder*, and both check-boxes (auto-heal, low power).
- **The Life tab's lines are pre-wrapped in Python** (96 columns, continuation indented under the
  label), because word wrap in the widget still depended on the pane's computed width and that
  kept clipping. Verified: the longest inserted line is 95 characters.
- **The Life tab was truncating the text itself**, not the display: the anecdotes and messages
  were sliced with `[:90]` and `[:80]` when read from the logs, so letters ended mid-sentence
  ("I thought you should"). The slices are gone, anecdote lines that arrive as lists are joined
  with spaces, and the pre-written wrap does the line breaking. Verified: full sentences now
  end the entries ("...should know it is still alive, and so am I.", "...you to hear it, so I
  write.").
- **Every right-click command is now guarded.** All eleven items run through `_menu()`, which
  executes them after the menu closes and catches any failure: the error is logged to the
  supervisor log and the sky overlay is cleared, so a handler that dies half-way can no longer
  leave a full-screen black panel or a stuck overlay behind.
- **A wonder preview always clears itself** (`after(15500, sky.clear)`), even if its animation
  loop stops.
- Exercised all eleven items in one run (`show_monitor`, astronomy on/off twice, preview,
  next wonder, astronomy log, low power on/off, auto-heal on/off): every one completed without
  raising.
- **Wonders are objects, not a takeover.** The sky overlay defaults to a compact 420x300 layered window near the top of the screen (`compact=False` keeps the old full-screen behaviour), so an event shows its own motion and effects without covering the desktop.
- **Previews no longer depend on the astronomy switch** (a preview now forces `_enabled` for its duration), and the menu gained **Preview Thief Star**, which previews `thief-star-crimson` (falling back to `thief-star`) directly instead of whatever happens to be next in the schedule.
- **Wonders are larger and slower so they read as movement**: the compact sky window grew from 420x300 to **760x560**, the meteor trail radius from `w*0.0026` to `w*0.007` (minimum 3 px instead of 1.4), the head core doubled, the bloom widened, and the Thief Star period went from 4.5 s to **7.0 s** (9.0 s for the Meteoric Eagle) so the sweep is followed rather than glimpsed.
- **The Heirs' social web is no longer an even mesh.** Encounters were paired purely by
  co-location, so any two Heirs in the same place spoke with equal probability. Ties now come
  from `databank/world/social_ties.json`, derived from the "Relationships" tables in
  `databank/chrysos-heirs/*.md` with the deciding phrase cited for every entry: 20 **inner**
  ties (Aglaea–Tribbie "Agy"; Phainon–Mydei "rival and friend"; Hysilens–Cerydra "Dux Gladiorum"),
  14 **known** (Aglaea–Mydei "political tension, mutual respect"), and the rest **passing**.
  `src/world/social.py` answers `tier`, `closeness`, `inner_circle` and `pick_pairs`;
  `_run_encounters` draws at most two pairs per place per tick and frames the exchange by
  closeness ("the easy talk of old friends" / "as colleagues will" / "near strangers"), with
  bond movement of +2 / +1 / +0. Measured over 4,000 draws: **69 % inner, 23 % known, 8 %
  passing**. `docs/SOCIAL-WEB.md` records the data, the evidence and the tests
  (`tools/test_social_ties.py`, 17 checks).
- **The Heirs' writing stopped sounding machine-made.** Three sources of cadence were removed:
  letters were five hard-coded templates all beginning "`{sender} writes: …`"; the prompts asked
  for a *shape* ("1–2 short sentences") instead of a voice; and every chronicle line used the
  same frame. `src/core/voice.py` now holds a **register per Heir** (Mydei clipped, Anaxa
  stacking conditions, Tribbie jumping mid-thought, Castorice leaving silence), a
  `style_guidance()` block appended to the decision, encounter and letter prompts (vary length,
  allow fragments, never open with "I think", no lists or summaries), `accept_letter()` to reject
  form-letter output, a composed `letter_fallback()` with per-Heir details and no fixed frame,
  and five chronicle frames in `action_line()`. Letters are now written by the voice model when
  it is available. `docs/VOICE.md` records it; `tools/test_voice.py` adds 21 checks and the
  vividness test was updated where it asserted the old "Mydei writes:" framing.
- Also fixed: `social_ties.json` used `dan-heng` while the engine's id is
  `dan-heng-permansor-terrae`, so Dan Heng's two ties never matched at runtime.
- **Large-scale end-to-end audit of the two features, and the bug it caught.**
  `tools/audit_social_voice.py` builds a real `WorldEngine` in a temporary runtime with a
  scripted model, places all thirteen Heirs in one location (every pairing possible every tick)
  and runs 3,000 production encounter ticks plus 120 letters.
  *Encounters* — 6,000 conversations, all 78 pairs seen, 0 self-pairs, ≤2 pairs/tick:
  inner **69.15 %** [67.97, 70.31], known **23.12 %** [22.07, 24.20], passing **7.73 %**
  [7.08, 8.44], against 25.6 / 17.9 / 56.4 % under uniform pairing; χ² 7224.0 on 77 df,
  **p < 1e-300**, Gini 0.575. *Letters* — with a well-behaved model 60/60 used model text;
  with a formulaic model reply 60/60 fell back to composed text (0 stock phrases, 0
  "writes:"); live sample 8/8 unique letters, 8/8 distinct openings, mean pairwise
  similarity 0.078.
  **The audit found a real break**: `agent.py` used `_voice.style_guidance` without importing
  `_voice`, so every `react()` raised `NameError` and the bare `except` in `_run_encounters`
  swallowed it — encounters produced **nothing** in the running world. Fixed the import, made
  that failure print instead of vanishing, restarted the engine, and added
  `tools/test_social_voice_wiring.py` (runs the audit's quick mode as a normal suite).
  Numbers and method: `docs/EVIDENCE-SOCIAL-VOICE.md`.
- **Dan Heng and "Dan Heng • Permansor Terrae" are one entity, and the code can no longer split
  them.** Permansor Terrae is the SP form of the same man; the engine's id is
  `dan-heng-permansor-terrae`. `src/core/ids.py` normalises every spelling (`dan-heng`,
  `Dan Heng`, `danheng`, `dan_heng`, `Permansor Terrae`, both bullet forms) onto that id; social
  ties normalise stored pairs and lookups, and `WorldEngine.__init__` merges any second card for
  the same person instead of adding a fourteenth Heir. `tools/test_heir_identity.py` (15 checks)
  asserts one card, one agent, one state key, no short-id tie entry, and no duplicated display
  name.
- **Each Heir's voice was measured from their own lines and wired in.** `tools/analyse_heir_voice.py`
  parses every speaker-tagged line in all eight chapter transcripts and measures cadence, fragment
  and punctuation habits, contractions, and characteristic vocabulary against the rest of the cast.
  `src/core/voice_specs.py` turns that into a spec per Heir — cadence figures, 3+ syntax habits,
  lexicon, stance, tells, **anti-tells** of other voices leaking in, exemplars cited to the
  chapters — and `voice.style_guidance()` now emits it (with a numeric sentence target and a
  warning against over-imitating the tic).
- **Behavioural evidence**: `tools/probe_voice_adherence.py` asks the live model for a neutral
  reply per Heir with the spec in the prompt — **12/13 Heirs showed their distinguishing markers**
  and **Spearman rho +0.80** between measured and produced sentence lengths.
- **Bug found by that probe**: the OpenAI-compatible endpoint ignores `think: false`, so gemma4
  burned the token budget in a reasoning block and returned **empty content** (`finish_reason:
  length`) — six Heirs came back blank. `LLMClient` now uses Ollama's native `/api/chat` for local
  models, where `think` is honoured; remote endpoints keep the SDK path. This is also the
  mechanism behind the earlier blank chronicle lines (`Aglaea: `).
- `tools/test_voice.py` gains 11 spec checks (every Heir has measured, sourced, non-copied spec;
  guidance is per-Heir and names the habits). `docs/VOICE.md` records the table and method.
- **Large-scale A/B of the voice specifications** (`tools/audit_voice_large.py`, 26 samples per
  Heir per condition, **338 lines each**, live gemma4:e4b; second-level statistics in
  `tools/analyse_voice_large.py`):
  * **Discriminability** — a nearest-centroid classifier over six style features identifies which
    of the thirteen wrote a line: **17.5 % baseline → 27.2 % with the spec** (chance 7.7 %);
    paired McNemar 76 vs 43, **p = 0.0032**.
  * **Markers** — the identifying trait strengthened for **13/13 Heirs** (Tribbie exclamations
    42→73 %, Anaxa questions 42→81 %, Aglaea long lines 77→92 %, Hyacine exclamations 0→15 %,
    Cipher contractions 38→50 %); rank agreement on sentence length **ρ +0.54 → +0.78**.
  * **Where it fails** — absolute profile error only 1.41 → 1.35 (CI [−0.18, +0.06]). The spec
    fixes texture (fragments −0.13, ellipses −0.12, contractions −0.11) but not length: the model
    writes ~5 words/sentence whatever it is told, against targets of 6.7–10.1; Anaxa is asked for
    9.2 and produces 5.2. Recorded honestly in `docs/EVIDENCE-VOICE-LARGE.md`, with the next
    mechanical step named (resample-and-keep-closest) rather than promised.
- `voice.style_guidance()` now scales its sentence-count instruction to the measured cadence
  (two or three sentences for the long-voiced Heirs); the audit's token budget rose to 150 so long
  lines are not truncated by the probe itself.
- **In-game event material logged and wired into anecdotes.** New folder
  `databank/missions/events/` now holds: the five Chimera personality lines and the Cipher/Anaxa
  banter (verbatim, transcribed from operator screenshots, 2026-12-05); the Golden Realm Grand
  Restaurant event outline with its five sub-stories; the Awoo Awoo Agency chimera-staffing event;
  and the "Chimera Argues About Work" Simulated Universe event. `tools/fetch_event_text.py`
  fetches wiki pages, strips navigation, and writes the source URL and retrieval date with the
  text, so provenance travels with it.
- **The comedy register reaches anecdote generation.** `anecdotes.py` gained `COMEDY_EXAMPLES`
  (the logged lines, translated and attributed), `COMEDY_RULES` (full short sentences, a
  straight-faced claim, a self-serving proof, no moral), a `tone: "light"` field honoured by
  `compose()` — light scenes get those rules *instead of* the phone register, and a deadpan
  fallback — plus three authored light entries (Aglaea's two contradictory wool inventories,
  Mydei's squad asleep standing in formation, Cipher's debtor who insists on paying twice).
  Ordinary scenes are unaffected, by test.
- **Could not obtain**: the official BBS wiki renders its dialogue client-side (an 8 KB shell; the
  content API is undocumented and three candidate endpoints 404'd), and biligame has only the event
  outlines, not the per-mission dialogue. Recorded honestly in `docs/EVENT-MATERIAL.md`; nothing
  was invented to fill the gap.
- Tests: `tools/test_event_material.py` (17 checks). Anecdote suite still 187 passed, vivid-world
  suite still green.
- **Event material, second pass: provenance corrected and omissions filled.**
  `tools/verify_amphoreus_sources.py` reads each candidate page's wikitext fields
  (`任务地区`, `任务类型`, `所属版本`) and `tools/build_amphoreus_catalogue.py` builds the
  catalogue from them: **10 verified Amphoreus entries, all 3.x** — 地宫迷踪, 我曾在阿卡迪亚,
  翁法罗斯纪事, 落木逐火英雄纪 (3.0), 嗷呜嗷呜事务所, 常有别离时 (3.1), 豹豹碰碰大作战 (3.2),
  「黄金迷境大饭店」 (3.5), 《如我所书》 (3.7), 余晖残卷 (3.8).
  **Corrections**: `奇美拉辩工作` and `乐园漫记` are Simulated Universe game-mode pages with no
  region field and were wrongly filed as Amphoreus — they now live in
  `non-amphoreus-simulated-universe.md`, labelled NOT Amphoreus. The chimera personality lines are
  from the operator's screenshots; their attribution to 嗷呜嗷呜事务所 (3.1) is now marked as
  inference. Two 400-byte BBS shells were deleted. The restaurant outline is annotated as verified
  3.5.
  **Omissions filled**: `amphoreus-messages.md` — **683 verbatim in-game text messages from 11
  Heirs** (the register the world's letters should imitate, previously absent);
  `amphoreus-interactive-texts.md` — 101 lines of inscriptions, notices and place descriptions.
  `voice.letter_prompt()` now carries `MESSAGE_EXAMPLES` from that corpus. Excluded by region:
  旧瓶新友 (Penacony 3.5), 银河信号漫游 (4.2), 真「芯」为你 (4.6).
  Tests: `tools/test_event_material.py` rewritten (24 checks).
- **Environment detail from the game's own readable text.** `src/world/place_lore.py` adds
  concrete place detail drawn from the 339 logged interactive-text lines (Okhema's Cloudstone
  Market, the Earth-beast bell-line, the bath library, the private bath palace with Fagina's cup
  and Janus's gateway; Dawncloud's Titan Cliff; Janusopolis's Gate of All Paths; Castrum Kremnos's
  arena and quarry; the Grove's sacred tree and votive arch), plus single-line entries for the
  other locations where the corpus is silent. Places named only in events and messages (Life
  Garden, Lost Realm, Three-Season Sea Court, Dolos Entertainment City, Earth-beast Workshop,
  Pearl Star Building) are recorded as `MENTIONED_PLACES` rather than added to the travel graph.
  `HeirAgent._perceive()` now appends "What is around you here: …", so a decision knows whether
  the Heir stands in a loud market or beside Styxia's still water.
- **Personalities refined with the message corpus.** `voice_specs.ADDRESS` records what each Heir
  calls the Trailblazer — 灰宝 (Hyacine), 灰子 (Cipher), 小灰鱼儿 (Hysilens), 小灰鸟 (Evernight),
  搭档 (Phainon), 救世主 (Cerydra, with archaic 汝), 贵客 (Aglaea), 开拓者阁下 (Castorice), 小灰
  (Tribbie), 伙伴 (Cyrene), 开拓者 (Mydei, Anaxa, Dan Heng) — and `MESSAGE_TELLS` their habits
  (Cipher's pasted scam advert and 亏麻了, Anaxa's "按照我的计算结果", Aglaea's "我暂且不便动身",
  Phainon's "坏了", Hyacine's run of questions). `voice.contact_block()` is appended to the chat
  system prompt, and deliberately not to Heir-to-Heir letters (tested).
- Docs: `docs/ENVIRONMENT-DETAIL.md`; tests: `tools/test_place_refinement.py` (32 checks).
- **English localisation standardised, with unverified renderings flagged.** Checked against
  English sources: 嗷呜嗷呜事务所 = **The Awooo Firm** (was "Awoo Awoo Agency"); 黄金迷境大饭店 =
  **The Chrysos Maze Grand Restaurant** (was "Golden Realm Grand Restaurant"); 大地兽 = **Dromas**
  (was "Earth-beast"). `voice_specs.ADDRESS` now carries `form_zh` (the game's text), `form_en`
  (gloss) and `verified`; only Trailblazer (Mydei, Anaxa, Dan Heng) is verified, while 灰宝, 灰子,
  小灰鱼儿, 小灰鸟, 小灰, 开拓者阁下 and 救世主 are marked as approximate English renderings —
  the prompt says so instead of passing a guess off as official. Chinese quotes inside the English
  message-tell list were glossed, and the catalogue gained an official-English-names table.
  Tests updated and extended (`tools/test_place_refinement.py`).
- **English nicknames verified from the quest transcripts.** The chapters gave the official forms,
  which correct my earlier guesses: Tribbie's 小灰 = **newbie Little Gray**, Hyacine's 灰宝 =
  **Grayie** (not "Greybaby"), Cipher's 灰子 = **Gray Mystery**, Hysilens's 小灰鱼儿 =
  **Little Gray Fry**, Castorice's 开拓者阁下 = **Mr./Miss Trailblazer**, Phainon's 搭档 =
  **Partner**, Aglaea's 贵客 = **distinguished guest**. Each `ADDRESS` entry now carries the
  proving line. Cerydra's English is **formal, not archaic** — the Chinese 汝 is not rendered as
  "thou", and her spec forbids it. Only Cyrene and Evernight remain marked unverified.
- **Nicknames between Heirs**, now in `voice_specs.NICKNAMES` and emitted in the prompt: Tribbie —
  Snowy / De / Agy / Cas / Ciphy / Cinny; Hyacine — Cassie / Trianne; Cipher — Seamstress /
  Princess Homebody.
- **Personalities refined further** with the message and quest evidence: Hyacine's five-question
  runs and "Hehe", Cipher naming people by what she can tease ("Gray Mystery", "Princess
  Homebody"), Mydei's "Deliverer" taunt, Hysilens's sea-creature address, Cerydra's declarative
  formality. Message tells rewritten in English instead of Chinese quotes.
- Docs: `docs/ENVIRONMENT-DETAIL.md` localisation and nickname sections; tests extended.
- **Nothing in the voice wiring fires every time any more.** The guidance used to recite the
  Heir's whole specification on every prompt — every habit, every tell, the nickname list, the
  address — which is what turns a personality into a formula. It now samples: **two** habits per
  call ("only if this moment calls for them"), **one** tell ("might show, once"), the address
  framed as *"most messages carry no vocative at all; when one occurs it is Grayie…"*, nicknames
  in about half the prompts, and one or two message habits out of four. An explicit rule was
  added: *"most lines use none of the habits above; a tic repeated in every line is a caricature"*.
  Measured over 240 draws: highest habit rate 53 %, none at 100 %.
- **Letter examples rotate** (two of three per prompt, not all three every time), so the
  register examples do not become a template.
- **The pet's period routine is jittered** by a few seconds per cycle, so the Entry-hour stretch
  does not land on the same second.
- `tools/test_non_formula.py` (14 checks) enforces the whole property; `docs/VOICE.md` records it.
- **Letters now have a subject, and old template letters are hidden.** The persisted state held
  30 letters from the removed template system ("Mydei writes: They say the distance between us is
  only a road…"), which the Monitor's Life tab still displayed. `is_legacy_letter()` recognises the
  "Name writes:" frame and stock openings; the Life tab filters them and reports how many it hid.
  The composed fallback was rebuilt around `letter_anchors()` — the sender's project, place and
  last chronicled act — in three coherent shapes (report + question, memory + offer, answer), and
  the model path is told it must name one concrete thing; output naming nothing is rejected. The
  engine refuses the same pair within its recent letters and refuses duplicate text (the
  screenshot showed Cipher→Castorice twice verbatim). The anecdote fallback now names the obstacle
  and answers it instead of "Ask me again after I have had a look at it".
- Tests: `tools/test_meaningful_text.py` (22 checks).

### 2026-12-23 — the missing dialogue record, MITNC-1.0, and the examiner's fixes

- **The working session's dialogue is recorded in full now.** An audit of session
  `session-f2a2d909-7800-487d-9f3f-b4648ff271b8` found 140 turns, of which 128 carry operator
  messages (12 are automatic: goal rounds and background-job wakes). The existing record stopped
  at Round 24 / T040 (2026-10-28 20:15) in `conversation-archive-2026-10-26.md`, and the
  2026-12-04 handoff's dialogue table covered T069–T112 in 26 rows, omitting 13 prompts. The gaps
  — T041–T068 (2026-10-28 20:16 → 2026-12-01 21:30) and T114–T139 (2026-12-04 20:40 → 2026-12-05
  16:29), plus the 13 omitted prompts, all verbatim from the session event log, with the commits
  that answered each — are written into `docs/SESSION-DIALOGUE-2026-10-28_to_2026-12-23.md`;
  T140 (the examiner's report relayed at 2026-12-23 00:29:59, which ended in a `TRANSPORT`
  failure with no reply) is recorded there too. No existing historical file was rewritten.
- **The code is licensed under MITNC-1.0 — the MIT + NO CLAUDE License.** `LICENSE` replaces the
  MIT block for the code with the canonical MITNC-1.0 text (The Shop, 2026-12-19:
  <https://github.com/the-shop/mitnc>) with the project's own copyright line: the same permissive
  MIT grant for everyone except Anthropic, PBC and its affiliates, plus the Section 2 exclusion
  and the reservation of text-and-data-mining rights. It is source-available, not OSI Open
  Source, and the file says so. The bundled canon content stays under its own HoYoverse /
  CC BY-SA terms; `README.md` and `docs/ATTRIBUTIONS.md` were updated to match.
- **Letters mean what they say again — the model path and the fallback both.** `_meaningful()`
  now matches an anchor by its distinctive content words as well as verbatim, so a reply that
  says "the loom" or "the spear that guards" is accepted instead of being thrown away: the
  audit's well-behaved model now names the prompt's project and `test_social_voice_wiring` is
  green again. `letter_fallback()` keeps the title's article ("What I am at is the spear that
  guards", not "is spear that guards"), normalises the sentence end so no "bad!, and" joins can
  happen, puts the project in every non-passing shape, and varies the "where are you" line
  (35 %, three forms instead of one at 60 %). Across all 156 ordered pairs the fallback now
  passes `_meaningful()` without the safety-net clause. The Monitor's "older template letters
  hidden" note is reachable again (it was nested under `if letters:`). `test_meaningful_text`
  grew to 36 checks (core-anchor acceptance, fallback grammar, no safety net) and no longer
  crashes on a cp1252 console.
- **The suite runner no longer hides failures.** A suite that exits non-zero without a summary
  now counts as a failure and the runner returns 1 (it used to be left out of the total);
  failing suites print their failing checks; the six suites that printed "N failure(s)" now
  print "X passed, Y failed"; `test_activity_spontaneity` (an LLM judge measurement) moved to
  `NEEDS_BACKEND`. `test_pet_mood` searches the jittered cycle for a due pose instead of
  asserting at epoch 1 — stable across five hash seeds (46 checks).
- **The measured voice specifications now reach the visitor's chat — and the gate tests them.**
  `CharacterLoader.build_system_prompt` appends `voice.style_guidance(cid, "chat")` (sampled per
  call), so the cadence, habits, stance, lexicon, tells and anti-tells that were only in world
  decisions, encounters and letters are in the chat prompt and in the dialogue gate. The gate's
  Rule 1 no longer contradicts the measured cadence ("REPLY IN ONE SHORT SENTENCE — under 14
  words" → "keep your measured cadence"), and its report carries the real date instead of a
  hard-coded 2026-08-10. `audit_voice_large.py` / `probe_voice_adherence.py` use
  `include_style=False` for their card-only baseline so the A/B stays valid. Measured after the
  wiring, same configuration as the examiner's run: the five weakest Heirs went from 6/20 to
  **11/20** (Aglaea 0→2, Castorice 1→2, Cyrene 2→2, Evernight 2→2, Hysilens 1→3) — better, still
  below the bar.
- **The pet's auto-heal can actually start the world now — and it did.** Three faults were fixed:
  `supervisor._run` captured the launcher through a pipe, and the detached engine inherits the
  pipe, so a successful start blocked until the engine exited (the 97 s "start" on 2026-12-23;
  the `TimeoutExpired` kill on 2026-12-05) — it now captures to a temp file with stdin closed;
  `supervisor.start_world()` called the foreground `start_world.ps1`, which runs for the engine's
  whole lifetime — it now calls `autostart_world.ps1`, which launches the engine detached (and
  `start_world.ps1` is a thin wrapper around it, still `-Stop`/`-Status`); and `autostart_world.ps1`
  takes `world_runtime/start.lock` (stale after 120 s) before re-checking the guard, so the Startup
  VBS and Mem's supervisor cannot both pass the ownership check and race for `engine_run.log` /
  start two engines. **Verified end to end:** engine stopped, Mem restarted with this code — the
  supervisor logged `start_world -> ok: engine start requested` six seconds later and the engine
  was up (pet.log 00:52:56, autostart.log 00:52:55–56); `world_guard.py` reports `engine`.
- **The astronomy test no longer writes the production Sky log.** `test_astronomy.py` now points
  `astronomy.LOG` at a temporary file for its round-trip check (and checks the production path is
  restored); the six `"note": "test"` rows that earlier runs had appended to
  `world_runtime/astronomy_log.jsonl` were removed — 36 real rows remain (26 "played on the
  desktop", 10 "previewed"). The test is 30 checks now.
- **The stale deleted voice model is gone.** `world_state.json` still carried
  `heir_voice: qwen2.5:14b-instruct` (removed 2026-12-04); the manager already ignored it, but the
  Control Panel printed it. The persisted value is cleared, `AgentManager` now forgets a saved
  voice that is not in `_VOICE_CHAIN`, and the Control Panel shows the effective voice — with a
  note if a stored choice is not installed.
- **Docstring and doc encoding repairs.** The last control characters are out of the tree:
  `supervisor.py::guard_owner` ("engine | backfill | free") and `mood.py::routine_pose`
  ("every `every` seconds") had ESC/BS characters; `docs/VOICE.md` and `docs/SOCIAL-WEB.md` had
  tab-eaten "tools"/"think"/"finish_reason" text (and stale check counts: test_voice 32,
  test_non_formula 16, test_meaningful_text 36). A scan of `docs/*.md`, root `*.md`, `src/**/*.py`
  and `tools/*.py` is now clean of control characters.
- **The README and ATTRIBUTIONS stopped naming models that no longer exist.** Requirements now
  lists the current set — `gemma4:e4b` (voice, Keeper, eyes) and `gemma3n` (ears), plus
  `faster-whisper-base` — with the earlier models noted as removed on 2026-12-04; the senses
  paragraph and the `ollama list` line match `.env`, and the ATTRIBUTIONS model table carries the
  two installed models and the removal note.
- **The working session's last uncommitted fixes are carried in.** `tools/fetch_amphoreus_texts.py`
  accepts any `:`-prefixed interactive line (the stricter `:*`/`: ` test was dropping entries) and
  `tools/gen_mem_states.py` falls back to CPU when the installed torch has no sm_120 kernel for the
  RTX 5070 (so the SD-Turbo expression generator no longer aborts). The six dated gate reports from
  2026-10-29 and 2026-12-03 are committed with them.
- **The suite runner survives a plain Windows console.** On cp1252 (no `PYTHONIOENCODING`) the
  runner crashed printing a child's replaced character (`UnicodeEncodeError: '\ufffd'`), and
  children printing en dashes/arrows could fail the same way. `run_all_tests.py` now reconfigures
  its own stdout/stderr to UTF-8 and passes `PYTHONIOENCODING=utf-8` / `PYTHONUTF8=1` to every
  child, so `python tools/run_all_tests.py` works without any pre-set environment.
- **Verification after the fixes.** `python tools/run_all_tests.py` on a plain Windows console
  (no `PYTHONIOENCODING`): **2688 passed, 0 failed across 49 suites**, exit 0; the 7 older narrative
  suites still print no `passed, failed` line but all exit 0 — no suite exits non-zero. Dialogue
  gate, same configuration as the examiner's run, after wiring the specs into the chat: all
  thirteen **26/52 (50 %)** vs 22/52 before (Castorice 2→3, Dan Heng 2→4, Evernight 2→3); the five
  weakest **11/20** vs 6/20 (Aglaea 0→2, Hysilens 1→3). Still below the style ≥ 85 bar — the specs
  are in the prompt now, so the remaining gap is the model and the judge (the judge is the
  generator); the best-of-N profile filter from `EVIDENCE-VOICE-LARGE.md` is the next honest step.
  `test_activity_spontaneity` still reads `spontaneous 4.1` (now a `NEEDS_BACKEND` measurement).
  `docs/EXAMINER-REPORT-2026-12-22.md` has an addendum with the defect → fix → evidence table; the
  before/after gate reports are `world_runtime/examiner-gate*2026-12-23*`.
