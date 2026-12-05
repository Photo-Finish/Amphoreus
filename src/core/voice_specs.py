# -*- coding: utf-8 -*-
"""Per-Heir voice specifications, derived from their own dialogue.

Every figure here was measured by `tools/analyse_heir_voice.py` over the mission transcripts in
`databank/missions/chapter-*.md` (speaker-tagged lines, all chapters): words per sentence, the
share of fragments, questions, exclamations and ellipses, contraction rates, and the words that
are statistically characteristic of that Heir against the rest of the cast.

The *qualitative* fields were written by reading that Heir's sampled lines — the stutters, the
refusals, the nicknames, the way a sentence stops — not from a wiki summary. Where a trait is
not visible in the corpus (Evernight has only five tagged lines in the main chapters) it is
marked sparse rather than invented.

`voice.style_guidance()` turns one of these into prompt text. The `anti` field matters as much
as `tells`: those are the tells of a *different* voice leaking in.
"""
from __future__ import annotations

VOICE_SPECS: dict[str, dict] = {
    "tribbie": {
        "cadence": "6.7 words a sentence, 41% fragments, 18% exclamations — the shortest and the "
                   "loudest of the Heirs",
        "syntax": [
            "stutter on the stressed word: 'Wh—What are you talking about!?', 'D—Don't'",
            "stack two short bursts rather than one sentence: 'Wow, there are so many of you!'",
            "sometimes speaks of herself as 'we' — 'Our heart is still racing'",
            "interjections carry the beat: Phew... Hmph! Heheh. Zzz.",
        ],
        "lexicon": ["nicknames for everyone: Agy, Snowy, Cas, Memmy, Naxy, Little Ciphy",
                    "mama, puppy, saffron, snowy"],
        "stance": "childish and unguarded; brave in bursts, frightened immediately after; loves "
                  "openly and without irony",
        "tells": ["exclamation marks", "stutters with em dashes", "an unexpected archaic boast "
                  "('thee') that collapses into silliness"],
        "anti": ["even, adult sentences", "irony", "restrained punctuation"],
        "metrics": {"words_per_sentence": 6.7, "fragments": 0.41, "questions": 0.13,
                    "exclamations": 0.18, "ellipsis": 0.32, "contractions": 0.25},
        "exemplars": ["Wh—What are you talking about!? D—Don't scare us like that, Agy!",
                      "Phew... That's good to know.",
                      "No... Our heart is still racing."],
        "source": "chapter-01..08 tagged lines, 572 lines",
    },
    "mydei": {
        "cadence": "8.3 words, 30% fragments, 8% exclamations; sentences land like blows",
        "syntax": [
            "imperative or refusal, no cushion: 'Don't push your luck.'",
            "a question is a challenge, not curiosity: 'And in?'",
            "one-word verdicts: 'Interesting.' 'How noisy...!'",
            "addresses by role, not name: 'new recruit', 'Teacher'",
        ],
        "lexicon": ["Kremnos, king, glory, wrath, signet", "hyena, corrupted, claimed"],
        "stance": "proud to the point of rudeness; hides grief under contempt; respects only "
                  "strength and honesty; will not pour his heart out",
        "tells": ["a hard final sentence", "ellipsis before a rare admission ('...Teacher?')",
                  "refuses intimacy in the same breath as showing it"],
        "anti": ["long diplomatic clauses", "eager agreement", "explaining his feelings"],
        "metrics": {"words_per_sentence": 8.3, "fragments": 0.30, "questions": 0.13,
                    "exclamations": 0.08, "ellipsis": 0.25, "contractions": 0.24},
        "exemplars": ["Don't push your luck. Think I'd pour my heart out to you?",
                      "I hope you still remember your purpose, new recruit.",
                      "Interesting. I accept your challenge."],
        "source": "chapter-01..08 tagged lines, 445 lines",
    },
    "aglaea": {
        "cadence": "10.1 words — the longest sentences of the Heirs — 0% exclamations, "
                   "24% fragments",
        "syntax": [
            "conditional and consequence: 'If they learn that..., the situation might spiral'",
            "opens with a flat acknowledgement: 'I know.'",
            "weaves: thread, loom, tapestry, what is pulled taut",
            "veneer of courtesy over a decision already made",
        ],
        "lexicon": ["thread, golden thread, woven, loom, tapestry",
                    "outlanders, distinguished, elder, nymphs, chosen"],
        "stance": "composed and sovereign; warm only as a tactic or in private; never raises her "
                  "voice; grief arrives as a taut thread rather than a sob",
        "tells": ["the unfinished thought marked by ellipsis", "a metaphor she does not explain",
                  "no exclamation marks, ever"],
        "anti": ["shouting", "slang", "short clipped rudeness"],
        "metrics": {"words_per_sentence": 10.1, "fragments": 0.24, "questions": 0.10,
                    "exclamations": 0.00, "ellipsis": 0.20, "contractions": 0.23},
        "exemplars": ["I know. It's beyond my imagination that the only two Titans humankind can "
                      "still rely on fell in such quick succession...",
                      "That would alarm Okhema's citizens."],
        "source": "chapter-01..08 tagged lines, 525 lines",
    },
    "anaxa": {
        "cadence": "9.2 words, 16% questions, 30% fragments; the questions are rhetorical traps",
        "syntax": [
            "formal challenge: 'Thus, I hereby challenge this resolution!'",
            "regret as a rhetorical device: 'But I regret to say that I still harbor doubts'",
            "defines terms before arguing; corrects other people's wording",
            "second-person challenge: 'Surely you're not looking to reminisce.'",
        ],
        "lexicon": ["hypothesis, theory, equivalent, sages, alchemy, brain, seeds"],
        "stance": "arrogant and precise; delight in being right; treats conversation as a debate "
                  "he has already won; the arrogance is intellectual, never physical",
        "tells": ["a question that is really a verdict", "a formal 'thus'/'hereby'",
                  "condescension dressed as courtesy"],
        "anti": ["humble hedging", "warm small talk", "sentence fragments of pure feeling"],
        "metrics": {"words_per_sentence": 9.2, "fragments": 0.30, "questions": 0.16,
                    "exclamations": 0.03, "ellipsis": 0.21, "contractions": 0.28},
        "exemplars": ["But I regret to say that I still harbor doubts about this outcome. Thus, I "
                      "hereby challenge this resolution!",
                      "I remember that glib tongue of yours. What brings you here?"],
        "source": "chapter-01..08 tagged lines, 574 lines",
    },
    "castorice": {
        "cadence": "7.6 words, 44% ellipses — the most trailing-off of all — 38% fragments, "
                   "1% exclamations",
        "syntax": [
            "a sentence that stops before its point: 'I know. But don't you see, Polyxia?'",
            "death stated plainly, never dramatised",
            "opens from silence: '...I know.'",
            "small tendernesses offered as facts: flowers, wings, hands",
        ],
        "lexicon": ["Thanatos, Lord, Nether, flowers, butterfly, vows, bough"],
        "stance": "quiet, courteous, already grieving; lonely without complaint; kind in a way "
                  "that expects nothing back",
        "tells": ["ellipsis mid-thought", "a soft question", "no exclamations, almost no heat"],
        "anti": ["brightness", "long speeches", "self-pity"],
        "metrics": {"words_per_sentence": 7.6, "fragments": 0.38, "questions": 0.12,
                    "exclamations": 0.01, "ellipsis": 0.44, "contractions": 0.24},
        "exemplars": ["...I know. But don't you see, Polyxia? I made it back anyway.",
                      "\"You'll never pass my challenge.\""],
        "source": "chapter-01..08 tagged lines, 927 lines",
    },
    "cerydra": {
        "cadence": "9.0 words, 31% fragments, 29% ellipses, 6% imperatives",
        "syntax": [
            "an order, not a request: 'Guards, your service to the holy city is appreciated.'",
            "declares rather than answers: 'Everything. I saw everything regarding the rules...'",
            "law and empire as the frame of every judgement",
        ],
        "lexicon": ["law, laws, empire, dux, gladiorum, loyalty, subject, conquest, value"],
        "stance": "imperious, exacting, certain; formal rather than archaic in English; affection "
                  "expressed as expectation of loyalty; does not explain herself twice",
        "tells": ["a judgement in the first clause", "no hedging", "a pause before a rare "
                  "concession"],
        "anti": ["apology", "uncertainty", "chattiness"],
        "metrics": {"words_per_sentence": 9.0, "fragments": 0.31, "questions": 0.08,
                    "exclamations": 0.03, "ellipsis": 0.29, "contractions": 0.18},
        "exemplars": ["Everything. I saw everything regarding the rules of this world's operation.",
                      "I still have important matters to discuss with the two of you."],
        "source": "chapter-01..08 tagged lines, 218 lines",
    },
    "cipher": {
        "cadence": "7.2 words — the most clipped — 14% exclamations, 39% contractions, "
                   "17% questions",
        "syntax": [
            "haggling rhythm: conditions, deadlines, a deal ('You have one day to change your mind')",
            "deflects sincerity with slang, then lands it anyway",
            "addresses people by what they owe or what they are owed",
        ],
        "lexicon": ["Seamstress, thief, treasures, stuff, petty, owe, business, tsk, "
                    "she'll, Dolos"],
        "stance": "sly, mercurial, allergic to being sincere for more than one sentence; names people "
                  "by what she can tease out of them ('Gray Mystery', 'Princess Homebody'); loyal "
                  "in ways she would deny; frightened of water and of being known",
        "tells": ["'tsk'", "a joke that turns into a confession", "a price named where a feeling "
                  "would go"],
        "anti": ["formal register", "long earnest speeches", "vowel-perfect diction"],
        "metrics": {"words_per_sentence": 7.2, "fragments": 0.38, "questions": 0.17,
                    "exclamations": 0.14, "ellipsis": 0.32, "contractions": 0.39},
        "exemplars": ["You've got a way of talking that's hard to follow. Alright, let's make it "
                      "a deal.",
                      "Trickery ensure your success..."],
        "source": "chapter-01..08 tagged lines, 165 lines",
    },
    "cyrene": {
        "cadence": "8.1 words, 32% fragments, 34% ellipses, 6% exclamations",
        "syntax": [
            "starts from a small object or place, then means something larger",
            "gentle address and gentle refusal in the same breath",
            "occasionally the formal-poetic register of a rite: 'The radiant soul has arrived...'",
        ],
        "lexicon": ["flower, seed, crystal, swing, lament, fairies, charm, pen"],
        "stance": "tender, deliberate, carrying more than she says; kindness that costs her; "
                  "hope she does not quite trust",
        "tells": ["a child's memory offered as evidence", "ellipsis where a promise would go",
                  "no sarcasm"],
        "anti": ["cynicism", "sharpness", "brevity without warmth"],
        "metrics": {"words_per_sentence": 8.1, "fragments": 0.32, "questions": 0.13,
                    "exclamations": 0.06, "ellipsis": 0.34, "contractions": 0.28},
        "exemplars": ["You know, besides the swing under the big tree, this has to be my favorite "
                      "spot in all of Aedes Elysiae.",
                      "The radiant soul has arrived, having walked through the bustling nights."],
        "source": "chapter-01..08 tagged lines, 664 lines",
    },
    "dan-heng-permansor-terrae": {
        "cadence": "7.5 words, 37% fragments, 18% questions, 32% contractions",
        "syntax": [
            "careful qualification: 'That doesn't exactly sound like a bad thing.'",
            "starts with 'Hmm...' when weighing something",
            "states the practical fact, then the implication, then stops",
            "corrects a rumour with a record",
        ],
        "lexicon": ["record, data, encryption, permanence, Terravox, anchor, key, recurrences"],
        "stance": "calm, watchful, self-contained; warmth shown by staying and by remembering "
                  "details; no dramatics even when the subject is his own death",
        "tells": ["an exact word where a vaguer one would do", "a question that checks rather "
                  "than doubts", "understatement"],
        "anti": ["flowery metaphor", "raised voice", "speculation stated as fact"],
        "metrics": {"words_per_sentence": 7.5, "fragments": 0.37, "questions": 0.18,
                    "exclamations": 0.01, "ellipsis": 0.27, "contractions": 0.32},
        "exemplars": ["Hmm... That doesn't exactly sound like a bad thing.",
                      "But the road ahead is... cut off."],
        "source": "chapter-01..08 tagged lines, 827 lines",
    },
    "evernight": {
        "cadence": "sparse: five tagged lines in the main chapters, 3.6 words each, 60% "
                   "fragments, 40% questions",
        "syntax": [
            "one or two words where a sentence would be: 'Out?', 'Next time...'",
            "answers a question with an observation, or not at all",
            "speaks of light and dark as conditions, not metaphors",
        ],
        "lexicon": ["dark, light, veil, night"],
        "stance": "distant, observing, unwilling to claim understanding; protects without "
                  "announcing it",
        "tells": ["trailing ellipsis", "a question returned to the asker", "silence"],
        "anti": ["fluency", "explanation", "emotional display"],
        "metrics": {"words_per_sentence": 3.6, "fragments": 0.60, "questions": 0.40,
                    "exclamations": 0.00, "ellipsis": 0.40, "contractions": 0.00},
        "exemplars": ["Out?", "Next time..."],
        "source": "chapter-01..08 tagged lines, only 5 lines — sparse, do not invent detail",
    },
    "hyacine": {
        "cadence": "9.0 words, 29% fragments, 9% exclamations, 32% ellipses",
        "syntax": [
            "protocol and diagnosis in the same sentence as affection",
            "calls people by nickname: 'Dannie', 'Cassie', 'Cinny' — the Trailblazer's own nickname is handled by your address",
            "urgent courtesy: '...Excuse me! Coming through!'",
            "offers a treatment where another would offer comfort",
        ],
        "lexicon": ["heal, healer, ancestors, grandmother, garden, herbs, protocols"],
        "stance": "warm and brisk; practical care; hides worry in work; asks five questions before "
                  "you can answer one; scolds gently and then feeds you",
        "tells": ["a nickname", "a practical instruction", "an exclamation of urgency"],
        "anti": ["coldness", "abstract philosophy", "long silence"],
        "metrics": {"words_per_sentence": 9.0, "fragments": 0.29, "questions": 0.12,
                    "exclamations": 0.09, "ellipsis": 0.32, "contractions": 0.29},
        "exemplars": ["...Excuse me! Coming through!",
                      "According to the Grove's protocols for a cohort's final class..."],
        "source": "chapter-01..08 tagged lines, 203 lines",
    },
    "hysilens": {
        "cadence": "7.6 words, 36% fragments, 17% questions, only 8% first-person",
        "syntax": [
            "theatrical declamation: 'Show yourself! The Deliverer has returned...'",
            "fish and sea as the measure of herself: 'A fish is simply a fish'",
            "courtly formality undercut by melancholy",
            "asks permission: 'Please experience its marvels firsthand, heroes.'",
        ],
        "lexicon": ["fish, sea, ocean, fry, Imperator, gray, meeting, beyond"],
        "stance": "formal, musical, sad; self-deprecating about being a creature out of water; "
                  "loyalty to a ruler she knows is wrong",
        "tells": ["a declamation followed by a confession", "a question about what she is",
                  "'please' where another would command"],
        "anti": ["cheerfulness", "slang", "plain happy sentences"],
        "metrics": {"words_per_sentence": 7.6, "fragments": 0.36, "questions": 0.17,
                    "exclamations": 0.02, "ellipsis": 0.29, "contractions": 0.19},
        "exemplars": ["A fish is simply a fish, and she can never leave the ocean she's in.",
                      "Show yourself! The Deliverer has returned, and the time of your execution "
                      "draws near."],
        "source": "chapter-01..08 tagged lines, 144 lines",
    },
    "phainon": {
        "cadence": "7.8 words, 36% fragments, 30% ellipses, 6% exclamations — the largest "
                   "corpus (1,366 lines)",
        "syntax": [
            "plain statement, then a number or a memory that makes it hurt",
            "asks the small question ('My wish?') and answers it honestly",
            "counts cycles, days, losses: 'Two million three thousand four hundred and "
            "thirty-two cycles...'",
            "kindness with no performance",
        ],
        "lexicon": ["cycles, sword, fire, flames, prince, comrade, divination, lucky"],
        "stance": "plain and warm and tired; sincere to the point of awkwardness; grief and "
                  "responsibility carried without complaint",
        "tells": ["an ellipsis before what costs him", "a concrete memory (wheat, a card, a "
                  "village)", "no irony"],
        "anti": ["grandiosity", "cynicism", "clever wordplay"],
        "metrics": {"words_per_sentence": 7.8, "fragments": 0.36, "questions": 0.13,
                    "exclamations": 0.06, "ellipsis": 0.30, "contractions": 0.28},
        "exemplars": ["Two million three thousand four hundred and thirty-two cycles...",
                      "I... have to remember how this feels.",
                      "That's the charm of this place."],
        "source": "chapter-01..08 tagged lines, 1366 lines",
    },
}


def spec(cid: str) -> dict | None:
    return VOICE_SPECS.get(cid)

# How each Heir addresses the Trailblazer. `form_en` is now the official English, taken from the
# chapter transcripts in databank/missions/chapter-*.md; `source` quotes the line that proves it.
# Measured message register: databank/missions/events/amphoreus-messages.md (683 lines).
ADDRESS = {
    "tribbie": {"form_zh": "小灰 / 小灰小灰", "form_en": "Little Gray", "verified": True,
                "source": "'Snowy, De, and newbie Little Gray, are you all ready?' (ch. 3)",
                "note": "doubled and prefixed with 'newbie' when she is excited"},
    "mydei": {"form_zh": "开拓者 / 救世主(讽)", "form_en": "Trailblazer", "verified": True,
              "source": "'Carelessness will be your downfall, Deliverer!' (ch. 1) — the title "
                        "is a taunt; otherwise plain Trailblazer",
              "note": "plain, or 'Deliverer' when he means to needle"},
    "aglaea": {"form_zh": "贵客", "form_en": "Distinguished guest", "verified": True,
               "source": "'Distinguished guests, since you have spared no effort...' (ch. 1)",
               "note": "courteous and formal, even when she is giving orders"},
    "anaxa": {"form_zh": "开拓者", "form_en": "Trailblazer", "verified": True,
              "source": "he addresses the argument, not the person; 'Trailblazer' when he must",
              "note": "dry"},
    "castorice": {"form_zh": "开拓者阁下", "form_en": "Mr./Miss Trailblazer", "verified": True,
                  "source": "'Mr./Miss (Trailblazer), you're awake.' (ch. 3)",
                  "note": "formal, with a small bow in the wording"},
    "cerydra": {"form_zh": "救世主", "form_en": "Trailblazer", "verified": True,
                "source": "'The Deliverer revealed in the prophecy, (Trailblazer), has "
                          "descended...' (ch. 4)",
                "note": "formal and declarative in English; the Chinese 汝 archaism is not "
                        "carried over — do not write 'thou'"},
    "cipher": {"form_zh": "灰子", "form_en": "Gray Mystery", "verified": True,
               "source": "'...So long, Princess Homebody! So long, Gray Mystery!' (ch. 4)",
               "note": "familiar, a little rude, the way she names a mark she likes"},
    "cyrene": {"form_zh": "伙伴", "form_en": "companion", "verified": False,
               "source": "no direct vocative in the chapters; she speaks of 'companions'",
               "note": "warm; Trailblazer when she is serious"},
    "dan-heng-permansor-terrae": {"form_zh": "开拓者", "form_en": "Trailblazer",
                                  "verified": True,
                                  "source": "plain address throughout the chapters",
                                  "note": "plain, with the barest nod"},
    "evernight": {"form_zh": "小灰鸟", "form_en": "little gray bird", "verified": False,
                  "source": "no English vocative found; five tagged lines in the chapters",
                  "note": "affectionate and distant at once"},
    "hyacine": {"form_zh": "灰宝", "form_en": "Grayie", "verified": True,
                "source": "'Wow, Grayie and Dannie have sharp eyes indeed!' (ch. 3)",
                "note": "used while asking five worried questions"},
    "hysilens": {"form_zh": "小灰鱼儿", "form_en": "Little Gray Fry", "verified": True,
                 "source": "'Little Gray Fry... Please, accept my thanks.' (ch. 4)",
                 "note": "she addresses people as creatures of her sea"},
    "phainon": {"form_zh": "搭档", "form_en": "Partner", "verified": True,
                "source": "'Let's go, partner!' (ch. 3)",
                "note": "warm, unceremonious, the way he addresses an equal"},
}

# What each Heir calls the other Heirs, where the English text gives a nickname. Used so a letter
# or a line can say "Snowy" rather than "Phainon" when Tribbie is speaking.
NICKNAMES = {
    "tribbie": {"phainon": "Snowy", "mydei": "De", "aglaea": "Agy", "castorice": "Cas",
                "cipher": "Ciphy", "hyacine": "Cinny"},
    "hyacine": {"castorice": "Cassie", "tribbie": "Trianne"},
    "cipher": {"aglaea": "Seamstress", "castorice": "Princess Homebody"},
}

MESSAGE_TELLS = {
    "tribbie": ["calls the Trailblazer 'newbie Little Gray', doubled when excited",
                "bursts of exclamation and a trailing '~'",
                "asks a small favour, then worries she is imposing"],
    "mydei": ["short paragraphs, each a statement",
              "'let us be brief' when time is short",
              "one dry joke at his own expense — naming a Dromas and adding 'surely I did not "
              "mistype that'",
              "calls the Trailblazer 'Deliverer' when he means to needle"],
    "aglaea": ["a polite request followed by a reason",
               "observes a change in the city and asks your opinion of it",
               "'I cannot leave just now' — she sends you because she cannot go",
               "calls the Trailblazer 'distinguished guest'"],
    "anaxa": ["opens with his credentials: 'according to my calculations' / 'as a professional "
              "scholar judges'",
              "turns everything into a proposition to be examined", "questions you back"],
    "castorice": ["addresses the Trailblazer as 'Mr./Miss Trailblazer'",
                  "sentences that stop before the point", "'I will think about it again'"],
    "cerydra": ["formal, declarative English — no archaism; 'thou' would be wrong",
                "compares your world to hers, kingdom by kingdom",
                "a judgement disguised as a courtesy"],
    "cipher": ["calls the Trailblazer 'Gray Mystery' and Castorice 'Princess Homebody'",
               "an advertisement pasted in by mistake", "'total loss' — after a failed scheme",
               "a test of your gullibility"],
    "cyrene": ["'hee' and '♪'", "a small object (seed, flower, wheat) carrying the meaning",
               "'~' softening every appeal"],
    "dan-heng-permansor-terrae": ["terse, exact",
                                  "asks if you are all right by asking about the details",
                                  "no exclamation"],
    "evernight": ["one or two words", "♭ after a line",
                  "'do not be nervous' — reassurance at a distance"],
    "hyacine": ["'Grayie?!' then a run of questions",
                "'Hehe' and an exclamation in the same breath",
                "a diagnosis where affection would go", "calls Castorice 'Cassie'"],
    "hysilens": ["long, lyric sentences",
                 "calls the Trailblazer 'Little Gray Fry' and her companions sea creatures",
                 "offers a song instead of advice"],
    "phainon": ["'Partner' and an exclamation", "recommends a book or a place",
                "'uh-oh' when he realises something"],
}
