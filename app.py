import os
import json
import time
import requests
from flask import Flask, render_template, request, Response
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.1-8b-instruct")

app = Flask(__name__)

# -----------------------
# CASES
# -----------------------
with open("cases.json", "r") as f:
    CASES = json.load(f)


# -----------------------
# TOOLS
# -----------------------
def get_suspects(case_id):
    return list(CASES[case_id]["suspects"].keys())

def get_clues(case_id):
    return CASES[case_id]["suspects"]


def get_case_summary(case_id):
    case = CASES[case_id]
    return {
        "title": case["title"],
        "suspect_count": len(case["suspects"]),
        "suspects": list(case["suspects"].keys())
    }


def select_tool(user_input):
    lower = user_input.lower()

    if any(k in lower for k in ["alibi", "camera", "gps", "log", "badge", "entry", "shift", "seen", "sight", "footprint", "fingerprint", "phone", "signal", "maintenance", "security"]):
        return "get_clues"
    if any(k in lower for k in ["who", "suspect", "person", "name", "names", "profiles"]):
        return "get_suspects"
    return "get_case_summary"


# -----------------------
# OPENROUTER CALL (SAFE)
# -----------------------
def call_llm(prompt):

    def parse_response(content):
        if not isinstance(content, str):
            return "THINK", ""

        lines = [line.strip() for line in content.strip().splitlines() if line.strip()]
        action = ""
        thought = ""

        for line in lines:
            if line.upper().startswith("ACTION:"):
                action = line.split(":", 1)[1].strip().upper()
                continue
            if line.upper().startswith("THOUGHT:"):
                thought = line.split(":", 1)[1].strip()
                continue

        if not action and lines:
            first = lines[0].split()[0].upper()
            if first in {"THINK", "TOOL", "FINAL"}:
                action = first
                thought = " ".join(lines[0].split()[1:]).strip()

        if action not in {"THINK", "TOOL", "FINAL"}:
            action = "THINK"

        return action, thought

    url = "https://openrouter.ai/api/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost",
        "X-Title": "Mystery Agent"
    }

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": """
You are a detective reasoning agent.

Answer with two lines only.
The first line must begin with ACTION: followed by THINK, TOOL, or FINAL.
The second line must begin with THOUGHT: followed by a short reasoning summary.
Do not include extra punctuation outside these fields.
"""
            },
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.2
    }

    try:
        res = requests.post(url, headers=headers, json=payload, timeout=20)
        res.raise_for_status()
        data = res.json()
        content = data["choices"][0]["message"]["content"]
        return parse_response(content)
    except Exception:
        return "THINK", ""


# -----------------------
# AGENT LOOP (FIXED + STABLE)
# -----------------------
def run_agent(user_input, case_id):

    case = CASES[case_id]

    state = f"""
CASE: {case['title']}
QUESTION: {user_input}
CLUES: {json.dumps(case['suspects'], indent=2)}
"""

    yield {"type": "thinking", "text": "🕵️ Starting investigation..."}
    time.sleep(0.4)

    memory = ""
    layers = ["Evidence", "Alibi", "Suspect", "Summary", "Final"]
    tool_map = {
        "get_suspects": get_suspects,
        "get_clues": get_clues,
        "get_case_summary": get_case_summary
    }

    for step in range(10):

        action, thought = call_llm(state + memory)

        yield {"type": "llm", "action": action, "text": thought}
        time.sleep(0.2)

        # ---------------- THINK ----------------
        if action == "THINK":
            layer = layers[min(step, len(layers) - 1)]
            reason = thought or f"Layered reasoning: {layer} analysis..."
            yield {
                "type": "thinking",
                "text": f"🧠 {reason}"
            }

            memory += f"\n[THINK:{layer}:{reason}]"
            continue

        # ---------------- TOOL ----------------
        if action == "TOOL":
            tool_name = select_tool(user_input)
            result = tool_map[tool_name](case_id)

            yield {
                "type": "tool",
                "name": tool_name,
                "output": result
            }

            memory += f"\n[TOOL:{tool_name}:{thought}:{result}]"
            continue

        # ---------------- FINAL ----------------
        if action == "FINAL":

            final_prompt = state + memory + "\nGive final detective conclusion clearly."

            headers = {
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost",
                "X-Title": "Mystery Agent"
            }

            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json={
                    "model": MODEL,
                    "messages": [
                        {"role": "user", "content": final_prompt}
                    ],
                    "temperature": 0.2
                },
                timeout=20
            )

            final = response.json()["choices"][0]["message"]["content"]

            yield {
                "type": "final",
                "answer": final
            }
            return

    final_prompt = state + memory + "\nGive final detective conclusion clearly."
    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost",
                "X-Title": "Mystery Agent"
            },
            json={
                "model": MODEL,
                "messages": [
                    {"role": "user", "content": final_prompt}
                ],
                "temperature": 0.2
            },
            timeout=20
        )
        response.raise_for_status()
        final = response.json()["choices"][0]["message"]["content"]
    except Exception:
        final = "No conclusion reached"

    yield {"type": "final", "answer": final}


# -----------------------
# STREAM
# -----------------------
@app.route("/stream")
def stream():

    case_id = request.args.get("case", "museum_theft")
    q = request.args.get("q", "")

    def event_stream():
        for event in run_agent(q, case_id):
            yield f"data: {json.dumps(event)}\n\n"
            time.sleep(0.1)

    return Response(event_stream(), mimetype="text/event-stream")


# -----------------------
# UI
# -----------------------
@app.route("/")
def home():
    return render_template("index.html", cases=CASES)


if __name__ == "__main__":
    app.run(debug=True)