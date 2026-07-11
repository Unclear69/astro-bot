"""
WHATSAPP BOT WRAPPER FOR astrologer.py (Meta WhatsApp Cloud API)
==================================================================
Runs astrologer.py as a subprocess per request, feeding it birth data
+ a menu choice over stdin, and sends back the relevant section.

ENV VARS REQUIRED:
    WHATSAPP_TOKEN       - permanent access token from Meta
    WHATSAPP_PHONE_ID    - phone number ID from Meta
    WHATSAPP_VERIFY_TOKEN - any random string for webhook verification
"""

import os
import re
import sys
import json
import traceback
import subprocess
from pathlib import Path

import requests
from flask import Flask, request, jsonify

# =======================================================================
# CONFIG
# =======================================================================

WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_ID = os.environ.get("WHATSAPP_PHONE_ID", "")
VERIFY_TOKEN = os.environ.get("WHATSAPP_VERIFY_TOKEN", "")

# Log startup
print(f"[startup] TOKEN starts with: {WHATSAPP_TOKEN[:20]}...")
print(f"[startup] PHONE_ID: {WHATSAPP_PHONE_ID}")
print(f"[startup] VERIFY_TOKEN: {VERIFY_TOKEN}")

if not WHATSAPP_TOKEN:
    raise SystemExit("FATAL: WHATSAPP_TOKEN not set")
if not WHATSAPP_PHONE_ID:
    raise SystemExit("FATAL: WHATSAPP_PHONE_ID not set")
if not VERIFY_TOKEN:
    raise SystemExit("FATAL: WHATSAPP_VERIFY_TOKEN not set")

GRAPH_API_VERSION = "v25.0"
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
# FILE HELPERS
# =======================================================================

def _load(path: Path) -> dict:
    try:
        if path.exists():
            return json.loads(path.read_text())
    except Exception as e:
        print(f"[file error] loading {path}: {e}")
    return {}

def _save(path: Path, data: dict):
    try:
        path.write_text(json.dumps(data, indent=2))
    except Exception as e:
        print(f"[file error] saving {path}: {e}")

def get_chart(wa_id: str):
    return _load(CHARTS_FILE).get(wa_id)

def save_chart(wa_id: str, data: dict):
    charts = _load(CHARTS_FILE)
    charts[wa_id] = data
    _save(CHARTS_FILE, charts)
    print(f"[chart] saved for {wa_id}")

def get_state(wa_id: str):
    return _load(STATE_FILE).get(wa_id)

def set_state(wa_id: str, state: dict | None):
    states = _load(STATE_FILE)
    if state is None:
        states.pop(wa_id, None)
        print(f"[state] cleared for {wa_id}")
    else:
        states[wa_id] = state
        print(f"[state] set step={state.get('step')} for {wa_id}")
    _save(STATE_FILE, states)

# =======================================================================
# SENDING MESSAGES
# =======================================================================

def send_whatsapp_message(to: str, body: str):
    """Send a text message via WhatsApp Cloud API. Returns True on success."""
    if not body:
        print(f"[send] SKIPPED empty body to {to}")
        return False
    
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": body[:4000]},  # safety truncation
    }
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }
    
    print(f"[send] attempting to={to} len={len(body)}")
    
    try:
        resp = requests.post(SEND_URL, json=payload, headers=headers, timeout=20)
        print(f"[send] status={resp.status_code} resp={resp.text[:500]}")
        if resp.status_code == 200:
            return True
        else:
            print(f"[send] FAILED: {resp.status_code} - {resp.text}")
            return False
    except Exception as e:
        print(f"[send] EXCEPTION: {e}")
        traceback.print_exc()
        return False

def chunk_message(text: str, limit: int = 3900) -> list[str]:
    """Split long text on paragraph boundaries."""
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
    """Send multiple sections, chunking if needed."""
    for i, section in enumerate(sections):
        chunks = chunk_message(section)
        for j, chunk in enumerate(chunks):
            label = f"section {i+1}/{len(sections)} chunk {j+1}/{len(chunks)}"
            print(f"[send_sections] {label}")
            success = send_whatsapp_message(to, chunk)
            if not success:
                print(f"[send_sections] FAILED at {label}")

# =======================================================================
# ASTROLOGER SUBPROCESS
# =======================================================================

COORD_PATTERN = re.compile(
    r"(?:Using coordinates:|Latitude:)\s*(-?\d+\.?\d*)\D+?(-?\d+\.?\d*)"
)

def run_astrologer(birth: dict, menu_choice: str, wa_id: str = None) -> list[str]:
    """Run astrologer.py with birth data, return output sections."""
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

    print(f"[astrologer] running with choice={menu_choice}")

    try:
        proc = subprocess.run(
            [sys.executable, str(ASTROLOGER_PATH)],
            input=stdin_data, capture_output=True, text=True,
            timeout=60, env=env,
        )
    except subprocess.TimeoutExpired:
        print("[astrologer] TIMEOUT")
        return ["That took too long to calculate. Try again."]

    if proc.returncode != 0:
        err = proc.stderr[-500:] if proc.stderr else "(no stderr)"
        print(f"[astrologer] ERROR returncode={proc.returncode} stderr={err}")
        return [f"Something went wrong. Debug: {err}"]

    output = proc.stdout
    print(f"[astrologer] output length: {len(output)} chars")

    # Parse sections from output
    text = output.replace("\r\n", "\n")
    
    # Find the relevant part (after menu choice, before "Press Enter")
    choice_idx = text.find("Enter your choice")
    if choice_idx == -1:
        # No menu prompt - return everything
        stripped = text.strip()
        return [stripped[:3900]] if stripped else ["(No output.)"]
    
    newline_after = text.find("\n", choice_idx)
    body_start = newline_after + 1 if newline_after != -1 else len(text)
    end_idx = text.find("Press Enter", body_start)
    if end_idx == -1:
        end_idx = len(text)
    
    relevant = text[body_start:end_idx].strip()
    
    # Split into sections by === headers
    section_pattern = re.compile(r"=+\s*\n(.+?)\n=+\s*\n(.*?)(?=\n=+\s*\n|\Z)", re.DOTALL)
    sections = []
    for m in section_pattern.finditer(relevant):
        title = m.group(1).strip()
        body = m.group(2).strip()
        sections.append(f"{title}\n\n{body}" if body else title)
    
    if not sections:
        sections = [relevant[:3900]] if relevant else ["(No output for that section.)"]
    
    print(f"[astrologer] parsed {len(sections)} sections")
    
    # Save coordinates for future use
    if not have_coords and wa_id is not None:
        match = COORD_PATTERN.search(output)
        if match:
            birth["lat"] = float(match.group(1))
            birth["lon"] = float(match.group(2))
            save_chart(wa_id, birth)
    
    return sections

# =======================================================================
# CONVERSATION FLOW
# =======================================================================

STEP_PROMPTS = {
    "year": "✨ Let's build your birth chart.\n\nWhat year were you born? (e.g. 1999)",
    "month": "Month? (1-12)",
    "day": "Day? (1-31)",
    "hour": "What hour were you born? Local time, 24-hour clock (0-23)",
    "minute": "And the minute? (0-59)",
    "location": "Last one — what city and country were you born in?\n(e.g. Stockholm, Sweden)\nOr send coordinates as latitude,longitude",
}

def validate_step(step: str, text: str):
    """Returns (value, error_message)."""
    text = text.strip()
    try:
        if step == "year":
            val = int(text)
            return (val, None) if 1900 <= val <= 2026 else (None, "Year between 1900-2026, please.")
        if step == "month":
            val = int(text)
            return (val, None) if 1 <= val <= 12 else (None, "Month 1-12.")
        if step == "day":
            val = int(text)
            return (val, None) if 1 <= val <= 31 else (None, "Day 1-31.")
        if step == "hour":
            val = int(text)
            return (val, None) if 0 <= val <= 23 else (None, "Hour 0-23.")
        if step == "minute":
            val = int(text)
            return (val, None) if 0 <= val <= 59 else (None, "Minute 0-59.")
        if step == "location":
            return (text, None) if text else (None, "Please send a city and country.")
    except ValueError:
        return (None, f"Please enter a number for {step}.")
    return (None, "Unexpected step.")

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

def handle_message(wa_id: str, raw_text: str):
    """Process an incoming message. Runs in a separate thread."""
    try:
        text = raw_text.strip().lower().lstrip("/")
        print(f"[handle] from={wa_id} text='{text}'")
        
        # Check if user is mid-newchart flow
        state = get_state(wa_id)
        
        if state and text == "cancel":
            set_state(wa_id, None)
            send_whatsapp_message(wa_id, "Okay, cancelled. Send newchart to start over.")
            return
        
        if state:
            print(f"[handle] continuing newchart flow, step={state['step']}")
            step = state["step"]
            value, error = validate_step(step, raw_text)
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
            
            # All steps done
            birth = state["data"]
            set_state(wa_id, None)
            save_chart(wa_id, birth)
            send_whatsapp_message(wa_id, "🔮 Calculating your chart...")
            sections = run_astrologer(birth, MENU["today"], wa_id=wa_id)
            send_whatsapp_message(wa_id, "✅ Chart saved! Here's today's planetary weather:")
            send_sections(wa_id, sections)
            send_whatsapp_message(
                wa_id,
                "Try love, career, children, money, health, timing, yogas, "
                "luckyplanets, strengths, or fullreading any time."
            )
            return
        
        # Not in a flow - handle commands
        if text in ("start", "help", "hi", "hello"):
            print(f"[handle] sending help to {wa_id}")
            success = send_whatsapp_message(wa_id, HELP_TEXT)
            print(f"[handle] help send result: {success}")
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
        
        # Unknown command
        send_whatsapp_message(wa_id, "Not sure what you mean — send help to see what I can do.")
        
    except Exception as e:
        print(f"[handle] CRASH: {e}")
        traceback.print_exc()
        try:
            send_whatsapp_message(wa_id, "Something went wrong. Try again or send help.")
        except:
            pass

# =======================================================================
# FLASK ROUTES
# =======================================================================

@app.route("/webhook", methods=["GET"])
def verify_webhook():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    print(f"[webhook verify] mode={mode} token={'match' if token == VERIFY_TOKEN else 'MISMATCH'}")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Verification failed", 403

@app.route("/webhook", methods=["POST"])
def receive_webhook():
    data = request.get_json(silent=True) or {}
    
    try:
        entry = data["entry"][0]
        change = entry["changes"][0]["value"]
        messages = change.get("messages")
        
        if not messages:
            # Status update (delivered/read) - ignore
            return jsonify({"status": "ignored"}), 200
        
        msg = messages[0]
        wa_id = msg["from"]
        
        if msg.get("type") != "text":
            print(f"[webhook] non-text message from {wa_id}")
            send_whatsapp_message(wa_id, "I can only read text messages — try typing help.")
            return jsonify({"status": "ok"}), 200
        
        text = msg["text"]["body"]
        print(f"[webhook] RECEIVED from={wa_id} text='{text}'")
        
        # Process in main thread for simplicity (Render has time)
        handle_message(wa_id, text)
        
    except (KeyError, IndexError) as e:
        print(f"[webhook] parse error: {e}")
    except Exception as e:
        print(f"[webhook] CRASH: {e}")
        traceback.print_exc()
    
    return jsonify({"status": "ok"}), 200

@app.route("/", methods=["GET"])
def health_check():
    return "WhatsApp astrology bot is running.", 200

@app.route("/test-send", methods=["GET"])
def test_send():
    """Test endpoint: /test-send?to=PHONENUMBER&text=hello"""
    to = request.args.get("to", "")
    text = request.args.get("text", "test message")
    if not to:
        return "Missing 'to' parameter", 400
    success = send_whatsapp_message(to, text)
    return f"Send result: {success}", 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"[startup] Starting on port {port}")
    app.run(host="0.0.0.0", port=port)