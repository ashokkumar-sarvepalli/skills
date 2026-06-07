#!/usr/bin/env python3
"""
Step 3: Cut video into shorts using segments JSON produced by Claude.
Usage: python scripts/youtube-shorts/cut.py <output-dir> [--vertical]

Reads:  <output-dir>/segments.json   (Claude writes this)
        <output-dir>/video.mp4
Writes: <output-dir>/shorts/<n>_<slug>.mp4  for each segment

--vertical  Convert to 9:16 (1080x1920) with blurred background — for YouTube Shorts / Reels
"""
import sys, os, json, re, subprocess

def slugify(title: str) -> str:
    slug = re.sub(r"[^\w\s-]", "", title.lower())
    slug = re.sub(r"[\s_]+", "-", slug).strip("-")
    return slug[:50]

def format_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}"

def cut_segment(video_path: str, start: float, end: float, out_path: str, vertical: bool = False):
    duration = end - start

    if vertical:
        # Blur background fill: scale source to 1080w landscape → blur → place on 1080x1920 canvas
        # then overlay the original scaled to fit width=1080 centered vertically
        vf = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,boxblur=20:20[bg];"
            "[0:v]scale=1080:-2[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2"
        )
        cmd = [
            "ffmpeg", "-y",
            "-ss", format_time(start),
            "-i", video_path,
            "-t", str(duration),
            "-filter_complex", vf,
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            out_path
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-ss", format_time(start),
            "-i", video_path,
            "-t", str(duration),
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            out_path
        ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"   ✗ ffmpeg error: {result.stderr[-300:]}")
        return False
    return True

def main():
    if len(sys.argv) < 2:
        print("Usage: python cut.py <output-dir> [--vertical]")
        sys.exit(1)

    out_dir = sys.argv[1]
    vertical = "--vertical" in sys.argv
    segments_path = os.path.join(out_dir, "segments.json")
    shorts_dir = os.path.join(out_dir, "shorts" if not vertical else "shorts_vertical")

    if not os.path.exists(segments_path):
        print(f"✗ segments.json not found in {out_dir}")
        print("  Claude should have written segments.json — run the /shorts skill first")
        sys.exit(1)

    # Find video file
    video_path = None
    for f in os.listdir(out_dir):
        if f.endswith(".mp4") and f != "video.mp4":
            video_path = os.path.join(out_dir, f)
            break
    if not video_path:
        video_path = os.path.join(out_dir, "video.mp4")
    if not os.path.exists(video_path):
        print(f"✗ No video file found in {out_dir}")
        sys.exit(1)

    with open(segments_path) as f:
        segments = json.load(f)

    os.makedirs(shorts_dir, exist_ok=True)

    fmt = "9:16 vertical (1080x1920)" if vertical else "original aspect ratio"
    print(f"\n✂️  Cutting {len(segments)} shorts from: {video_path}")
    print(f"   Format : {fmt}")
    print(f"   Output : {shorts_dir}\n")

    created = []
    for i, seg in enumerate(segments, 1):
        start = float(seg["start"])
        end = float(seg["end"])
        title = seg.get("title", f"short-{i}")
        hook = seg.get("hook", "")
        duration = end - start

        slug = slugify(title)
        out_path = os.path.join(shorts_dir, f"{i:02d}_{slug}.mp4")

        print(f"  [{i}/{len(segments)}] {title}")
        print(f"          {format_time(start)} → {format_time(end)} ({duration:.0f}s)")
        if hook:
            print(f"          Hook: {hook}")

        ok = cut_segment(video_path, start, end, out_path, vertical=vertical)
        if ok:
            size_mb = os.path.getsize(out_path) / 1024 / 1024
            print(f"          ✓ {out_path} ({size_mb:.1f} MB)\n")
            created.append({"file": out_path, "title": title, "hook": hook})
        else:
            print(f"          ✗ Failed\n")

    print(f"\n🎉 Done! {len(created)}/{len(segments)} shorts created in:")
    print(f"   {shorts_dir}\n")
    for c in created:
        print(f"   • {os.path.basename(c['file'])} — {c['title']}")

if __name__ == "__main__":
    main()
