"""Sits between Home Assistant and Whisper and removes the wake word from what was heard.
The display sometimes sends the end of "Hey Google", and then no command matches."""
import asyncio, json, re

WHISPER, PORT = ("core-whisper", 10300), 8097
WAKE = re.compile(r"^\W*(?:(?:hey|hay|hi|ok|okay|a)\W+)?(?:google|googles|goo?gle's|gogle|googol)\b(?=\W|$)\W*", re.I)
# "Google pasta recipes" is a web search: keep it when nothing but the bare name came before.
SEARCH = re.compile(r"^\W*google\s+(?!(?:what|when|where|who|why|how|is|are|do|does|will|can|could|should|"
                    r"play|show|open|set|start|stop|pause|resume|add|put|tell|give|turn|call|remind|cancel|"
                    r"next|skip|save|remove|delete|look|search|find|read|check|lap|reset|mark|make|cook|"
                    r"weather|timers?|stopwatch|snooze|louder|quieter|volume|mute|unmute|the|my|i|it|help|good|thanks|thank)\b)", re.I)

def clean(text):
    m = None if SEARCH.match(text) else WAKE.match(text)
    if not m or not text[m.end():].strip(): return text
    rest = text[m.end():].strip()
    return rest[0].upper() + rest[1:]

async def message(r):
    line = await r.readline()
    if not line: return None
    head = json.loads(line)
    data = await r.readexactly(head.get("data_length") or 0)
    return head, data, await r.readexactly(head.get("payload_length") or 0)

async def up(r, w):
    while chunk := await r.read(65536):
        w.write(chunk); await w.drain()

async def down(r, w):
    while m := await message(r):
        head, data, payload = m
        if head["type"] in ("transcript", "transcript-chunk"):
            body = {**(head.get("data") or {}), **(json.loads(data) if data else {})}
            if "text" in body and head["type"] == "transcript":
                said, body["text"] = body["text"], clean(body["text"])
                if said != body["text"]: print("wake word removed")
            data = json.dumps(body).encode(); head.pop("data", None); head["data_length"] = len(data)
        w.write(json.dumps(head).encode() + b"\n" + data + payload); await w.drain()

async def client(r, w):
    try: r2, w2 = await asyncio.open_connection(*WHISPER)
    except OSError as e: print("Whisper is not reachable:", e); w.close(); return
    a, b = asyncio.create_task(up(r, w2)), asyncio.create_task(down(r2, w))
    try: await asyncio.wait([a, b], return_when=asyncio.FIRST_COMPLETED)
    finally:
        for t in (a, b): t.cancel()
        await asyncio.gather(a, b, return_exceptions=True)
        for x in (w, w2): x.close()

async def serve(): return await asyncio.start_server(client, "0.0.0.0", PORT, limit=2**24)

if __name__ == "__main__":
    for s, want in {"Google, what's the weather right now?": "What's the weather right now?", "Hey Google, stop.": "Stop.", "Google what time is it": "What time is it",
                    "Google pasta recipes": "Google pasta recipes", "Google weather": "Weather", "Google.": "Google.", "What's the weather?": "What's the weather?", "Open Google Photos": "Open Google Photos",
                    "Okay Google play jazz": "Play jazz", "Put milk on my list": "Put milk on my list", "Google, set a timer": "Set a timer"}.items():
        assert clean(s) == want, (s, clean(s))
    print("ok")
