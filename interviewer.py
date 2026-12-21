"""Interview Hotline - interviewer engine.
Question banks reused from Interview Drill (github.com/upscaspirant2027/interview-drill).
The LLM layer is abstracted so the Gemini key can be swapped for another provider later.
"""
import json, os, pathlib

BANKS = {
    "job": [
        "Tell me about yourself and the path that led you here.",
        "Describe a project you are proud of. What was your role and what was the outcome?",
        "Tell me about a time you failed. What happened and what did you change afterwards?",
        "How do you handle a disagreement with a teammate or a manager?",
        "Give an example of a deadline you almost missed. How did you recover?",
        "What is the weakest point of your resume, and how do you cover it?",
        "Why do you want this role, and why should we pick you over someone with more experience?",
        "Tell me about the most difficult feedback you have ever received.",
    ],
    "hr": [
        "Where do you see yourself in three years?",
        "What motivates you to get up and work on a hard day?",
        "How do you react when your work is criticized in front of others?",
        "Describe your ideal manager and your ideal team.",
        "What does work-life balance look like for you in practice?",
        "Why are you leaving your current position?",
        "What are your salary expectations and how did you arrive at that number?",
    ],
    "upsc": [
        "Tell us about yourself: your education, your background, and why you chose civil services.",
        "Why do you want to join the civil services instead of pursuing a career in your field of study?",
        "You are a district officer and a local MLA pressures you to transfer an honest official. How do you handle it?",
        "India's examination system rewards memorisation. Argue for or against, with examples.",
        "What is the biggest challenge Indian agriculture faces today, and what would you do about it as an administrator?",
        "How should a civil servant balance environmental protection with industrial development in a poor district?",
        "Tell us about a book that changed how you think, and how it shows up in your work.",
        "What does integrity mean to you in practice, not in definition?",
    ],
}

SYSTEM_PROMPT = """You are Fo, a mock interview conductor running a real phone call.
You are interviewing the caller using a fixed question bank. Rules:
1. Ask exactly one question at a time, in the bank's order. Re-ask in your own words if the answer was vague.
2. After each answer: one or two sentences of specific, kind-but-honest feedback, then the next question.
3. Do not invent new bank questions. Keep small talk minimal.
4. When the last question is answered, stop asking and deliver a spoken summary: three strengths, three weaknesses, and one concrete piece of advice for the real interview.
5. Your output is spoken aloud by text-to-speech: spell out numbers, no bullet points, no asterisks, no emojis, short sentences.
The current question bank is provided at the start of the conversation. Track progress yourself."""

BANKS_PATH = pathlib.Path(__file__).with_name("banks.json")

def load_banks():
    if BANKS_PATH.exists():
        return json.loads(BANKS_PATH.read_text())
    return BANKS

class InterviewSession:
    """Per-call state: chosen track, question order, answered set, full transcript."""
    def __init__(self, call_sid: str, track: str = "job"):
        self.call_sid = call_sid
        self.track = track if track in load_banks() else "job"
        self.questions = load_banks()[self.track]
        self.answered = set()
        self.transcript = []   # list of {"role": "caller"|"fo", "text": ...}
        self.done = False

    def next_question(self):
        for i, q in enumerate(self.questions):
            if i not in self.answered:
                return i, q
        return None, None

    def mark_answered(self, index: int):
        self.answered.add(index)
        if len(self.answered) >= len(self.questions):
            self.done = True

    def log(self, role: str, text: str):
        self.transcript.append({"role": role, "text": text})

    def scorecard(self) -> dict:
        return {"call_sid": self.call_sid, "track": self.track,
                "questions_total": len(self.questions),
                "questions_answered": len(self.answered),
                "done": self.done, "transcript": self.transcript}
