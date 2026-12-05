#!/usr/bin/env python3
"""
create_working_srt.py - create the work-in-progress file <SCENE>-<P>.WIP.srt of a part from its two input files.
(The plain <SCENE>-<P>.srt is the FINAL file, produced at the very end by tools/finalize_srt.py.)

Inputs (never modified):
    <SCENE>-<P>.final-ai-debug.srt                          subtitles + metadata
    <SCENE>-<P>.Worker.<id>.TERRAIN-MAP.srt                 audio: every cue is a piece of SOUND ('A'..'Z' speech, '~' breath);
    (or <SCENE>-<P>.TERRAIN-MAP.srt)                        what is not covered by a cue is SILENCE.   OPTIONAL: without it,
                                                            no silence is assumed anywhere ({Silences:none} on every cue)

Output:
    <SCENE>-<P>.WIP.srt = a copy of the debug file, where each cue's metadata block gets one more line:

        [terrain] {Silences:from 00:23:25.234 to 00:23:26.132; from 00:23:27.001 to 00:23:27.350}

    listing the silences (longer than --min-ms, default 100 ms) that OVERLAP that subtitle, with their real
    start/end (a silence can start before the subtitle or end after it). 'none' when there is no silence
    under the subtitle (continuous sound). They are the places where the subtitle can be cut.
    The silence after the last sound ends at the duration of the part, read from <SCENE>-.parts-duration.txt
    (one line per part: "<part name> <hh:mm:ss.fff>", written by the subtitle generator). Without that file
    (or without the part in it) the end is unknown: it is written 'from <time> to the end'.

    <SCENE>-<P>.audio-signature.txt = the AUDIO SIGNATURE cues of the debug file, byte for byte (toolbox of 2026-12,
    first seen on SAVR-526): after the end of the audio, a run of 1-second cues whose text is one long line,
    '[FunscriptToolboxAudioSignature v2/L4/60, N blocks][1]<base64>' then '[2]<base64>'...'[N]<base64>'. They are
    NOT in the WIP file (no metadata, no lint, no work on them): tools/finalize_srt.py appends them, unchanged, at
    the very end of the final .srt. Only written when the debug file has a signature (overwritten: it is derived
    from the input, never edited).

Everything else in the file is kept byte for byte (BOM, CRLF/LF mix...), only the lines are added.
Exception, the old toolbox layout (2025, source [voice-texts]): the cue text is BEFORE the metadata header; such a cue
is rewritten in the standard layout (header first, the text moved to a [voice-texts] {TranslatedText:...} line).
An existing <SCENE>-<P>.WIP.srt is NEVER overwritten (it holds the work in progress): the part is skipped.

Usage:
    python tools/create_working_srt.py <scene folder>                  every part of the folder
    python tools/create_working_srt.py --debug X.final-ai-debug.srt [--terrain X.TERRAIN-MAP.srt]
        [--min-ms 100]

Only the Python standard library is needed.
"""
import argparse
import os
import re
import sys

TIMING = re.compile(r"^(\d{2}):(\d{2}):(\d{2})[,.](\d{3}) --> (\d{2}):(\d{2}):(\d{2})[,.](\d{3})[ \t]*(\r?\n)", re.MULTILINE)
METADATA_HEADER = "------- Metadatas -------"
DEBUG_SUFFIX = ".final-ai-debug.srt"
PARTS_DURATION_SUFFIX = ".parts-duration.txt"
TERRAIN_NAME = re.compile(r"^(?P<base>.+?)(?:\.Worker\..*?)?\.TERRAIN-MAP\.srt$", re.IGNORECASE)
INFINITY = 10 ** 12


def to_ms(h, m, s, ms):
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(ms)


def fmt(ms):
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return "%02d:%02d:%02d.%03d" % (h, m, s, ms)


def read_text(path):
    # newline='' keeps CR/LF as they are; 'utf-8' (not 'utf-8-sig') keeps the BOM as the first character.
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


SIGNATURE_SUFFIX = ".audio-signature.txt"
# the cue (number line + timing line) whose text starts the audio signature block of the toolbox
SIGNATURE_CUE = re.compile(r"^\d+[ \t]*\r?\n\d{2}:\d{2}:\d{2}[,.]\d{3} --> \d{2}:\d{2}:\d{2}[,.]\d{3}[ \t]*\r?\n"
                           r"\[FunscriptToolboxAudioSignature ", re.MULTILINE)
SIGNATURE_HEAD = re.compile(r"^\[FunscriptToolboxAudioSignature [^\]]*?(\d+) blocks\]\[1\]")


def split_signature(text):
    """(text without the signature cues, signature cues text or None). The signature cues are the LAST cues of the
    file, from the cue starting with '[FunscriptToolboxAudioSignature ...]' to the end; checked: N blocks [1]..[N]."""
    m = SIGNATURE_CUE.search(text)
    if not m:
        return text, None
    sig = text[m.start():]
    check_signature(sig)
    return text[:m.start()], sig


def check_signature(sig):
    """Raises ValueError unless sig = N cues, one text line each: '[Funscript...N blocks][1]...', '[2]...', ... '[N]...'."""
    blocks = [b for b in re.split(r"\r?\n[ \t]*\r?\n", sig) if b.strip()]
    texts = []
    for b in blocks:
        lines = b.splitlines()
        if len(lines) != 3 or not TIMING.match(lines[1] + "\n"):
            raise ValueError("audio signature: unexpected cue (expected number, timing, ONE text line): %r" % b[:80])
        texts.append(lines[2])
    head = SIGNATURE_HEAD.match(texts[0]) if texts else None
    if not head:
        raise ValueError("audio signature: bad header line %r" % (texts[0][:80] if texts else ""))
    n = int(head.group(1))
    if len(texts) != n:
        raise ValueError("audio signature: the header announces %d blocks, %d cues found" % (n, len(texts)))
    for i, t in enumerate(texts[1:], 2):
        if not t.startswith("[%d]" % i):
            raise ValueError("audio signature: block %d does not start with [%d]: %r" % (i, i, t[:20]))
    return n


def terrain_sounds(path):
    """(start_ms, end_ms) of every sound piece of the terrain map, sorted."""
    sounds = [(to_ms(*m.groups()[0:4]), to_ms(*m.groups()[4:8])) for m in TIMING.finditer(read_text(path))]
    sounds.sort()
    return sounds


def parts_durations(folder):
    """{part name: duration in ms} from the *.parts-duration.txt of the folder; None when there is no such file."""
    files = [f for f in os.listdir(folder) if f.endswith(PARTS_DURATION_SUFFIX)]
    if not files:
        return None
    if len(files) > 1:
        raise ValueError("more than one *%s in %s" % (PARTS_DURATION_SUFFIX, folder))
    result = {}
    for line in read_text(os.path.join(folder, files[0])).lstrip("﻿").splitlines():
        m = re.match(r"^\s*(.+?)\s+(\d+):(\d{2}):(\d{2})[.,](\d{3})\s*$", line)
        if m:
            name = m.group(1)
            # 'HNVR-141-A.mp4 00:29:40.970' (the documented format, same as finalize_srt.py): the key is the part name
            if "." in name and name.lower().rsplit(".", 1)[1] in ("mp4", "mkv", "avi", "mov", "m4v", "webm", "wmv"):
                name = name.rsplit(".", 1)[0]
            result[name] = to_ms(*m.groups()[1:5])
        elif line.strip():
            raise ValueError("unexpected line in %s: %r" % (files[0], line))
    return result


def silences(sounds, min_ms, end_ms=None):
    """Silences = what the sounds don't cover, longer than min_ms. The last one ends at end_ms (open ended if None)."""
    result = []
    cursor = 0
    for start, end in sounds:
        # The terrain map shortens each piece by 1 ms, so pieces that touch leave a 1 ms hole: min_ms ignores it.
        if start - cursor > min_ms:
            result.append((cursor, start))
        cursor = max(cursor, end)
    if end_ms is None:
        result.append((cursor, INFINITY))
    elif end_ms - cursor > min_ms:
        result.append((cursor, end_ms))
    return result


def silence_line(cue_start, cue_end, all_silences, newline):
    found = [s for s in all_silences if s[0] < cue_end and s[1] > cue_start]
    if not found:
        text = "none"
    else:
        text = "; ".join(
            "from %s to the end" % fmt(a) if b == INFINITY else "from %s to %s" % (fmt(a), fmt(b))
            for a, b in found)
    return "[terrain] {Silences:%s}%s" % (text, newline)


def build(debug_text, all_silences):
    """Adds the silences line right after the '------- Metadatas -------' line of every cue."""
    out = []
    pos = 0
    count = 0
    for m in TIMING.finditer(debug_text):
        start, end = to_ms(*m.groups()[0:4]), to_ms(*m.groups()[4:8])
        newline = m.group(9)
        after = m.end()
        header_end = after + len(METADATA_HEADER)
        if debug_text.startswith(METADATA_HEADER, after):
            # skip the line ending of the header, insert our line after it
            eol = re.compile(r"\r?\n").match(debug_text, header_end)
            if not eol:
                raise ValueError("unexpected content after the metadata header at %s" % fmt(start))
            insert_at = eol.end()
            out.append(debug_text[pos:insert_at])
            out.append(silence_line(start, end, all_silences, eol.group(0)))
            pos = insert_at
        else:
            blank = re.compile(r"\r?\n[ \t]*\r?\n|\Z").search(debug_text, after)
            insert_at = blank.start()
            body = debug_text[after:insert_at]
            nl = newline
            header = re.compile(r"^" + re.escape(METADATA_HEADER) + r"[ \t]*(\r?\n|\Z)", re.MULTILINE).search(body)
            if header:
                # Old toolbox layout (e.g. SIVR-093, 2025): the cue text comes BEFORE the metadata header and the
                # source is [voice-texts]. Rewrite it in the standard layout (header first) so that every tool sees
                # the cue as not finalized: the text becomes a {TranslatedText:...} line of the same source.
                text = body[:header.start()].rstrip("\r\n")
                meta = body[header.end():].rstrip("\r\n")
                source = re.match(r"\[([\w-]+)\] \{", meta)
                out.append(debug_text[pos:after])
                out.append(METADATA_HEADER + nl + silence_line(start, end, all_silences, nl))
                if text:
                    out.append("[%s] {TranslatedText:%s}" % (source.group(1) if source else "voice-texts", text) + nl)
                out.append(meta)
            else:
                # A cue without a metadata block: add one after the cue text (before the blank line).
                out.append(debug_text[pos:insert_at])
                out.append(nl + METADATA_HEADER + nl + silence_line(start, end, all_silences, "").rstrip("\r\n"))
            pos = insert_at
        count += 1
    out.append(debug_text[pos:])
    return "".join(out), count


def find_pairs(folder):
    """(debug_path, terrain_path or None) for every part of the folder (recursively)."""
    pairs = []
    for root, _dirs, files in os.walk(folder):
        terrains = {}
        for name in files:
            m = TERRAIN_NAME.match(name)
            if m:
                terrains.setdefault(m.group("base"), []).append(os.path.join(root, name))
        for name in sorted(files):
            if name.endswith(DEBUG_SUFFIX):
                base = name[: -len(DEBUG_SUFFIX)]
                candidates = terrains.get(base, [])
                pairs.append((os.path.join(root, name), candidates))
    return pairs


def warn_no_asig(debug_path):
    """The audio signature of the video the timings were made on (<base>.asig) is kept in the scene folder."""
    asig = debug_path[: -len(DEBUG_SUFFIX)] + ".asig"
    if not os.path.isfile(asig):
        print("WARNING: no %s in the scene folder: copy the .asig of this part from the toolbox work folder "
              "(it links the subtitles to the video they were timed on)" % os.path.basename(asig), file=sys.stderr)


def process(debug_path, terrain_path, min_ms):
    name = os.path.basename(debug_path)
    if not name.endswith(DEBUG_SUFFIX):
        print("ERROR: not a *%s file: %s" % (DEBUG_SUFFIX, debug_path), file=sys.stderr)
        return 1
    warn_no_asig(debug_path)
    out_path = os.path.join(os.path.dirname(debug_path), name[: -len(DEBUG_SUFFIX)] + ".WIP.srt")
    try:
        debug_text, signature = split_signature(read_text(debug_path))
    except ValueError as e:
        print("ERROR: %s: %s" % (debug_path, e), file=sys.stderr)
        return 1
    if os.path.exists(out_path):
        print("skipped (the WIP file already exists, not overwritten): " + out_path)
        if signature is not None and not os.path.exists(debug_path[: -len(DEBUG_SUFFIX)] + SIGNATURE_SUFFIX):
            write_signature(debug_path, signature)
        return 0
    if terrain_path is None:
        # The terrain map is OPTIONAL: without it we assume there is no silence anywhere (every cue gets {Silences:none}).
        result, count = build(debug_text, [])
        with open(out_path, "w", encoding="utf-8", newline="") as f:
            f.write(result)
        print("created %s: %d subtitles; NO TERRAIN-MAP found: assuming no silence anywhere (every cue has {Silences:none})" % (out_path, count))
        write_signature(debug_path, signature)
        return 0
    sounds = terrain_sounds(terrain_path)
    if not sounds:
        print("ERROR: no cue found in " + terrain_path, file=sys.stderr)
        return 1
    part = name[: -len(DEBUG_SUFFIX)]
    try:
        durations = parts_durations(os.path.dirname(debug_path) or ".")
    except ValueError as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1
    end_ms = None
    if durations is None:
        print("WARNING: no *%s in the folder: the last silence will be open ended ('to the end')" % PARTS_DURATION_SUFFIX, file=sys.stderr)
    elif part not in durations:
        print("ERROR: part '%s' is not listed in the *%s file" % (part, PARTS_DURATION_SUFFIX), file=sys.stderr)
        return 1
    else:
        end_ms = durations[part]
        if sounds[-1][1] > end_ms + 1000:
            print("ERROR: the terrain map goes past the duration of %s (%s > %s)" % (part, fmt(sounds[-1][1]), fmt(end_ms)), file=sys.stderr)
            return 1
    result, count = build(debug_text, silences(sounds, min_ms, end_ms))
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        f.write(result)
    print("created %s: %d subtitles, silences from %s (> %d ms)" % (out_path, count, os.path.basename(terrain_path), min_ms))
    write_signature(debug_path, signature)
    return 0


def write_signature(debug_path, signature):
    """The audio signature cues go to <base>.audio-signature.txt, byte for byte (finalize_srt.py puts them back)."""
    if signature is None:
        return
    path = debug_path[: -len(DEBUG_SUFFIX)] + SIGNATURE_SUFFIX
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(signature)
    print("  audio signature: %d blocks kept apart in %s (appended back by finalize_srt.py)"
          % (check_signature(signature), os.path.basename(path)))


def main():
    ap = argparse.ArgumentParser(description="Create the working .srt from a .final-ai-debug.srt and a .TERRAIN-MAP.srt.")
    ap.add_argument("folder", nargs="?", help="a scene folder: every part found in it is processed")
    ap.add_argument("--debug", help="the *.final-ai-debug.srt file (single part mode)")
    ap.add_argument("--terrain", help="the *.TERRAIN-MAP.srt file (single part mode; optional: without it, no silence is assumed anywhere)")
    ap.add_argument("--min-ms", type=int, default=100, help="ignore silences of this duration or shorter (default 100)")
    args = ap.parse_args()

    if args.debug or args.terrain:
        if not (args.debug and not args.folder):
            ap.error("use either a folder, or --debug (plus --terrain when there is a terrain map)")
        for p in (args.debug, args.terrain):
            if p is not None and not os.path.isfile(p):
                print("ERROR: not found: " + p, file=sys.stderr)
                return 2
        return process(args.debug, args.terrain, args.min_ms)

    if not args.folder:
        ap.error("give a scene folder, or --debug (and --terrain)")
    if not os.path.isdir(args.folder):
        print("ERROR: not a folder: " + args.folder, file=sys.stderr)
        return 2
    pairs = find_pairs(args.folder)
    if not pairs:
        print("ERROR: no *%s found in %s" % (DEBUG_SUFFIX, args.folder), file=sys.stderr)
        return 2
    errors = 0
    for debug_path, terrains in pairs:
        if len(terrains) > 1:
            # Ambiguous: reported, the part is not processed. (No terrain map at all is allowed: no silence is assumed.)
            print("ERROR: %s: expected at most one TERRAIN-MAP.srt for this part, found %d" % (debug_path, len(terrains)), file=sys.stderr)
            errors += 1
            continue
        errors += process(debug_path, terrains[0] if terrains else None, args.min_ms)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
