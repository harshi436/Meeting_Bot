import os
import requests
import uuid

RECORDINGS_DIR = "recordings"
os.makedirs(RECORDINGS_DIR, exist_ok=True)


def save_recording(url: str) -> str:
    file_id = str(uuid.uuid4())
    file_path = os.path.join(RECORDINGS_DIR, f"{file_id}.mp3")

    print(f"⬇️  Downloading audio from URL...")
    response = requests.get(url, stream=True, timeout=120)
    response.raise_for_status()

    with open(file_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

    size_kb = os.path.getsize(file_path) / 1024
    print(f"💾 Saved recording at: {file_path} ({size_kb:.1f} KB)")
    return file_path