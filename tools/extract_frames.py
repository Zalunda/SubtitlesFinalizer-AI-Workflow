#!/usr/bin/env python3
"""
extract_frames.py - save still frames of the scene's video as small .jpg images (ffmpeg), so the assistant can look at
the picture when a question about a subtitle depends on it (her face, a gesture, what she holds), instead of trusting
the AI picture description of the debug file. Audio is never extracted here (see extract_audio.py).

The VR video (side by side, half-equirectangular) is turned into a flat view of one eye with ffmpeg's v360 filter
(user's settings, GOPJ-328): input=he, in_stereo=sbs, output=sg (stereographic), 90 degree field of view.
Default pitch 0 = looking straight ahead (faces); a negative pitch looks down (e.g. -35 for the body).

Usage:
    python tools/extract_frames.py <working.srt> --at 00:08:47 [--at ...] [--frames N] [options]
    python tools/extract_frames.py <working.srt-or-video> --range 00:08:43 00:09:00 [--frames N] [options]
    python tools/extract_frames.py <working.srt-or-video> --time 00:08:50.500 [--time ...] [options]

Selecting the frames:
    --at TIME        the subtitle that contains TIME (or, if none, the first one that starts after it): N frames spread
                     over it. Can be repeated.
    --range S E      N frames spread over a time range (no subtitle needed). Can be repeated.
    --time T         one frame at exactly T. Can be repeated.
    --frames N       frames per subtitle / range (default 2): taken at the middle of N equal slices (N=1: the middle).

Picture options:
    --pitch DEG      up/down angle of the view (default 0 = straight ahead; -35 = looking down at the body)
    --yaw DEG        left/right angle (default 0)
    --fov DEG        field of view (default 90)
    --size PX        width = height of the image (default 1024)
    --input FMT      v360 input projection (default he = half equirectangular, the usual VR180; fisheye: fisheye)
    --filter TEXT    a full ffmpeg -vf filter instead of the v360 one (e.g. "crop=...,scale=...")

Other options (same as extract_audio.py): --video FILE, --out-dir DIR (default: the 'clips' folder next to the .srt,
git-ignored), --ffmpeg PATH. The video is found like extract_audio.py does: <base>.mp4 next to the .srt, else in the
VideoFolders of extract_audio[.private].config.json.

Output file name:  <base>.frame-<time>.jpg   e.g.  GOPJ-328-A.frame-00-08-50.500.jpg   (numbered lines, in time order)

Only the Python standard library and ffmpeg are needed.
"""
import argparse
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_audio import fmt, find_video_in_folders, load_config, parse_time, read_cues  # noqa: E402

V360 = ("v360=input={input}:in_stereo=sbs:pitch={pitch}:yaw={yaw}:v_fov={fov}:h_fov={fov}:d_fov=180"
        ":output=sg:w={size}:h={size}")


def spread(start, end, n):
    """n times inside [start, end): the middle of n equal slices."""
    return [int(start + (i + 0.5) * (end - start) / n) for i in range(n)]


def main():
    ap = argparse.ArgumentParser(description="Save still frames of the video (one eye, flat view) as .jpg (ffmpeg).")
    ap.add_argument("source", help="the working .srt (or a video, with --range / --time)")
    ap.add_argument("--at", action="append", default=[], metavar="TIME")
    ap.add_argument("--range", action="append", default=[], nargs=2, metavar=("START", "END"))
    ap.add_argument("--time", action="append", default=[], metavar="TIME")
    ap.add_argument("--frames", type=int, default=2)
    ap.add_argument("--pitch", type=float, default=0)
    ap.add_argument("--yaw", type=float, default=0)
    ap.add_argument("--fov", type=float, default=90)
    ap.add_argument("--size", type=int, default=1024)
    ap.add_argument("--input", default="he")
    ap.add_argument("--filter")
    ap.add_argument("--video")
    ap.add_argument("--out-dir")
    ap.add_argument("--ffmpeg", default=None)
    args = ap.parse_args()

    if not (args.at or args.range or args.time):
        ap.error("give at least one of --at, --range, --time")
    if args.frames < 1:
        ap.error("--frames must be 1 or more")
    if not os.path.isfile(args.source):
        print("ERROR: not found: " + args.source, file=sys.stderr)
        return 2

    is_srt = args.source.lower().endswith(".srt")
    base_path = os.path.splitext(args.source)[0]
    if base_path.endswith(".WIP"):
        base_path = base_path[: -len(".WIP")]
    video = args.video or (base_path + ".mp4" if is_srt else args.source)
    cfg = load_config(args.source)
    ffmpeg = args.ffmpeg or cfg["Ffmpeg"]
    if not os.path.isfile(video) and not args.video and is_srt:
        scene = os.path.basename(os.path.dirname(os.path.abspath(args.source)))
        pm = re.match(r"^\S*?\d+[ -]([A-Z](?:-[A-Z])?)(?=[ .\[]|$)", os.path.basename(base_path))
        found = find_video_in_folders(cfg["VideoFolders"], os.path.basename(video), scene, pm.group(1) if pm else None)
        if found:
            print("video found through VideoFolders of the config: " + found)
            video = found
    if not os.path.isfile(video):
        print("ERROR: video not found: %s (use --video, or add its folder to VideoFolders in extract_audio.private.config.json)" % video, file=sys.stderr)
        return 2
    base = os.path.basename(base_path)
    out_dir = args.out_dir or os.path.join(os.path.dirname(os.path.abspath(args.source)), "clips")

    times = []
    try:
        for t in args.time:
            times.append(parse_time(t))
        for s, e in args.range:
            times += spread(parse_time(s), parse_time(e), args.frames)
        if args.at:
            if not is_srt:
                print("ERROR: --at needs the .srt as the first argument", file=sys.stderr)
                return 2
            cues = read_cues(args.source)
            for t in args.at:
                ms = parse_time(t)
                c = next((c for c in cues if c["start"] <= ms < c["end"]), None) or next((c for c in cues if c["start"] > ms), None)
                if not c:
                    print("ERROR: no subtitle at or after " + t, file=sys.stderr)
                    return 1
                times += spread(c["start"], c["end"], args.frames)
    except ValueError as e:
        print("ERROR: " + str(e), file=sys.stderr)
        return 2

    vf = args.filter or V360.format(input=args.input, pitch=args.pitch, yaw=args.yaw, fov=args.fov, size=args.size)
    os.makedirs(out_dir, exist_ok=True)
    status = 0
    for n, ms in enumerate(sorted(set(times)), 1):
        out = os.path.join(out_dir, "%s.frame-%s.jpg" % (base, fmt(ms, ".").replace(":", "-")))
        cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", "%.3f" % (ms / 1000.0), "-i", video,
               "-frames:v", "1", "-vf", vf, "-q:v", "3", out]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True)
        except FileNotFoundError:
            print("ERROR: ffmpeg not found (%s). Install it or use --ffmpeg PATH." % ffmpeg, file=sys.stderr)
            return 2
        if r.returncode != 0 or not os.path.isfile(out):
            print("ERROR: ffmpeg failed at %s: %s" % (fmt(ms), r.stderr.strip()), file=sys.stderr)
            status = 1
            continue
        print("%d. %s  (%s)" % (n, out, fmt(ms)))
    return status


if __name__ == "__main__":
    sys.exit(main())
