"""Simulate a Twilio ConversationRelay call against a locally running server.

Usage: python3 tests/simulate_call.py [track] [port]
Sends a setup frame, answers every question in the track's bank, then closes
so the server writes the scorecard. Exits 0 when the scorecard shows every
question answered.
"""
import asyncio, json, sys, time

sys.path.insert(0, ".")
from interviewer import load_banks

import websockets

TRACK = sys.argv[1] if len(sys.argv) > 1 else "upsc"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8099
CALL_SID = f"CA-SIM-{TRACK}"


async def run():
    async with websockets.connect(f"ws://127.0.0.1:{PORT}/ws") as ws:
        await ws.send(json.dumps({"type": "setup", "callSid": CALL_SID,
                                  "customParameters": {"track": TRACK}}))
        first = json.loads(await ws.recv())
        print("Q1:", first["token"][:110])
        bank = load_banks()[TRACK]
        for i, _ in enumerate(bank, start=1):
            await ws.send(json.dumps({"type": "prompt", "text":
                f"Answer {i}: I would approach this by keeping the answer concrete and short."}))
            reply = json.loads(await ws.recv())["token"]
            print(f"A{i} -> {reply[:90]}")
        print("turns taken:", len(bank))


asyncio.run(run())
card = None
for _ in range(20):   # the server writes the card on disconnect; give it a beat
    try:
        card = json.load(open(f"scorecards/{CALL_SID}.json"))
        break
    except (FileNotFoundError, json.JSONDecodeError):
        time.sleep(0.1)
if card is None:
    raise SystemExit("FAIL: no scorecard written")
print("scorecard:", {k: card[k] for k in ("call_sid", "track", "questions_total",
                                          "questions_answered", "done")})
ok = card["questions_answered"] == card["questions_total"] and card["done"]
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
