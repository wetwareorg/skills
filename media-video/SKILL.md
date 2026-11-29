---
name: media-video
description: Generate short videos with Higgsfield (Seedance 2.0 by default, text or image to video) through the wetwareorg/skills GitHub workflow; the Higgsfield key stays in GitHub secrets.
version: 1.0.0
required_environment_variables:
  - name: GH_TOKEN
    prompt: GitHub token with repo + workflow scope on wetwareorg/skills
    help: Classic PAT; the Higgsfield key itself lives in the wetwareorg org secret HIGGSFIELD_API_KEY
    required_for: dispatching the media workflow
metadata:
  hermes:
    tags: [media, video, higgsfield, wetware]
    category: media
    requires_toolsets: [terminal]
---

# /media-video

## When to Use
Someone asks for a clip, reel, animation, or wants a still image brought to life.

## Procedure
1. Write one shot description: subject, action, camera move, mood. Keep it to a single shot.
2. Text to video:
   `python3 ~/.hermes/skills/media-video/scripts/media.py video "<prompt>" --duration 5 --aspect-ratio 16:9`
   Image to video (the image must be a public URL, e.g. one from /media-image):
   `python3 ~/.hermes/skills/media-video/scripts/media.py video "<prompt>" --image-url <url> --duration 5`
   - `--duration` 4-15 s (default 5), `--resolution 480p|720p|1080p|4k` (default 720p), `--aspect-ratio 16:9 4:3 1:1 3:4 9:16 21:9`, `--no-audio` to skip generated sound.
   - Another model (Kling, Wan, ...): `--endpoint <endpoint id> --args '<json body>'` from that model's page at https://docs.higgsfield.ai/docs/models/video-generation.md. Never guess an endpoint.
3. It takes ~1-5 min. Tell the user it's rendering, then reply with the bare file path the script prints (so the video is attached) and the URL (expires after 7 days).

## Pitfalls
- Video costs far more credits than images: default to 5 s at 720p unless asked, never batch or resubmit a slow run.
- Discord attachments over the upload limit fail; share the URL instead for long or 1080p+ clips.
- `status: nsfw` means moderation blocked it; rephrase.
- `submit rejected (422)`: the body doesn't match the model schema.
- If `scripts/media.py` is missing, fetch it: `curl -fsSL https://raw.githubusercontent.com/wetwareorg/skills/main/media-video/scripts/media.py -o /tmp/media.py`.

## Verification
The result JSON has `"status": "completed"` and a video URL, and the saved `.mp4` plays.
