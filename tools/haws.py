"""Helper: run Home Assistant websocket commands. haws.py '<json msg>' ... prints JSON results."""
import asyncio, json, os, pathlib, sys, websockets
TOK = (pathlib.Path(__file__).parent / ".ha-token").read_text().strip()
HOST = os.environ["HA_HOST"]  # such as homeassistant.local:8123
async def run(msgs, timeout=900):
    out = []
    async with websockets.connect(f"ws://{HOST}/api/websocket", max_size=None) as s:
        await s.recv(); await s.send(json.dumps({"type": "auth", "access_token": TOK}))
        assert json.loads(await s.recv())["type"] == "auth_ok"
        for i, m in enumerate(msgs, 1):
            await s.send(json.dumps({"id": i, **m}))
            while True:
                r = json.loads(await asyncio.wait_for(s.recv(), timeout))
                if r.get("id") == i and r["type"] == "result":
                    out.append(r.get("result") if r["success"] else {"ERROR": r["error"]}); break
    return out
if __name__ == "__main__":
    for r in asyncio.run(run([json.loads(a) for a in sys.argv[1:]])): print(json.dumps(r))
