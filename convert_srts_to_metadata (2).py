import os
import json
import time
import requests
import argparse
from tqdm import tqdm
from json import JSONDecodeError

# --- CONFIG ---
PROMPT_FILE = "prompt.txt"
MODEL = "tngtech/deepseek-r1t2-chimera:free"         # Any OpenRouter model (e.g., "gpt-4o", "mistral-large", etc.)
MAX_RETRIES = 2
OUTPUT_SUFFIX = ".analysis.json"
API_URL = "https://openrouter.ai/api/v1/chat/completions"

# --- LOAD API KEY ---
API_KEY = os.getenv("OPENROUTER_API_KEY")
if not API_KEY and os.path.exists("openrouter_key.txt"):
    with open("openrouter_key.txt", "r", encoding="utf-8") as f:
        API_KEY = f.read().strip()

if not API_KEY:
    raise SystemExit("❌ No OpenRouter API key found. Set OPENROUTER_API_KEY or create openrouter_key.txt.")

# --- HELPERS ---

def read_prompt():
    """Read the base prompt text from file."""
    if not os.path.exists(PROMPT_FILE):
        raise FileNotFoundError(f"Missing {PROMPT_FILE}")
    with open(PROMPT_FILE, "r", encoding="utf-8") as f:
        return f.read().strip()

def read_srt_text(path):
    """Convert .srt to plain transcript text."""
    lines = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.isdigit() and "-->" not in line:
                lines.append(line)
    return " ".join(lines)

def get_srt_for_video(video_path):
    """Return English .srt if present, otherwise original."""
    base, _ = os.path.splitext(video_path)
    eng_srt = base + ".en.srt"
    orig_srt = base + ".srt"
    if os.path.exists(eng_srt):
        return eng_srt
    elif os.path.exists(orig_srt):
        return orig_srt
    return None

def load_info_json(video_path):
    """Load the optional .info.json companion file."""
    base, _ = os.path.splitext(video_path)
    info_path = base + ".info.json"
    if os.path.exists(info_path):
        try:
            with open(info_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠️ Failed to read {info_path}: {e}")
    return None

def send_to_openrouter(prompt, transcript, info=None):
    """Send to OpenRouter and return model output text."""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "HTTP-Referer": "http://localhost",   # ✅ matches OpenRouter docs
        "X-Title": "Transcript Analyzer"
    }

    system_message = (
        "You are an expert video metadata generator. "
        "Given a transcript and existing metadata context, "
        "produce a complete, publish-ready JSON object with all details needed to upload. "
        "DO NOT repeat existing metadata verbatim — instead, synthesize and enhance it. "
        "Always respond with STRICTLY VALID JSON — no markdown, no extra text."
    )

    # Combine all user input
    user_content = f"{prompt}\n\nTranscript:\n{transcript}"
    if info:
        user_content += "\n\nExisting metadata (context only, do not copy):\n" + json.dumps(info, ensure_ascii=False, indent=2)

    data = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_message},
            {"role": "user", "content": user_content}
        ]
    }

    # ✅ Important: use data=json.dumps() instead of json=data
    response = requests.post(API_URL, headers=headers, data=json.dumps(data), timeout=180)
    # Handle rate limits / auth errors gracefully
    if response.status_code == 403:
        raise SystemExit("🚫 403 Forbidden — likely daily limit reached or invalid API key.")
    elif response.status_code == 429:
        raise SystemExit("🚦 429 Too Many Requests — you've hit your rate limit for now.")
    elif response.status_code >= 500:
        print("⚠️ Server error from OpenRouter, retrying...")
        raise requests.RequestException(f"Server error {response.status_code}")

    response.raise_for_status()


    raw_text = response.json()["choices"][0]["message"]["content"]
    return raw_text.strip()


def validate_json(text):
    """Validate that response is valid JSON."""
    try:
        return json.loads(text)
    except JSONDecodeError:
        return None

def analyze_video(video_path, prompt):
    srt_path = get_srt_for_video(video_path)
    if not srt_path:
        print(f"⚠️ No subtitles found for {os.path.basename(video_path)}")
        return None

    transcript = read_srt_text(srt_path)
    info = load_info_json(video_path)
    base, _ = os.path.splitext(video_path)
    out_path = base + OUTPUT_SUFFIX
    
    # Skip if already processed
    if os.path.exists(out_path):
        print(f"⏩ Skipping {os.path.basename(video_path)} (already processed)")
        return None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            output_text = send_to_openrouter(prompt, transcript, info)
            parsed = validate_json(output_text)
            if parsed:
                with open(out_path, "w", encoding="utf-8") as f:
                    json.dump(parsed, f, indent=2, ensure_ascii=False)
                return parsed
            else:
                print(f"⚠️ Invalid JSON on attempt {attempt} for {os.path.basename(video_path)}")
        except Exception as e:
            print(f"⚠️ Error on attempt {attempt} for {os.path.basename(video_path)}: {e}")

        time.sleep(2)

    print(f"❌ Failed to process {os.path.basename(video_path)}")
    return None

def enumerate_videos(root_dir):
    """Recursively find all .mp4 files."""
    for root, _, files in os.walk(root_dir):
        for f in files:
            if f.lower().endswith(".mp4"):
                yield os.path.join(root, f)

# --- MAIN ---

def main():
    parser = argparse.ArgumentParser(description="Analyze and generate full upload JSON for video transcripts.")
    parser.add_argument("directory", help="Directory to recursively search for .mp4 videos")
    args = parser.parse_args()

    root_dir = args.directory
    if not os.path.isdir(root_dir):
        raise SystemExit(f"❌ Invalid directory: {root_dir}")

    prompt = read_prompt()
    videos = list(enumerate_videos(root_dir))
    print(f"📂 Found {len(videos)} video(s) under {root_dir}")

    for video in tqdm(videos, desc="Analyzing videos"):
        analyze_video(video, prompt)

if __name__ == "__main__":
    main()
