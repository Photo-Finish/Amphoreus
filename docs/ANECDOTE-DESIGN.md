# B — how Genshin's anecdote system works, and how Amphoreus should generate its own

*Study of the Anecdote Chronicle (游逸旅闻 / のんびり旅行記 / "Travelers' Tales"), saved at
`corpus/external/genshin-anecdotes/`.*

## What was saved, and what could not be

| | |
|---|---|
| source | kamigame's のんびり旅行記 guide |
| saved | **143 anecdote entries across 68 characters** (`titles.json`: character, title, region) + the guide's system sections (`rules.md`) |
| **not saved** | the anecdote **scripts**. They are not on that page, and the sites that carry them refused this session: Fandom timed out, Game8 and Dot Esports returned 403, Baidu blocked |

So B is studied at the level of **title + character + place + count + system rules** — which
happens to be exactly the level the design questions need. Line-by-line prose is not
available to me, and I will not invent it.

## Mechanics (translated from the guide)

- Companions **appear in the open world at fixed spots**; you go to them.
- **Talking to one makes the next appear** — appearances chain rather than all standing at once.
- **How many appear per day is random.**
- Which characters show up **differs between players**.
- **Warping away makes them vanish**; some vanish right after you talk.
- Each character has **1–3 anecdotes** (the corpus shows a few with 4–6 across chapters).
- Talking grants **stamp-like tokens**; collecting them pays premium currency.
- **Traces persist.** One documented case: after a Noelle/Jean anecdote, a **sword is stuck
  in the ceiling** of the Knights' office — and it stays there.

That last point is the one worth stealing. An anecdote is not a dialog box; it is a small
event that **leaves a mark in the world**.

## What kinds of events there can be

Read from the 143 titles, grouped. Note the dominant shape: **the title is an object or a
task, not a theme** — *茶*, *薬*, *書*, *劇*, *定価*, *稽古日*, *修理…？*.

| family | example titles (translated) |
|---|---|
| **duty in place** | Patrol · Request · Meeting · Practice Day · Duties · Training and Exams · Search · Pursuit |
| **small commerce** | Fixed Price · A Fair Reward · A Word Worth a Thousand Gold · Buying Tickets · Old Coins · Regular Customer |
| **food & drink** | Tea · Cooking · Bottomless Drinker · Sword and Wine · Delicious! · The Importance of Food |
| **animals & creatures** | The Cat of Mondstadt · Cats Are Cute · Hey, Cat— · Just a Slime · The Prey's True Identity · Turn, Ixhua |
| **mishap & comedy** | Bad, Bad · The Reason for Tiredness · Emergency! · The Bandit's End · Not Strong Enough · An Unexpected Assistant · Repairs…? |
| **relations** | For a Letter · A Gift from a Disciple · A Knight's Romance · Words of Thanks · Family Gathering · Guest of Honour · Time to Say Goodbye |
| **craft & self-improvement** | How to Improve · A Way to Get Taller…? · Swordsmanship · Calligraphy and Sword I–II · Spear Practice · Magic · Treatment |
| **memory & place** | Memories of Mondstadt · An Encounter at Wolvendom · A Shadow Running at Starsnatch Cliff · Long Journey |
| **rest** | Day Off · Holiday…? · A Leisurely Vacation · Time to Meditate · Daily Life |
| **the small case** | Strange Case · The Truth · The Day the Case Closed · Another's Guilt · Time for Patience · Can You Be Trusted? |
| **performance** | A New Live · Magic · Tabletop Theatre · The Press Corps |

Two structural facts fall out of this:

1. **Titles tease.** A trailing *…？* ("Holiday…?", "Repairs…?", "A Way to Get Taller…?")
   signals a small problem the player will walk into. Our titles would name the subject;
   theirs name the **hook**.
2. **Everyone's anecdote is about their job or their hobby**, never their plot role. Zhongli
   gets *Book*, *Tea*, *Opera* — not "the Geo Archon's burden". Furina gets *Buying
   Tickets* and *Tabletop Theatre*. The divinity is implied by the taste, not stated.

## Where anecdotes happen

At the character's **habitual place**, and the place is itself characterisation: the
Knights' office for Noelle, tea houses and bookshops for Zhongli, the opera for Furina, the
harbour for commerce characters. Presence is what's random; **location is never random**.

## Cause and effect: the five beats

Every anecdote in the set reduces to the same machine:

1. **Appearance** — a character is somewhere, doing something, *before* you arrive.
2. **Interruption** — you walk up; the task is now shared.
3. **Complication** — one small concrete thing is off: a price, a dish, a lost cat, a stuck
   blade, a timid disciple.
4. **Resolution in character** — they solve it the way only they would (Noelle overworks,
   Fischl declaims, Zhongli pays too much).
5. **Token** — a stamp, and sometimes a **trace left in the world**.

No villain, no stakes escalation, no lore dump. The conflict is *domestic*; the character
is revealed by how they handle a trifle.

## Mapping to Amphoreus

We already have the hard parts: hour-aware placement, "who is here this hour", bond and
memory, and a world engine that writes daily lines. What we lack is the **beats** and the
**trace**.

### Data shape

```
anecdote = {
  heir, place, hour,                     # where the world already puts them
  task,                                  # what they were doing when you arrived
  obstacle,                              # the one concrete thing that is off
  resolution,                            # how THIS Heir handles it
  title,                                 # object or hook, never a theme
  trace,                                 # optional: a mark left in the world
}
```

### Per-Heir obstacle decks (5–8 each), drawn from what they already are

| Heir | task | obstacles |
|---|---|---|
| **Aglaea** | weaving a gold thread for a petition | a thread that will not take dye; a petitioner who lies; a letter that must be re-sealed |
| **Mydei** | drilling the Kremnos guard | a recruit who flinches; a blade nicked; a lion that will not leave the yard |
| **Castorice** | tending the shrine's flowers | flowers that wilt overnight; a name misspelt on a tablet; a child who asks what dying is |
| **Tribbie** | counting pilgrims at the Century Gate | a gate that sticks; a pilgrim with no name; a tally that disagrees with itself |
| **Hysilens** | keeping the tide records | ink that runs in the damp; a song half-remembered; a drowned bell that rings at the wrong hour |

The obstacle must be **small enough to solve in one scene** and **specific enough that only
that Heir's answer works**.

### The trace

Record it in world state (`world_runtime/world_state.json`) as a durable mark:

```
traces: [{id, heir, place, what, set_on_day}]
```

Then the scene renders it: the repaired awning stays repaired, the sword stays in the
ceiling. This is the difference between an anecdote and a log line — the world is visibly
changed by something small.

### Generation, not invention

The engine can pick (heir, task, obstacle) from the decks and write the scene **in the
phone register measured in `docs/STYLE-IN-GAME-MESSAGES.md`**: short lines, one question,
a concrete object, no travel narration. The *decks* are authored; the *text* is generated.
That keeps canon control where it matters and variety where it does not.

### Reading it back

An **Anecdotes** section in the Chronicle: title, Heir, place, in-world day, and the trace
if any. That is the "browsable notebook" property that makes Genshin's version work.

## What I would ask before building

1. **Authored or generated?** Decks authored + text generated is my recommendation; fully
   authored anecdotes would be maybe 60 scenes for 13 Heirs, and never grow.
2. **Do traces persist across in-world years?** A sword in the ceiling forever, or a
   season and then quiet?
3. **Do anecdotes feed bond/memory**, or stand outside the relationship system?
4. **Collectible stamps** (Genshin's model) or simply a browsable archive?

Answer those four and I can build it without guessing.
