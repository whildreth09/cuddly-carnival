#!/usr/bin/env python3
"""A simple empathetic lifeline chatbot.

The chatbot adapts to tone using the VADER sentiment analyzer when available,
falling back to a tiny built-in lexicon.  It remembers each user's last mood
and allows them to pick an AI persona (gender and ethnicity) that is recalled
for future sessions.  Every run is tracked with a session ID and logged to the
``logs/`` directory.

This tool is **not** a substitute for professional mental health support.
If you are in crisis, please contact local emergency services.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import datetime
import uuid
from typing import Dict, Any, Optional

try:  # sentiment analysis
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
except Exception:  # pragma: no cover - fallback if library missing
    SentimentIntensityAnalyzer = None

DATA_FILE = "user_data.json"

POSITIVE_WORDS = {"good", "great", "awesome", "happy", "fantastic", "love", "excellent"}
NEGATIVE_WORDS = {"bad", "sad", "terrible", "awful", "hate", "angry", "upset"}

def load_user_data() -> Dict[str, Dict[str, str]]:
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_user_data(data: Dict[str, Dict[str, str]]) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

@dataclass
class Persona:
    gender: str = "non-binary"
    ethnicity: str = "unspecified"


@dataclass
class Lifeline:
    name: str
    session_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    data: Dict[str, Dict[str, Any]] = field(default_factory=load_user_data)
    analyzer: Optional[SentimentIntensityAnalyzer] = field(init=False, default=None)
    log_path: str = field(init=False)
    persona: Persona = field(init=False)

    def __post_init__(self) -> None:
        if SentimentIntensityAnalyzer is not None:
            self.analyzer = SentimentIntensityAnalyzer()
        os.makedirs("logs", exist_ok=True)
        self.log_path = os.path.join("logs", f"session_{self.session_id}.log")

    # --- persona and greetings -------------------------------------------------
    def _choose_persona(self) -> Persona:
        user_record = self.data.setdefault(self.name, {})
        persona_data = user_record.get("persona")
        if persona_data:
            return Persona(**persona_data)
        gender = input("Choose the AI's gender (male/female/non-binary): ").strip().lower() or "non-binary"
        ethnicity = input("Choose the AI's ethnicity: ").strip() or "unspecified"
        persona = Persona(gender=gender, ethnicity=ethnicity)
        user_record["persona"] = persona.__dict__
        save_user_data(self.data)
        return persona

    def greet(self) -> None:
        self.persona = self._choose_persona()
        user_record = self.data.setdefault(self.name, {})
        last_mood = user_record.get("last_mood")

        pronoun = {
            "male": "he/him",
            "female": "she/her",
            "non-binary": "they/them",
        }.get(self.persona.gender, "they/them")
        greeting = (
            f"You are chatting with your {self.persona.ethnicity} {self.persona.gender} AI companion"
            f" ({pronoun})."
        )
        print(greeting)
        self.log("lifeline", greeting)

        if last_mood == "positive":
            msg = f"Welcome back, {self.name}! Ready for more good vibes?"
        elif last_mood == "negative":
            msg = f"Hey {self.name}, I'm here for you. How are you feeling today?"
        else:
            msg = f"Hello {self.name}, nice to see you again. What's on your mind?"
        print(msg)
        self.log("lifeline", msg)

    # --- tone analysis --------------------------------------------------------
    def analyze_tone(self, text: str) -> str:
        if self.analyzer:
            score = self.analyzer.polarity_scores(text)["compound"]
            if score >= 0.05:
                return "positive"
            if score <= -0.05:
                return "negative"
            return "neutral"

        words = set(text.lower().split())
        pos_hits = len(words & POSITIVE_WORDS)
        neg_hits = len(words & NEGATIVE_WORDS)
        if pos_hits > neg_hits:
            return "positive"
        if neg_hits > pos_hits:
            return "negative"
        return "neutral"

    # --- responses and logging -------------------------------------------------
    def log(self, speaker: str, text: str) -> None:
        timestamp = datetime.utcnow().isoformat()
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(f"{timestamp} {speaker}: {text}\n")

    def respond(self, text: str) -> str:
        mood = self.analyze_tone(text)
        self.data.setdefault(self.name, {})["last_mood"] = mood
        save_user_data(self.data)

        if mood == "positive":
            reply = "That's awesome to hear! Keep that energy going!"
        elif mood == "negative":
            reply = "I'm sorry things are tough. I'm here to listen."
        else:
            reply = "Thanks for sharing. Tell me more."

        self.log("lifeline", reply)
        return reply


if __name__ == "__main__":
    user_name = input("What's your name? ")
    lifeline = Lifeline(user_name)
    print(f"Session ID: {lifeline.session_id}")
    lifeline.greet()
    print("Type 'quit' to end the conversation.\n")

    while True:
        try:
            message = input("You: ")
        except (EOFError, KeyboardInterrupt):
            message = "quit"
        if message.strip().lower() == "quit":
            lifeline.log("user", "quit")
            farewell = "Take care! Talk to you soon."
            print(farewell)
            lifeline.log("lifeline", farewell)
            break
        lifeline.log("user", message)
        reply = lifeline.respond(message)
        print(f"Lifeline: {reply}")
