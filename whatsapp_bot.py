"""
WHATSAPP BOT WRAPPER FOR astrologer.py (Meta WhatsApp Cloud API)
==================================================================
Same idea as the Telegram version: runs astrologer.py as a subprocess per
request, feeding it birth data + a menu choice over stdin, and sends back
the relevant section. The difference is WhatsApp works over an HTTPS
webhook instead of long-polling, so this is a small Flask app instead of
a standalone script.

SETUP (see WHATSAPP_SETUP.md for the full walkthrough):
    pip install -r requirements.txt

    Environment variables required:
        WHATSAPP_TOKEN       - access token from Meta for Developers
        WHATSAPP_PHONE_ID    - the "Phone number ID" for your test number
        WHATSAPP_VERIFY_TOKEN - any string you make up yourself, used to
                                 prove Meta's webhook calls are legitimate

RUN LOCALLY (for testing with ngrok):
    python whatsapp_bot.py

RUN IN PRODUCTION (e.g. on Render):
    gunicorn whatsapp_bot:app
"""

import os
import re
import json
import threading
import subprocess
from pathlib import Path

import requests
from flask import Flask, request, jsonify

# =======================================================================
# CONFIG
# =======================================================================

WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN")
WHATSAPP_PHONE_ID = os.environ.get("WHATSAPP_PHONE_ID")
VERIFY_TOKEN = os.environ.get("WHATSAPP_VERIFY_TOKEN")

for name, val in [("WHATSAPP_TOKEN", WHATSAPP_TOKEN),
                   ("WHATSAPP_PHONE_ID", WHATSAPP_PHONE_ID),
                   ("WHATSAPP_VERIFY_TOKEN", VERIFY_TOKEN)]:
    if not val:
        raise SystemExit(f"Missing required environment variable: {name}")

GRAPH_API_VERSION = "v21.0"  # bump this if Meta deprecates it later
SEND_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{WHATSAPP_PHONE_ID}/messages"

ASTROLOGER_PATH = Path(__file__).parent / "astrologer.py"
CHARTS_FILE = Path(__file__).parent / "saved_charts.json"
STATE_FILE = Path(__file__).parent / "conversation_state.json"

MENU = {
    "fullreading": "1",
    "health": "2",
    "money": "3",
    "love": "4",
    "children": "5",
    "career": "6",
    "timing": "7",
    "strengths": "8",
    "today": "9",
    "yogas": "10",
    "luckyplanets": "11",
}

STEPS = ["year", "month", "day", "hour", "minute", "location"]

app = Flask(__name__)

# =======================================================================
# PERSISTENT PER-USER DATA (birth charts + where each user is in /newchart)
# =======================================================================

_lock = threading.Lock()

def _load(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text())
    return {}

def _save(path: Path, data: dict):
    path.write_text(json.dumps(data, indent=2))

def get_chart(wa_id: str):
    with _lock:
        return _load(CHARTS_FILE).get(wa_id)

def save_chart(wa_id: str, data: dict):
    with _lock:
        charts = _load(CHARTS_FILE)
        charts[wa_id] = data
        _save(CHARTS_FILE, charts)

def get_state(wa_id: str):
    with _lock:
        return _load(STATE_FILE).get(wa_id)

def set_state(wa_id: str, state: dict | None):
    with _lock:
        states = _load(STATE_FILE)
        if state is None:
            states.pop(wa_id, None)
        else:
            states[wa_id] = state
        _save(STATE_FILE, states)

# =======================================================================
# SENDING MESSAGES
# =======================================================================

def send_whatsapp_message(to: str, body: str):
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": body},
    }
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}"}
    try:
        resp = requests.post(SEND_URL, json=payload, headers=headers, timeout=20)
        print(f"[send] to={to} status={resp.status_code} body={resp.text[:200]}")
        if resp.status_code >= 300:
            print(f"[send error] {resp.status_code}: {resp.text}")
    except Exception as e:
        print(f"[send exception] {e}")

def chunk_message(text: str, limit: int = 3900) -> list[str]:
    """WhatsApp's hard limit is 4096 chars; split long sections on blank
    lines so we never cut a sentence in half."""
    if len(text) <= limit:
        return [text]
    parts, current = [], ""
    for paragraph in text.split("\n\n"):
        candidate = f"{current}\n\n{paragraph}" if current else paragraph
        if len(candidate) > limit and current:
            parts.append(current)
            current = paragraph
        else:
            current = candidate
    if current:
        parts.append(current)
    return parts

def send_sections(to: str, sections: list[str]):
    for section in sections:
        for chunk in chunk_message(section):
            send_whatsapp_message(to, chunk)

# =======================================================================
# RUN astrologer.py AS A SUBPROCESS AND PARSE ITS OUTPUT INTO SECTIONS
# =======================================================================

COORD_PATTERN = re.compile(
    r"(?:Using coordinates:|Latitude:)\s*(-?\d+\.?\d*)\D+?(-?\d+\.?\d*)"
)
SECTION_PATTERN = re.compile(r"=+\s*\n(.+?)\n=+\s*\n(.*?)(?=\n=+\s*\n|\Z)", re.DOTALL)

def parse_sections(full_output: str) -> list[str]:
    text = full_output.replace("\r\n", "\n")
    choice_idx = text.find("Enter your choice")
    if choice_idx == -1:
        return [text.strip()[-3900:]] if text.strip() else ["(No output.)"]
    newline_after = text.find("\n", choice_idx)
    body_start = newline_after + 1 if newline_after != -1 else len(text)
    end_idx = text.find("Press Enter to return", body_start)
    if end_idx == -1:
        end_idx = len(text)
    relevant = text[body_start:end_idx]
    sections = []
    for m in SECTION_PATTERN.finditer(relevant):
        title, body = m.group(1).strip(), m.group(2).strip()
        if not title:
            continue
        sections.append(f"{title}\n\n{body}" if body else title)
    if not sections:
        stripped = relevant.strip()
        return [stripped[:3900]] if stripped else ["(No output for that section.)"]
    return sections

def run_astrologer(birth: dict, menu_choice: str, wa_id: str = None) -> list[str]:
    have_coords = "lat" in birth and "lon" in birth
    location_line = f"{birth['lat']},{birth['lon']}" if have_coords else birth["location"]

    stdin_data = "\n".join([
        str(birth["year"]), str(birth["month"]), str(birth["day"]),
        str(birth["hour"]), str(birth["minute"]),
        location_line, menu_choice, "q",
    ]) + "\n"

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    try:
        proc = subprocess.run(
            ["python", str(ASTROLOGER_PATH)],
            input=stdin_data, capture_output=True, text=True,
            timeout=60, env=env,
        )
    except subprocess.TimeoutExpired:
        return ["That took too long to calculate (location lookup may be down). Try again in a moment."]

    if proc.returncode != 0:
        return [f"Something went wrong generating that. (debug: {proc.stderr[-500:]})"]

    output = proc.stdout

    if not have_coords and wa_id is not None:
        match = COORD_PATTERN.search(output)
        if match:
            birth["lat"] = float(match.group(1))
            birth["lon"] = float(match.group(2))
            save_chart(wa_id, birth)

    return parse_sections(output)

# =======================================================================
# CONVERSATION LOGIC (the /newchart step-by-step flow, WhatsApp has no
# native multi-step form, so we track "what step is this user on" ourselves)
# =======================================================================

STEP_PROMPTS = {
    "year": "✨ Let's build your birth chart.\n\nWhat year were you born? (e.g. 1999)",
    "month": "Month? (1-12)",
    "day": "Day? (1-31)",
    "hour": "What hour were you born? Local time, 24-hour clock (0-23)",
    "minute": "And the minute? (0-59)",
    "location": "Last one — what city and country were you born in? (e.g. Stockholm, Sweden) — or send coordinates as latitude,longitude",
}

def validate_step(step: str, text: str):
    """Returns (value, error_message). value is None if invalid."""
    text = text.strip()
    if step == "year":
        return (int(text), None) if text.isdigit() else (None, "Just the year, digits only — e.g. 1999")
    if step == "month":
        return (int(text), None) if text.isdigit() and 1 <= int(text) <= 12 else (None, "Month as a number 1-12, please.")
    if step == "day":
        return (int(text), None) if text.isdigit() and 1 <= int(text) <= 31 else (None, "Day as a number 1-31, please.")
    if step == "hour":
        return (int(text), None) if text.isdigit() and 0 <= int(text) <= 23 else (None, "Hour 0-23 (e.g. 14 for 2pm).")
    if step == "minute":
        return (int(text), None) if text.isdigit() and 0 <= int(text) <= 59 else (None, "Minute 0-59.")
    if step == "location":
        return (text, None) if text else (None, "Please send a city and country.")
    return (None, "Unexpected step.")

def handle_newchart_step(wa_id: str, text: str):
    state = get_state(wa_id)
    step = state["step"]
    value, error = validate_step(step, text)
    if error:
        send_whatsapp_message(wa_id, error)
        return

    state["data"][step] = value
    next_idx = STEPS.index(step) + 1

    if next_idx < len(STEPS):
        next_step = STEPS[next_idx]
        state["step"] = next_step
        set_state(wa_id, state)
        send_whatsapp_message(wa_id, STEP_PROMPTS[next_step])
        return

    # All steps done - save the chart and show today's weather
    birth = state["data"]
    set_state(wa_id, None)
    save_chart(wa_id, birth)
    send_whatsapp_message(wa_id, "🔮 Calculating your chart...")
    sections = run_astrologer(birth, MENU["today"], wa_id=wa_id)
    send_whatsapp_message(wa_id, "✅ Chart saved! Here's today's planetary weather as a first look:")
    send_sections(wa_id, sections)
    send_whatsapp_message(
        wa_id,
        "Try love, career, children, money, health, timing, yogas, "
        "luckyplanets, strengths, or fullreading any time."
    )

HELP_TEXT = (
    "🔮 Vedic Birth Chart Bot\n\n"
    "newchart - create or redo your birth chart\n"
    "today - today's planetary weather\n"
    "love - relationships & marriage\n"
    "career - your career path\n"
    "money - wealth & finances\n"
    "health - health & body\n"
    "children - children & creativity\n"
    "timing - what's happening now & what's next\n"
    "strengths - your strongest traits and growth areas\n"
    "yogas - special combinations in your chart\n"
    "luckyplanets - which planets help or challenge you\n"
    "fullreading - your complete reading, everything\n"
)

def handle_incoming_text(wa_id: str, raw_text: str):
    text = raw_text.strip().lower().lstrip("/")

    # If mid-conversation (doing /newchart), treat this message as the answer
    # to the current step, unless they're cancelling.
    state = get_state(wa_id)
    if state and text != "cancel":
        handle_newchart_step(wa_id, raw_text)
        return
    if state and text == "cancel":
        set_state(wa_id, None)
        send_whatsapp_message(wa_id, "Okay, cancelled. Send newchart to start over.")
        return

    if text in ("start", "help"):
        send_whatsapp_message(wa_id, HELP_TEXT)
        return

    if text == "newchart":
        set_state(wa_id, {"step": STEPS[0], "data": {}})
        send_whatsapp_message(wa_id, STEP_PROMPTS[STEPS[0]])
        return

    if text in MENU:
        birth = get_chart(wa_id)
        if not birth:
            send_whatsapp_message(wa_id, "You haven't made a chart yet — send newchart to get started.")
            return
        send_whatsapp_message(wa_id, "🔮 One moment...")
        sections = run_astrologer(birth, MENU[text], wa_id=wa_id)
        send_sections(wa_id, sections)
        return

    send_whatsapp_message(wa_id, "Not sure what you mean — send help to see what I can do.")

# =======================================================================
# FLASK ROUTES
# =======================================================================

@app.route("/webhook", methods=["GET"])
def verify_webhook():
    """Meta calls this once, when you save the webhook URL in the dashboard,
    to prove you actually control this server."""
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Verification failed", 403

@app.route("/webhook", methods=["POST"])
def receive_webhook():
    """Meta calls this every time a message comes in. We ack immediately
    and do the actual work in a background thread, since replies are sent
    via a separate outbound API call, not the webhook response itself."""
    data = request.get_json(silent=True) or {}
    try:
        entry = data["entry"][0]
        change = entry["changes"][0]["value"]
        messages = change.get("messages")
        if not messages:
            # This is a status update (delivered/read), not a new message - ignore it.
            return jsonify({"status": "ignored"}), 200
        msg = messages[0]
        wa_id = msg["from"]
        if msg.get("type") != "text":
            threading.Thread(
                target=send_whatsapp_message,
                args=(wa_id, "I can only read text messages right now — try typing help."),
            ).start()
            return jsonify({"status": "ok"}), 200
        text = msg["text"]["body"]
        print(f"[incoming] from={wa_id} text={text}")
        threading.Thread(target=handle_incoming_text, args=(wa_id, text)).start()
    except (KeyError, IndexError):
        pass  # malformed/unexpected payload shape - nothing to do
    return jsonify({"status": "ok"}), 200

@app.route("/", methods=["GET"])
def health_check():
    return "WhatsApp astrology bot is running.", 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
