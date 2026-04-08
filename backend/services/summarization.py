from groq import Groq 
import os 
from dotenv import load_dotenv 
load_dotenv() 

client = Groq(api_key=os.getenv("GROQ_API_KEY")) 


def generate_meeting_report(transcript_text: str):
    prompt = f"""
    Return ONLY valid JSON. No explanation.

    Convert the meeting transcript into a PROFESSIONAL Minutes of Meeting format.

    JSON FORMAT:

    {{
      "header": {{
        "meeting_title": "",
        "date_time": "",
        "location": "",
        "attendees": [],
        "absentees": []
      }},
      "agenda": {{
        "purpose": "",
        "items": []
      }},
      "discussion": {{
        "key_points": [],
        "highlighted_points": []
      }},
      "challenges": {{
        "deadlocks": [],
        "roadblocks": []
      }},
      "action_items": [
        {{
          "task": "",
          "owner": "",
          "deadline": "",
          "status": ""
        }}
      ],
      "decisions": [],
      "next_steps": {{
        "next_meeting": "",
        "adjournment_time": ""
      }},
      "transcript": "{transcript_text}"
    }}

    Transcript:
    {transcript_text}
    """

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=1200
    )

    return response.choices[0].message.content









"""
Audio File
   ↓
transcription.py → converts audio → text
   ↓
summarization.py → converts text → structured meeting JSON
   ↓
report_generator.py → converts JSON → PDF
   ↓
main.py → connects everything (API)

"""







"""

def generate_meeting_report(transcript_text: str):
    prompt = f
    Return ONLY valid JSON. No explanation.

    Extract the following from the meeting transcript:

    {{
      "meeting_title": "",
      "date": "",
      "participants": [],
      "summary": "",
      "key_points": [],
      "action_items": [
        {{
          "task": "",
          "owner": "",
          "deadline": ""
        }}
      ],
      "transcript": "{transcript_text}"
    }}

    Transcript:
    {transcript_text}
    

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=800
    )

    return response.choices[0].message.content
"""







"""
def summarize_text(transcript_text, target_language="en"): 
  prompt = f"Summarize the following text in {target_language}:\n{transcript_text}" 

  response = client.chat.completions.create( 
    model="llama-3.1-8b-instant", # ✅ free + fast
    messages=[
       {"role": "user", "content": prompt} ],
         temperature=0.5, 
         max_tokens=150 )
  
  return response.choices[0].message.content"""