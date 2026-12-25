"""Google's own ambient photos (the ones Chromecast and Nest Hub show), served the way an Immich library would be.

The display only knows how to read Immich and Google Photos albums, so this answers the few Immich calls it makes.
"""
import asyncio, hashlib, json, os, random, re, time

import aiohttp
from aiohttp import web

FEED = "https://clients3.google.com/cast/chromecast/home"
SAVED = "/data/photos.json" if os.path.isdir("/data") else "photos.json"
MOST, EVERY = 600, 1800
photo_routes = web.RouteTableDef()
photos = {}  # id -> {"url", "by", "seen"}


def parse(page):
    raw = re.search(r"JSON\.parse\('(.*?)'\)", page, re.S).group(1)
    raw = re.sub(r"\\x([0-9a-fA-F]{2})", lambda m: chr(int(m.group(1), 16)), raw)
    raw = raw.replace("\\/", "/").replace("\\\\", "\\")
    for p in json.loads(raw)[0]:
        url, by = p[0], p[1]
        if by and re.match(r"https://[\w-]+\.googleusercontent\.com/", url):  # no author: Google's own adverts
            url = re.sub(r"=[\w-]+$", "=w1920-h1200-p-k-no-nd-mv", url)
            yield hashlib.sha1((p[9] or url).encode()).hexdigest()[:32], {"url": url, "by": by, "seen": time.time()}


async def refresh(http):
    async with http.get(FEED) as r:
        r.raise_for_status()
        photos.update(parse(await r.text()))
    for old in sorted(photos, key=lambda i: photos[i]["seen"])[:-MOST]:
        del photos[old]
    with open(SAVED + ".new", "w") as f:
        json.dump(photos, f)
    os.replace(SAVED + ".new", SAVED)


async def keep_photos_fresh(app):
    try:
        with open(SAVED) as f:
            photos.update(json.load(f))
    except (OSError, ValueError):
        pass
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as http:
        app["http"] = http

        async def loop():
            while True:
                try:
                    await refresh(http)
                    print("photos:", len(photos), flush=True)
                except Exception as e:
                    print("photo feed failed:", repr(e), flush=True)
                await asyncio.sleep(EVERY if len(photos) >= 200 else 60)

        task = asyncio.create_task(loop())
        yield
        task.cancel()


@photo_routes.get("/api/api-keys/me")
async def key(request):
    return web.json_response({"permissions": ["server.about", "asset.read", "asset.view", "memory.read"]})


@photo_routes.get("/api/server/about")
async def about(request):
    return web.json_response({"version": "v3.2.0"})


@photo_routes.get("/api/memories")
async def memories(request):
    return web.json_response([])


@photo_routes.post("/api/search/random")
async def pick(request):
    size = min(int((await request.json()).get("size", 50)), len(photos))
    return web.json_response([{"id": i, "type": "IMAGE", "width": 1920, "height": 1200}
                              for i in random.sample(list(photos), size)])


@photo_routes.get("/api/assets/{id}/thumbnail")
async def picture(request):
    p = photos.get(request.match_info["id"])
    if not p:
        raise web.HTTPNotFound(text="gone")
    async with request.app["http"].get(p["url"]) as r:
        if r.status in (403, 404, 410):  # the link expired; the feed will bring a new one
            photos.pop(request.match_info["id"], None)
            raise web.HTTPNotFound(text="gone")
        r.raise_for_status()
        return web.Response(body=await r.read(), content_type=r.content_type)
