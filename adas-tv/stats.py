"""Absolute ADAS YouTube numbers -> adas-tv/stats.json (Mark, Dec 20: "add the view and subscriber counts").

Read only. Two sources, each optional, so a missing key never breaks the run:
  1. YT_API_KEY: exact public views and likes per video, and the channel's subscribers and total views.
  2. The channel's own sign-in (YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN): views and watch minutes
     per video from YouTube Analytics (about 2 days behind), and subscribers gained minus lost.
The Absolute ADAS app reads the file for its Marketing > YouTube tab.
"""
import datetime
import json
import os
import pathlib
import sys
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).parent
OUT = HERE / "stats.json"


def get(url, token=None):
    req = urllib.request.Request(url)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def by_key(ids, key):
    videos, channel = {}, None
    for i in range(0, len(ids), 50):
        q = urllib.parse.urlencode({"part": "statistics,snippet", "id": ",".join(ids[i:i + 50]), "key": key})
        for it in get(f"https://www.googleapis.com/youtube/v3/videos?{q}").get("items", []):
            s = it.get("statistics", {})
            videos[it["id"]] = {"views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0))}
            channel = channel or it.get("snippet", {}).get("channelId")
    out = {"videos": videos}
    if channel:
        q = urllib.parse.urlencode({"part": "statistics", "id": channel, "key": key})
        items = get(f"https://www.googleapis.com/youtube/v3/channels?{q}").get("items", [])
        if items:
            s = items[0]["statistics"]
            out["channel"] = {"id": channel, "subscribers": int(s.get("subscriberCount", 0)), "views": int(s.get("viewCount", 0)), "videos": int(s.get("videoCount", 0))}
    return out


def by_signin():
    data = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
                                   "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    with urllib.request.urlopen("https://oauth2.googleapis.com/token", data, timeout=60) as r:
        token = json.load(r)["access_token"]
    base = {"ids": "channel==MINE", "startDate": "2015-01-01", "endDate": datetime.date.today().isoformat()}

    def report(**extra):
        return get("https://youtubeanalytics.googleapis.com/v2/reports?" + urllib.parse.urlencode(base | extra), token).get("rows") or []

    out = {}
    t = report(metrics="views,estimatedMinutesWatched,subscribersGained,subscribersLost")
    if t:
        out["channel"] = {"views": int(t[0][0]), "watch_minutes": int(t[0][1]), "subscribers_gained": int(t[0][2]), "subscribers_net": int(t[0][2]) - int(t[0][3])}
    rows = report(metrics="views,estimatedMinutesWatched", dimensions="video", sort="-views", maxResults=200)
    out["videos"] = {r[0]: {"views": int(r[1]), "watch_minutes": int(r[2])} for r in rows}
    return out


def main():
    log = json.loads((HERE / "published.json").read_text())
    ids = [v for e in log for v in (e.get("youtube"), e.get("short")) if v]
    stats = {"updated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "sources": [], "channel": {}, "videos": {}}
    if os.environ.get("YT_API_KEY") and ids:
        try:
            k = by_key(ids, os.environ["YT_API_KEY"])
            stats["videos"].update(k["videos"]); stats["channel"].update(k.get("channel", {})); stats["sources"].append("key")
        except Exception as e:  # noqa: BLE001
            print(f"::warning::the API key read failed: {type(e).__name__}")
    if all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")):
        try:
            a = by_signin()
            for vid, v in a.get("videos", {}).items():
                cur = stats["videos"].setdefault(vid, {})
                cur.setdefault("views", v["views"]); cur["watch_minutes"] = v["watch_minutes"]
            for k2, v in a.get("channel", {}).items():
                stats["channel"].setdefault(k2, v)
            stats["sources"].append("signin")
        except Exception as e:  # noqa: BLE001
            print(f"::warning::the sign-in read failed: {type(e).__name__}")
    if not stats["sources"]:
        print("::warning::no YouTube numbers could be read; stats.json left as it was")
        return 0
    stats["videos"] = {k: v for k, v in stats["videos"].items() if k in set(ids)}
    OUT.write_text(json.dumps(stats, indent=1) + "\n")
    print(f"sources {stats['sources']}, {len(stats['videos'])} videos, channel fields {sorted(stats['channel'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
