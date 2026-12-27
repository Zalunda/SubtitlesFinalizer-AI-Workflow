# SubtitlesFinalizer - Agent Working Guidelines

This folder is where the user and an AI assistant put the **finishing touch** on subtitle files (`.srt`) that were produced by an automatic AI transcription/translation process (Japanese adult VR videos translated to English). You don't need to know how that process works: everything you need is described in this folder.

The AI output is good but not final. Your job is to be the last editor:

1. **Fix / improve the translation** (natural, punchy, spoken English; fix mishearings and context errors).
2. **Split lines at the right spot** (at real speech pauses, not mid-phrase).
3. **Split or merge subtitles** when it makes sense (readability, reading speed, speaker changes).
4. **Ask the user** when the transcription / analysis is suspicious and only the video can tell.

Read these before working on a scene:
* [WORKFLOW.md](WORKFLOW.md): the exact step-by-step process, the file conventions, the "waves".
* [STYLE-GUIDE.md](STYLE-GUIDE.md): the translation and subtitle style rules (register, splitting, timing, vocabulary).

---

## 1. Folder Layout

```text
SubtitlesFinalizer/
├── AGENTS.md / CLAUDE.md / WORKFLOW.md / STYLE-GUIDE.md
├── tools/                                          helper scripts (see section 6)
├── Release/                                        git-ignored: files prepared by tools/publish_srt.py --release in one folder per batch, Release/<date>/ (<scene>-<part>.srt/.asig + CHANGES-<date>.txt for the forum, which includes the text of Release/POST-TEXT.txt)
└── Scenes/
    ├── --RELEASED/<date>/<SCENE-ID>/              scenes already released, moved there by batch (WORKFLOW.md, "Prepare the batch")
    └── <SCENE-ID>/                                 e.g. Scenes/HNVR-141/
        ├── <SCENE>-<P>.final-ai-debug.srt          INPUT  (read-only, source of truth)
        ├── <SCENE>-<P>.Worker.annotated-timings-proposal.TERRAIN-MAP.srt   INPUT (read-only audio terrain, see 2.2). OPTIONAL: without it, no silence is assumed anywhere
        ├── <SCENE>-<P>.WIP.srt                     WORK IN PROGRESS (the only file you edit), created by tools/create_working_srt.py
        │                                             from the two inputs above
        ├── <SCENE>-<P>.audio-signature.txt         the audio signature cues of the debug file (see 2.1), set apart by create_working_srt.py and
        │                                             appended back unchanged by finalize_srt.py; never edited, committed with the scene
        ├── <SCENE>-<P>.srt                         FINAL file (plain name), produced at the very end by tools/finalize_srt.py from the .WIP.srt
        ├── <SCENE>-<P>.asig                        audio signature of the video the timings were made on (same base name as the .WIP.srt), copied from the toolbox work folder (`E:\FSTB-Finished\<scene>`) at Setup; kept and committed: the small link between the subtitles and their video. create_working_srt.py and publish_srt.py warn when it is missing
        ├── REVIEW.md                               (starts with the `## Progress checklist` of the scene: see WORKFLOW.md, "The scene checklist"; read it first when resuming) THE single channel with the user for the WHOLE scene (all its parts in one file): cues finalized with a doubt (R: notes of apply_cues, tagged with the part letter), clip tables (with a context for the transcriber), open questions with an `Answer:` line, scene-wide notes, a `## Scene name` section (`Actors:` / `Title:`, used for the release). In chat, only say "created/updated REVIEW.md" + counts (see WORKFLOW.md)
        ├── GLOSSARY.md                             Scene glossary + character notes (created after the pilot batch, see WORKFLOW.md)
        └── <SCENE>-<P>.mp4                         Optional video (git-ignored); usually found through VideoFolders instead. I never listen to it; I may look at still frames of it (`tools/extract_frames.py`, section 6)
```
`<P>` is the part letter (`A`, `B`, `C`...): a scene can have several parts, each with its own set of files. Treat each part independently.

---

## 2. The Input Files

### 2.1 `*.final-ai-debug.srt` (subtitles + metadata)
A normal SRT, except each cue has a `------- Metadatas -------` block after the timing line. Each metadata line looks like `[source] {Key:Value}` (values can span several lines until the closing `}`). The same key can appear several times in one cue (e.g. one `[transcription-from-ai] {VoiceText}` line per segment).

**The current format (the default; toolbox of 2026-12)** has three sources. The whole-audio source has **one of two names, both current** (user, JUVR-299): `[transcription-from-google-ai-transcribe]` when the workflow used the Google transcript to improve the timings (e.g. CLVR-100, SAVR-526), `[transcription-from-ai]` otherwise (e.g. JUVR-299). Same role and format; below, `[transcription-from-ai]` stands for both.

| Source / Key | Meaning |
| :--- | :--- |
| `[transcription-from-ai] {VoiceText}` (or `[transcription-from-google-ai-transcribe]`) | The **original** transcription (whole audio, AI), one line per original segment mapped to the cue (0 to 4 lines). **Only a help, not the main text** (user, CLVR-100): when the cue's text is ambiguous in the context of the scene, the original may have a different word that makes more sense. Extra lines are normal: when the user merges timings, the segments of all of them are mapped to the merged cue; the man's `うん。`, a staff line or a neighbour's words can also show up (a segment at a boundary often shows up in both neighbours: translate it once, in the cue whose clip `VoiceText` holds it). Ignore the lines that are not in the cue's text. A line break between two segments = usually a short pause: a natural place to split the cue (still check the `[terrain] {Silences}`). |
| `{Overlap:BleedLeft}` / `{Overlap:BleedRight}` (in `[transcription-from-ai]` and in `[annotated-timings]`) | Written by the transcriber when a segment bleeds into the previous / next subtitle (the second one starts before the first speaker stopped). **Ignore it** (user, JUVR-299): the timings were adjusted afterwards, so it can't be taken at face value. Two voices in one cue show in the clip `VoiceText` as `- ` lines (the analyst heard two people). |
| `[annotated-timings] {...}` (other keys) | The user's annotation: `OngoingContext` (scene premise, tone instructions), `OngoingSpeakers`, `Speaker` (who talks in this cue; `Multiple` = several), `GrabOnScreenText` (empty value: read the text shown on screen for this cue). **These are the user's instructions: always obey them.** `AudioTraining:<name>` / `VisualTraining:<description>` are hints given to the AI to recognize the voices / faces (e.g. `Yuki (on the left, more tanned)`): use them as speaker hints only. |
| `[analysis-and-translation-en] {VoiceText}` | Japanese heard when the AI listened to *just this cue's clip* (with images). Almost always the `[transcription-from-ai]` lines on one line; the usual differences are small (an `あっ` added or dropped, punctuation). `- ` lines = two speakers. |
| `[analysis-and-translation-en] {OnScreenText}` | Text shown on screen (e.g. the POV-man's inner monologue on a black screen), on the cues marked `GrabOnScreenText`. These cues have no `VoiceText`, and their `Speaker` is meaningless (the default speaker). |
| `[analysis-and-translation-en] {TranslatedText}` | The English translation = the cue text in the final subtitle. |
| `[analysis-and-translation-en] {TranslationAnalysis}` | AI description of the clip: `Vector:` (who she talks to / pronoun rule), `State:` (mood + Tier 1-3 arousal), `Cadence:` (number of spoken parts), then a visual/vocal analysis. May start with `Gap Summary:` (what happened since the previous clip). |
| `[analysis-and-translation-en] {Speaker}` | Speaker, rarely (multi-speaker scenes). |

**Any metadata whose key starts with `Ongoing` (`OngoingContext`, `OngoingSpeakers`...) applies to EVERY following cue** until a later cue overrides it with a new metadata of the same name. It is usually written only once, on the first cue that needs it. **All the parts (A, B, C...) of a scene folder are ONE long scene as far as metadata is concerned**: an `Ongoing*` set in part A still applies in parts B and C (confirmed by the user), until overridden. (Other rules, like "treat each part independently" for the working files, still hold.)

**Audio signature cues (toolbox of 2026-12, first seen on SAVR-526; user rule: keep them as-is in the final subtitle).** After the end of the audio (about 10 s after the video end), the debug file ends with a run of 1-second cues with no metadata, one long text line each: `[FunscriptToolboxAudioSignature v2/L4/60, N blocks][1]<base64>`, then `[2]<base64>` ... `[N]<base64>` (an audio signature like the `.asig`, at 60 samples per second instead of 120 to keep it smaller). They are not subtitles: `create_working_srt.py` keeps them out of the WIP, in `<base>.audio-signature.txt` (byte for byte), and `finalize_srt.py` appends them unchanged at the very end of the final `.srt`, after the credits (same timings and text; only the cue numbers follow the new numbering: the toolbox does not use them, user). Never edit, move or translate them.

**How the files are produced (why the signals can disagree):**
1. The **whole audio file** is transcribed (AI): the segments of `[transcription-from-ai]`.
2. Annotation (`[annotated-timings]`): the subtitle timings are set (an automated proposal, reviewed by the user: timings changed, subtitles merged or split), each cue gets its speaker and the scene context.
3. `[analysis-and-translation-en]` receives only the **audio clip of each subtitle as it is after those changes** (+ images) and transcribes/translates it.
   * A timing can be off, so the clip can **miss words** (cut off at the start/end) or contain **the neighbour's words**: look at the neighbours' text when a sentence looks cut.
   * Whole-audio lines that are not in the cue's text (merged timings, the other voice's short answer, a neighbour's words, the text of a timing the user deleted in the review) are **ignored**: no clip, no question (user, CLVR-100). **This includes the moans and climax lines** (`イク`, `イッちゃう`, `気持ちいい`, `ああ`, `もっと`...) found only in the whole-audio lines, with no subtitle anywhere near: the user removed those timings, or merged them into the previous or next subtitle, **on purpose**. Don't list them, don't report them as an upstream problem and don't ask about them (user, CLVR-100 and again SAVR-526).
   * **The opposite case needs a clip (user rule, CLVR-100):** a cue with no Japanese (no `[transcription-from-ai]` line) can be a timing the user added by ear (he doesn't speak Japanese, so he can't type the text). If the clip `VoiceText` is empty too (the analyst heard nothing), extract its audio for the transcriber (the two-step rule of section 3).
   * All of these are AI guesses; the real arbiter is the user's ears (`REVIEW.md`).

How to read the signals:
* **The main transcription is `[analysis-and-translation-en] {VoiceText}`** (user, CLVR-100): translate from it. The whole-audio lines (`[transcription-from-ai]`) are only consulted when that text is ambiguous or doesn't fit the context (a word that makes no sense): the original may have a better word. A real conflict in meaning that the context can't settle = a suspicious transcription: ask the user.
* A `TranslationAnalysis` is the AI's *interpretation*, not ground truth. When the AI mishears a word, its analysis usually invents a story that justifies the mishearing. Never treat it as proof the translation is right.
* The cue text in the debug file is **not shown** in the metadata block; the translation is in `{TranslatedText}`.

**Older formats (scenes made before; read them with this mapping):**
* **CLVR-100 only:** an `[annotated-timings] {VoiceTextReviewed}` (AI text, not reviewed by the user, misleading): ignore it; the field is not produced any more.
* **2026-11-29 to 2026-12 (e.g. GOPJ-328, IPVR-399):** same source names, but **no whole-audio lines**: the `[analysis-and-translation-en] {VoiceText}` is the only Japanese, so there is no disagreement signal (suspicious transcriptions are spotted from the context only).
* **Before 2026-11-29:** `[singlevad-ai-refined]` = `[analysis-and-translation-en]` (per-clip VoiceText / TranslatedText / TranslationAnalysis / Speaker); `[manual-input]` = `[annotated-timings]` (the user's input, obey it; it could hold a manual `VoiceText`, or a `Talker`); `[full-ai] {VoiceText}` = the whole-audio pass (the role of the `[transcription-from-ai]` lines now), **one line per cue**, which often **repeats the previous or next subtitle's text** (the whole-file pass lined up differently): then follow `[singlevad-ai-refined]`. `[full-ai]` vs `[singlevad-ai-refined]` disagreeing = suspicious.
* **2025 toolbox (e.g. SIVR-093):** one source `[voice-texts]` (`VoiceText` + an occasional `TranslationAnalysis-Audio` on the delivery; no whole-audio pass, no visual analysis), and the English is the cue text, written *before* the metadata header; `create_working_srt.py` rewrites those cues in the standard layout (the text becomes a `[voice-texts] {TranslatedText:...}` line) and the tools read `[voice-texts]` as `[singlevad-ai-refined]`.
* TERRAIN-MAP name: `<S>-<P>.Worker.annotated-timings-proposal.TERRAIN-MAP.srt` now, `<S>-<P>.Worker.manual-input-preparer.TERRAIN-MAP.srt` before 2026-11-29 (same format).
* `view_cues.py` / `pair_cues.py` read the old names too.

### 2.2 `*.TERRAIN-MAP.srt` and the `[terrain] {Silences}` line (audio: where speech is possible)
The audio of the scene was analyzed. The result is `<S>-<P>.Worker.annotated-timings-proposal.TERRAIN-MAP.srt`: every cue is a *piece of sound* (`A`..`Z` cycling letters = **voiced speech**, `~` = **breath / rustle / unvoiced sound**); the gaps between cues are **silence** (no sound above the noise level).

You normally **don't read that file**. `tools/create_working_srt.py` already merged it into the working file: every cue's metadata block has a line

```
[terrain] {Silences:from 00:23:25.234 to 00:23:26.132; from 00:23:27.001 to 00:23:27.350}
```
listing the silences (longer than 100 ms) that **overlap that subtitle**, with their real start and end (a silence can begin before the subtitle or end after it; times are `HH:MM:SS.mmm`). `{Silences:none}` means continuous sound under the subtitle: **don't split it inside**. A silence listed as `from <time> to the end` is after the last sound of the audio.

Use it to decide **where a subtitle can be cut or timed**: a split between two sentences should land in a listed silence; a cue should not extend across a long silence unless the speaker is really still talking; a cue that sits almost entirely inside a silence has no sound under it (trim it). Breaths (`~`) count as sound, so a breath is not listed as silence; open the TERRAIN-MAP.srt only if you need to tell speech from breath around a given time.

**Cutting inside continuous sound (`{Silences:none}`) is allowed only for a really long cue** (too long to read in one go). I can't hear the audio, so I need the user's ears to find the spot:
* Give the user the **romaji** (romanized Japanese, so they can sound it out and match it to what they hear) of the cue's `VoiceText`, with the timestamp, in the questions file (or in chat). Mark the candidate cut point(s) I'm considering with `|`.
* The user listens, picks the spot, and tells me the time of the cut (or confirms mine). I then split there.

**Cutting at a listed silence** is normally my own call, but when the two halves are ambiguous (the VoiceTexts disagree, or I'm not sure which words belong to which side of the pause), ask the user what is said **in each part, in romaji**, before splitting.
The format is deliberately simple and can be improved. If you need other info (levels, voicing...), say so and propose it.

---

## 3. Golden Rules

* **NEVER modify `*.final-ai-debug.srt` or `*.TERRAIN-MAP.srt`.** They are inputs; the user regenerates them.
* **The working file is `<SCENE>-<P>.WIP.srt`** (the plain `<SCENE>-<P>.srt` is the final file, generated from it at the end; never edit it by hand). At the start of a part, create it with `python tools/create_working_srt.py Scenes/<SCENE>` (a copy of the debug file + the `[terrain] {Silences}` line of each cue; don't copy the debug file by hand). **If `<SCENE>-<P>.WIP.srt` already exists, do not overwrite it** (the tool refuses too): continue from it.
* **File formatting:** keep the UTF-8 **BOM**. The files mix CRLF/LF; the user said that is not important while working (the tools keep whatever is there), **but the final file must be Windows CRLF**: `tools/finalize_srt.py` produces it (CRLF + numbering); **the WIP file is never converted or renumbered** (the user diffs it while you work). Don't write other scripts that reformat/re-encode files. **Never use the Edit/Write tools on a `.srt`**: the Edit tool silently rewrites the whole file with a single line ending (verified: it turned the mixed CRLF/LF working file into all-CRLF). Read cues with `tools/view_cues.py` and write decisions with `tools/apply_cues.py` (both below), which only touch the cues they name.
* **Cue numbers do not matter while working.** When you split or merge cues, don't renumber by hand (no wasted tokens): **never renumber the WIP file** (the user diffs it: renumbering ruins the diff); the final file is renumbered by `tools/finalize_srt.py`. Do keep the timing lines valid (`HH:MM:SS,mmm --> HH:MM:SS,mmm`).
* **Never delete a subtitle without the user's own confirmation, in two steps (user rule, NHVR-070).** An empty or "no speech" VoiceText is not proof: the AI may have missed words, and I can't hear the audio. (1) Keep the cue (with a `[finalizer] {Question:...}`) and **only put its clip in the transcriber table** (`extract_audio.py`, include the neighbouring line of the same voice when there is one); **don't ask the user anything yet**. (2) When the transcriber's answer comes back: if it heard words, use them. If it heard nothing (or only an unintelligible murmur), **the transcriber's "nothing" is NOT a confirmation**: list the cue under `Ear checks (you)` in `REVIEW.md` and ask the user to listen. Only after the user confirms that there is no speech do I delete it (`D:` in apply_cues). Same for trimming a cue down to almost nothing.
* **Never invent content.** Only translate what was said. If the meaning is unclear, don't guess silently: flag it (see Workflow wave 2).
* **No silent defaults for missing information.** If a scene has no `OngoingContext` or an unknown speaker, say so and ask; don't assume. **Exception (user decision): the TERRAIN-MAP is optional.** Without it, every cue gets `{Silences:none}` (no silence anywhere) and the tool says so; then no split is possible by the terrain, and any split of a cue goes through the romaji / user-confirmation procedure of 2.2.
* **Obey `[annotated-timings]` metadata** (old name `[manual-input]`; `OngoingContext`, `Speaker` etc.; not `Overlap`, see 2.1): it carries the user's creative direction for this scene (e.g. "more about teasing the POV-man").
* **Adult content:** the material is explicit adult video. Translate it faithfully and uncensored, in the tone of the scene; don't sanitize or moralize.
* **Git (two repositories):** the root folder (tools, `.md`, configs: public) and `Scenes/` (the working files: private, its own `git init`, ignored by the root repo through `/Scenes/`) are **two separate git repos**. **NEVER run `git add`** (the user inspects and stages changes manually), and **never commit or push on my own**. Commit only when the user asks ("commit what I staged"), always with this process:
  1. `git status` + `git diff --cached --stat` in the repo(s) concerned (root and/or `Scenes/`: run each command inside its own folder); commit **only what is staged**; if something is unstaged or nothing is staged, say so and don't stage it for the user. **For every scene folder in the staged files of `Scenes/`, check that its `<clean name>.wipsubtitles.gz` is there** (or one `<clean name>-<P>.wipsubtitles.gz` per part) (staged or already tracked); if one is missing, say so before the commit.
  2. **Show the user a preview of the commit message first** (short subject line + a few bullets of what changed, in the style of the existing `git log`) and **wait for the go** before committing.
  3. Commit with that message (end it with the attribution footer required by the session, when there is one), then show `git log --oneline -1`. Never `--amend`, `--no-verify` or force options unless the user asks.
  4. **Push only when the user explicitly asks**, and name the repo and its visibility (root = public, `Scenes/` = private) before pushing. Pushing publishes the content. Before a push of the public repo, check that no scene file is tracked (`git ls-files | findstr Scenes` must print nothing) and that no `*.private.config.json` is.
  `.mp4`/audio files and `*.private.config.json` are git-ignored (see the `.gitignore` files).
* **Report faithfully**: if you only finished part of a wave, or a step was skipped, say so.

---

## 4. Finalized vs. Not-Yet-Finalized Cues (the state of the working file)

The working file mixes both kinds of cues, and **the presence of the metadata block IS the state**:

* **Not finalized** = the cue still has its `------- Metadatas -------` block. (Initially, all of them.)
* **Finalized** = the metadata block has been **removed** and the cue contains only the final subtitle text (1-2 lines). Once you're sure about a translation, strip the metadata: that cue is done and must not be touched again unless the user asks.
* **Question pending** = the metadata block is kept and you add a line `[finalizer] {Question:<short question for the user>}` (and optionally `[finalizer] {Suggestion:<your best-guess translation>}`). When the user answers, resolve the cue and strip the metadata.

Splitting/merging:
* **Split** a cue = make 2+ cues inside the original range, cut at a silence listed in the cue's `[terrain] {Silences}`: each piece **starts ~0.1 s before its speech** (the most important point: a subtitle never appears before the voice) and ends where its speech ends, the pause between them stays empty (user rule, GOPJ-328; WORKFLOW.md, "Splitting / merging checklist"). Finalized pieces get no metadata; if a piece is still uncertain, copy only the relevant metadata to it.
* **Merge** cues = one cue spanning the combined range. Merge same-speaker, back-to-back (small gap) cues into one sentence. Different speakers may only be put in one cue as a **dash dialogue** (`- ...` / `- ...`, STYLE-GUIDE section 6) when both lines are short and back to back; **the user does not run the toolbox conformer while finalizing with the assistant, so the assistant adds the dashes itself**. Never stitch one speaker's sentence across another speaker's interjection.
* Keep a split/merged cue's text within the style guide's limits (line length, reading speed).

---

## 5. Working Mode: Waves

Work in **waves** (details in [WORKFLOW.md](WORKFLOW.md)):
1. **Wave 1: the easy ones.** Go through the whole part and finalize every cue you are confident about (translation, split points, merges). Leave anything suspicious untouched (with a `[finalizer] {Question:...}` line).
2. **Wave 2: questions.** Write the questions in the scene's `REVIEW.md` (timestamp, what you see in the data, what you need to know). The user checks the video and answers; you apply the answers.
3. **Wave 3: polish.** Final pass over the whole file (consistency, reading speed, cue overlaps, check no metadata is left), the numbering and the CRLF conversion are done by `tools/finalize_srt.py` (never renumber the WIP file: the user diffs it).

Keep the user informed in short plain updates. At the end of each wave, report: how many cues were finalized, how many remain, and the list of open questions.

---

## 6. Tools

* **`tools/create_working_srt.py`** (Python 3, standard library only): creates the work-in-progress `<S>-<P>.WIP.srt` from `<S>-<P>.final-ai-debug.srt` + `<S>-<P>.Worker.*.TERRAIN-MAP.srt`.
  * `python tools/create_working_srt.py Scenes/<SCENE>` processes every part of the folder; or `--debug <file> --terrain <file>` for a single part; `--min-ms 100` is the minimum silence length.
  * The output is the debug file, byte for byte (BOM, line endings), plus one `[terrain] {Silences:...}` line in each cue's metadata block (see 2.2).
  * It **never overwrites** an existing working file (it prints "skipped"), and reports an error when a part has SEVERAL TERRAIN-MAP files. It warns when the part's `<base>.asig` is not in the scene folder. **A missing TERRAIN-MAP is allowed**: the WIP is created with `{Silences:none}` on every cue (assume no silence anywhere) and a note is printed.
  * The **audio signature cues** of the debug file (section 2.1) are not copied into the WIP: they are written to `<base>.audio-signature.txt` (byte for byte, checked: `N blocks`, `[1]`..`[N]`; also written when the WIP already exists and that file is missing).
  * Inputs are never modified.

* **`tools/renumber_srt.py`** (Python 3, standard library only): renumbers the cues of one or more `.srt` files 1..N in file order, in place.
  * `python tools/renumber_srt.py <file.srt> [...]`; `--dry-run` only reports.
  * Only the number lines change (BOM, CRLF/LF mix, timings, text, metadata untouched). Refuses to write if a cue has no number line. Also reports overlapping / out-of-order cues.

* **`tools/view_cues.py <working.srt> [--from <cue# | HH:MM:SS>] [--count N] [--brief] [--all] [--old] [--oneline]`** (`--old` shows the overlapping cues of `<base>.OLD.srt`, an earlier hand-reviewed version, as a source of good phrasings only; `--oneline` = one compact line per cue with the exact start time, speaker, Japanese, translation and OLD, to work through a part quickly)**: read-only compact view of the not-yet-finalized cues: timing + cps, Japanese (both VoiceTexts, `DIFF!` when they differ), current translation, the full `TranslationAnalysis` (the visual paragraph is omitted with `--brief`), silences, manual-input and other metadata. Use it instead of reading the raw file. The analysis is a hint, never proof.
* **`tools/apply_cues.py <working.srt> <decisions.txt> [--dry-run]`**: writes my decisions into the working file: finalize (`@<start>` + text), split (timing lines inside the block), merge (`@<start1>+<start2>`), or question (`Q:` / `S:` lines, metadata kept), or redo an already finalized cue (`@!<start>`), or insert a cue where none exists (`@^<start>` + one timing line + text, for a voice that has no cue). A block with only `D:` **deletes** the cue (no speech: breath, noise, empty VoiceText). Any finalize/split/merge block can carry `R: <doubt>` lines: the cue is finalized as usual and a line `==>[ ] <part> HH:MM:SS | text | doubt` is appended to `REVIEW.md` (the single review file of the scene folder, shared by all its parts), the list of cues the user should re-check by ear (or with `extract_audio.py` + a second transcription). Use it instead of keeping doubts only in chat. Format at the top of the script. All-or-nothing validation; keeps BOM and line endings; warns on lines > 42 chars, > 2 lines, > 20 cps. Put the decisions file in the session scratchpad, not in the repo.

* **`tools/extract_audio.py <working.srt> --at HH:MM:SS [--at ...] [--cue N] [--range S E] [--pad-ms N]`**: cuts the audio of subtitles (or of a time range) out of the scene's `.mp4` with ffmpeg into 16 kHz mono `.wav` files in a `clips/` folder next to the `.srt` (git-ignored), named `<base>.<start>_<end>.wav`. The user gives those clips to the transcriber to redo a transcription. The assistant never listens to the audio: the tool only hands the video to ffmpeg (for the picture, see `extract_frames.py` below). **Standing rule: before reporting a part, extract the clips of all unchecked `REVIEW.md` items yourself, without asking (see WORKFLOW.md, "Audio clips for the review items").** Offer it when a cue stays doubtful after the romaji questions (or when the transcription itself looks wrong); **extracting clips preemptively is always an option**: extract the doubtful clips and tell the user to run them through the transcriber. **The transcriber AI does not see the file names**, so the match between a transcription and a clip is fuzzy: send the clips in a known order and give the user a numbered table (order, cue time, current text, **duration**); the durations help to match the answers back to the cues. Ask the user to answer in the same order.

* **`tools/extract_frames.py <working.srt> --at HH:MM:SS [--at ...] [--range S E] [--time T] [--frames N] [--pitch DEG]`** (user decision, GOPJ-328, 2026-12-14): saves still frames of the video as 1024 px `.jpg` in the `clips/` folder (git-ignored), named `<base>.frame-<time>.jpg`, which I then look at. The VR picture (side by side, half-equirectangular) is flattened to one eye with ffmpeg's `v360` filter (`input=he:in_stereo=sbs ... output=sg`, 90 degree view; the user's settings). `--at` = N frames spread over the subtitle (default 2), `--range` = N frames over a time range, `--time` = one frame at that time. `--pitch 0` (default) looks straight ahead, for faces; `--pitch -35` looks down at the body. Same video search as `extract_audio.py`. **Use it for questions about the picture** (her expression, a gesture, what she holds, who does what), instead of trusting the AI `TranslationAnalysis` (on GOPJ-328 it said "pouting" where she was serious, then thinking). A frame is a still: take one per subtitle plus the gaps where something happens, and keep it to a few frames per question (each image is costly in context, so don't use it to review a whole scene). It is still my reading of a picture: say so in `REVIEW.md` when a decision relies on it. Delete the frames once the question is settled.

* **`tools/finalize_srt.py <base>.WIP.srt [--config FILE] [--no-inject] [--out FILE] [--extend-ms N] [--min-ms N] [--gap-ms N]`**: the very last step, **run when the subtitles are final, always immediately followed by `publish_srt.py`** (user rule: "finalize" = both, on the user's go) (it also does the CRLF conversion and the numbering). Writes the **plain `<base>.srt`** (the final file) from the `.WIP.srt`, which is never modified (so a second run can't add the time twice). It adds 300 ms to every end, makes every subtitle at least 1 s long, never past the next subtitle's start (starts untouched), **injects the credit subtitles listed in the config**, **appends the audio signature cues of `<base>.audio-signature.txt` unchanged at the very end** (no +300 ms, after the credits; checked against the `.final-ai-debug.srt` and again in the written file; a debug file with a signature but no `.audio-signature.txt`, or a WIP that contains the signature, is an error: nothing written), and renumbers. Refuses a file that still has metadata. Prints a report (extended / limited by the next cue / still < 1 s).
  * **Config**: `finalize.config.json` at the repo root (or one next to the `.WIP.srt` to override it), same shape as the FunscriptToolbox output rule: `MinimumSubtitleDuration`, `ExpandSubtileDuration`, `SubtitlesToInject` (`Origin` Start/End, `InjectInAllFiles`, `OffsetTime`, `Duration`, `Lines`; `{date}` in a line = the date of the run, `yyyy-mm-dd`). The assistant reads it when creating the final file: to change the credits or the timing rules, edit that file, not the tool.
  * **Injected subtitles never overlap the dialogue**: they are added after the timing pass and *crunched* (shortened) to fit; with no room at all they are still injected, **with duration 0** (the credits are mostly a marker in the text file, so their reading speed is not checked). A warning lists each crunch. `Origin: Start` = starts at `OffsetTime` and is cut at the first dialogue (credits 0-10 s + first dialogue at 3.07 s -> 0-3.07 s); a negative `OffsetTime` = before the start of the video (clamped to 0, SRT has no negative time). `Origin: End` = **starts `OffsetTime` before the end of the video** and lasts `Duration` (`OffsetTime` = `Duration` -> ends exactly at the video end); a **negative `OffsetTime` puts it after the end of the scene**; its start moves later if a dialogue subtitle is still showing.
  * `InjectInAllFiles: true` = in every part; `false` = first part only for `Start`, last part only for `End` (parts = the sibling `.WIP.srt` files of the folder, part token `A`, `D`, `R1`, `2`...).
  * **`<clean name>.parts-duration.txt`** (in the scene folder, extracted by me from the scene's `.wipsubtitles` file, `TimelineMap.Segments`, see WORKFLOW.md Setup): one line per part, e.g. `HNVR-141-A.mp4 00:29:40.970`. Needed for any `Origin: End` injection: if it is missing (or has no line for the part), the tool stops with an error instead of guessing.

* **`tools/lint_srt.py <file.WIP.srt> [...] [--min-severity warn] [--rule ID] [--summary] [--strict]`**: read-only style check of the finalized cues, driven by **`lint.config.json`** (repo root; the user can read and edit it: regex `rules` with severity/message/enabled, numeric `limits` for line length, lines, cps, orphan last word). Known false positives go in `<scene folder>/lint.ignore.txt` (`<rule-id> <HH:MM:SS>`). Run it before finalizing and fix or justify every `warn`/`error`; when a style rule is added to STYLE-GUIDE.md, add its pattern to `lint.config.json` too. `lint.config.json` also has `repeats` (a word used N times in the last M cues: `cum`, `boobs`, `cock`), reported as `info`.

* **`tools/pair_cues.py <base>.WIP.srt [--debug FILE] [--from HH:MM:SS] [--to HH:MM:SS] [--cue-numbers] [--visual | --visual-all] [--visual-chars N]`**: read-only. `--visual-all` adds a `VIS:` line (visual part of the `TranslationAnalysis`) under every cue: it is the evidence for the single advisor call of WORKFLOW.md wave 3 step 2b; `--visual` only under the cues whose Japanese points at something or that are 3 words or fewer (fallback for a very long scene). Prints, for every finalized subtitle, `time | English | Japanese` where the Japanese is the VoiceText (or OnScreenText) of the debug cues it overlaps (priority: `[manual-input]`, `[singlevad-ai-refined]`, `[full-ai]`). Cues that still have metadata and the injected credits of a final `.srt` are skipped. It is the evidence to print in the conversation before asking the **advisor** (or a stronger model) for the final review of a scene (WORKFLOW.md, wave 3, step 2b).

* **`tools/publish_srt.py <SCENE> [--dry-run] [--release] [--release-dir DIR] [--no-asig] [--title "..."] [--include-different]`**: the step after `finalize_srt.py`; **I run it, the user never does** (he asks me). It copies each final `.srt` next to **every copy** of the video found in the `VideoFolders` of `extract_audio[.private].config.json` (searched in order, recursively; a `*.FAST.mp4` low-quality proxy is never treated as a copy), after saving the old `.srt` as `<name>.srt.BACKUP-<date-time>` (never deleted; the user cleans them up by searching for `BACKUP`). It does it by default (no preview) and prints the list of files changed. **A copy gets the subtitles only when its duration (ffprobe) is the duration of the part** (within 0.5 s; the part's duration comes from `<clean name>.parts-duration.txt`, else from the first copy found), whatever its size or folder: a re-encode, an upscale or a color-graded copy is updated; **an excerpt ("part of a part") or another cut is not touched** and only listed in the output (user rule, GOPJ-328, 2026-12-14: no question to the user; `--include-different` forces it anyway). If ffprobe can't read a duration, that copy falls back to the old rule (same size in bytes as the first copy). It warns for each part with no `<base>.asig` in the scene folder (then I copy it from the toolbox work folder). `--release` also fills the git-ignored `Release/` folder (`<scene>-<part>.srt/.asig`, the `.asig` from the first copy, else the one of the scene folder, or `<scene>-<part> - <title>` with `--title` / `Scenes/<S>/RELEASE.json`); the forum text is made by me on request (WORKFLOW.md, "Prepare the batch"). Settings: `publish.config.json` (+ `publish.private.config.json`, git-ignored).

### Improving the tooling (the user is open to it)

The user said the terrain formats can change and that you may need more helper scripts. If a repetitive or error-prone step keeps coming up (e.g. "show me the terrain and subtitles around 12:34", "list cues with reading speed over 20 cps", "renumber the SRT", "list cues where the two VoiceTexts differ"):
* **Propose it to the user first** (what it does, what input it needs). Don't silently add large tooling.
* Put helper scripts in a `tools/` folder here, read-only with respect to inputs, and document them in `WORKFLOW.md`.
* If the change would be in the process that *generates* the input files (e.g. a different TERRAIN-MAP format), you can't do it from here: describe the change you'd like to the user.
