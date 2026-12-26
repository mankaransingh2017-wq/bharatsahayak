"""Step 4: test the riskiest free-tier pieces before building anything else.
Run from the project folder:  python checks/smoke_test.py"""
import io
import wave

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client()

print("1) Text with gemini-3.5-flash-lite ...")
r = client.models.generate_content(model="gemini-3.5-flash-lite",
                                   contents="Say hello in Telugu, Hindi and English, one line each.")
print("   OK:", r.text.strip()[:200])

print("1b) Orchestrator model gemini-4-hydrogen ...")
try:
    r = client.models.generate_content(model="gemini-4-hydrogen", contents="Reply with one word: ready")
    print("   OK:", r.text.strip()[:100])
except Exception as e:
    print("   FAILED:", str(e)[:160], "\n   -> The app will fall back to gemini-3.5-flash-lite automatically.")

print("2) Telugu text-to-speech with gemini-3.8-flash-tts ...")
try:
    r = client.models.generate_content(
        model="gemini-3.8-flash-tts",
        contents="నమస్తే, నేను భారత్ సహాయక్. మీ వ్యాపారానికి ప్రభుత్వ పథకాలు కనుగొనడంలో సహాయం చేస్తాను.",
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Kore")))))
    pcm = r.candidates[0].content.parts[0].inline_data.data
    with wave.open("checks/telugu_test.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    print("   OK: saved checks/telugu_test.wav (open it and listen)")
    tts_ok = True
except Exception as e:
    print("   FAILED:", e, "\n   -> The app will fall back to the browser's voice.")
    tts_ok = False

print("3) Telugu speech-to-text (audio in) ...")
if tts_ok:
    audio = open("checks/telugu_test.wav", "rb").read()
    r = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[types.Part.from_bytes(data=audio, mime_type="audio/wav"),
                  "Transcribe this speech exactly in its original script."])
    print("   OK:", r.text.strip()[:200])
else:
    print("   Skipped (no test audio). Test it from the web page mic instead.")

print("4) Google Search grounding (expected to FAIL on the free tier) ...")
try:
    r = client.models.generate_content(
        model="gemini-3.5-flash-lite", contents="Is PMEGP open for applications in 2026-27?",
        config=types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())]))
    print("   Worked on your key:", r.text.strip()[:200])
except Exception as e:
    print("   Not available on your key, as expected:", str(e)[:160])
    print("   -> The Verifier uses fetch_official_page instead.")
