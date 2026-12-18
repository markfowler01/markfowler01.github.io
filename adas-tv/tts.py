"""The narration voice: text in, 24 kHz 16-bit mono PCM out.

Tries OpenAI's voice first (OPENAI_API_KEY), then Google's Gemini voice (GEMINI_API_KEY); on a
Mac with neither key it falls back to the built-in `say` voice so a test render still has sound.
TTS_ORDER changes the order, e.g. TTS_ORDER=gemini,openai.

ADAS is never handed to the voice as written: voices read it "add-ass". spoken() swaps in a
phonetic spelling (ADAS_SAY, default "AY-dass", Mark's way) and reads phone numbers digit by digit.
"""
import base64
import json
import os
import re
import subprocess
import tempfile
import urllib.request

RATE = 24000
ADAS_SAY = os.environ.get("ADAS_SAY") or "AY-dass"
VOICE = os.environ.get("ADAS_TV_VOICE") or "ash"                  # OpenAI voice
GEMINI_VOICE = os.environ.get("ADAS_TV_GEMINI_VOICE") or "Charon"
STYLE = ("Confident and plain-spoken, like an experienced mobile calibration technician talking to a "
         "collision shop owner in his bay. Warm and steady, a brisk natural pace that keeps moving, no hype, "
         "only brief pauses at the periods.")
# Mark (Dec 18): "the speaking is a little too slow". Every line is sped up this much after the voice
# makes it, pitch unchanged. ADAS_TV_TEMPO=1.0 turns it off.
TEMPO = float(os.environ.get("ADAS_TV_TEMPO") or 1.12)

DIGITS = "zero one two three four five six seven eight nine".split()


def spoken(text, adas=None):
    """What the voice should say for a caption line."""
    adas = adas or ADAS_SAY
    s = text
    s = s.replace("1-844-FIX-ADAS", "1 8 4 4, FIX, ADAS")
    s = re.sub(r"1-844-349-2327", "1 8 4 4, 3 4 9, 2 3 2 7", s)
    s = re.sub(r"\babsoluteadas\.com/(\w+)", r"absolute ADAS dot com slash \1", s, flags=re.I)
    s = re.sub(r"\babsoluteadas\.com\b", "absolute ADAS dot com", s, flags=re.I)
    s = re.sub(r"\b(\d) (\d) (\d) (\d)\b", lambda m: " ".join(DIGITS[int(g)] for g in m.groups()), s)
    s = re.sub(r"\b(\d) (\d) (\d)\b", lambda m: " ".join(DIGITS[int(g)] for g in m.groups()), s)
    s = re.sub(r"\b1 (?=eight)", "one ", s)
    s = re.sub(r"\bADAS\b", adas, s)
    s = re.sub(r"\bcccone\.com\b", "C C C one dot com", s, flags=re.I)
    s = re.sub(r"\bCCC ONE\b", "C C C One", s)
    s = re.sub(r"\bCCC\b", "C C C", s)
    s = re.sub(r"\bWORKFILE\b", "Workfile", s)
    s = re.sub(r"\bOEM\b", "O E M", s)
    s = re.sub(r"\bOEMs\b", "O E Ms", s)
    s = re.sub(r"\bVIN\b", "vin", s)
    s = re.sub(r"\bI-CAR\b", "eye car", s)
    s = s.replace("*", "")
    return s


def say(text, provider=None, adas=None):
    """PCM bytes for the text (already a caption line; spoken() is applied here)."""
    line = spoken(text, adas)
    order = [provider] if provider else (os.environ.get("TTS_ORDER") or "openai,gemini,say").split(",")
    errors = []
    for p in order:
        p = p.strip()
        try:
            if p == "openai" and os.environ.get("OPENAI_API_KEY"):
                return faster(openai_pcm(line))
            if p == "gemini" and os.environ.get("GEMINI_API_KEY"):
                return faster(gemini_pcm(line))
            if p == "say" and subprocess.run(["which", "say"], capture_output=True).returncode == 0:
                return faster(say_pcm(line))
        except Exception as e:  # try the next voice
            errors.append(f"{p}: {e}")
            print(f"::warning::{p} voice failed: {e}")
    raise RuntimeError("no voice worked: " + "; ".join(errors or ["no TTS key set"]))


def openai_pcm(line):
    body = json.dumps(dict(model=os.environ.get("OPENAI_TTS_MODEL") or "gpt-4o-mini-tts", voice=VOICE, input=line,
                           instructions=STYLE, response_format="pcm")).encode()
    req = urllib.request.Request("https://api.openai.com/v1/audio/speech", data=body, headers={
        "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        pcm = r.read()
    if len(pcm) < RATE:  # under half a second of sound for a whole line: something is wrong
        raise RuntimeError(f"short audio ({len(pcm)} bytes)")
    return pcm


def gemini_pcm(line):
    key = os.environ["GEMINI_API_KEY"]
    models = [m for m in (os.environ.get("GEMINI_TTS_MODEL"), "gemini-2.5-flash-preview-tts", "gemini-2.5-flash-tts",
                          "gemini-2.5-pro-preview-tts") if m]
    last = None
    for model in models:
        body = json.dumps({
            "contents": [{"parts": [{"text": f"Say this {STYLE.lower()}:\n{line}"}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": GEMINI_VOICE}}}},
        }).encode()
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
            data=body, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.load(r)
            part = data["candidates"][0]["content"]["parts"][0]["inlineData"]
            return base64.b64decode(part["data"])   # 24 kHz s16le mono
        except Exception as e:
            last = e
    raise RuntimeError(f"gemini tts: {last}")


def say_pcm(line):
    from render import ffmpeg
    with tempfile.TemporaryDirectory() as d:
        aiff = os.path.join(d, "a.aiff")
        subprocess.run(["say", "-r", "175", "-o", aiff, line], check=True)
        out = subprocess.run([ffmpeg(), "-v", "error", "-i", aiff, "-f", "s16le", "-ac", "1", "-ar", str(RATE), "-"],
                             check=True, capture_output=True)
        return out.stdout


def faster(pcm):
    """Speed the line up by TEMPO without changing the pitch (ffmpeg atempo)."""
    if abs(TEMPO - 1.0) < 0.01:
        return pcm
    from render import ffmpeg
    out = subprocess.run([ffmpeg(), "-v", "error", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "-",
                          "-filter:a", f"atempo={TEMPO}", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-"],
                         input=pcm, capture_output=True, check=True)
    return out.stdout


def seconds(pcm):
    return len(pcm) / (2 * RATE)


def silence(sec):
    return b"\x00\x00" * int(RATE * sec)


def write_wav(path, pcm):
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm)
