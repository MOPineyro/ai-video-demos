# 06 Dub a talking head into Spanish

Status: complete. The Spanish audio wasn't checked against a transcript. Listen to it once before the talk.

## What it shows

A 10 s English clip from a NASA interview goes through one API call that translates the speech, generates Spanish in a clone of the speaker's voice, and re-renders the mouth to match the new words. The comparison plays the same picture twice: first with the English audio, then with the Spanish dub, so the room can hear both.

## Model ID

| Endpoint | Arguments beyond `video_url` |
|---|---|
| `veed/dubbing` | `target_language: "es"`, `source_language: "en"` |

The endpoint ID was confirmed on fal before the run. No model was substituted.

## Runtime

| Item | Value |
|---|---|
| Input length | 10.4 s |
| fal processing time | 52 s |
| Wall clock | 52 s |

## Checks done

- The mouth is re-rendered: at the same timestamps the lip shapes differ from the original.
- The audio is new: the dubbed track doesn't match the English waveform (correlation about 0.0).
- The output comes back at 25 fps (the input is 23.976 fps), 261 frames. The comparison resamples both sides by timestamp so they stay in sync.
- Not checked: whether the Spanish is accurate. No transcription was run.

## Files

- `input/talking_head_10s_en.mp4`: 10.4 s, 1920x1080, English audio.
- `output/talking_head_10s_es.mp4`: the Spanish dub.
- `output/comparison_en_then_es.mp4`: the comparison to show. 20.8 s. Pass 1 plays the English audio, pass 2 plays the Spanish audio. An orange "AUDIO ON" label marks which side you're hearing.
- `output/run_log.json`: request ID and timings.

## Re-run

```bash
export FAL_KEY=...
python3 run.py --dry-run
python3 run.py             # Spanish, about 1 min
python3 run.py --lang fr   # any other target language the endpoint supports
```

## Source and license

NASA Goddard interview with Ernie Wright about a total lunar eclipse (NASA SVS 14791). NASA video is public domain in the US. Wikimedia Commons file `NASA_Interview_Opportunity-_Watch_A_Red_Moon_Dance_Across_The_Sky_THIS_Friday_(SVS14791_-_Ernie_Wright_lunar_eclipse).webm`, cut between 18.0 s and 28.4 s.

## Talking point

"Translation, voice cloning and lip sync used to be three vendors and a week; this was one API call and 52 seconds."
