#!/usr/bin/env python3
"""Check every question script before it can become a video. Run it after adding questions:

  python3 adas-tv/check.py          # prints each problem; exit code 1 if there are any

The rules are Mark's: say calibration requirements (never "recommend"), Ford and GM windshield
cameras are dynamic only, no claims he hasn't confirmed, short plain sentences, no long dashes.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from draw import ICONS  # noqa: E402

BANNED = [
    (r"\brecommend", 'say "require" or "requirement", never "recommend"'),
    (r"\u2014|\u2013| -- ", "no long dashes; use a period or a comma"),
    (r"50,?000", "50,000 is Mark's own count, not the company's; leave it out"),
    (r"all insurance|every insurance|accepted by all", "we can't promise every insurer accepts it"),
    (r"(geico|usaa)[^.]{0,40}preferred", "only State Farm and Allstate preferred vendor are confirmed"),
    (r"\bguarantee", 'use the Promise wording: "every calibration requirement we call out, you get paid for"'),
    (r"\bADOS\b", "spell it ADAS"),
    (r"\bAbsolute ADOS\b|\bAbsoluteADAS\b(?![\w.])", "spell it Absolute ADAS"),
]


def ford_gm_static(text):
    """A sentence that puts Ford or GM windshield/front cameras with targets or static is wrong."""
    for sent in re.split(r"(?<=[.!?])\s+", text):
        s = sent.lower()
        if s.rstrip().endswith("?"):
            continue          # asking the question is fine; the answer is what must be right
        if re.search(r"\b(ford|gm|chevy|chevrolet|gmc|cadillac|buick)\b", s) and "camera" in s \
                and re.search(r"\bstatic\b|\btarget", s) and "dynamic only" not in s:
            return sent
    return None


def problems(q):
    out = []
    need = ["id", "title", "thumb", "short_title", "answer", "tags", "scenes"]
    for k in need:
        if not q.get(k):
            out.append(f"missing {k}")
    if out:
        return out
    if len(q["title"]) > 100:
        out.append("title over 100 characters")
    if len(q["short_title"]) > 100:
        out.append("short_title over 100 characters")
    if not 3 <= len(q["scenes"]) <= 8:
        out.append("use 3 to 8 scenes (the closing card is added for you)")
    words = 0
    texts = [q["title"], q["thumb"], q["short_title"], q["answer"]]
    for i, sc in enumerate(q["scenes"], 1):
        for k in ("eyebrow", "head", "say", "draw"):
            if not sc.get(k):
                out.append(f"scene {i}: missing {k}")
        say = sc.get("say", "")
        words += len(say.split())
        if len(say) > 260:
            out.append(f"scene {i}: narration over 260 characters ({len(say)})")
        for sent in re.split(r"(?<=[.!?])\s+", say):
            if len(sent.split()) > 26:
                out.append(f"scene {i}: sentence too long ({len(sent.split())} words): {sent[:60]}...")
        head = sc.get("head", "")
        if head.count("*") != 2:
            out.append(f"scene {i}: the headline needs one *orange phrase*")
        if len(head.replace("*", "")) > 70:
            out.append(f"scene {i}: headline over 70 characters")
        for it in sc.get("draw", []):
            name = it.get("i") if isinstance(it, dict) else it
            if isinstance(it, dict) and name not in ICONS:
                out.append(f"scene {i}: no picture called {name!r}")
        if len(sc.get("draw", [])) > 5:
            out.append(f"scene {i}: at most 5 pictures in a scene")
        texts += [say, head, sc.get("eyebrow", "")]
    if not 60 <= words <= 230:
        out.append(f"narration is {words} words; aim for 90 to 200 (about a minute)")
    if q["thumb"].count("*") != 2:
        out.append("thumb needs one *orange phrase*")
    blob = "\n".join(texts)
    for pat, why in BANNED:
        m = re.search(pat, blob, re.I if "ADOS" not in pat and "AbsoluteADAS" not in pat else 0)
        if m:
            out.append(f'"{m.group(0)}": {why}')
    bad = ford_gm_static(blob)
    if bad:
        out.append(f"Ford and GM windshield cameras are dynamic only: {bad}")
    return out


def main():
    qs = json.load(open(os.path.join(HERE, "questions.json")))
    try:
        qs += json.load(open(os.path.join(HERE, "onboarding.json")))
    except FileNotFoundError:
        pass
    seen, bad = set(), 0
    for q in qs:
        if q.get("id") in seen:
            print(f"{q['id']}: the id is used twice")
            bad += 1
        seen.add(q.get("id"))
        for p in problems(q):
            print(f"{q.get('id', '?')}: {p}")
            bad += 1
    print(f"{len(qs)} questions checked, {bad} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
