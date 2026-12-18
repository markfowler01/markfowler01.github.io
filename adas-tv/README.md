# Absolute ADAS question videos (adas-tv)

The Absolute ADAS YouTube channel posts one short animated video each weekday, each answering one
question a collision shop asks (YouTube is where a lot of them search). Same look as the two
explainers from Dec 15: white page, hand-drawn pictures that draw themselves, one big headline
with an orange phrase, captions on a dark bar, the closing card with 1-844-FIX-ADAS.

- `questions.json`: the scripts, in posting order. New ones: see `WRITING.md`.
- `check.py`: the script check (Mark's wording rules and calibration facts). Run it after edits.
- `build.py`: voices the next script, draws it, renders `video.mp4` (1920x1080), `short.mp4`
  (1080x1920), `thumbnail.jpg` and `details.json`; `--log` records what posted.
- `draw.py`: the picture library. `render.py`: frames, captions, thumbnail. `tts.py`: the voice.
- `published.json`: what posted, with the YouTube ids. A question counts as used once it's here.

The workflow `.github/workflows/absolute-adas-daily.yml` runs it: the video goes public at 7 am
Pacific and the Short at noon. A Claude scheduled task starts it on time on weekdays; GitHub's
own schedule is the backup. It reuses `garage-tv/youtube_upload.py`.

## One-time setup (Mark)
Sign in the channel once, the same way as CEO Focus: put the Google key file
(client_secret_….json) in Downloads, then in Terminal

    cd ~/Documents/absolute-adas/garage-tv && python3 get_youtube_token.py --adas

pick the Absolute_ADAS channel in the browser and paste the one secret it copies
(YT_REFRESH_TOKEN_ADAS). Custom thumbnails need the channel's phone number verified in YouTube
Studio > Settings > Channel > Feature eligibility.

## The voice
OpenAI `gpt-4o-mini-tts` (voice `ash`), Google Gemini as the backup. The voice never sees the
letters ADAS: `tts.spoken()` swaps in "AY-dass". To change it, set the repository variable
`ADAS_SAY` (e.g. `AY-dahs`). A preview run (Run workflow > preview) attaches
`adas-pronunciation.m4a` with three versions to compare.

## Try it on a Mac
    python3 -m venv /tmp/v && /tmp/v/bin/pip install Pillow imageio-ffmpeg
    TTS_ORDER=say /tmp/v/bin/python adas-tv/build.py --outdir /tmp/kit --id who-pays
