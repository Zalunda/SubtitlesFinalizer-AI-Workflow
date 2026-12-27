# Workflow - Finalizing the Subtitles of a Scene

Applies to **each part** (`A`, `B`, `C`...) of a scene folder (`Scenes/<SCENE>/`) independently. See [AGENTS.md](AGENTS.md) for the file formats and golden rules, and [STYLE-GUIDE.md](STYLE-GUIDE.md) for the style.

## The scene checklist (the backbone of this workflow)

**Every scene has a `## Progress checklist` at the very top of its `Scenes/<S>/REVIEW.md`** (right after the title). It is the single place that says what is done and what is left. Rules:
* **Create it at Step 0**, copied from the template below, with the first items ticked as they are done. Never start a scene without it.
* **Update it as you go**: tick `[x]` an item the moment it is done (same edit as the work, no batching at the end). Add scene-specific sub-items under a step when needed (e.g. one line per part, one line per open question batch). Items that depend on the user stay unticked until the user acts.
* **The steps below are the detail of each checklist item**; when starting a new session on a scene, read the checklist first to know where to resume.
* A skipped step is not silently ticked: write `[x] ... (skipped: reason)` or `(none raised)`.

Template (parts = `A`, `B`... or `-2`, `-3`; tick per part when it matters, e.g. `[x] Wave 1 part A / [ ] Wave 1 part B`):

```markdown
## Progress checklist

- [ ] Setup
  - [ ] `<clean name>.parts-duration.txt` (I always extract it myself from the `.wipsubtitles` file: `TimelineMap.Segments`, one line `<Filename> <Duration>` per part, durations rounded to the ms, CRLF; read it from the `.wipsubtitles.gz` with Python's `gzip` module)
  - [ ] `<clean name>.wipsubtitles.gz` present in the scene folder (user rule, CLVR-100: **all the `.wipsubtitles` are kept `.gz`-compressed, no zip, no 7z**: the toolbox usually gives a `.wipsubtitles.gz`, I copy it as is, renamed `<clean name>.wipsubtitles.gz`; a raw `.wipsubtitles` I compress myself with Python's `gzip` module, check that it decompresses to the same bytes, then delete the raw file; a scene with one project file per part keeps one `<clean name>-<P>.wipsubtitles.gz` per part, e.g. NHVR-070); `<clean name>` = the cleanest scene name, used for the `.wipsubtitles.gz`, the `.cost.txt` and the `.parts-duration.txt` of the folder: the JAV code only (`KIWVR-220`, no part letter, no actress/title), or for a western scene the video name without `[flat]` / ` [zalunda]...`; checked again each time a commit of `Scenes/` is prepared, see AGENTS.md section 3)
  - [ ] `<clean name>.cost.txt` present in the scene folder (provided by the user; not used by the process, only a reminder: if it is missing, tell the user, and leave this unticked until it is there)
  - [ ] `<base>.asig` of every part in the scene folder, same base name as the `.WIP.srt` (I copy it myself from the toolbox work folder `E:\FSTB-Finished\<scene>`, the `.asig` the timings were made on; else next to the video copy, in `Release/<date>/` or in `P:\Download\EroscriptRelease` (the user's earlier releases); it is committed in `Scenes/`. `create_working_srt.py` and `publish_srt.py` warn when it is missing; a part with no `.asig` anywhere but whose `.funscript` holds an `"audioSignature"` node: build `<base>.asig` from it, a JSON file holding only `{"audioSignature":{...}}` (same format as an `.asig`, user decision); no signature at all: tell the user, `FunscriptToolbox.exe as.cas "<video>.mp4"` can make one)
  - [ ] WIP files created (`create_working_srt.py`); TERRAIN-MAP present or "no terrain" noted
  - [ ] Scene context read (`OngoingContext` / speakers); asked the user if missing
- [ ] Pilot batch (first ~40 cues) + report: sample, character understanding
  - [ ] Tone confirmed by the user
  - [ ] `GLOSSARY.md` created
  - [ ] Corrections applied to the pilot cues
- [ ] Wave 1: all easy cues finalized (per part)
- [ ] Wave 2: questions
  - [ ] Clips extracted for the unchecked items, table + context for the transcriber
  - [ ] User's answers applied
- [ ] Scene name (`## Scene name`: Actors in western order, Title) confirmed by the user
- [ ] Wave 3: polish
  - [ ] Re-read as a viewer (names, terms, repeats)
  - [ ] `lint_srt.py` clean (fixed, or justified in `lint.ignore.txt`)
  - [ ] Final review: `pair_cues.py` printed, advisor called, proposals in REVIEW.md
  - [ ] User ticked the proposals, applied (`@!`), lint rerun
- [ ] Finalize = `finalize_srt.py` + `publish_srt.py`, always together, on the user's go (`--extend-ms 0` if the timings were already expanded; copies with another duration, excerpts, are skipped by the tool: count reported)
- [ ] Release batch (`--release`, POST-TEXT, CHANGES): only when the user asks
```

(No checklist item for the commit: a tick can't be recorded in the commit it is about. The commit checks, including the `.wipsubtitles.gz`, are in AGENTS.md section 3, "Git".)

## Step 0 - Setup (once per part)

00. **Source outside `Scenes/` (user rule)**: when the user gives a path to a toolbox work folder (e.g. `P:\...\CreateSubtitles\...\<scene>`, `E:\FSTB-Finished\<scene>`), first gather the needed files into `Scenes/<clean name>/` and then work only from there: the `<S>-<P>.final-ai-debug.srt` and `<S>-<P>.Worker.*.TERRAIN-MAP.srt` of every part (if there is none, ask the user: he may generate it), the `<base>.asig` of every part, the `.cost.txt` (renamed `<clean name>.cost.txt`) and the `.wipsubtitles` (`.gz`, see the checklist). Copy, never move: the source folder is never modified. No `.mp4`/`.wav`/`.pcm` (`extract_audio.py` and `publish_srt.py` find the video through `VideoFolders`).
0. Create (or open) `Scenes/<SCENE>/REVIEW.md` with the checklist above.

1. Check the inputs exist: `<S>-<P>.final-ai-debug.srt` (required: if it is missing, tell the user and stop) and `<S>-<P>.Worker.annotated-timings-proposal.TERRAIN-MAP.srt` (older scenes: `Worker.manual-input-preparer`; **optional**: if it is missing, the tool assumes no silence anywhere, i.e. `{Silences:none}` on every cue; say so in your first report and remember that every split then needs the user's confirmation).
2. If `<S>-<P>.WIP.srt` does **not** exist, create it: `python tools/create_working_srt.py Scenes/<SCENE>` (a copy of the debug file where every cue also has its `[terrain] {Silences:...}` line; the audio signature cues at the end of the debug file, if any, go to `<S>-<P>.audio-signature.txt` instead: never edit it, `finalize_srt.py` appends it back, see AGENTS.md 2.1). If it exists, continue from it (don't overwrite; the tool refuses to anyway).
3. Read the scene context from the first cues' `[annotated-timings] {OngoingContext}` / `{OngoingSpeakers}` (this is the user's direction for the scene). If there is none, tell the user and ask for a one-line summary of the scene and the characters.
4. Skim the whole part first (the files are big: read in chunks, ~500 lines at a time) to learn the scene: who talks, the story beats, the tone.

## Wave 1 - Finalize the easy cues

### Pilot batch first (always)
Don't bulk-finalize a new scene right away. **Finalize the first ~40 cues only**, run `tools/lint_srt.py`, then **stop and report** to the user:
1. a short sample (about 10 lines, Japanese + English) showing the register and the choices made, so the user can say if the tone is right;
2. an **overall understanding of the character(s)** (sensual? teasing? bitchy? shy? sore loser?): the user confirms or corrects it;
3. a first `Scenes/<SCENE>/GLOSSARY.md` (names, recurring terms and how I translate them, the pronoun/vocabulary decisions: see `Scenes/HNVR-141/GLOSSARY.md` for the format).
Only after the user's go (and the corrections applied to the 40 cues and to the glossary) continue with the rest of wave 1. Read the glossary again at the start of every batch, and keep it up to date.

### Then, for each remaining cue

**Never delete a cue on my own** (empty VoiceText, "no speech", breath/noise looking cue). Two steps (user rule, NHVR-070): (1) put its clip in the transcriber table (with the neighbouring line of the same voice when there is one), without asking the user anything; (2) if the transcriber heard words, use them; if it heard nothing, that is **not** a confirmation: put the cue under `Ear checks (you)` in `REVIEW.md` and ask the user to listen. `D:` in apply_cues is used only after **the user** confirmed the audio has no speech.

For each cue still holding a metadata block, in order:

1. Read the cue's Japanese (the clip `[analysis-and-translation-en] {VoiceText}` = the main text; the whole-audio `[transcription-from-ai]` lines only as a help when it is ambiguous; AGENTS.md 2.1), `TranslatedText`, `TranslationAnalysis`, the neighbouring cues (before/after) and its `[terrain] {Silences}` line.
2. **Decide: easy or suspicious?**
   * *Easy*: the clip `VoiceText` makes sense in the context, the translation matches it, the timing fits the terrain.
   * *Suspicious*: the clip `VoiceText` is ambiguous and the original (whole-audio line) has a different word that changes the meaning, a cue's sentence looks cut, the Japanese doesn't fit the conversation (a name, a topic change from nowhere), the analysis contradicts neighbouring cues (e.g. someone "welcomes" a person who is already in the room), a mid-sentence cut between two speakers, a very short or very long cue with no speech under it in the terrain, mumbling/moans transcribed as words.
3. **Easy cues**: rewrite the translation following the style guide, decide splits/merges (below), then **remove the metadata block**, leaving only timing + subtitle text.
4. **Suspicious cues**: leave the metadata block and add `[finalizer] {Question:...}` (+ `{Suggestion:...}` if you have a best guess). Don't spend time agonizing: that's what wave 2 is for. If you can finalize with a decent guess but are not sure, finalize it and add an `R:` note in the decisions file: it lands in `Scenes/<S>/REVIEW.md` for the user's audio check.

### Splitting / merging checklist
* Total subtitle characters per line <= ~42, max 2 lines (see the style guide). Split into two cues instead of making a 3-line cue.
* Reading speed: aim <= ~17 chars/sec, tolerate up to ~20 on fast/emotional lines; never below ~1.0 s of display for a cue with more than 1-2 words (if the audio gap is too short, merge with the neighbour instead of flashing it).
* **Split** at a real pause: one of the silences listed in the cue's `[terrain] {Silences}` line (or found in the TERRAIN-MAP). **Where the pieces start and end (user rule, GOPJ-328, 2026-12-14): the subtitle starts with the voice.** Most important: the next piece **starts about 0.1 s before its speech starts** (the end of the silence), never earlier, so it never shows before she says it. Less important: the first piece **ends where its speech ends** (the start of the silence); `finalize_srt.py` adds 0.3 s to it, up to the next start. So the pieces leave the pause empty between them (they don't tile the original range). On a short pause (under ~0.25 s): a single cut point ~0.1 s before the next speech, no gap. Never cut in the middle of a long pause: on a 1 s pause the next subtitle would appear 0.5 s before her voice. Don't cut inside a stretch of sound (`{Silences:none}`) by default. Exception: a **really long** cue with no silence: put a question in the questions file with the cue's **romaji** and the candidate cut point(s) marked `|`, so the user can find the right spot by ear. When a cut at a silence is ambiguous (which words are on which side?), ask the user for what is said in each part, in romaji, before splitting (see AGENTS.md, section 2.2).
* **Cues longer than ~5 s** are not a hard error, but evaluate each one: if a listed silence (>= ~0.3 s) falls between two clauses, split there; if the only candidates are tiny gaps or continuous sound, ask the user (romaji + candidate times in the questions file) or leave it when it is one sentence at a comfortable reading speed. (Silences are only in the metadata of not-yet-finalized cues: decide this *before* finalizing, or use `@!` to redo.)
* **Merge** two cues when they are one sentence/thought from the same speaker, back to back (gap < ~0.4 s), and short enough. **Different speakers**: don't merge into one sentence; but two very short back-to-back lines (gap <= ~0.5 s, total <= ~4 s, each line <= 42 characters including the `- `) may share one cue in the dash format (the conformer of the toolbox is NOT run when finalizing, so I add the `- ` myself). Do not stitch a sentence across another speaker's interjection (the AI process did that; undo it: give each speaker their own cue and finish each sentence in its own cue).
* A cue's start/end should sit on real speech: don't leave a cue showing during long silence/breaths; trim it.
* When two speakers talk in the same cue, use the dash dialogue format from the style guide.

### Rules for the work itself
* **Speaker tags** (`[annotated-timings] {Speaker}`, `[analysis-and-translation-en] {Speaker}`, older `[manual-input] {Talker}`, `Speaker Correction` in the analysis) **are hints for me, not a task for the user**. Use them to pick the voice and the dash dialogues. Put a cue in `REVIEW.md` only when the speaker looks wrong to me **and the translation would differ depending on the speaker**; otherwise just follow the content and the best-supported tag.
* Work in batches (e.g. 20-40 cues per round), saving progress to the working file after each batch, so progress survives a stop. Loop per batch: `python tools/view_cues.py <file> --count 40` (reads the next unfinalized cues) -> write a decisions file in the scratchpad -> `python tools/apply_cues.py <file> <decisions>`. Never use the Edit/Write tools on the `.srt` (they normalize line endings).
* Never leave a half-edited cue: either it's finalized (no metadata) or it's untouched/with a `[finalizer]` question.
* Don't revisit finalized cues, except in wave 3 or if the user asks.

## Wave 2 - Questions to the user

1. Collect every cue that has a `[finalizer] {Question:...}` into the scene's `Scenes/<S>/REVIEW.md` (one section per part), one entry per question, ordered by time:

   ```markdown
   ### 12:34 - cue "..."          <- timestamp in the video (hh:mm:ss) so the user can jump to it
   - What the data says: clip AI heard "...", whole-audio AI "..."; translation currently "..."
   - Why it's suspicious: ...
   - Romaji (when the question is about a cut point or what is said): `...kore wa | doko ni...`   <- `|` = candidate cut
   - What I need: what is said/shown? (e.g. is she saying X or Y? who is speaking? what is on screen?)
   - My best guess: ...
   - **Answer:** (the user fills this)
   ```
   Group questions that need the same check (e.g. "all the cues about the bath scene") and keep them short: the user checks the video, so don't make them read your analysis.
2. Stop and ask the user to answer. Don't continue guessing.
3. When the user answers (in `REVIEW.md` or in chat), apply each answer: fix the transcription/translation, finalize the cue, strip its metadata (including the `[finalizer]` lines).

### Scene name (decided while working on the scene)

Each scene's `REVIEW.md` has a section `## Scene name` with two lines, `Actors: ...` and `Title: ...` (a short, meaningful, recognizable title; the video file name's title when it has one). **Actor names are written in western order: given name first, family name last** (Japanese order is family name first). Check what the actress says about herself: if she introduces herself by her given name (e.g. "I'm Mitsuki"), that is the given name, so `Mitsuki Nagisa` (not `Nagisa Mitsuki`). The video file name may use the other order or a different romanization: the scene name in `REVIEW.md` wins; don't rename files on my own. During the pilot or wave 2, I **suggest** the name there (marked `(suggested)`) and the user confirms or edits it (then drop the marker and tick the checklist item); it is used for the release (`publish_srt.py` file names with a title, and the CHANGES file of "Prepare the batch"). The scripter and paid/free are not part of it (always TODO for the user).

## Wave 3 - Polish and finish

1. Re-read the whole working file from the top, as a viewer would (only the subtitle text), and check that every cue continued by the next one ends with `,` or `...` (STYLE-GUIDE section 5) and that no short same-speaker pair with a small gap should have been merged; fix: inconsistent names/terms/pronouns, repeated filler ("Look." x5), tone drifting, tags that don't match the character, anything unnatural.
2. Run `python tools/lint_srt.py Scenes/<SCENE>/<S>-<P>.WIP.srt --min-severity warn` and fix every finding (or add the false positives to `Scenes/<SCENE>/lint.ignore.txt`). Check: no `------- Metadatas -------` left; no overlapping cues; every cue has valid timing; reading speed outliers (flag/fix); each part ends cleanly.
2b. **Final review by a stronger reviewer (user rule, before `finalize_srt.py`)**: once the lint is clean and every doubt of `REVIEW.md` is resolved, ask the **advisor** (the `advisor` tool, when the session has it; otherwise switch the session to a stronger model, e.g. `/model opus`, as was done on SIVR-108) for a review of the whole scene. The reviewer only sees the conversation (it has no tools: it can't fetch anything itself), so **first print in the conversation, for every final cue, the English subtitle, the Japanese of the debug cues it overlaps and the visual description of the picture**: `python tools/pair_cues.py <base>.WIP.srt --visual-all` (one line `time | English | Japanese` per cue, plus a `VIS:` line, the visual part of the `TranslationAnalysis`), then call the advisor **once** (user decision, BIBIVR-091). Print it in chunks of ~150 lines and check the size in bytes first: the Japanese takes ~3 bytes per character, a 200-line chunk was cut at 30 KB; a cut chunk must be printed again in halves, or the advisor doesn't see it. Why every cue and not a selection (BIBIVR-091: 3 passes compared): the worst errors look fine in the text (`Not just your own.` meant his nipples, `Go ahead.` read as permission to cum while she only meant his thrusts); a deictic filter (`--visual`) or the advisor's own choice of cues misses them by design. `--visual` is only a fallback for a very long scene. The `VIS:` text is an AI reading of the picture, not ground truth: say so in REVIEW.md when a proposal relies on it. Look also at: what a vague `this` / `here` / `these` points to, who does what (her own body or his), the object (lotion vs cum, the chair...), position changes. What to look for: meaning errors vs the Japanese, lines that repeat the same word or structure too often (`came`, `Welcome`, `Not yet`...), callbacks to the scene's premise or rules (`not allowed`, a secret, a running joke), fragments left by a merge/split or by a removed laugh, unnatural word order, denial protocol / `だめ` rendering, consistency with the glossary. Put the proposals in `Scenes/<S>/REVIEW.md` under `Suggested improvements` (one line per proposal: `==>[ ]` cue time, current -> proposed, reason; see "How the user answers in `REVIEW.md`"), **don't apply them on my own**: the user writes `accepted` / `rejected` / their own wording in each, then apply them in the WIP (`@!`) and regenerate the final files.
3. **Do NOT renumber or convert the WIP file** (the user diffs it while you work: renumbering makes the diff unreadable). The numbering and the Windows CRLF line endings are produced at the end by `tools/finalize_srt.py` in the final file.
4. When the user says the subtitles are final ("finalize"): **`finalize_srt.py` and `publish_srt.py` always run together**. Ask for the go first, since the publish changes the user's real folders. `python tools/finalize_srt.py Scenes/<SCENE>/<S>-<P>.WIP.srt` (adds 0.3 s to every end, minimum 1 s, limited by the next start; writes the final plain `<S>-<P>.srt`; the WIP file is kept). Run it once, last.
5. Report a final summary (cues finalized / split / merged / questions resolved) and anything you want the user to double-check.

## Publishing the final files (right after `finalize_srt.py`, in the same go)

Run `python tools/publish_srt.py <SCENE>` (add `--release`, and `--title "..."` if the user wants a short description in the file names, for the release). It updates the `.srt` next to every copy of each video (with `*.srt.BACKUP-<date-time>` files), and lists the files changed. Report that list in `REVIEW.md` terms: counts in chat, details in the tool output. Copies whose duration differs from the part's (excerpts, other cuts) are skipped by the tool and only listed: mention the count, no question (user rule, GOPJ-328); `--include-different` only if the user asks for a given copy.

### Prepare the batch (when the user says so, e.g. "prepare the batch for subtitles")

The batch = the scenes at the root of `Scenes/` (not in `--RELEASED/`), minus the ones the user names as not ready. `<date>` = today, `yyyy-mm-dd`.

0. **Readiness check** (report before changing anything): every part has its final `.srt`, no metadata left in the WIP, the WIP not newer than the final file, `.wipsubtitles.gz` + `.parts-duration.txt` + the `<base>.asig` of every part present, a `## Scene name` section (`Actors:` / `Title:`), and the unchecked `REVIEW.md` items listed per scene. The user decides on the gaps (e.g. "check everything").
1. **Missing `.asig`**: the `<base>.asig` of each part is now kept in the scene folder (copied at Setup); the release takes it from there, so a video copy without an `.asig` beside it is **not a gap** when the scene folder has one (`publish_srt.py` prints `no .asig beside the video: the scene .asig is used`; don't report it, don't ask). The rest of this step is only for the case with no scene `.asig` either (older scenes): `publish_srt.py` prints `NO .asig` for the video copies without one, and `no .asig, signature in the .funscript: not needed` when the `.funscript` next to the video already has an `"audioSignature"` (a scene scripted by the user: no `.asig` needed, user decision, batch 2026-11-18). Just report those in the output; for the real `NO .asig` ones, **ask the user first**. When one is wanted, generate it next to the video with `externalTools/FunscriptToolbox/FunscriptToolbox.exe as.cas "<video>.mp4"` (several files or `*.mp4` accepted; slow, run it in the background), before the release run. The tool skips by itself a video whose `.funscript` already contains the signature ("Skipping because ... already contains").
2. Run `python tools/publish_srt.py <SCENE> --release --release-dir Release/<date>` for each scene of the batch. File names: `<scene>-<part>.srt/.asig` (part tokens `A`, `A-B`, `2`, `R1`, `[D]`), or `<scene>.srt` for a single file with no part token. Report skipped copies as above, and the parts with no video found (no `.asig` for them).
3. Write **one** text file, `Release/<date>/CHANGES-<date>.txt` (the user pastes it in the forum; he drags the `.srt` / `.asig` files himself, so no file lines). It holds:
   * the static post text, copied from `Release/POST-TEXT.txt` (the process link and the "files to synchronize" link, `publish.config.json` `ProcessUrl` / `SyncUrl`);
   * the "new subtitles of the day" list: one bullet per scene, `* [<SCENE> - <actors> - <title>](TODO url), scripted by TODO **\[TODO script\]**.` (western scene: `<Studio> - <actors> - <title>`). The actors and the title come from the `## Scene name` section of the scene's `REVIEW.md`, else from the video file name; otherwise I **suggest** a short meaningful title (marked `(suggested)`). The scripter name and the paid/free type are always left as TODO for the user.
4. Tick the `Release batch` item of each scene's checklist.
5. **Move the released scenes** to `Scenes/--RELEASED/<date>/` (plain move; the user stages it). Only after step 2: `publish_srt.py` looks for the scene at the root of `Scenes/`.
6. Commit of `Scenes/` (and of the root repo if the tools changed): only when the user asks, with the usual process.

## Audio clips for the review items (standing rule, user decision)

**How the user answers in `REVIEW.md` (user rule, DSVR-2048, 2026-12-27).** Every item that waits for the user (open question, ear or visual check, clip row, suggested improvement, cue finalized with a doubt) starts with **`==>[ ]`**: one box, at the start of the line (the user never touches the `==>`: it makes the items easy to find). The user **writes a word** inside the brackets (`accepted`, `rejected`, their own wording, the answer), never a bare tick. **An empty `[ ]` = not answered yet (forgotten or for later), never "rejected"**: ask again, don't assume. So never write "tick to accept" or "untick = keep"; for a choice, put my recommended option first and say "`accepted` = <that option>; or write the other one" (the user answers `accepted` to mean my recommendation). Once applied: `==>[x] <the user's word> ... (applied: ...)`. This replaces the older `Answer:` lines below. The progress checklist at the top of the file keeps plain `- [ ]` / `- [x]` (my own ticks).

**Single channel (user decision): `Scenes/<S>/REVIEW.md` is the ONLY place for questions, doubts and clip tables of a part. Do not repeat them in the chat.** When a part is done, write/update the review.md (sections: *Clips to transcribe* with the numbered table, *Open questions* with an `Answer:` line each, *Cues finalized with a doubt*) and tell the user only: `I created/updated Scenes/<S>/REVIEW.md` + the counts (cues finalized, questions, clips). Questions that used to go to `questions.md` go to the review.md too. The user answers in the file or in chat; tick the items when resolved.

**Before showing the report of a part, always extract the audio clips of every unchecked item of `Scenes/<S>/REVIEW.md` (and of any open question that audio can answer) with `tools/extract_audio.py`. Never ask the user whether to do it.** Then put in the report a numbered table (order, cue time, current text, duration, what to check) so the user can send the clips to the transcriber in that order.
* **Give a small context for each clip in the numbered table (user rule): one or two sentences the user can paste to the transcriber AI along with the clip** (kind of video and setting, who speaks to whom and how, what happens just before and after the clip, from the cue neighbours and the `Gap Summary`), so the transcriber can place the words. Keep it factual and short; don't state my translation as truth, and **don't pass the AI `Gap Summary` / `TranslationAnalysis` on as facts** (it can be wrong and would bias the transcriber): use only what the user confirmed or what is certain (setting, speaker, neighbouring cue texts).
* **Audio only in the clip table (user rule).** The table is pasted to the transcriber AI without the user checking it, so it only asks what the audio can answer (what is said, how many speakers). Questions that need the picture ("what did she do?", "what came out?") go in a separate list for the user ("Visual checks (you)", each with an `Answer:` line). **Before asking one, look at the frames myself** (`tools/extract_frames.py`: a frame per subtitle, plus the gaps where something happens; `--pitch 0` for her face, `--pitch -35` for the body): when they settle it, decide and note `(frames)` in `REVIEW.md`; ask the user only what the frames leave open (motion, something out of the view, an expression that keeps changing).
* `--at HH:MM:SS` takes the cue that *contains* that time: use a time inside the cue (a second after its start), not the review line's rounded time, or the tool picks the previous cue. Check the printed time ranges.
* **Where is the video?** `extract_audio.py` first looks for `<S>-<P>.mp4` next to the `.srt`. If it is not there, it searches, **recursively**, the folders listed in `VideoFolders` of an `extract_audio.config.json` / `extract_audio.private.config.json` (read from the `.srt`'s folder up to the filesystem root, plus the ones at the repo root; the user's real folders are in `extract_audio.private.config.json` at the repo root, which is git-ignored by `*.private.config.json`) for a file with the same name. So don't ask the user for the video path: just run the tool. Ask only if the tool says it found nothing (the user then adds the folder to `VideoFolders`, or you pass `--video`).
* If `<S>-<P>.mp4` is only a `.lnk` shortcut, resolve its target (PowerShell `WScript.Shell` `CreateShortcut(...).TargetPath`) and pass it with `--video`.
* Delete the `.wav` clips once the user has answered.

## Reporting format (end of each wave)

Short and concrete: `Wave 1 of part A: 312 cues finalized (18 split, 9 merged), 41 left with questions. Questions are in HNVR-141/REVIEW.md.` Mention anything that surprised you (a systematically bad stretch, a speaker mix-up) because it may point to an upstream problem in the AI process the user can fix.
