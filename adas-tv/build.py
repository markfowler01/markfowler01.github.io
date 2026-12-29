#!/usr/bin/env python3
"""Make one Absolute ADAS question video: the wide video, the tall Short, the thumbnail and the
YouTube title and description, from the next unposted question in questions.json.

  python3 adas-tv/build.py --outdir kit                 next question
  python3 adas-tv/build.py --outdir kit --id who-pays   a chosen question
  python3 adas-tv/build.py --outdir kit --sample        also make the ADAS pronunciation sample
  python3 adas-tv/build.py --log TAG ID VIDEO_ID SHORT_ID   record what posted (after the upload)

The log (adas-tv/published.json) holds one line per posted video; a question is "used" once it
is there with a YouTube id. Nothing is recorded by a build alone.
"""
import argparse
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402
import render  # noqa: E402
import tts  # noqa: E402

LOG = os.path.join(HERE, "published.json")
PHONE = "1-844-FIX-ADAS (1-844-349-2327)"

CLOSERS = [
    dict(head="Call us *before your next repair.*",
         say="Got a car that needs a calibration? Call Absolute ADAS at 1-844-FIX-ADAS. Same day. Done right."),
    dict(head="Every requirement we call out, *you get paid for.*",
         say="Every calibration requirement we call out, you get paid for. Call Absolute ADAS at 1-844-FIX-ADAS."),
    dict(head="We come *to your shop.*",
         say="Family owned, mobile, and serving Washington and Idaho. Call 1-844-FIX-ADAS. Same day. Done right."),
]

FOOTER = f"""Absolute ADAS is a family owned, father and son mobile ADAS calibration company. We come to collision shops, glass shops and dealerships and calibrate cameras, radar and blind spot sensors in your bay, to the manufacturer's procedure, with the paperwork your insurer asks for. Same day. Done right.

Book a calibration: {PHONE}
Website: https://absoluteadas.com
Free calibration denial audit: https://absoluteadas.com/audit
ADAS Brew, the daily brief for shops: https://absoluteadas.com/brew

Serving Western Washington (Seattle, Everett, Lake Stevens, Bellevue, Lynnwood, Tacoma, Bellingham) and Idaho (Boise, Meridian, Nampa, Caldwell, Twin Falls).

Every vehicle is different. Always follow the manufacturer's repair procedure for the exact vehicle.

#ADAS #ADASCalibration #CollisionRepair"""

BASE_TAGS = ["ADAS calibration", "Absolute ADAS", "mobile ADAS calibration", "collision repair", "body shop",
             "OEM procedures", "Washington", "Idaho"]


def load(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def onboarding():
    """Onboarding how-tos (onboarding.json): posted when asked for by id, never by the daily run."""
    return load(os.path.join(HERE, "onboarding.json"), [])


def next_question(qs, log, want=None):
    if want:
        q = next((x for x in qs + onboarding() if x["id"] == want), None)
        if not q:
            sys.exit(f"no question with id {want!r}")
        return q
    used = {e["id"] for e in log if e.get("youtube")}
    for q in qs:
        if q["id"] not in used:
            return q
    sys.exit("every question has been posted: add more to adas-tv/questions.json (see WRITING.md)")


def details(q):
    heads = [sc["head"].replace("*", "") for sc in q["scenes"]]
    desc = (f"{q['title']}\n\nShort answer: {q['answer']}\n\nIn this video:\n"
            + "\n".join(f"- {h}" for h in heads) + "\n\n" + FOOTER)
    tags, seen = [], set()
    for t in q["tags"] + BASE_TAGS:
        if t.lower() not in seen and sum(len(x) + 1 for x in tags) + len(t) < 480:
            tags.append(t)
            seen.add(t.lower())
    return dict(
        title=q["title"][:100], description=desc[:4900], tags=tags, categoryId="2", alteredContent=True,
        short_title=q["short_title"][:100], full_label="Full answer",
        short_description=f"{q['answer']}\n\nSame day. Done right. Absolute ADAS, family owned and mobile in "
                          f"Washington and Idaho.\n{PHONE} | absoluteadas.com\n\n#ADAS #CollisionRepair #shorts",
    )


def voice_scenes(q, closer_i):
    """Voice every scene; returns the scenes with timings and the whole soundtrack."""
    scenes = [dict(sc) for sc in q["scenes"]]
    closer = q.get("closer") or CLOSERS[closer_i % len(CLOSERS)]
    scenes.append(dict(eyebrow="Your next move", head=closer["head"], say=closer["say"], cta=True))
    audio = b""
    for i, sc in enumerate(scenes):
        pcm = tts.say(sc["say"])
        lead, tail = 0.15, (1.4 if i == len(scenes) - 1 else 0.4)
        sc.update(lead=lead, speech=tts.seconds(pcm), dur=lead + tts.seconds(pcm) + tail)
        audio += tts.silence(lead) + pcm + tts.silence(tail)
        print(f"  scene {i + 1}: {sc['dur']:.1f}s  {sc['say'][:60]}", flush=True)
    return scenes, audio


def pronunciation_sample(out):
    """Three ways to say ADAS, one after another, so Mark can pick (an .m4a he can play anywhere)."""
    pcm = b""
    for n, (name, how) in enumerate([("one", "AY-dass"), ("two", "AY-dahs"), ("three", "A. D. A. S.")], 1):
        pcm += tts.say(f"Version {name}. Absolute ADAS. Same day ADAS calibration.", adas=how) + tts.silence(0.9)
    wav = out + ".wav"
    tts.write_wav(wav, pcm)
    os.system(f'"{render.ffmpeg()}" -v error -y -i "{wav}" -c:a aac -b:a 160k "{out}"')
    os.remove(wav)


def build(outdir, want=None, sample=False):
    os.makedirs(outdir, exist_ok=True)
    qs = load(os.path.join(HERE, "questions.json"), [])
    log = load(LOG, [])
    q = next_question(qs, log, want)
    bad = check.problems(q)
    if bad:
        sys.exit(f"{q['id']} fails the script check:\n  " + "\n  ".join(bad))
    print(f"Question: {q['title']}", flush=True)
    if sample:
        pronunciation_sample(os.path.join(outdir, "adas-pronunciation.m4a"))
    scenes, audio = voice_scenes(q, len(log))
    wav = os.path.join(outdir, "voice.wav")
    tts.write_wav(wav, audio)
    total = sum(s["dur"] for s in scenes)
    print(f"Length: {total:.0f} seconds", flush=True)
    render.render(scenes, "wide", wav, os.path.join(outdir, "video.mp4"))
    print("wide video done", flush=True)
    render.render(scenes, "tall", wav, os.path.join(outdir, "short.mp4"))
    print("Short done", flush=True)
    render.thumbnail(q["thumb"], q["scenes"][0], os.path.join(outdir, "thumbnail.jpg"))
    os.remove(wav)
    d = details(q)
    with open(os.path.join(outdir, "details.json"), "w") as f:
        json.dump(d, f, indent=1)
    from zoneinfo import ZoneInfo
    today = dt.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()
    tag = f"adas-{today}-{q['id']}"
    open(os.path.join(outdir, "TAG"), "w").write(tag)
    open(os.path.join(outdir, "QID"), "w").write(q["id"])
    open(os.path.join(outdir, "RELEASE_TITLE"), "w").write(f"Absolute ADAS: {q['title']}")
    with open(os.path.join(outdir, "details.txt"), "w") as f:
        f.write(f"{d['title']}\n\n{d['description']}\n\nShort title: {d['short_title']}\n"
                f"Question id: {q['id']}  Length: {total:.0f}s\n")
    return q


def record(tag, qid, video, short):
    log = load(LOG, [])
    qs = {q["id"]: q for q in load(os.path.join(HERE, "questions.json"), [])}
    ob = {q["id"]: q for q in onboarding()}
    entry = dict(date=tag[5:15], tag=tag, id=qid, title=(qs.get(qid) or ob.get(qid) or {}).get("title", ""),
                 youtube=video or "", short=short or "")
    if qid in ob:
        entry["kind"] = "onboarding"    # doesn't count as the day's question video
    log.append(entry)
    with open(LOG, "w") as f:
        json.dump(log, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="kit")
    ap.add_argument("--id")
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--log", nargs="+", metavar="X", help="TAG ID VIDEO_ID [SHORT_ID]")
    # YouTube ids can start with a dash (Dec 29: "-vuc3w-D11M"), which argparse takes for an
    # option: read what follows --log straight from the command line
    argv = sys.argv[1:]
    if "--log" in argv:
        vals = argv[argv.index("--log") + 1:]
        if len(vals) < 3:
            ap.error("--log needs TAG ID VIDEO_ID [SHORT_ID]")
        record(vals[0], vals[1], vals[2], vals[3] if len(vals) > 3 else "")
        sys.exit(0)
    a = ap.parse_args()
    if a.log:
        tag, qid, video = a.log[:3]
        record(tag, qid, video, a.log[3] if len(a.log) > 3 else "")
    else:
        build(a.outdir, a.id, a.sample)
