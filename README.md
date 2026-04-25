# Mystery Agent

A small Flask-based detective agent that uses OpenRouter to drive a reasoning loop for suspect analysis.

## Project overview

- `app.py` runs a Flask web app with a streaming endpoint for step-by-step agent output.
- `cases.json` contains mystery cases, suspects, and associated clue hints.
- `templates/index.html` provides a browser UI that displays LLM actions, reasoning logs, tool outputs, and the final conclusion.

## How it works

1. The app loads a case from `cases.json`.
2. The user asks a question in the browser UI.
3. The app sends prompts to OpenRouter, asking the LLM to return an action and a short reasoning thought.
4. The agent either:
   - `THINK`: logs a reasoning step,
   - `TOOL`: queries local case data for suspects or clues,
   - `FINAL`: generates a final detective conclusion.
5. The UI updates live through Server-Sent Events.

## Requirements

- Python 3.10+ (or compatible)
- `Flask`
- `requests`
- `python-dotenv`

## Installation

```bash
python -m pip install flask requests python-dotenv
```

## Setup

1. Create a `.env` file in the project root.
2. Add your OpenRouter API key and optionally the model name:

```env
OPENROUTER_API_KEY=your_api_key_here
OPENROUTER_MODEL=meta-llama/llama-3.1-8b-instruct
```

## Run the app

```bash
python app.py
```

Then open:

```text
http://127.0.0.1:5000/
```

## Available cases

- `museum_theft`: Museum Artifact Theft
- `bank_heist`: Bank Night Heist
- `gallery_intrusion`: Gallery After-Hours Break In
- `harbor_smuggling`: Harbor Smuggling Ring

## Customizing cases

Edit `cases.json` to add or update cases. Each case should include:

- `title`: case title
- `suspects`: map of suspect names to clue text

## Notes

- The app currently uses a simple action parser to capture LLM decisions and reasoning.
- The browser log now displays both the LLM action and the short reasoning thought for each step.

## File structure

- `app.py`: application and agent logic
- `cases.json`: case definitions and suspects
- `templates/index.html`: web interface
- `.env`: environment variables (not committed)

## Youtube
https://youtu.be/V6848pzI6zg
