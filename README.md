# Astral Age — One Minute of Star Magic

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/h05meigames2/astral-age-07des26/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/h05meigames2/astral-age-07des26/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 60-second vertical pilot for an 80s New Age space magic fantasy series,
for make.fun's [Astral Age Sprint: One Minute of Star Magic](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
bounty ($2 in USDC).

A hooded traveller crosses a nebula sky: a ringed chrome planet, a valley
of glowing crystals, a temple of floating chrome pyramids, a sigil portal,
a drift among the stars, a synthwave sun over a neon grid, and a held orb
of light — and returns, crowned in stars, where the journey began.

Everything in the video is made by the program in this repository: every
pixel is computed procedurally with numpy + PIL (nebula skies, chrome
geometry, glowing sigils, the traveller), and every sound is synthesized
with numpy (detuned-saw chord pads, a pentatonic pluck arpeggio, shimmer).
No borrowed clips, art, music, logos, characters, or real people.

## Files

- `video.mp4` — the finished video: 720x1280 vertical, 60 s, H.264 + AAC.
- `keyframes.jpg` — the sheet of 8 stills, made from `video.mp4` with the
  competition's own ffmpeg commands (1004x886, 4 across x 2 down).
- `main.py` — the entry program (stdlib only): copies `keyframes.jpg` to
  `/output/entry.png` and prints its path.
- `render.py` — renders all 1,440 frames (8 shots x 7.5 s, 24 fps) and
  streams raw RGB24 to stdout for ffmpeg.
- `audio.py` — synthesizes the 60 s stereo soundtrack to `audio.wav`.
- `make_video.sh` — builds `video.mp4` and `keyframes.jpg` from scratch.

## Rebuild

```bash
./make_video.sh
```

Requires Python 3 with numpy + Pillow, and ffmpeg with libx264. The render
takes about 10 minutes on a 4-core machine.
