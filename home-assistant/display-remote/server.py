"""Helper for the kitchen display.

Port 8099, only reachable from Home Assistant's internal network:
  GET /youtube?q=words, /recipes?q=words (empty clears the filter)   type into the display's own search boxes
  GET /music?q=words                                                 find YouTube Music tracks to play
  GET /news, /remind?q=sentence&now=ISO                              headlines; when and what to remind (see daily.py)
Port 8098, reachable by the display: Google's ambient photos (see photos.py)
"""
import asyncio, base64, ipaddress, json, os, ssl, sys, time
from datetime import datetime

import aiohttp
from aiohttp import web
from aiortc import RTCConfiguration, RTCPeerConnection, RTCSessionDescription

import daily
from music import find_music
from photos import keep_photos_fresh, photo_routes

if os.path.exists("/data/options.json"):
    with open("/data/options.json") as f:
        o = json.load(f)
    HOST, PASSWORD = o["display_host"], o["display_password"]
else:
    HOST, PASSWORD = os.environ["DISPLAY_HOST"], os.environ["DISPLAY_PASSWORD"]
PAGES = {  # the taps that end in the search box
    "/youtube": [(0.056, 0.18), (0.5, 0.052)],
    "/recipes": [(0.4, 0.184)],
}
TLS = ssl.create_default_context()
TLS.check_hostname, TLS.verify_mode = False, ssl.CERT_NONE  # the display's certificate is self-signed
busy = asyncio.Lock()


async def search(page, words, host=HOST):
    API = f"https://{host}/api/v1"
    *before, box = PAGES[page]
    async with aiohttp.ClientSession(headers={"Authorization": "Basic " + base64.b64encode(b"x:" + PASSWORD.encode()).decode()}, timeout=aiohttp.ClientTimeout(total=12)) as http:
        pc = RTCPeerConnection(RTCConfiguration(iceServers=[]))
        try:
            pc.addTransceiver("video", direction="recvonly")
            channel, ready = pc.createDataChannel("input"), asyncio.Event()
            channel.on("open", ready.set)
            await pc.setLocalDescription(await pc.createOffer())
            offer = {"type": "offer", "sdp": pc.localDescription.sdp}
            for _ in range(5):
                async with http.post(API + "/desktop", json=offer, ssl=TLS) as r:
                    if r.status == 409:
                        await asyncio.sleep(1)
                        continue
                    r.raise_for_status()
                    answer = (await r.json(content_type=None))["answer"]
                    break
            else:
                raise RuntimeError("the display is already being controlled")
            await pc.setRemoteDescription(RTCSessionDescription(answer["sdp"], answer["type"]))
            await asyncio.wait_for(ready.wait(), 8)

            async def tap(at):
                for phase in ("down", "up"):
                    channel.send(json.dumps({"phase": phase, "x": at[0], "y": at[1], "id": 0}))
                    await asyncio.sleep(0.08)

            async def field():
                async with http.get(API + "/control/keyboard", ssl=TLS) as r:
                    return await r.json(content_type=None) if r.status == 200 else None

            for at in before:
                await tap(at)
                await asyncio.sleep(0.4)
            for _ in range(4):
                await tap(box)
                await asyncio.sleep(0.5)
                f = await field()
                if f and f.get("target"):
                    break
            else:
                raise RuntimeError("the search box did not open")
            for action in ("replace", "save"):
                f = await field()
                async with http.post(API + "/control/keyboard", ssl=TLS, json={
                        "target": f["target"], "revision": f["revision"], "text": words, "action": action}) as r:
                    r.raise_for_status()
                await asyncio.sleep(0.3)
        finally:
            await pc.close()


async def tap_page(request):
    words = request.query.get("q", "").strip()[:200]
    if request.path == "/youtube" and not words:
        return web.json_response({"error": "q is empty"}, status=400)
    host = request.query.get("host", "")  # where Home Assistant sees the display now
    try:
        assert ipaddress.IPv4Address(host).is_private
    except (ValueError, AssertionError):
        host = HOST
    async with busy:
        await search(request.path, words, host)
    return web.json_response({"ok": True})


async def music(request):
    words = request.query.get("q", "").strip()[:200]
    return web.json_response(await asyncio.to_thread(find_music, words))


async def news(request):
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=8)) as http:
        return web.json_response(await daily.news(http))


async def remind(request):
    now = datetime.fromisoformat(request.query["now"]).replace(tzinfo=None)
    return web.json_response(daily.understand(request.query.get("q", "")[:300], now))


@web.middleware
async def errors(request, handler):
    try:
        return await handler(request)
    except web.HTTPException:
        raise
    except Exception as e:
        print("failed:", request.path, repr(e), flush=True)
        return web.json_response({"error": str(e) or type(e).__name__}, status=502)


import hearing


async def main():
    control = web.Application(middlewares=[errors])  # internal only: it can tap the screen
    control.add_routes([web.get("/youtube", tap_page), web.get("/recipes", tap_page), web.get("/music", music),
                        web.get("/news", news), web.get("/remind", remind)])
    pictures = web.Application(middlewares=[errors])  # reachable by the display: photos only
    pictures.add_routes(photo_routes)
    pictures.cleanup_ctx.append(keep_photos_fresh)
    for app, port in ((control, 8099), (pictures, 8098)):
        runner = web.AppRunner(app, access_log=None)
        await runner.setup()
        await web.TCPSite(runner, "0.0.0.0", port).start()
    await hearing.serve()  # internal only: between Home Assistant and Whisper
    await asyncio.Event().wait()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        t = time.time()
        asyncio.run(search(sys.argv[1], " ".join(sys.argv[2:])))
        print("done in", round(time.time() - t, 1), "s")
    else:
        asyncio.run(main())
