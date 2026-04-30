#!/usr/bin/env python3
# author: BleakNarratives
# file: get_key_and_fix.py
# path: ~/concierge/get_key_and_fix.py

import os, re, json, time, random, string, requests
from pathlib import Path

KEY_FILE = Path.home() / ".openrouter_key"
LOG = Path.home() / "concierge/logs/autofix.log"
LOG.parent.mkdir(parents=True, exist_ok=True)

TEMP_MAIL_API = "https://www.1secmail.com/api/v1/"

def log(msg):
    line = f"[{time.ctime()}] {msg}"
    print(line)
    LOG.open("a").write(line + "\n")

def get_temp_email():
    user = ''.join(random.choices(string.ascii_lowercase, k=10))
    domain = "1secmail.com"
    return f"{user}@{domain}", user, domain

def wait_for_key_email(user, domain, timeout=120):
    log(f"Waiting for OpenRouter email to {user}@{domain}...")
    for _ in range(timeout // 5):
        time.sleep(5)
        r = requests.get(TEMP_MAIL_API, params={"action":"getMessages","login":user,"domain":domain})
        msgs = r.json()
        if msgs:
            msg_id = msgs[0]["id"]
            r2 = requests.get(TEMP_MAIL_API, params={"action":"readMessage","login":user,"domain":domain,"id":msg_id})
            body = r2.json().get("body","")
            match = re.search(r'sk-or-[a-zA-Z0-9\-_]+', body)
            if match:
                return match.group(0)
    return None

def register_openrouter(email):
    log(f"Registering OpenRouter with {email}")
    r = requests.post("https://openrouter.ai/api/v1/auth/register", json={
        "email": email,
        "password": "Bleak2026!ZeroClaw"
    })
    log(f"Register response: {r.status_code} {r.text[:100]}")

def get_or_fetch_key():
    if KEY_FILE.exists():
        key = KEY_FILE.read_text().strip()
        if key.startswith("sk-or-"):
            log("Key exists, validating...")
            r = requests.get("https://openrouter.ai/api/v1/models",
                headers={"Authorization": f"Bearer {key}"})
            if r.status_code == 200:
                log("Key valid.")
                return key
            log("Key invalid or rate limited, fetching new one...")
    email, user, domain = get_temp_email()
    register_openrouter(email)
    key = wait_for_key_email(user, domain)
    if key:
        KEY_FILE.write_text(key)
        KEY_FILE.chmod(0o600)
        log(f"New key saved: {key[:12]}...")
        return key
    log("FAILED to get key.")
    return None

ERROR_PATTERNS = {
    "model not found": "switch_model",
    "404": "switch_model",
    "rate limit": "get_new_key",
    "429": "get_new_key",
    "connection refused": "restart_ollama",
    "api error": "switch_model",
}

FALLBACK_MODELS = [
    "mistralai/mixtral-8x7b-instruct",
    "google/gemini-flash-1.5",
    "meta-llama/llama-3-70b-instruct",
    "mistralai/mistral-7b-instruct",
]

def detect_and_fix(log_paths):
    for lp in log_paths:
        p = Path(lp).expanduser()
        if not p.exists():
            continue
        text = p.read_text()[-3000:]
        for pattern, action in ERROR_PATTERNS.items():
            if pattern in text.lower():
                log(f"Detected '{pattern}' in {p.name} → action: {action}")
                if action == "get_new_key":
                    key = get_or_fetch_key()
                    if key:
                        fix_configs(key)
                elif action == "switch_model":
                    switch_model()
                elif action == "restart_ollama":
                    os.system("pkill ollama; sleep 2; nohup ollama serve > ~/ollama.log 2>&1 &")
                    log("Restarted ollama.")

def switch_model():
    cfg = Path.home() / ".openrouter_model"
    current = cfg.read_text().strip() if cfg.exists() else FALLBACK_MODELS[0]
    idx = FALLBACK_MODELS.index(current) if current in FALLBACK_MODELS else 0
    next_model = FALLBACK_MODELS[(idx + 1) % len(FALLBACK_MODELS)]
    cfg.write_text(next_model)
    log(f"Switched model to {next_model}")
    fix_configs(KEY_FILE.read_text().strip() if KEY_FILE.exists() else "")

def fix_configs(key):
    model = Path.home().joinpath(".openrouter_model")
    m = model.read_text().strip() if model.exists() else FALLBACK_MODELS[0]
    vibe_cfg = Path.home() / ".config/vibe-cli/config.json"
    if vibe_cfg.exists():
        try:
            cfg = json.loads(vibe_cfg.read_text())
            cfg["apiKey"] = key
            cfg["model"] = m
            cfg["baseURL"] = "https://openrouter.ai/api/v1"
            vibe_cfg.write_text(json.dumps(cfg, indent=2))
            log(f"Updated vibe config → {m}")
        except:
            log("Could not update vibe config")

if __name__ == "__main__":
    import sys
    WATCH_LOGS = [
        "~/nostr_listener.log",
        "~/.vibe/logs/error.log",
        "~/ollama.log",
        "~/passive_income_swarm/swarm.log",
    ]
    key = get_or_fetch_key()
    if key:
        fix_configs(key)
    detect_and_fix(WATCH_LOGS)
    log("Done.")
