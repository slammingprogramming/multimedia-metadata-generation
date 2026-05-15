import requests, json, os

API_KEY = os.getenv("OPENROUTER_API_KEY") or open("openrouter_key.txt").read().strip()

resp = requests.post(
    "https://openrouter.ai/api/v1/chat/completions",
    headers={
        "Authorization": f"Bearer {API_KEY}",
        "HTTP-Referer": "http://localhost",
        "X-Title": "Test Script"
    },
    data=json.dumps({
        "model": "qwen/qwen3-235b-a22b:free",
        "messages": [{"role": "user", "content": "Say hello"}]
    })
)

print(resp.status_code)
print(resp.text)
