import requests
import os
from dotenv import load_dotenv

load_dotenv(override=True)

RECALL_API_KEY = os.getenv("RECALL_API_KEY")
RECALL_REGION  = os.getenv("RECALL_REGION", "us-west-2")
WEBHOOK_URL    = os.getenv("WEBHOOK_URL")


def _headers():
    # ✅ Recall.ai wants the raw key — NOT "Token xyz" or "Bearer xyz"
    return {
        "Authorization": RECALL_API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def create_meeting_bot(meeting_url: str):
    url = f"https://{RECALL_REGION}.recall.ai/api/v1/bot/"

    payload = {
        "meeting_url": meeting_url,
        "bot_name": "AI Assistant",
        "webhook_url": f"{WEBHOOK_URL}/recall-webhook",
        "automatic_leave": {
            "everyone_left_timeout": {
                "timeout": 5,
                "activate_after": 1
            }
        },
        # ✅ CORRECT: audio_mixed_mp3 gives you a downloadable MP3 after meeting
        "recording_config": {
            "audio_mixed_mp3": {}
        }
    }

    print(f"🚀 Creating bot for  : {meeting_url}")
    print(f"🔗 Webhook URL       : {WEBHOOK_URL}/recall-webhook")
    print(f"🔑 API Key (first 8) : {RECALL_API_KEY[:8]}...")
    print(f"🌍 Region            : {RECALL_REGION}")

    response = requests.post(url, json=payload, headers=_headers())

    print(f"📡 Status Code : {response.status_code}")
    print(f"📦 Response    : {response.text}")

    if response.status_code not in [200, 201]:
        raise Exception(f"Bot creation failed [{response.status_code}]: {response.text}")

    return response.json()


def get_bot_status(bot_id: str) -> dict:
    url = f"https://{RECALL_REGION}.recall.ai/api/v1/bot/{bot_id}/"
    response = requests.get(url, headers=_headers())

    if response.status_code != 200:
        raise Exception(f"Failed to fetch bot status: {response.text}")

    data = response.json()
    status_code = data.get("status_changes", [{}])[-1].get("code", "unknown")
    print(f"📊 Bot [{bot_id}] current status: {status_code}")
    return data


def get_recording_url(bot_id: str) -> str | None:
    """
    Fetch the bot, then query /api/v1/audio_mixed/ for the download URL.
    Only works AFTER bot.done fires (audio_mixed_mp3 must be in recording_config).
    """
    # Step 1: get bot to find recording ID
    bot_url = f"https://{RECALL_REGION}.recall.ai/api/v1/bot/{bot_id}/"
    resp = requests.get(bot_url, headers=_headers())
    data = resp.json()

    recordings = data.get("recordings", [])
    if not recordings:
        print("⏳ No recordings on bot yet.")
        return None

    recording_id = recordings[0]["id"]
    print(f"📼 Recording ID: {recording_id}")

    # Step 2: query audio_mixed endpoint-> actual audio file chahiye
    audio_url = f"https://{RECALL_REGION}.recall.ai/api/v1/audio_mixed/"
    audio_resp = requests.get(audio_url, headers=_headers(), params={"recording_id": recording_id})
    audio_data = audio_resp.json()

    results = audio_data.get("results", [])
    if not results:
        print("⏳ Audio not ready yet (no results).")
        return None

    for audio in results:
        status = audio.get("status", {}).get("code", "")
        download_url = audio.get("data", {}).get("download_url")
        print(f"🎵 Audio status: {status} | URL ready: {bool(download_url)}")
        if status == "done" and download_url:
            return download_url

    print("⏳ Audio processing not done yet.")
    return None