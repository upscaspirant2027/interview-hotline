"""Interview Hotline - a dial-in mock interview over Twilio ConversationRelay.
Adapted from rishabkumar7/twilio-cr-gemini-python. Track selection via /twiml?track=job|hr|upsc.
"""
import os, json, asyncio
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import Response
from dotenv import load_dotenv
from interviewer import InterviewSession, SYSTEM_PROMPT, load_banks

load_dotenv()
PORT = int(os.getenv("PORT", "8080"))
DOMAIN = os.getenv("PUBLIC_URL")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not DOMAIN:
    raise ValueError("PUBLIC_URL environment variable not set.")

WS_URL = f"wss://{DOMAIN}/ws"
GREETINGS = {
    "job": "Hi! You've reached the Interview Hotline, a practice interview over the phone. We'll go through eight questions and you'll get feedback after each one. Let's start. Question one.",
    "hr": "Hi! You've reached the Interview Hotline, HR-round edition. Same drill: seven questions, feedback after each. Let's start. Question one.",
    "upsc": "Hi! You've reached the Interview Hotline, civil services board practice. Eight questions, feedback after each, spoken like a real board. Let's start. Question one.",
}

app = FastAPI()
sessions = {}

try:
    from google import genai
    client = genai.Client(api_key=GOOGLE_API_KEY) if GOOGLE_API_KEY else None
except Exception:
    client = None

def llm_respond(chat_session, user_text: str) -> str:
    if client is None:
        return "The interview brain is not configured yet. Please check the API key."
    return chat_session.send_message(user_text).text

@app.post("/twiml")
async def twiml(request: Request):
    track = request.query_params.get("track", "job")
    greeting = GREETINGS.get(track, GREETINGS["job"])
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response><Connect><ConversationRelay url="{WS_URL}" welcomeGreeting="{greeting}" ttsProvider="Google" voice="en-US-Neural2-F" transcriptionProvider="Google" speechModel="telephony" /></Connect></Response>"""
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
                session = InterviewSession(call_sid, track)
                first_idx, first_q = session.next_question()
                bank_brief = "; ".join(session.questions)
                if client:
                    chat = client.chats.create(model="gemini-2.5-flash", config={"system_instruction": SYSTEM_PROMPT + f"\n\nThe question bank for this call is: {bank_brief}"})
                sessions[call_sid] = session
                await websocket.send_text(json.dumps({"type": "text", "token": f"Question {first_idx + 1} of {len(session.questions)}. {first_q}", "voice": True}))

            elif mtype == "prompt" and session:
                caller_text = msg.get("text", "")
                session.log("caller", caller_text)
                reply = llm_respond(chat, f"Caller said: {caller_text}")
                session.log("fo", reply)
                await websocket.send_text(json.dumps({"type": "text", "token": reply, "voice": True}))

            elif mtype == "dtmf" and session:
                # DTMF is reserved: v2 uses it for repeat-question or skip.
                pass

    except WebSocketDisconnect:
        if session:
            card = session.scorecard()
            with open(f"scorecards/{call_sid}.json", "w") as f:
                f.write(json.dumps(card, indent=2))
