import requests
import time
import os
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

API_KEY = os.getenv("ASSEMBLYAI_API_KEY")

UPLOAD_URL = "https://api.assemblyai.com/v2/upload"
TRANSCRIPT_URL = "https://api.assemblyai.com/v2/transcript"


# -------------------- Upload Audio --------------------
def upload_audio(file):
    print("🔑 API KEY VALUE:", repr(API_KEY))

    headers = {
        "authorization": API_KEY,
        "content-type": "application/octet-stream"
    }

    try:
        audio_data = file.file.read()
        print("📁 File size:", len(audio_data))
    except Exception as e:
        raise Exception(f"File read error: {e}")

    response = requests.post(
        UPLOAD_URL,
        headers=headers,
        data=audio_data
    )

    print("📡 Upload Status:", response.status_code)
    print("📡 Raw Response:", response.text)

    if response.status_code != 200:
        raise Exception(f"Upload failed: {response.text}")

    try:
        response_json = response.json()
    except Exception:
        raise Exception(f"Invalid JSON in upload: {response.text}")

    upload_url = response_json.get("upload_url")

    if not upload_url:
        raise Exception("No upload_url received")

    return upload_url


# -------------------- Transcribe Audio --------------------
def transcribe_audio(file):
    audio_url = upload_audio(file)

    headers = {
        "authorization": API_KEY,
        "content-type": "application/json"
    }

    data = {
        "audio_url": audio_url,
        "language_detection": True,
        "speech_models": ["universal-2"]
    }

    # Start transcription
    response = requests.post(
        TRANSCRIPT_URL,
        headers=headers,
        json=data
    )

    if response.status_code != 200:
        raise Exception(f"Transcription start failed: {response.text}")

    transcript_id = response.json().get("id")

    # Polling for result
    while True:
        response = requests.get(
            f"{TRANSCRIPT_URL}/{transcript_id}",
            headers={"authorization": API_KEY}
        )

        if response.status_code != 200:
            raise Exception(f"Polling failed: {response.text}")

        check = response.json()

        if check.get("status") == "completed":
            transcript_data = {
                "text": check.get("text"),
                "language": check.get("language"),
                "confidence": check.get("confidence"),
                "words": check.get("words", [])
            }

            # Save JSON file
            os.makedirs("transcripts", exist_ok=True)
            file_path = f"transcripts/{transcript_id}.json"

            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(transcript_data, f, indent=4)

            # Return saved file path
            return file_path

        elif check.get("status") == "error":
            raise Exception(check.get("error"))

        # Wait before next poll
        time.sleep(3)
        