# Interview Hotline

A phone number you dial to run a full mock interview. Twilio ConversationRelay carries the
voice; the interviewer engine (question banks reused from
[interview-drill](https://github.com/upscaspirant2027/interview-drill)) drives one question
at a time, gives spoken feedback after each answer, and finishes with a spoken verdict.

Built for the Twilio Voice AI Hackathon, Track 1 (The Voice AI Agent).

- Pick a track with the webhook query: `https://<host>/twiml?track=job` (or `hr`, `upsc`)
- Every call ends with a scorecard saved to `scorecards/<callSid>.json`
- Feedback follows the honest-interviewer rule: specific, kind, not flattering

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env   # add PUBLIC_URL and your Google AI Studio key
python main.py
```

Point your Twilio number's "A CALL COMES IN" webhook at `https://<host>/twiml?track=job`.

MIT licensed.

## Run it locally

```
pip install -r requirements.txt
python main.py            # PORT defaults to 8080
```

Simulate a full call without a phone or LLM key (the built-in mock brain answers):

```
python tests/simulate_call.py upsc 8080
```

The simulator speaks the ConversationRelay protocol against `/ws`, answers every question in the track's bank, and PASSes when the server writes a complete scorecard under `scorecards/`.

## Deploy your own (one click)

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/upscaspirant2027/interview-hotline)

Render reads `render.yaml` and asks you for exactly one value: a free LLM API key (a Groq key from console.groq.com works). Everything else is preset to Groq's OpenAI-compatible endpoint, and your copy runs the real interviewer, not the mock brain.

## Live deployment

A reference instance runs on Render's free tier (sleeps when idle; the first request after a gap can take ~50 seconds to wake):

- Health check: https://interview-hotline.onrender.com/
- The interview itself runs over Twilio ConversationRelay, so a live URL alone is not demoable; point your own Twilio number's webhook at it.

It serves the built-in mock brain until an `OPENAI_API_KEY` (any OpenAI-compatible key, e.g. Groq) or `GOOGLE_API_KEY` (Gemini) env var is set on the service.
