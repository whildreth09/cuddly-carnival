# Empathetic Lifeline

A simple command line chatbot that adapts to a user's tone and remembers the
mood from the previous session.  Users can select the AI's gender and ethnicity
persona, which is remembered across runs.  Each conversation is tagged with a
session ID and logged locally for reference.

## Usage

Run the chatbot from the command line:
```bash
python empathetic_lifeline.py
```

Optional: install the VADER sentiment analyzer for improved tone detection:
```bash
pip install vaderSentiment>=3.3.2
```

All conversation data is stored locally in `user_data.json`, and per-session
logs are written to the `logs/` directory.  This project is for demonstration
and is **not** a substitute for professional mental health support.
