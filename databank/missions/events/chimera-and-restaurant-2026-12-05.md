# In-game events — Chimera work, the Golden Realm restaurant, Cipher's trial

> Two sources are recorded here.
> 1. **Operator-provided screenshots** (2026-12-05) — verbatim Chinese, transcribed from the
>    images; the event screenshots show the Chimera personality lines and a Cipher/Anaxa scene.
> 2. **Public wiki summaries** of the events themselves, retrieved 2026-12-05 from
>    `wiki.biligame.com/sr` (event outline pages), which are official-text reproductions.
>
> These are the game's *comedy* register: short, self-aware, work-weary lines written for a
> mini-game. They are useful to the world engine as an example of how Amphoreus sounds when it is
> being funny rather than mythic — the Heirs' chronicle should be able to carry that register
> without turning every day into an epic.

## Chimera personality lines (screenshots)

The chimera work mini-game gives each creature a one-line personality title and a spoken line.
The humour is deadpan, self-deprecating, and built on work-life absurdity.

| personality | line (verbatim) | literal sense |
|---|---|---|
| 认真的奇美拉 | 没有困难的工作，只有勇敢的奇美拉。加油！你可以的！ | "There's no hard work, only brave chimeras. Go on! You can do it!" |
| 偷懒的奇美拉 | 我很有毅力的，坚持每天偷懒。 | "I have great perseverance — I slack off every single day." |
| 骄傲的奇美拉 | 就算是累趴下的奇美拉，只要想到奥赫玛的繁荣，也会不由自主地高昂起头！ | "Even a chimera flat on its face lifts its head at the thought of Okhema's prosperity!" |
| 抱怨的奇美拉 | 早起的园丁有饭吃，早起的奇美拉只有苦吃。 | "The early gardener gets a meal; the early chimera only gets grief." |
| 疲惫的奇美拉 | 瑟希斯啊，这群奇美拉都不用工作的吗？ | "By Sesius — do none of these chimeras work?" |

The fifth line invokes **Sesius / Cerces** (瑟希斯) as an oath, which is how ordinary Amphoreans
swear — useful for any NPC voice in the world.

## Cipher and Anaxa (screenshots)

The Chimera trial scene, in which Cipher sets the player a test and Anaxa is the officious foil:

| speaker | line (verbatim) | literal sense |
|---|---|---|
| 那刻夏 (Anaxa) | 啧，你们多洛斯人就没有偷以外的打招呼方式？没错，树庭的地区徽章就在我手里。 | "Tch — do you Dolosians have no greeting other than theft? Yes, the Grove's district badge is in my hand." |
| 那刻夏 (Anaxa) | 想带走的话，先想办法通过我的测验吧。 | "If you want to take it, first find a way to pass my test." |
| 赛飞儿 (Cipher) | 我说啊，树庭男孩，你是什么时候产生了能打得过我的错觉？嘻，究竟谁是考官…… | "Listen, Grove boy — when did you get the idea you could beat me? Heh. Who's the examiner here…" |
| 赛飞儿 (Cipher) | 不到最后，可都还说不准哦？ | "It's not decided until the very end, you know?" |

Notes for voice work:

- **Anaxa** opens with a sneer-sound (啧 / "tch") and a correction of another culture's manners;
  he names the institution he represents ("the Grove's district badge") before anything else.
  That is the same scholar's arrogance measured in `voice_specs.py`, in comic miniature.
- **Cipher** answers with a rhetorical question that reverses the power relation, laughs mid-line
  (嘻), and ends on a teasing threat that is also a promise. Her "嘻" is her version of a grin —
  a tell worth remembering alongside her "tsk".
- The register is **banter**: short clauses, one-upmanship, no exposition. Anecdotes set in the
  chimera/restaurant events should sound like this, not like the chronicle's mythic register.

## Event outlines (wiki, retrieved 2026-12-05)

### 黄金迷境大饭店 — "Golden Realm Grand Restaurant"
The restaurant management event, told as a bedtime story Cyrene tells: the player falls into the
Fairy Tree Hollow (妖精树洞) and wakes in the Lost Realm (迷路迷境), where the Heirs run a
restaurant together and aim for the Michelin-like **迷其林 four-star medal**. Sub-stories:

| sub-story | premise |
|---|---|
| 掉进妖精树洞 | falling into the fairy hollow; waking in the Lost Realm to run a restaurant |
| 谁做的馅饼最好吃？ | a themed "Sweetest Day" festival; Tribbie's three selves disagree about the sweetest dish |
| 主厨的角斗场 | "Chef's Arena": Phainon and Mydei cook against each other |
| 农作物与神奇的炼金术 | crop shortage; the party asks Anaxa for a way to raise yields; giant crops result |
| 最盛大的宴会 | the grand banquet; fairies and companions celebrate, and nobody wants it to end |

### 嗷呜嗷呜事务所 — "Awoo Awoo Agency"
The chimera placement agency (3.1): chimeras bred in the Garden of Life become helpers to the
people of Okhema, and the player is their administrator, solving residents' problems.

### 奇美拉辩工作 — "The Chimera Argues About Work"
A Simulated Universe event (3.8, 千面英雄 / 乐园漫记): a small chimera defends its poor
performance with a paradox —

> 「可是…领导，追赶进度是不可能的事情！因为若要追赶其他同事的进度，就先要追上现在的进度。
> 可是追上了现在的进度后，其他同事的进度就又往前推进了！如此反复下去，我永远也不可能追得上
> 其他同事的进度！」

The player answers with one of: *好有道理！* (approve — the chimera gets holiday), *给我回去工作！*
(back to work — a fight), or *你这是诡辩！* (sophistry — buffs). This is the same voice as the
"lazy chimera" line above: bureaucratic absurdity argued in perfect logical form.

## How the world engine uses this

- `src/world/anecdotes.py` includes these as **few-shot examples** for the "chimera" and
  "restaurant" anecdote kinds, so the comedy register is available and distinguishable from the
  mythic one.
- The chronicle does not gain new events; this is style and reference material.
- Provenance: verbatim lines are the operator's screenshots; outlines are the public wiki
  summaries cited above. No invented lines.
