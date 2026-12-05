# Environment detail — what a Heir actually perceives

> `LOCATIONS` described each place in one abstract clause ("the holy city beneath Kephale's
> gaze"). A Heir standing there perceived nothing specific. `src/world/place_lore.py` adds the
> concrete detail, and `_perceive()` now includes it.

## Source

Every line is drawn from the in-game readable text of Okhema's districts and the other
city-states, logged verbatim in
[`databank/missions/events/amphoreus-interactive-texts.md`](../databank/missions/events/amphoreus-interactive-texts.md)
(339 lines, retrieved from `wiki.biligame.com/sr/互动文本/翁法罗斯`), or from a verified event
description in
[`amphoreus-events-pre-4.0.md`](../databank/missions/events/amphoreus-events-pre-4.0.md).
Nothing was invented; where the corpus is silent about a location, the entry is one line and says
so rather than elaborating.

## What is now perceptible

**Okhema** — the Cloudstone Market with its fruit stall, tailor and bookseller; a signboard that
claims it can borrow a Titan's authority for enough coins; the Earth-beast bus that stops when you
ring; the bath library where people read in the water; the private bath palace whose door carries
Fagina's cup and Janus's gateway.

**Dawncloud** — the sacred path to the Titan Cliff, Kephale's sleeping form, the circular assembly
hall.

**Janusopolis** — the Gate of All Paths, the scales of Talanton, Oronyx's shrine; in the ruin, the
prophecy library behind the Gates of Destiny.

**Castrum Kremnos** — the arena under night, the broken campaign road, the quarry and the
smithies, Nikador's greatsword.

**Grove of Epiphany** — the sacred tree, the Hall of Friendship, the Court of Compassion, the
votive arch; scholars arguing in the open air.

The remaining places (Styxia, Aidonia, Aedes Elysiae, Vortex of Genesis, Great Tomb, and the
Dawn-era variants) have one line each, from their canon descriptions.

## Places named only in events and messages

Recorded in `MENTIONED_PLACES` rather than added to the travel graph, because they are true but
are not nodes a Heir travels between:

| place | where it comes from |
|---|---|
| Life Garden (生命花园) | the chimera event (3.1) and the scroll event (3.8) |
| Lost Realm (迷路迷境) | the restaurant event (3.5), reached through the fairy hollow |
| Three-Season Sea Court (三季海庭) | the seal festival event (3.2) |
| Dolos Entertainment City | Cipher's scam message |
| Earth-beast Workshop | Aglaea's message about a commotion there |
| Pearl Star Building | Castorice's message arranging a meeting |

## Perception

`HeirAgent._perceive()` now appends:

```
What is around you here: Cloudstone Market is always loud: a fruit stall, a tailor's shop, …
```

so a decision prompt knows whether the Heir is standing in a loud market or beside the quiet
water of Styxia. Verified in `tools/test_place_refinement.py` (a Heir in Okhema perceives the
market; the same Heir in Aedes Elysiae perceives wheat and the swing).

## Tests

`tools/test_place_refinement.py` — 32 checks: the lore covers eight or more locations, the richest
carry several lines, the module cites its source, mentioned-only places are recorded, unknown
locations degrade to nothing, perception differs by place, and the contact refinement below is in
the prompt.

# Contact refinement — how each Heir addresses the Trailblazer

The 683 in-game messages gave the one thing the profiles could not: what each Heir actually
*calls you*, and what their messages feel like.

| Heir | address | message habit |
|---|---|---|
| Tribbie | 小灰 / 小灰小灰 | '！' in bursts, '~' at the end, asks a small favour then worries |
| Mydei | 开拓者 | short statements, '长话短说', one dry self-deprecating joke |
| Aglaea | 贵客 | polite request plus a reason; sends you because she cannot go |
| Anaxa | 开拓者 | opens with credentials, turns everything into a proposition |
| Castorice | 开拓者阁下 | sentences that stop before the point, '嗯，我再想想' |
| Cerydra | 救世主 | archaic 汝, compares your world to hers kingdom by kingdom |
| Cipher | 灰子 | a nickname and a hustle, an advert pasted by mistake, '亏麻了' |
| Cyrene | 伙伴 | '嘻' and '♪', a small object carrying the meaning |
| Dan Heng | 开拓者 | terse, exact, asks after you by asking about details |
| Evernight | 小灰鸟 | one or two words, '♭', '别紧张' |
| Hyacine | 灰宝 | '灰宝？！' then a run of worried questions |
| Hysilens | 小灰鱼儿 | long lyric sentences, offers a song instead of advice |
| Phainon | 搭档 | '搭档' and an exclamation, recommends a book or a place, '坏了' |

`voice.contact_block(cid)` is appended to the **chat** system prompt
(`CharacterLoader.build_system_prompt`), so the Heir addresses the user correctly in conversation.
It is deliberately *not* added to Heir-to-Heir letters — an address meant for the Trailblazer would
be wrong on a letter to Tribbie — and a test enforces that separation.


# Localisation — English as the standard

## Verified from the English quest transcripts

The chapter text in databank/missions/chapter-*.md is the official English dialogue, so the
nicknames were settled there rather than guessed:

| Chinese | official English | the line that proves it |
|---|---|---|
| 小灰 (Tribbie) | **newbie Little Gray** | "Snowy, De, and newbie Little Gray, are you all ready?" |
| 灰宝 (Hyacine) | **Grayie** | "Wow, Grayie and Dannie have sharp eyes indeed!" |
| 灰子 (Cipher) | **Gray Mystery** | "...So long, Princess Homebody! So long, Gray Mystery!" |
| 小灰鱼儿 (Hysilens) | **Little Gray Fry** | "Little Gray Fry... Please, accept my thanks." |
| 开拓者阁下 (Castorice) | **Mr./Miss Trailblazer** | "Mr./Miss (Trailblazer), you're awake." |
| 搭档 (Phainon) | **Partner** | "Let's go, partner!" |
| 贵客 (Aglaea) | **distinguished guest** | "Distinguished guests, since you have spared no effort..." |

Two corrections to my earlier guesses: **Grayie**, not "Greybaby"; and **Cerydra's English is
formal, not archaic** — the Chinese uses 汝, but the English never says "thou", so her spec now
explicitly forbids it.

Only two entries remain unverified — **Cyrene** (no direct vocative in the chapters) and
**Evernight** (five tagged lines). Their prompts say "approximate English rendering".

## Official English event and place names

| Chinese | official English | replaces |
|---|---|---|
| 嗷呜嗷呜事务所 | **The Awooo Firm** | "Awoo Awoo Agency" |
| 黄金迷境大饭店 | **The Chrysos Maze Grand Restaurant** | "Golden Realm Grand Restaurant" |
| 大地兽 | **Dromas** | "Earth-beast" |

# Nicknames — how the Heirs name each other

Verified from the same transcripts and now in oice_specs.NICKNAMES, so a letter or a line can
say "Snowy" rather than "Phainon" when Tribbie is speaking:

| speaker | the others |
|---|---|
| **Tribbie** | Phainon = **Snowy**, Mydei = **De**, Aglaea = **Agy**, Castorice = **Cas**, Cipher = **Ciphy**, Hyacine = **Cinny** |
| **Hyacine** | Castorice = **Cassie**, Tribbie = **Trianne** |
| **Cipher** | Aglaea = **Seamstress**, Castorice = **Princess Homebody** |

style_guidance() emits these as "In your mouth the others are: …", and the address plus the
message habits are appended to the chat prompt by oice.contact_block().
