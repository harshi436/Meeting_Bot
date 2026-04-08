import streamlit as st
import requests

st.set_page_config(page_title="Audio Summarizer", page_icon="🎧")

st.title("🎧 Multilingual Audio Summarizer")
st.write(
    "Upload any audio file (mp3, wav, etc.). "
    "The app will transcribe it, detect language, and summarize it."
)

# File uploader
uploaded_file = st.file_uploader("Choose an audio file", type=["mp3", "wav", "m4a"])

# Checkbox for summarization
summarize_option = st.checkbox("Generate Summary", value=True)

if uploaded_file is not None:
    st.info("Uploading and processing audio... This may take a few seconds.")

    # Prepare multipart data
    files = {"file": (uploaded_file.name, uploaded_file, uploaded_file.type)}
    payload = {"summarize": summarize_option}

    # Hit backend FastAPI endpoint
    try:
        response = requests.post("http://127.0.0.1:8000/process-audio", files=files, params=payload)
        if response.status_code == 200:
            data = response.json()
            st.success("✅ Audio processed successfully!")

            # Display results
            st.subheader("Transcript")
            st.text(data.get("transcript", "Not available"))

            st.subheader("Language Detected")
            st.text(data.get("language_detected", "Unknown"))

            if summarize_option:
                st.subheader("Summary")
                st.text(data.get("summary", "Not available"))

        else:
            st.error(f"Error: {response.status_code} - {response.text}")

    except Exception as e:
        st.error(f"Error connecting to backend: {e}")