"""Turns spoken words into a list of YouTube Music tracks, without an account."""
import re

import requests
from ytmusicapi import YTMusic

yt = None
MOST = 40
HITS = "RDCLAK5uy_kmPRjHDECIcuVwnKsx2Ng7fyNgFKWNJFs"  # YouTube Music's own "The Hit List", for a plain "play music"


def find_music(words):
    global yt
    try:
        yt = yt or YTMusic()
        return search(words)
    except requests.ConnectionError:  # YouTube closed the connection kept from last time
        yt = YTMusic()
        return search(words)


def search(words):
    kind, title, tracks = pick(words) if words else ("playlist", "The Hit List", queue(playlistId=HITS))
    ids = list(dict.fromkeys(filter(None, map(audio, tracks))))[:MOST]
    title = re.sub(r"\s*[(\[].*?[)\]]", "", title).replace(" • ", ", ").strip() or title
    return {"kind": kind, "title": title, "ids": ids} if ids else {"error": "nothing found"}


def audio(track):
    """The album version rather than the music video, when YouTube Music has both."""
    other = track.get("counterpart") or {}
    if track.get("videoType") != "MUSIC_VIDEO_TYPE_ATV" and other.get("videoType") == "MUSIC_VIDEO_TYPE_ATV":
        return other.get("videoId")
    return track.get("videoId")


def queue(**what):
    return yt.get_watch_playlist(limit=MOST, **what)["tracks"]


def names(item):
    return " and ".join(a["name"] for a in (item.get("artists") or [])[:2] if a.get("name"))


def pick(words):
    if re.search(r"\b(music|songs|hits|playlist|mix|tunes)\b", words, re.I):  # a mood or genre, not one artist
        lists = yt.search(words, filter="featured_playlists")[:8]
        want = set(re.findall(r"\w{3,}", words.lower())) - {"music", "songs", "some", "playlist", "the"}
        lists.sort(key=lambda p: -len(want & set(re.findall(r"\w+", p["title"].lower()))))  # stable: search order wins ties
        for p in lists[:1]:
            return "playlist", p["title"], queue(playlistId=p["browseId"].removeprefix("VL"), shuffle=False)
    found = yt.search(words)
    top = next((r for r in found if r["resultType"] in ("artist", "album", "playlist", "song", "video")), None)
    if top and top["resultType"] == "artist":
        who = (top.get("artists") or [{}])[0]
        if who.get("id"):
            artist = yt.get_artist(who["id"])
            for key in ("shuffleId", "radioId"):
                if artist.get(key):
                    return "artist", artist["name"], queue(playlistId=artist[key])
    if top and top["resultType"] in ("album", "playlist") and top.get("playlistId"):
        by = names(top)
        return top["resultType"], top["title"] + (f" by {by}" if by else ""), queue(playlistId=top["playlistId"])
    songs = [top] if top and top["resultType"] == "song" else yt.search(words, filter="songs")[:1]
    for s in songs:
        by = names(s)
        rest = queue(videoId=s["videoId"], radio=True)
        return "song", s["title"] + (f" by {by}" if by else ""), [s, *rest]
    return "nothing", "", []
