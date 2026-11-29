---
name: media-image
description: Generate images with Higgsfield (SOUL by default) through the wetwareorg/skills GitHub workflow; the Higgsfield key stays in GitHub secrets.
version: 1.0.0
required_environment_variables:
  - name: GH_TOKEN
    prompt: GitHub token with repo + workflow scope on wetwareorg/skills
    help: Classic PAT; the Higgsfield key itself lives in the wetwareorg org secret HIGGSFIELD_API_KEY
    required_for: dispatching the media workflow
metadata:
  hermes:
    tags: [media, image, higgsfield, wetware]
    category: media
    requires_toolsets: [terminal]
---

# /media-image

## When to Use
Someone asks for a picture, still, poster, portrait, illustration or other image for Wetware.

## Procedure
1. Turn the request into one concrete visual prompt (subject, setting, light, style). Pick an aspect ratio: `1:1` default, `16:9` banner, `9:16` story, also `4:3 3:4 2:3 3:2`.
2. Run (path is this skill's directory):
   `python3 ~/.hermes/skills/media-image/scripts/media.py image "<prompt>" --aspect-ratio 1:1`
   - `--resolution 1080p` for higher quality (default `720p`), `--batch 4` for four variants.
   - Another model: `--endpoint <endpoint id> --args '<json body>'`, using the endpoint and schema from that model's page at https://docs.higgsfield.ai/docs/models/image-generation.md. Never guess an endpoint.
3. It takes ~20-60 s. The script prints the result JSON, then one absolute file path per image. Put those bare paths in your reply so the image is attached, and add the `urls` for sharing (they expire after 7 days).

## Pitfalls
- `status: nsfw` means moderation blocked it; rephrase, don't retry the same prompt.
- `submit rejected (422)`: the body doesn't match the model schema; check the model page.
- `GitHub ... 404` on dispatch: GH_TOKEN lacks access to wetwareorg/skills or the `workflow` scope.
- Each run costs Higgsfield credits; don't loop or resubmit on a slow run. The run URL is printed to stderr.
- If `scripts/media.py` is missing, fetch it: `curl -fsSL https://raw.githubusercontent.com/wetwareorg/skills/main/media-image/scripts/media.py -o /tmp/media.py`.

## Verification
The result JSON has `"status": "completed"` and at least one URL, and the saved file opens as an image.
