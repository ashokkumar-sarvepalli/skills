# /shorts — YouTube to Shorts Generator

Convert a YouTube video into meaningful short clips using its transcript.

## Usage
```
/shorts <youtube-url>
/shorts /path/to/local/video.mp4
```

Accepts either a YouTube URL **or** a local video file path (mp4, mov, mkv, etc.).

## What you do (step by step)

### Step 1 — Install dependencies
Run this first if needed:
```bash
pip3 install yt-dlp youtube-transcript-api --break-system-packages -q
```
Also verify ffmpeg is available: `ffmpeg -version`

### Step 2 — Fetch video + transcript
```bash
# YouTube URL:
python scripts/youtube-shorts/fetch.py <url>

# Local file:
python scripts/youtube-shorts/fetch.py /path/to/video.mp4
```

**For local files:** transcript is generated automatically via Whisper (`openai-whisper` installed on first run). The video is symlinked (not copied) into the output dir to save disk space. If transcript.txt already exists in the output dir it is reused — no re-transcribing.

This saves:
- `scripts/youtube-shorts/output/<video-id>/video.mp4`
- `scripts/youtube-shorts/output/<video-id>/transcript.txt`
- `scripts/youtube-shorts/output/<video-id>/transcript.json`
- `scripts/youtube-shorts/output/<video-id>/info.json`

### Step 3 — Read and analyze the transcript
Read `transcript.txt` and `info.json` from the output directory.

Analyze the transcript carefully and identify **5–10 segments** that would make great standalone short-form videos (30–90 seconds each).

**Primary extraction strategy — Q&A segments (preferred):**
Look for moments where a specific question is asked (by host, interviewer, or the speaker setting up their own answer) followed by a complete, self-contained answer. These make the best shorts because they have a natural arc.

How to identify them:
- A direct question: "So how do you...?", "What's the trick for...?", "Why does...?", "Can you explain...?"
- A setup that implies a question: "Let me tell you what most engineers get wrong about X" → then the answer
- A debate or challenge: "Some people say X, but actually..." → the counter-argument and justification
- Start the clip 2–3 seconds BEFORE the question is asked (to include any brief context)
- End the clip 2–3 seconds AFTER the answer concludes (natural breath or topic shift)

**Secondary — punchy standalone statements (fallback when no clear Q&A exists):**
- Concrete tip explained with reasoning ("Do X because Y")
- A story with a clear lesson
- A surprising stat or counterintuitive claim with explanation

**Criteria for any good short — QUALITY OVER QUANTITY:**
- **Independently understandable** — someone who never watched the original video must fully understand it with zero prior context. If it needs context from elsewhere in the video to make sense, skip it.
- Covers exactly one complete idea/tip/answer (not a fragment of one)
- Ends at a natural pause, conclusion, or topic shift — never mid-sentence
- Has a strong hook moment in the first 5 seconds (question posed, bold claim made)
- 30–90 seconds ideal; never cut shorter than 25s
- **Only cut 3–6 clips maximum** — it is better to produce 3 excellent standalone clips than 8 mediocre ones. If unsure whether a segment stands alone, skip it.

**Always include the question before the answer:**
- If a segment is an answer to a question, the clip MUST start before the question is asked (2–3s before the question)
- Never start mid-answer — the viewer must see/hear the setup that triggered the response

**Avoid:**
- Intros/outros ("welcome back to my channel...", "subscribe and like...")
- Transition-only talk ("so now let's move on to...", "as I was saying...")
- Incomplete thoughts — if an answer trails into the next topic, find the natural end before that
- Starting mid-answer without the question context
- Segments that reference "as I mentioned earlier" or "going back to what we said" — those need prior context

### Step 4 — Write segments.json
Write the segments to `scripts/youtube-shorts/output/<video-id>/segments.json`:

```json
[
  {
    "start": 42.5,
    "end": 98.0,
    "title": "Why most people fail system design interviews",
    "hook": "The #1 mistake candidates make in system design"
  },
  {
    "start": 145.0,
    "end": 210.5,
    "title": "The 3-step framework for any coding problem",
    "hook": "Use this before writing a single line of code"
  }
]
```

Fields:
- `start` / `end` — seconds (float, from transcript timestamps)
- `title` — short, punchy clip title for the filename
- `hook` — suggested caption/hook for posting (one sentence)

### Step 5 — Cut the clips
```bash
# Original aspect ratio (landscape):
python scripts/youtube-shorts/cut.py scripts/youtube-shorts/output/<video-id>

# 9:16 vertical (1080×1920) for YouTube Shorts / Instagram Reels:
python scripts/youtube-shorts/cut.py scripts/youtube-shorts/output/<video-id> --vertical
```
Vertical output goes to `shorts_vertical/` subfolder.

### Step 6 — Report
Tell the user:
- How many shorts were created
- Where the files are (`scripts/youtube-shorts/output/<video-id>/shorts/`)
- List each short with its title, duration, and hook
- Any segments that failed

## Notes
- **YouTube**: transcript fetched via youtube-transcript-api. If unavailable, Whisper is used as fallback.
- **Local files**: Whisper (`openai-whisper`) transcribes automatically on first run. Re-runs skip transcription if transcript.txt exists.
- Output directory: `scripts/youtube-shorts/output/<video-id>/` for YouTube, `scripts/youtube-shorts/output/<filename>/` for local files.
- Re-running on the same source reuses already-downloaded/linked video and existing transcript.
