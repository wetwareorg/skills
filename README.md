# skills

The skillsets of Wetware: [Hermes](https://hermes-agent.nousresearch.com) skills, one directory per `/slash-command`.

## Media (`/media-*`)

Generative media on [Higgsfield](https://docs.higgsfield.ai). The key is the wetwareorg org secret `HIGGSFIELD_API_KEY` and is only read inside the [`media`](.github/workflows/media.yml) workflow; agents dispatch the workflow with a GitHub token (`repo` + `workflow`) and get back the media URLs.

| Skill | Default model | Install |
| - | - | - |
| [`/media-image`](media-image/SKILL.md) | `higgsfield-ai/soul/standard` | `/skills install https://raw.githubusercontent.com/wetwareorg/skills/main/media-image/SKILL.md` |
| [`/media-video`](media-video/SKILL.md) | `bytedance/seedance-2.0/text-to-video` (`image-to-video` with `--image-url`) | `/skills install https://raw.githubusercontent.com/wetwareorg/skills/main/media-video/SKILL.md` |

```bash
GH_TOKEN=... python3 media-image/scripts/media.py image "a sunlit lab bench, editorial photo"
gh workflow run media.yml -R wetwareorg/skills -f endpoint=higgsfield-ai/soul/standard -f args='{"prompt":"..."}'
```

`media/hf.py` is the Higgsfield REST client the workflow runs (submit with an `Idempotency-Key`, poll with backoff, cancel on timeout). `media-*/scripts/media.py` are identical copies of the dispatcher; CI checks they match.
