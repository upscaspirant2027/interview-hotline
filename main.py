"""Interview Hotline - a dial-in mock interview over Twilio ConversationRelay.
Adapted from rishabkumar7/twilio-cr-gemini-python. Track selection via /twiml?track=job|hr|upsc.
"""
import os, json
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import Response
from dotenv import load_dotenv
from interviewer import InterviewSession, SYSTEM_PROMPT, Chat, load_banks

load_dotenv()
PORT = int(os.getenv("PORT", "8080"))
os.makedirs("scorecards", exist_ok=True)
sessions = {}
chats = {}

app = FastAPI()

def ws_url() -> str:
    domain = os.getenv("PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL")
    if not domain:
        raise ValueError("PUBLIC_URL (or RENDER_EXTERNAL_URL) environment variable not set.")
    return f"wss://{domain}/ws"

GREETINGS = {
    "job": "Hi! You've reached the Interview Hotline, a practice interview over the phone. We'll go through eight questions and you'll get feedback after each one. Let's start. Question one.",
    "hr": "Hi! You've reached the Interview Hotline, HR-round edition. Same drill: seven questions, feedback after each. Let's start. Question one.",
    "upsc": "Hi! You've reached the Interview Hotline, civil services board practice. Eight questions, feedback after each, spoken like a real board. Let's start. Question one.",
}

@app.get("/")
async def health():
    brain = os.getenv("GOOGLE_API_KEY") or os.getenv("OPENAI_API_KEY")
    return {"service": "interview-hotline", "status": "ok",
            "brain": "gemini" if os.getenv("GOOGLE_API_KEY") else ("openai-compat" if os.getenv("OPENAI_API_KEY") else "mock")}

@app.post("/twiml")
async def twiml(request: Request):
    track = request.query_params.get("track", "job")
    greeting = GREETINGS.get(track, GREETINGS["job"])
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response><Connect><ConversationRelay url="{ws_url()}" welcomeGreeting="{greeting}" ttsProvider="Google" voice="en-US-Neural2-F" transcriptionProvider="Google" speechModel="telephony">
<Parameter name="track" value="{track}"/>
</ConversationRelay></Connect></Response>"""
    return Response(content=xml, media_type="text/xml")

@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    call_sid = None
    session = None
    chat = None
    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            mtype = msg.get("type")

            if mtype == "setup":
                call_sid = msg.get("callSid", "unknown")
                params = msg.get("customParameters") or {}
                track = params.get("track", "job") if isinstance(params, dict) else "job"
                session = InterviewSession(call_sid, track)
                first_idx, first_q = session.next_question()
                session.last_sent = first_idx
                session.log("question", first_q)
                bank_brief = "; ".join(session.questions)
                chat = Chat(SYSTEM_PROMPT + f"\n\nThe question bank for this call is: {bank_brief}")
                sessions[call_sid] = session
                chats[call_sid] = chat
                await websocket.send_text(json.dumps({"type": "text", "token": f"Question {first_idx + 1} of {len(session.questions)}. {first_q}", "voice": True}))

            elif mtype == "prompt" and session:
                caller_text = msg.get("text", "")
                session.log("caller", caller_text)
                reply = chats[call_sid].reply(f"Caller said: {caller_text}")
                session.log("fo", reply)
                await websocket.send_text(json.dumps({"type": "text", "token": reply, "voice": True}))
                if session.last_sent is not None:
                    session.mark_answered(session.last_sent)
                    idx, q = session.next_question()
                    session.last_sent = idx
                    if q:
                        session.log("question", q)

            elif mtype == "dtmf" and session:
                # DTMF is reserved: v2 uses it for repeat-question or skip.
                pass

    except WebSocketDisconnect:
        if session:
            card = session.scorecard()
            with open(f"scorecards/{call_sid}.json", "w") as f:
                f.write(json.dumps(card, indent=2))

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=PORT)
