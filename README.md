<p align="center">
  <a href="https://infraphysics.net/side-quests/chinese"><img src="docs/assets/infraphysics.svg" width="72" alt="InfraPhysics"></a>
</p>

<h1 align="center">apkg-chinese-structs</h1>

<p align="center">
  Raw Mandarin class notes in, a structured Anki deck out.<br>
  Pinyin, tones, IPA, audio, and a dry control sheet after every batch: what went in and what was decided.
</p>

<p align="center">
  <a href="https://github.com/yago-mendoza/apkg-chinese-structs/actions/workflows/check.yml"><img src="https://github.com/yago-mendoza/apkg-chinese-structs/actions/workflows/check.yml/badge.svg" alt="check"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/code-MIT-blue" alt="Code: MIT"></a>
  <a href="LICENSE-CONTENT"><img src="https://img.shields.io/badge/content-CC%20BY%204.0-lightgrey" alt="Content: CC BY 4.0"></a>
</p>

<p align="center">
  <b>A side project of <a href="https://infraphysics.net">InfraPhysics</a>.</b>
  Browse the whole dictionary, with audio, at <a href="https://infraphysics.net/side-quests/chinese"><b>infraphysics.net/side-quests/chinese</b></a>
</p>

---

## TL;DR

- **You** drop your notes in `1-inbox/` as plain text (mine arrive from a WhatsApp group) and now and then say *process the inbox*.
- **The agent** turns them into dictionary entries, sentences and cards, generates the audio and loads the deck into Anki.
- **After each batch** it leaves a control sheet: what went in, what it decided and on which written rule, and what truly needs your attention (usually nothing). It asks you nothing. To correct a card, send its code and a remark the same way you send your notes.
- **You study** in Anki: what you saw in class first, then the rest, one HSK level at a time. Nothing else to maintain.

<p align="center">
  <img src="docs/assets/anki-card.jpg" width="300" alt="A dictation card after answering: the word in tone-coloured hanzi with its pinyin and meaning, example sentences, a mnemonic, and the breakdown of each character">
</p>

I built this for my own Mandarin, so the repository ships with a real, working example: my deck, **🐉 Chino práctico**, built from my classes. The deck and my working notes are in Spanish; the system works for any learner. Use it as is, or empty it and start with your own notes.

## A worker, not a scheduler

This repository is a **content worker**: it knows how a note becomes a card and nothing about *when* to run. The rules that live here, and nowhere else, are the ones about content — among them the taxonomy of what a sentence is for:

- a fixed, everyday chunk you'd say verbatim (*我饿了*, "I'm full", "it's on me") becomes a **formula**, with its own production and recognition cards;
- a sentence that only illustrates grammar or a word stays as an **example** on the back of another card, with no card of its own unless it is useful on its own in real life (*where can I go to eat?*);
- a useful, generic pattern becomes one **compose** card — a scene plus the words you already know — that asks you to *say something that fits*, with model answers, instead of translating a fixed string.

What this repo deliberately does **not** own is the cadence: how often a batch runs, when to re-optimize the FSRS scheduler, when a growing backlog means *stop adding and go study*. Run it by hand — *process the inbox* — or from any scheduler of your own. In my setup an external orchestrator (my own system, GGUF.OS) drives that cadence and feeds the inbox; the repo stays self-contained and unaware of it. A batch never asks anything back: ambiguity is settled by written criteria and recorded on the control sheet, so an automated caller never waits on an answer. Every rule of the pipeline is also a named switch ([`docs/norms.md`](docs/norms.md)), so a settings page can build the pipeline from the switches that are on.

## How it works

<p align="center">
  <img src="docs/assets/deck-pipeline.webp" alt="One batch as a loop: your notes go into 1-inbox; the agent reads AGENTS.md, goal.md and design.md; it writes the data (lexicon, sentences, exercises, hanzi) and goes back and forth with anki.py check until it is clean; Azure gives the new text a voice; the deck reaches Anki and your phone; the review you answer goes back into the inbox for the next batch, and GitHub publishes to infraphysics.net">
</p>

**`1-inbox/`: where your notes land.** Plain text, exactly as it comes out: phone notes, half-finished lists, things you paste. The only thing that helps is the date you wrote each thing down. Corrections come the same way: a card's code and a remark.

**`1-inbox/history/`: the inbox's archive.** When a batch is closed, your notes are filed here untouched, one folder per batch.

**`2-digests/`: one log and one control sheet per batch.** The log is the agent's record: what went in, what did not and why, what it corrected and what it reorganized, what got in the way of the work, plus a running reflection on your level, your classes and your method. `state.md` is the current picture (level, classes, method, open notices), rewritten every batch, every line linked to the log it comes from. Read-only; it is the system's memory.

**`3-data/`: the database.** Everything the deck knows, one file per theme: words, expressions, characters, pronunciation rules, groups of easily confused items, sentences, cards and the generated audio. Only the agent edits it. It also holds the attic (`attic.yaml`): what came in my notes but is too advanced or too loose to enter yet, kept with all its context until a later batch brings something it connects to. Beside the cards it keeps what only the website plays: whole conversations (`conversations/`) and the situations of the background listening's Respond mode (`situations/`: something said to me, what I want to answer and three ways to say it), with their Chinese and Spanish audio.

**`4-notebook/`: the same database, readable.** Everything learned so far, by theme. Open it to look something up without Anki.

**`5-output/`: what comes out.** The compiled deck (`.apkg`, downloadable from the [latest release](https://github.com/yago-mendoza/apkg-chinese-structs/releases/latest)) and the public export (`dictionary.json`: entries, sentences, every card as Anki renders it, and the day-by-day history of the deck) behind [infraphysics.net/side-quests/chinese](https://infraphysics.net/side-quests/chinese).

**Batches.** A batch is whatever is in the inbox when you ask; how often is up to you, with no fixed rhythm (asking right after a class means its cards arrive before the next one): small batches give you feedback sooner, large ones let the agent see more at once. The structure is never frozen: every batch, themes and groups are revisited and reorganized when needed, without losing your progress.

**Nothing drifts out of sync.** `3-data/` is the single source of truth; the notebook, the deck and the dictionary are generated from it. `anki.py check` validates every change before it reaches Anki, and every closed batch is committed and tagged, so any earlier state can be recovered.

## What you don't need to worry about

- **Duplicate or redundant cards.** `check` flags cards that test the same thing; the agent merges them.
- **Words you can say but never use.** Every word you want to be able to say must appear in at least one sentence; if none does, the agent writes a natural one from words already in the deck.
- **Mistakes in your notes.** The agent fixes misread glosses and readings, marks them ⚠️ in the log and settles anything doubtful by written criteria, recording the choice on the control sheet.
- **Choosing themes up front.** Themes are reorganized whenever needed. Every card has a permanent ID, so moving or correcting it keeps its review history in Anki.
- **How many cards, and of what kind.** `anki.py` derives them from what you need each word for: reading it, understanding it by ear, or saying it.
- **Audio.** Only missing audio is synthesized, and it is cached; nothing is paid for twice.
- **Editing cards in Anki.** Don't: every push overwrites the deck from `3-data/`. Tell the agent instead and it fixes the source.

## What makes it more than generated flashcards

Generating cards is the easy part. What makes the system useful is that the agent decides by written rules and closes the loop without handing work back to the learner:

- **A control sheet after every batch**, dull on purpose: what went in, every non-obvious choice with the rule behind it, and the corrections applied. It asks nothing. Thematic gaps (you can say *morning* and *evening*, but not *afternoon*) go to the log, and are filled when they connect with what just came in.
- **Filtering, not hoarding.** Nothing is silently dropped: 🟡 recognize only, ❌ literary, archaic or obsolete, each with its reason.
- **Recall, not rereading.** Cards ask you to produce: type the pinyin or the hanzi, mark tones with digits, say sentences aloud and compare with the audio.
- **Grammar made visible.** Every word carries its part of speech (from the HSK list, checked), and sentence patterns are entries of their own, written with visible slots (`{S} + 很 + {Adj}`, `{Num} + 个 + {N}`) and checked against real example sentences.
- **Contrast and context.** Items that get confused (他/她/它, 生/牛/午) or form a series (上午/中午/下午/晚上) are shown together on the back of the card.
- **Pronunciation by ear.** Syllable pairs that play back to back, dictations, vowels to fill in and tones for every word; the theory (IPA, sandhi rules) stays in the notebook and the web dictionary, not on the cards.
- **Building sentences.** A scene and five words you already know; you say something that fits, then compare with several model answers, each with audio.
- **Rules that do not depend on the model.** Which cards are required, which are redundant and what is still missing is computed by `anki.py` from a written specification. The model writes; the code checks. A better model improves the deck without changing the system.

## The learner's goal: a swappable module

Everything that depends on *who* is learning lives in one file, [`docs/goal.md`](docs/goal.md): who they are, why they study, what should go in (to say, to understand, or not at all), in what order, and which gaps to point out. The agent reads it before every batch and applies it as the first filter on every decision.

It works as a swappable prompt module. [`docs/design.md`](docs/design.md) describes *how* the system works (formats, cards, coverage, audio, Anki) and holds no personal preferences; `goal.md` says *what* and *why* for this particular learner. Change the goal (more business vocabulary, less reading, a different person) and the agent's decisions change with it, without touching the code or the specification.

## Levels (HSK 3.0)

The deck is ordered by difficulty using the levels of the HSK 3.0 (the 2021 standard): 1 to 6, plus 7 for the advanced band (levels 7 to 9 share one vocabulary list). The HSK is the scale, not the goal: the aim is to speak, and items that are not on the official list get a level too.

- **Every item has a level.** Words on the official list (`sources/hsk/`) take their official level, computed by `anki.py`. Anything else gets a level estimated by the agent, with the reason written down. A sentence takes the highest level of its words, so it never smuggles in vocabulary from a later level.
- **Level first, theme second.** In Anki: `🀄 Chino práctico::HSK 1::02 Saludos y despedidas`. Moving an item to another level keeps its review history.
- **Class first, then one level at a time.** New cards from your classes come out first, whatever their level: the latest classes and the oldest pending ones, mixed, so neither waits for long. Everything else comes out level by level, so you study the whole deck. Anything from a higher level is filed under its level: from class, it still comes out with the class; from your own research, it waits.
- **Knowing where you stand.** Every batch log reports how much of each level's vocabulary the deck covers. When you reach a level (at least 80% of its vocabulary, plus the agent's judgement on the sentence patterns you already handle), the agent says so clearly. Anything that arrives later from a level you already passed is flagged as a gap from that level.
- **Gaps against a course order.** The log compares the deck with the official list and with an ideal study order (HSK 1–9, one hanzi at a time): it tells you how far the order is covered, suggests the next words that add the fewest new characters, and flags the "free" words you can already read with the characters you know. It is a suggestion, not a syllabus to pour in.

## Getting started

Setup, once (Windows shown; any OS with Python 3 works):

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

- **Audio**: an Azure AI Speech resource on the paid S0 tier (a few cents per batch), with `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION` set as environment variables (see `.env.example`). The free F0 tier is fine for personal use, but its audio may not be redistributed.
- **Anki**: Anki desktop with the AnkiConnect add-on (`2055492159`), signed in to AnkiWeb to sync with your phone.

Then, for each batch:

1. Put your notes in `1-inbox/` as text, with the date you wrote them.
2. Open a coding agent in the repository and ask it to *process the inbox*.
3. Read the control sheet it leaves in `2-digests/` if you like. To correct a card, add its code (`#K7Q2M`) and a remark to your next notes.

The agent pushes the deck itself, but only after you confirm your phone has synced; if you are not there, it leaves the deck ready and says so. To do it by hand:

```powershell
.\.venv\Scripts\python anki.py audio   # synthesize only the missing audio
.\.venv\Scripts\python anki.py push --phone-synced   # after syncing your phone: build, open Anki, import, set limits and order, sync
```

## Studying

> [!IMPORTANT]
> **Sync your phone the moment you stop studying.** Finished a session on the toilet? Sync before you flush. Two stops from home on the metro? Sync before the doors open. The waiter is coming with your noodles? Sync before the chopsticks touch the bowl.
>
> Anki keeps the newest version of each card. If your phone holds reviews it never uploaded and you then process a new batch from your desk, the desk's version wins and those reviews are gone: it already happened to 142 cards here. Sync, then eat.

- Study the whole deck: new cards from your classes come out first, then the rest level by level, lowest first. Levels and themes are subdecks, and level, theme, month and purpose are also tags for filtered sessions.
- Typed answers accept pinyin with tone marks or digits (`ni3 hao3`) or hanzi from a Chinese keyboard; spaces, case and punctuation are ignored. For sentences you say aloud, typing is optional.
- The back of each card shows the answer with pinyin and audio, example sentences with audio, your notes and mnemonics and, when there is one, the word's family, with the tested word highlighted.
- `push` sets the daily limits (`NEW_PER_DAY`, `REVIEWS_PER_DAY` in `anki.py`; this deck's values are in `docs/owner.md`). Reviews settle at roughly 5 to 8 times the new cards: 40 new cards a day means about 200 to 320 reviews, around 40 to 60 minutes.

## Using it with your own notes

1. Fork or clone the repository.
2. Empty the content but keep the structure: clear `1-inbox/history/`, `2-digests/` (including `state.md`), `3-data/audio/` (keep each `README.md`); delete the files in `3-data/lexicon/`, `3-data/sentences/` and `3-data/exercises/`; adjust `3-data/themes.yaml`. `4-notebook/` regenerates itself.
3. In `anki.py`, change `DECK_NAME` and `GUID_NAMESPACE` so your deck never collides with this one.
4. Rewrite `docs/goal.md` for yourself (who is learning, why, what should go in, in what order), replace `docs/owner.md` with your own notes and keep or empty `docs/decisions.md` (why this deck's rules are what they are). The sound-alike pairs it proposes (`near_soundalikes`) assume a Spanish speaker.
5. Set up Azure and Anki as above, drop your first notes in `1-inbox/` and ask your agent to *process the inbox*. `AGENTS.md` tells it everything else.

## Reference

**Documents**

- `AGENTS.md`: rules for any agent; the first thing it reads.
- `docs/goal.md`: the learner's goal: the first filter for everything that goes in.
- `docs/design.md`: the full specification (coverage, card types, audio, Anki).
- `docs/owner.md`: my own setup and the values in force for this deck.
- `docs/decisions.md`: why the system is the way it is, one dated entry per decision; the rule documents stay in the present tense.
- `docs/hypotheses.md`: what we believe helps the learner, how each belief is measured, and whether it was confirmed or rejected.
- `docs/norms.md`: every rule of the pipeline as a named switch: default, where it acts and which code enforces it.
- `sources/`: external reference lists, each with its origin and license.
- `tools/history.py`: what each batch did to every entry, sentence and exercise, from git; `close-batch` writes it to `records/history.json`.
- `tools/class_audio.py` (retired input, kept switched off): transcribes a class recording dropped in `1-inbox/` (local Whisper large-v3, chosen because it is the most accurate Whisper model for Chinese; the teacher's voice told apart from yours) into `private/`, as context for the batch. Separate environment: `tools/requirements-audio.txt`.

**Commands** (mostly for the agent): `lookup <term>`, `hanzi <characters>` (pieces, sound and meaning of each character), `plan` (missing cards), `scaffold` (writes them in the standard format), `gaps` (how the deck is distributed), `stats` (what you fail in Anki, read-only), `retro` (the process review every 4 batches), `check`, `notebook`, `build`, `export` (the public dictionary), `close-batch <batch>` (archive, commit and tag), `materials` (class materials no batch has read yet; retired input), `attic <batch>` (what wakes up from the attic), `audio`, `push`. `push` refuses to run until you confirm your phone has synced (`--phone-synced`), so what you studied on the phone is never overwritten. `push --prune` removes cards whose exercise no longer exists (it lists them first, requires `--force` if there are many and never deletes a card with real reviews in its history); `push --reset` returns the whole deck to new, with no progress; once the testing phase is over (`TESTING_PHASE`) it refuses without `--force`. Tests: `.\.venv\Scripts\python -m unittest discover -s tests`, including a simulated AnkiConnect that checks nothing outside this deck is ever moved, deleted or reconfigured. GitHub Actions runs `check` and the tests on every push.

**External lists.** Your notes and your goal decide what goes in. The HSK 3.0 word list (`sources/hsk/`, from [drkameleon/complete-hsk-vocabulary](https://github.com/drkameleon/complete-hsk-vocabulary), MIT) orders items by level and shows gaps; it is never imported wholesale. Course books and character references that cannot be redistributed are consulted locally only: nothing in the repository depends on them or copies from them.

**Conventions**

- File and folder names in English, lowercase, hyphenated. Pipeline folders carry their step number: `1-inbox` (with `history/`) → `2-digests` → `3-data` → `4-notebook` → `5-output`. Every folder's documentation is a `README.md`. This README is in English; the deck and the working documents are in Spanish.
- Batches are named `NNN-YYYY-MM-DD-topic` (processing order, processing date, topic in words), shared by `1-inbox/history/<batch>/`, `2-digests/summary-<batch>.md` and `2-digests/control-<batch>.md`. Archived notes are prefixed with the date they were written (`2026-10-03_bus-notes.txt`; `mixto_` for mixed days, `sin-fecha_` when undated).
- Dictionary and exercise IDs carry a type prefix and never change: `w.` word, `e.` expression, `c.` character, `p.` pronunciation, `g.` group, `st.` sentence structure, `s.` sentence, `x.` exercise.

**Audio is synthetic**, generated with Azure AI Speech (voice `zh-CN-YunyangNeural`, slowed down for learners).

## License and citation

- **Code** (`anki.py`, `tests/`): [MIT](LICENSE).
- **Content** (notes, data, logs, notebook, audio and documentation): [CC BY 4.0](LICENSE-CONTENT). Free for any use, including commercial, **with attribution**.
- **`sources/`**: third-party lists, each under its own license, stated in its `README.md`.

Cite as: *Yago Mendoza, «apkg-chinese-structs», https://github.com/yago-mendoza/apkg-chinese-structs, CC BY 4.0.*
