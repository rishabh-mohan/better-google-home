"""Remote control for the kitchen display's own YouTube and YouTube Music receivers (LANovo, dial.enabled).

  kitchen_youtube.py HOST play ID [ID ...]    play the first video full screen, queue the rest
  kitchen_youtube.py HOST music ID [ID ...]   the same as audio, in the player with its song list
  kitchen_youtube.py HOST next|previous       in whichever of the two was started last
Pairs over DIAL the way a phone does and remembers the two screens it was given.
"""
import json, os, re, sys, time, uuid

import requests
from casttube.YouTubeSession import BIND_DATA, BIND_URL, YouTubeSession

BIND_DATA["name"] = "Kitchen"  # shown in the corner of the player

SAVED = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".kitchen_youtube.json")


THEMES = {"play": "cl", "music": "m"}


def load():
    try:
        with open(SAVED) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(**new):
    with open(SAVED, "w") as f:
        json.dump(known | new, f)
    os.chmod(SAVED, 0o600)
    known.update(new)


def pair(host, theme):
    code = str(uuid.uuid4())
    requests.post(f"http://{host}:8060/apps/YouTube", timeout=8,
                  data={"pairingCode": code, "theme": theme, "dialLaunch": "watch"}).raise_for_status()
    for _ in range(10):
        r = requests.post("https://www.youtube.com/api/lounge/pairing/get_screen",
                          data={"pairing_code": code}, timeout=8)
        if r.ok:
            save(**{theme: r.json()["screen"]["screenId"]})
            return known[theme]
        time.sleep(1)
    sys.exit("the display did not pair")


def main(host, what, *ids):
    if what not in ("play", "music", "next", "previous") or (what in THEMES) != bool(ids) \
            or not all(re.fullmatch(r"[\w-]{11}", i) for i in ids):
        sys.exit("bad arguments")
    theme = THEMES.get(what) or known.get("last", "cl")
    BIND_DATA["theme"] = theme
    if theme == "m":  # only the YouTube Music app is given a real queue; others get one song that stops when they leave
        BIND_DATA.update({"app": "youtube-music-android", "capabilities": "que,mus"})

    def run(s):
        if not ids:
            return s._queue_action("", what)
        s._start_session()
        s._do_post(BIND_URL, session_request=True, headers={"X-YouTube-LoungeId-Token": s._lounge_token},
                   params={"SID": s._sid, "gsessionid": s._gsession_id, "RID": s._rid, "VER": 8, "CVER": 1},
                   data={"count": 1, "req0__sc": "setPlaylist", "req0_videoId": ids[0],
                         "req0_videoIds": ",".join(ids), "req0_currentIndex": 0, "req0_currentTime": 0,
                         "req0_listId": "", "req0_audioOnly": "false"})

    try:
        run(YouTubeSession(known[theme]))
    except (requests.RequestException, LookupError, AttributeError):
        run(YouTubeSession(pair(host, theme)))
    if ids:
        save(last=theme)


known = load()
main(*sys.argv[1:])
