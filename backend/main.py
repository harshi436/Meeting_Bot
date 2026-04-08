from fastapi import FastAPI, UploadFile, File, Request, Body
from fastapi.responses import JSONResponse
from backend.services.transcription import transcribe_audio
#from backend.services.summarization import summarize_text
from backend.services.recall_service import create_meeting_bot
from backend.services.file_utils import save_recording
from dotenv import load_dotenv  # ← ADD
from backend.services.recall_service import create_meeting_bot, get_bot_status, get_recording_url
from backend.services.file_utils import save_recording


from backend.services.summarization import generate_meeting_report
from backend.services.report_generator import create_pdf_report





import uuid
import re

import json
import os
import requests
import time

load_dotenv(override=True)  # ← ADD — loads .env file

app = FastAPI(title="Multilingual Audio Summarizer + Meeting Bot API")

RECALL_API_KEY = os.getenv("RECALL_API_KEY")
RECALL_REGION  = os.getenv("RECALL_REGION", "us-west-2")
WEBHOOK_URL    = os.getenv("WEBHOOK_URL")

print("🔗 WEBHOOK_URL :", WEBHOOK_URL)
print("🔑 API Key     :", RECALL_API_KEY[:8] + "..." if RECALL_API_KEY else "NOT SET")
print("🌍 Region      :", RECALL_REGION)


def detect_language(text):
    if any('\u0900' <= char <= '\u097F' for char in text):
        return "hi"
    return "en"


from fastapi import UploadFile, File
from fastapi.responses import JSONResponse
import json








@app.post("/process-audio")
async def process_audio(file: UploadFile = File(...)):
    try:
        # ---------------- STEP 1: Transcribe Audio ----------------
        transcript_path = transcribe_audio(file)

        with open(transcript_path, "r", encoding="utf-8") as f:
            transcript_data = json.load(f)

        transcript_text = transcript_data.get("text", "")

        if not transcript_text:
            return JSONResponse(
                {"error": "Transcript is empty"},
                status_code=400
            )

        # ---------------- STEP 2: Generate FINAL Meeting JSON ----------------
        meeting_json_str = generate_meeting_report(transcript_text)

        try:
            meeting_json = json.loads(meeting_json_str)
        except json.JSONDecodeError:
            return JSONResponse(
                {
                    "error": "Invalid JSON returned by AI",
                    "raw_output": meeting_json_str
                },
                status_code=500
            )

        # ---------------- STEP 3: Save FINAL JSON ----------------
        report_id = str(uuid.uuid4())
        os.makedirs("reports", exist_ok=True)

        final_json_path = f"reports/{report_id}_meeting.json"

        with open(final_json_path, "w", encoding="utf-8") as f:
            json.dump(meeting_json, f, indent=4, ensure_ascii=False)

        # ---------------- STEP 4: Generate PDF ----------------
        pdf_path = create_pdf_report(meeting_json, report_id)

        # ---------------- RESPONSE ----------------
        return JSONResponse({
            "message": "✅ Meeting processed successfully",
            "final_meeting_json": final_json_path,
            "pdf_report": pdf_path
        })

    except Exception as e:
        return JSONResponse(
            {"error": str(e)},
            status_code=500
        )
    



@app.post("/start-bot")
async def start_bot(meeting_url: str = Body(..., embed=True)):
    try:
        result = create_meeting_bot(meeting_url)
        bot_id = result.get("id")
        print(f"\n✅ Bot created! ID: {bot_id}")
        print(f"👉 Please ADMIT the bot in your meeting.\n")
        return JSONResponse({
            "message": "✅ Bot sent! Please ADMIT the bot in your meeting.",
            "bot_id": bot_id,
            "full_response": result
        })
    except Exception as e:
        print(f"❌ Error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)

"""
“Tell me current situation”
👉 Snapshot (current state)
"""
@app.get("/bot-status/{bot_id}")
async def bot_status(bot_id: str):
    try:
        data = get_bot_status(bot_id)
        recording_url = get_recording_url(bot_id)
        return JSONResponse({
            "bot_id": bot_id,
            "status": data.get("status_changes", [])[-1] if data.get("status_changes") else {},
            "recording_url": recording_url,
        })
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/recall-webhook")
async def recall_webhook(request: Request):
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON"}, status_code=400)

    event  = body.get("event", "unknown")
    data   = body.get("data", {})
    bot    = data.get("bot", {})
    inner  = data.get("data", {})
    bot_id   = bot.get("id", "N/A")
    code     = inner.get("code", "N/A")
    sub_code = inner.get("sub_code", None)

    STATUS_EMOJI = {
        "bot.joining_call":                "🔄",
        "bot.in_waiting_room":             "⏳",
        "bot.in_call_not_recording":       "👋",
        "bot.recording_permission_allowed":"✅",
        "bot.recording_permission_denied": "🚫",
        "bot.in_call_recording":           "🔴",
        "bot.call_ended":                  "📴",
        "bot.done":                        "🏁",
        "bot.fatal":                       "💀",
    }
    emoji = STATUS_EMOJI.get(event, "📡")

    print(f"\n{'─'*50}")
    print(f"{emoji}  EVENT     : {event}")
    print(f"   Bot ID   : {bot_id}")
    print(f"   Code     : {code}")
    if sub_code:
        print(f"   Sub-code : {sub_code}")

    # ✅ Only try to download on bot.done
    if event == "bot.done":
        print("\n🎙️  Meeting ended — fetching recording URL...")
        try:
            recording_url = get_recording_url(bot_id)
            if recording_url:
                print(f"\n🔗 RECORDING URL:\n   {recording_url}\n")
                save_recording(recording_url)
            else:
                print("⏳ Not ready yet — call /recording/{bot_id} in a minute.\n")
        except Exception as e:
            print(f"⚠️ Could not fetch recording: {e}\n")

    return JSONResponse({"status": "ok"}, status_code=200)

"""
“Wait until recording is ready, then give me”
👉 Blocking + retry logic
"""
@app.get("/recording/{bot_id}")
async def wait_for_recording(bot_id: str):
    print(f"🔁 Polling for recording: bot_id={bot_id}")
    for attempt in range(20):
        try:
            recording_url = get_recording_url(bot_id)
            print(f"⏳ Attempt {attempt+1} | URL ready: {bool(recording_url)}")
            if recording_url:
                saved_path = save_recording(recording_url)
                return JSONResponse({
                    "bot_id": bot_id,
                    "recording_url": recording_url,
                    "saved_to": saved_path,
                })
        except Exception as e:
            print(f"⚠️ Attempt {attempt+1} error: {e}")
        time.sleep(5)

    return JSONResponse({
        "bot_id": bot_id,
        "message": "Recording not ready yet. Try again in a minute.",
        "recording_url": None
    }, status_code=202)


@app.post("/meeting-to-report")
async def meeting_to_report(meeting_url: str = Body(..., embed=True)):
    try:
        # ---------------- STEP 1: Start Bot ----------------
        bot_response = create_meeting_bot(meeting_url)
        bot_id = bot_response.get("id")

        if not bot_id:
            return JSONResponse({"error": "Bot creation failed"}, status_code=500)

        print(f"🤖 Bot started: {bot_id}")
        print("👉 Waiting for meeting to complete...")

        # ---------------- STEP 2: Wait for Recording ----------------
        recording_url = None

        for attempt in range(2200):  # ~200 sec wait
            try:
                recording_url = get_recording_url(bot_id)
                if recording_url:
                    break
            except Exception as e:
                print(f"⚠️ Attempt {attempt+1}: {e}")

            time.sleep(5)

        if not recording_url:
            return JSONResponse({
                "bot_id": bot_id,
                "message": "Recording not ready yet"
            }, status_code=202)

        print(f"🎙️ Recording URL: {recording_url}")

        # ---------------- STEP 3: Download Recording ----------------
        audio_path = save_recording(recording_url)

        # ---------------- STEP 4: Transcribe ----------------
        with open(audio_path, "rb") as f:
            class FakeUpload:
                def __init__(self, file):
                    self.file = file

            transcript_path = transcribe_audio(FakeUpload(f))

        with open(transcript_path, "r", encoding="utf-8") as f:
            transcript_data = json.load(f)

        transcript_text = transcript_data.get("text", "")

        if not transcript_text:
            return JSONResponse({"error": "Empty transcript"}, status_code=400)

        # ---------------- STEP 5: Generate Report ----------------
        meeting_json_str = generate_meeting_report(transcript_text)

        try:
            meeting_json = json.loads(meeting_json_str)
        except:
            return JSONResponse({
                "error": "Invalid AI JSON",
                "raw": meeting_json_str
            }, status_code=500)

        # ---------------- STEP 6: Save JSON ----------------
        report_id = str(uuid.uuid4())
        os.makedirs("reports", exist_ok=True)

        json_path = f"reports/{report_id}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(meeting_json, f, indent=4)

        # ---------------- STEP 7: Generate PDF ----------------
        pdf_path = create_pdf_report(meeting_json, report_id)

        # ---------------- FINAL RESPONSE ----------------
        return JSONResponse({
            "message": "✅ FULL pipeline completed",
            "bot_id": bot_id,
            "recording_url": recording_url,
            "transcript": transcript_path,
            "report_json": json_path,
            "pdf": pdf_path
        })

    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


"""
Case 2: For real-time automation

👉 Then it becomes a limitation

Because without webhook:

You don’t know when bot joins
You don’t know when recording starts
You don’t get instant “meeting finished” signal

Clean takeaway

✔ Your backend is working
✔ Recording flow is correct
✔ Only webhook is not used (optional, not required)
"""

"""
@app.post("/process-audio")
async def process_audio(file: UploadFile = File(...)):
    json_path = transcribe_audio(file)

    with open(json_path, "r", encoding="utf-8") as f:
        transcript_data = json.load(f)

    transcript_text = transcript_data["text"]

    # ✅ Generate structured meeting JSON
    meeting_data = generate_meeting_json(transcript_text)

    # ✅ Save structured JSON
    structured_path = json_path.replace(".json", "_structured.json")
    with open(structured_path, "w", encoding="utf-8") as f:
        json.dump(meeting_data, f, indent=4)

    # ✅ Generate PDF
    report_path = create_meeting_report(meeting_data)

    return JSONResponse({
        "structured_json": structured_path,
        "report_pdf": report_path
    })

"""












"""

main.py  –  backend/main.py

Full pipeline:
  Audio upload -> AssemblyAI transcript -> structured JSON report -> PDF (ReportLab)

New endpoints:
  POST /process-audio-report     – full pipeline, returns JSON + PDF path
  POST /generate-report-from-json – generate PDF from an existing transcript JSON
  GET  /download-report/{filename} – download a generated PDF

Existing endpoints unchanged:
  POST /process-audio
  POST /start-bot
  GET  /bot-status/{bot_id}
  POST /recall-webhook
  GET  /recording/{bot_id}


from fastapi import FastAPI, UploadFile, File, Request, Body
from fastapi.responses import JSONResponse, FileResponse
from dotenv import load_dotenv
import json, os, time
from datetime import datetime

from backend.services.transcription      import transcribe_audio
from backend.services.summarization      import summarize_text
from backend.services.json_report_builder import build_json_report
from backend.services.report_generator   import generate_meeting_report
from backend.services.recall_service     import create_meeting_bot, get_bot_status, get_recording_url
from backend.services.file_utils         import save_recording

load_dotenv(override=True)

app = FastAPI(title="Multilingual Audio Summarizer + Meeting Bot API")

RECALL_API_KEY = os.getenv("RECALL_API_KEY")
RECALL_REGION  = os.getenv("RECALL_REGION", "us-west-2")
WEBHOOK_URL    = os.getenv("WEBHOOK_URL")

print("WEBHOOK_URL :", WEBHOOK_URL)
print("API Key     :", RECALL_API_KEY[:8] + "..." if RECALL_API_KEY else "NOT SET")
print("Region      :", RECALL_REGION)


def detect_language(text: str) -> str:
    if any('\u0900' <= c <= '\u097F' for c in text):
        return "hi"
    return "en"


# ═══════════════════════════════════════════════
# EXISTING  –  /process-audio  (unchanged)
# ═══════════════════════════════════════════════
@app.post("/process-audio")
async def process_audio(file: UploadFile = File(...), summarize: bool = True):
    #Original endpoint – transcript + plain summary.
    json_path, transcript_data = transcribe_audio(file)
    transcript_text   = transcript_data["text"]
    detected_language = detect_language(transcript_text)
    summary = None
    if summarize:
        summary = summarize_text(transcript_text, target_language=detected_language)
    return JSONResponse({
        "json_file":         json_path,
        "language_detected": detected_language,
        "summary":           summary,
    })


# ═══════════════════════════════════════════════
# NEW  –  /process-audio-report
# Full pipeline: audio -> transcript -> JSON -> PDF
# ═══════════════════════════════════════════════
@app.post("/process-audio-report")
async def process_audio_report(
    file:             UploadFile = File(...),
    meeting_title:    str = None,     # optional form field
    meeting_time:     str = None,
    meeting_duration: str = None,
    meeting_platform: str = None,
    participants:     str = None,     # comma-separated  e.g. "Alice,Bob,Charlie"
):
    
    Complete pipeline:
      1. Upload audio to AssemblyAI and get transcript
      2. Call Groq LLM to extract structured meeting data
      3. Save structured report as  transcripts/<id>_report.json
      4. Generate professional PDF  reports/<title>_<id>_<ts>.pdf
      5. Return everything in the JSON response
    

    # ── Step 1: Transcribe ────────────────────────────────
    json_path, transcript_data = transcribe_audio(file)

    transcript_text  = transcript_data.get("text", "")
    transcript_id    = transcript_data.get("id", "unknown")
    confidence       = transcript_data.get("confidence")
    audio_duration   = transcript_data.get("audio_duration")   # seconds float
    transcript_words = transcript_data.get("words", [])
    detected_lang    = detect_language(transcript_text)

    # ── Step 2 + 3: Extract structured data + save JSON ──
    parts = [p.strip() for p in participants.split(",")] if participants else []

    report, report_json_path = build_json_report(
        transcript_id       = transcript_id,
        transcript_text     = transcript_text,
        transcript_words    = transcript_words,
        language_detected   = detected_lang,
        confidence          = confidence,
        audio_duration_secs = int(audio_duration) if audio_duration else None,
        meeting_date        = datetime.now().strftime("%B %d, %Y"),
        meeting_time        = meeting_time     or datetime.now().strftime("%H:%M"),
        meeting_duration    = meeting_duration,
        meeting_platform    = meeting_platform,
        participants        = parts,
    )

    # Override title if caller supplied one
    if meeting_title:
        report["meeting_info"]["title"] = meeting_title

    # ── Step 4: Generate PDF ──────────────────────────────
    pdf_path = generate_meeting_report(report)

    # ── Step 5: Return response ───────────────────────────
    return JSONResponse({
        # file paths
        "transcript_json":  json_path,
        "report_json":      report_json_path,
        "pdf_report":       pdf_path,
        # quick-access fields
        "transcript_id":    transcript_id,
        "language_detected": detected_lang,
        "confidence":       confidence,
        "meeting_title":    report["meeting_info"]["title"],
        "executive_summary": report.get("executive_summary", ""),
        "key_highlights":   report.get("key_highlights", []),
        "action_items":     report.get("action_items", []),
        "decisions_made":   report.get("decisions_made", []),
        "important_topics": report.get("important_topics", []),
        "risks_and_blockers": report.get("risks_and_blockers", []),
        "next_steps":       report.get("next_steps", []),
        "participants":     report["meeting_info"].get("participants", []),
    })


# ═══════════════════════════════════════════════
# NEW  –  /generate-report-from-json
# Already have transcript JSON on disk? Use this.
# ═══════════════════════════════════════════════
@app.post("/generate-report-from-json")
async def generate_report_from_json(
    transcript_json_path: str  = Body(..., embed=True),
    meeting_title:        str  = Body(None, embed=True),
    meeting_time:         str  = Body(None, embed=True),
    meeting_duration:     str  = Body(None, embed=True),
    meeting_platform:     str  = Body(None, embed=True),
    participants:         list = Body([],   embed=True),
):
    
    Generate structured JSON report + PDF from an existing transcript JSON file.
    Useful when you already transcribed and want to re-generate the report.

    Body (JSON):
      {
        "transcript_json_path": "transcripts/abc123.json",
        "meeting_title": "Weekly Sync",          // optional
        "meeting_time": "10:00",                  // optional
        "meeting_duration": "45 minutes",         // optional
        "meeting_platform": "Google Meet",        // optional
        "participants": ["Alice", "Bob"]          // optional
      }
 
    if not os.path.exists(transcript_json_path):
        return JSONResponse({"error": f"File not found: {transcript_json_path}"}, status_code=404)

    with open(transcript_json_path, "r", encoding="utf-8") as f:
        transcript_data = json.load(f)

    transcript_text  = transcript_data.get("text", "")
    transcript_id    = transcript_data.get("id", os.path.basename(transcript_json_path).replace(".json",""))
    confidence       = transcript_data.get("confidence")
    audio_duration   = transcript_data.get("audio_duration")
    transcript_words = transcript_data.get("words", [])
    detected_lang    = detect_language(transcript_text)

    report, report_json_path = build_json_report(
        transcript_id       = transcript_id,
        transcript_text     = transcript_text,
        transcript_words    = transcript_words,
        language_detected   = detected_lang,
        confidence          = confidence,
        audio_duration_secs = int(audio_duration) if audio_duration else None,
        meeting_date        = datetime.now().strftime("%B %d, %Y"),
        meeting_time        = meeting_time,
        meeting_duration    = meeting_duration,
        meeting_platform    = meeting_platform,
        participants        = participants,
    )

    if meeting_title:
        report["meeting_info"]["title"] = meeting_title

    pdf_path = generate_meeting_report(report)

    return JSONResponse({
        "report_json":       report_json_path,
        "pdf_report":        pdf_path,
        "meeting_title":     report["meeting_info"]["title"],
        "executive_summary": report.get("executive_summary", ""),
        "action_items":      report.get("action_items", []),
        "decisions_made":    report.get("decisions_made", []),
        "key_highlights":    report.get("key_highlights", []),
        "next_steps":        report.get("next_steps", []),
    })


# ═══════════════════════════════════════════════
# NEW  –  /download-report/{filename}
# ═══════════════════════════════════════════════
@app.get("/download-report/{filename}")
async def download_report(filename: str):
    Download a generated PDF report by filename.
    pdf_path = os.path.join("reports", filename)
    if not os.path.exists(pdf_path):
        return JSONResponse({"error": f"Report '{filename}' not found."}, status_code=404)
    return FileResponse(path=pdf_path, media_type="application/pdf", filename=filename)


# ═══════════════════════════════════════════════
# EXISTING  –  Bot endpoints (unchanged)
# ═══════════════════════════════════════════════
@app.post("/start-bot")
async def start_bot(meeting_url: str = Body(..., embed=True)):
    try:
        result = create_meeting_bot(meeting_url)
        bot_id = result.get("id")
        print(f"Bot created! ID: {bot_id}")
        return JSONResponse({
            "message":       "Bot sent! Please ADMIT the bot in your meeting.",
            "bot_id":        bot_id,
            "full_response": result,
        })
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/bot-status/{bot_id}")
async def bot_status(bot_id: str):
    try:
        data          = get_bot_status(bot_id)
        recording_url = get_recording_url(bot_id)
        return JSONResponse({
            "bot_id":        bot_id,
            "status":        data.get("status_changes", [])[-1] if data.get("status_changes") else {},
            "recording_url": recording_url,
        })
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/recall-webhook")
async def recall_webhook(request: Request):
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON"}, status_code=400)

    event    = body.get("event", "unknown")
    data     = body.get("data", {})
    bot      = data.get("bot", {})
    inner    = data.get("data", {})
    bot_id   = bot.get("id", "N/A")
    code     = inner.get("code", "N/A")
    sub_code = inner.get("sub_code", None)

    STATUS_EMOJI = {
        "bot.joining_call":                 "[>>]",
        "bot.in_waiting_room":              "[wait]",
        "bot.in_call_not_recording":        "[in-call]",
        "bot.recording_permission_allowed": "[ok]",
        "bot.recording_permission_denied":  "[denied]",
        "bot.in_call_recording":            "[REC]",
        "bot.call_ended":                   "[end]",
        "bot.done":                         "[done]",
        "bot.fatal":                        "[fatal]",
    }
    emoji = STATUS_EMOJI.get(event, "[?]")
    print(f"\n{'-'*50}")
    print(f"{emoji}  EVENT : {event}  |  Bot: {bot_id}  |  Code: {code}")
    if sub_code:
        print(f"   Sub-code: {sub_code}")

    if event == "bot.done":
        print("Meeting ended - fetching recording URL...")
        try:
            recording_url = get_recording_url(bot_id)
            if recording_url:
                save_recording(recording_url)
            else:
                print("Not ready yet - call /recording/{bot_id} in a minute.")
        except Exception as e:
            print(f"Could not fetch recording: {e}")

    return JSONResponse({"status": "ok"}, status_code=200)


@app.get("/recording/{bot_id}")
async def wait_for_recording(bot_id: str):
    print(f"Polling for recording: bot_id={bot_id}")
    for attempt in range(20):
        try:
            recording_url = get_recording_url(bot_id)
            print(f"Attempt {attempt+1} | URL ready: {bool(recording_url)}")
            if recording_url:
                saved_path = save_recording(recording_url)
                return JSONResponse({
                    "bot_id":        bot_id,
                    "recording_url": recording_url,
                    "saved_to":      saved_path,
                })
        except Exception as e:
            print(f"Attempt {attempt+1} error: {e}")
        time.sleep(5)

    return JSONResponse({
        "bot_id":        bot_id,
        "message":       "Recording not ready yet. Try again in a minute.",
        "recording_url": None,
    }, status_code=202)

"""





























    
"""
@app.post("/process-audio")
async def process_audio(file: UploadFile = File(...)):
    json_path = transcribe_audio(file)

    with open(json_path, "r", encoding="utf-8") as f:
        transcript_data = json.load(f)

    transcript_text = transcript_data["text"]

    # ✅ Generate structured meeting JSON
    meeting_json_str = generate_meeting_report(transcript_text)

    try:
        meeting_json = json.loads(meeting_json_str)
    except Exception as e:
        return JSONResponse({"error": "Invalid JSON from AI", "raw": meeting_json_str})

    # ✅ Save structured JSON
    report_id = str(uuid.uuid4())
    structured_path = f"transcripts/{report_id}_meeting.json"

    with open(structured_path, "w", encoding="utf-8") as f:
        json.dump(meeting_json, f, indent=4)

    # ✅ Generate PDF
    pdf_path = create_pdf_report(meeting_json, report_id)

    return JSONResponse({
        "transcript_json": json_path,
        "meeting_json": structured_path,
        "pdf_report": pdf_path
    })"""