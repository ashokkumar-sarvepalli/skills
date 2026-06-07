#!/usr/bin/env python3
"""
Step 1: Download YouTube video + transcript, OR prepare a local video file.

Usage:
  python scripts/youtube-shorts/fetch.py <youtube-url> [output-dir]
  python scripts/youtube-shorts/fetch.py <local-video-path> [output-dir]

Output dir defaults to: scripts/youtube-shorts/output/<video-id>/
Creates:
  video.mp4       — downloaded or symlinked video
  transcript.json — [{start, duration, text}] with timestamps
  transcript.txt  — human-readable timestamped transcript
  info.json       — video title, description, duration
"""
import sys, os, json, re, subprocess

def is_url(s: str) -> bool:
    return s.startswith("http://") or s.startswith("https://") or s.startswith("youtu")

def get_video_id(url: str) -> str:
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([a-zA-Z0-9_-]{11})", url)
    if not m:
        raise ValueError(f"Could not extract video ID from: {url}")
    return m.group(1)

def local_video_id(path: str) -> str:
    return re.sub(r"[^\w-]", "_", os.path.splitext(os.path.basename(path))[0])[:40]

# ── YouTube path ──────────────────────────────────────────────────────────────

def download_video(url: str, out_dir: str) -> str:
    print(f"⬇  Downloading video...")
    result = subprocess.run([
        "yt-dlp",
        "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "--merge-output-format", "mp4",
        "-o", os.path.join(out_dir, "video.%(ext)s"),
        "--write-info-json",
        "--no-playlist",
        "--progress",
        url,
    ], text=True)
    if result.returncode != 0:
        raise RuntimeError("yt-dlp failed. Make sure it is installed: pip install yt-dlp")
    for f in os.listdir(out_dir):
        if f.endswith(".mp4"):
            return os.path.join(out_dir, f)
    raise RuntimeError("Video file not found after download")

def get_transcript(video_id: str, out_dir: str) -> list:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError:
        print("  Installing youtube-transcript-api...")
        subprocess.run([sys.executable, "-m", "pip", "install", "youtube-transcript-api", "--break-system-packages", "-q"], check=True)
        from youtube_transcript_api import YouTubeTranscriptApi

    print(f"📝 Fetching transcript for {video_id}...")
    api = YouTubeTranscriptApi()
    transcript_list = api.list(video_id)

    try:
        fetched = transcript_list.find_transcript(["en"]).fetch()
    except Exception:
        fetched = next(iter(transcript_list)).fetch()

    transcript = [
        {"start": s.start, "duration": s.duration, "text": s.text}
        for s in fetched
    ]
    _save_transcript(transcript, out_dir)
    print(f"   ✓ {len(transcript)} transcript entries saved")
    return transcript

def extract_info(out_dir: str) -> dict:
    for f in os.listdir(out_dir):
        if f.endswith(".info.json"):
            with open(os.path.join(out_dir, f)) as fh:
                d = json.load(fh)
            info = {
                "title": d.get("title", ""),
                "duration": d.get("duration", 0),
                "description": (d.get("description", "") or "")[:500],
                "uploader": d.get("uploader", ""),
            }
            with open(os.path.join(out_dir, "info.json"), "w") as fh:
                json.dump(info, fh, indent=2)
            return info
    return {}

# ── Local video path ──────────────────────────────────────────────────────────

def prepare_local_video(src_path: str, out_dir: str) -> str:
    """Symlink (or copy if cross-device) the local video into out_dir as video.mp4."""
    dest = os.path.join(out_dir, "video.mp4")
    if os.path.exists(dest) and os.path.samefile(src_path, dest):
        print(f"   ✓ Video already at: {dest}")
        return dest
    if os.path.exists(dest):
        os.remove(dest)
    try:
        os.symlink(os.path.abspath(src_path), dest)
        print(f"   ✓ Linked: {src_path} → {dest}")
    except OSError:
        import shutil
        print(f"   ✓ Copying {src_path} → {dest} (this may take a moment)...")
        shutil.copy2(src_path, dest)
    return dest

def get_transcript_whisper(video_path: str, out_dir: str) -> list:
    """Generate transcript from local video using openai-whisper."""
    try:
        import whisper
    except ImportError:
        print("  Installing openai-whisper (one-time, may take a minute)...")
        subprocess.run([sys.executable, "-m", "pip", "install", "openai-whisper", "--break-system-packages", "-q"], check=True)
        import whisper

    print(f"🎙  Transcribing with Whisper (base model)...")
    model = whisper.load_model("base")
    result = model.transcribe(video_path, word_timestamps=False)

    transcript = []
    for seg in result["segments"]:
        transcript.append({
            "start": seg["start"],
            "duration": seg["end"] - seg["start"],
            "text": seg["text"].strip(),
        })

    _save_transcript(transcript, out_dir)
    print(f"   ✓ {len(transcript)} transcript segments saved")
    return transcript

def get_duration_ffprobe(video_path: str) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", video_path],
        capture_output=True, text=True,
    )
    if r.returncode == 0:
        d = json.loads(r.stdout)
        return float(d.get("format", {}).get("duration", 0))
    return 0

def make_local_info(video_path: str, out_dir: str) -> dict:
    duration = get_duration_ffprobe(video_path)
    name = os.path.splitext(os.path.basename(video_path))[0]
    info = {"title": name, "duration": int(duration), "description": "", "uploader": "local"}
    with open(os.path.join(out_dir, "info.json"), "w") as fh:
        json.dump(info, fh, indent=2)
    return info

# ── Shared helpers ────────────────────────────────────────────────────────────

def _save_transcript(transcript: list, out_dir: str):
    with open(os.path.join(out_dir, "transcript.json"), "w") as f:
        json.dump(transcript, f, indent=2)
    with open(os.path.join(out_dir, "transcript.txt"), "w") as f:
        for entry in transcript:
            s = entry["start"]
            mins, secs = int(s // 60), int(s % 60)
            f.write(f"[{mins:02d}:{secs:02d}] {entry['text']}\n")

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("Usage: python fetch.py <youtube-url-or-local-path> [output-dir]")
        sys.exit(1)

    source = sys.argv[1]
    script_dir = os.path.dirname(__file__)

    if is_url(source):
        # ── YouTube ──
        video_id = get_video_id(source)
        base_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(script_dir, "output", video_id)
        os.makedirs(base_dir, exist_ok=True)

        print(f"\n🎬 YouTube Shorts Fetcher")
        print(f"   Source   : YouTube")
        print(f"   Video ID : {video_id}")
        print(f"   Output   : {base_dir}\n")

        video_path = download_video(source, base_dir)
        print(f"   ✓ Video  : {video_path}")
        get_transcript(video_id, base_dir)
        info = extract_info(base_dir)

    else:
        # ── Local file ──
        if not os.path.isfile(source):
            print(f"✗ File not found: {source}")
            sys.exit(1)

        video_id = local_video_id(source)
        base_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(script_dir, "output", video_id)
        os.makedirs(base_dir, exist_ok=True)

        print(f"\n🎬 YouTube Shorts Fetcher")
        print(f"   Source   : Local file")
        print(f"   File     : {source}")
        print(f"   Output   : {base_dir}\n")

        video_path = prepare_local_video(source, base_dir)

        # Check if transcript already exists (skip re-transcribing)
        transcript_path = os.path.join(base_dir, "transcript.txt")
        if os.path.exists(transcript_path):
            print(f"   ✓ Transcript already exists, skipping Whisper")
        else:
            get_transcript_whisper(video_path, base_dir)

        info = make_local_info(video_path, base_dir)

    if info.get("title"):
        dur = info.get("duration", 0)
        print(f"   ✓ Title  : {info['title']}")
        print(f"   ✓ Length : {dur//60}m {dur%60}s")

    print(f"\n✅ Ready for analysis. Output dir: {base_dir}")
    print(f"   Next: ask Claude to analyze transcript.txt and generate shorts")
    print(f"   Then: python cut.py {base_dir}")

if __name__ == "__main__":
    main()
