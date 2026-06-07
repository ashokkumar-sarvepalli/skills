# YouTube Shorts Generator — Claude Code Skill

Convert any YouTube video or local video file into standalone short-form clips using Claude Code as the AI analysis engine (no separate API key needed).

## Setup

```bash
pip3 install yt-dlp youtube-transcript-api --break-system-packages -q
# ffmpeg required: brew install ffmpeg
```

## Usage

### As a Claude Code slash command

Copy `.claude/commands/shorts.md` into your project's `.claude/commands/` folder, then:

```
/shorts https://www.youtube.com/watch?v=...
/shorts /path/to/local/video.mp4
```

Claude reads the transcript, picks the best 3–6 standalone Q&A segments, writes `segments.json`, and cuts the clips.

### Manual (script-only)

```bash
# Step 1 — fetch video + transcript
python scripts/fetch.py <youtube-url-or-local-path>

# Step 2 — (Claude analyzes transcript.txt and writes segments.json)

# Step 3 — cut clips
python scripts/cut.py scripts/youtube-shorts/output/<video-id>/

# For 9:16 vertical (YouTube Shorts / Instagram Reels):
python scripts/cut.py scripts/youtube-shorts/output/<video-id>/ --vertical
```

## Output

```
output/<video-id>/
├── video.mp4             — source video
├── transcript.txt        — timestamped transcript
├── segments.json         — Claude's chosen segments
├── shorts/               — landscape clips
│   └── 01_clip-title.mp4
└── shorts_vertical/      — 9:16 vertical clips (--vertical)
    └── 01_clip-title.mp4
```

## How it works

- **YouTube**: downloads via `yt-dlp`, transcript via `youtube-transcript-api`
- **Local files**: symlinked (no copy), transcript via OpenAI Whisper (auto-installed)
- **Vertical format**: blurred background fill — source video centered on 1080×1920 canvas
- **Segment selection**: Claude reads the full transcript and picks segments that are independently understandable complete Q&A exchanges
