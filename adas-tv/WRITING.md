# Writing Absolute ADAS question videos

Each weekday the channel posts the next unposted script in `questions.json`. When fewer than
8 are left, the morning starter writes 5 more using this page. Every script must pass
`python3 adas-tv/check.py` before it is pushed.

## Who it's for and what it answers
Collision shop owners, estimators, production managers and techs. Each video answers ONE question
the way they would type it into YouTube or Google: "does a wheel alignment require an ADAS
calibration", "who pays for ADAS calibration", "how long does a calibration take". The title is
that question. The first spoken line asks it and the next line answers it plainly.

Good sources of new questions: Google's "People also ask" for ADAS calibration searches, the
questions shops send us, I-CAR and OEM position-statement topics, the week's ADAS Brew stories.
Skip a question already in `questions.json` (check the ids and titles).

## Voice (Mark's rules)
- Talk like a calibration tech in a blue shirt with grease on his hands. Short sentences, third-grade
  words, no hype, no jokes at anyone's expense, never knock dealers or other shops.
- Say "requires", "required" and "requirement". Never "recommend".
- No long dashes. Use a period or a comma.
- Spell it "Absolute ADAS" and "ADAS" (the voice is told how to say it).
- The closing card and phone number are added for you. Do not put a sales pitch in the scenes,
  except one line in the last scene at most.

## Facts we stand on (do not go past them)
- Never make one reason sound like the only reason a calibration is required. A windshield
  replacement is one of several; the procedure for that exact vehicle lists them all (Mark, Dec 18).
  Name other reasons only once Mark confirms them here.
- Follow the manufacturer's procedure for the exact vehicle (by VIN). Say "many manufacturers"
  or "most manufacturers", never "every car", unless it truly is every car.
- Ford and GM (Chevy, GMC, Cadillac, Buick) windshield cameras are dynamic only: never targets
  or a static setup.
- Subaru with EyeSight: our rule is any collision means the EyeSight camera gets calibrated.
- Toyota, Lexus, Honda, Acura, Hyundai and Kia blind spot modules bolt to the quarter panel
  behind the rear bumper; we calibrate them with the rear bumper off.
- A ready car: alignment in spec with the printout, tires at the right pressure and size,
  normal ride height and no heavy load, glass urethane cured, bumpers and brackets on or off as
  the procedure says, no codes left, a good battery.
- Proof that gets it paid: the procedure or position statement, the calibration report, the
  pre and post scans, photos of the setup and measurements, an itemized invoice.
- The Absolute Promise, word for word: "Every calibration requirement we call out, you get paid
  for." and "If a carrier pushes back, we fight it with you."
- Same day: call early and we're usually there the same day; afternoon calls are usually first
  thing the next day. The report is in the file before we leave the lot.
- Allowed: CCC Secure Share (we look up every calibration from the estimate), our free
  calibration denial audit, family owned and mobile, Washington and Idaho.
- Never: "50,000 calibrations", "accepted by all insurance", GEICO or USAA "preferred vendor",
  prices, or any claim that isn't on this list. When unsure, leave it out.

## Format
One object in `questions.json` (append to the end; order is posting order):

```json
{
  "id": "short-kebab-id",
  "title": "The Question, Title Case, Under 100 Characters?",
  "thumb": "Few words. *Orange part?*",
  "short_title": "Plain question for the Short #ADAS #CollisionRepair",
  "answer": "Two or three sentences that answer it, for the YouTube description.",
  "tags": ["the search phrase", "4 or 5 close variants"],
  "scenes": [
    {"eyebrow": "Estimators ask:", "head": "Big headline with *one orange phrase.*",
     "say": "One to three short sentences the voice reads, shown as captions.",
     "draw": [{"i": "person", "mood": "frown"}, "question", {"i": "windshield", "label": "new glass"}]}
  ]
}
```

- 4 to 6 scenes, 90 to 200 spoken words in all (about a minute). The first scene's eyebrow says
  who asks ("Estimators ask:", "Shop owners ask:", "Techs ask:", "Production managers ask:").
- `head`: under 70 characters, exactly one `*orange phrase*`.
- `draw`: 1 to 5 items, drawn left to right. Strings `"->"` (arrow), `"or"`, `"+"`, `"="` and
  `"check"`, `"xmark"`, `"question"` go between pictures. A picture is `{"i": name}` plus a
  handwritten `"label"` under it and its own options:
  - `person` (`mood`: smile, frown, neutral; `arm`: none, right, left, up)
  - `car`, `van`, `shop`, `target`, `tire` (stand on the ground line)
  - `windshield` (`crack`: true), `camera`, `radar`, `bsm` (blind spot from above), `bumper`,
    `alignment`, `road`, `dash`, `gauge`, `tape` (measured distance)
  - `doc` (`mark`: check, x, slash), `laptop` (`screen`: short text such as "CCC" or "VIN"),
    `scantool`, `photo`, `bill`, `dollar`, `shield`, `phone`, `calendar`, `clock`, `magnifier`,
    `warning`, `wrench`, `quote` (`text`: a short spoken line), `word` (`text`)
- Keep pictures literal and few. Two or three per scene reads best.
