import os
import time
import re
from pathlib import Path

# Configuration
LOG_PATHS = [
    os.path.expanduser("~/nostr_listener.log"),
    os.path.expanduser("~/.vibe/logs/"),
]
RECOVERY_DIR = os.path.expanduser("~/passive_income_swarm/control/inbox/")

ERROR_PATTERNS = {
    "404": "network",
    "model not found": "model",
    "connection refused": "network",
    "exit code 1": "crash"
}

def scan_logs():
    for log_path in LOG_PATHS:
        if not os.path.exists(log_path):
            continue
            
        # Simplistic tail implementation
        with open(log_path, "r") as f:
            lines = f.readlines()[-10:]
            for line in lines:
                for pattern, category in ERROR_PATTERNS.items():
                    if pattern in line.lower():
                        trigger_recovery(category, line)

def trigger_recovery(category, original_line):
    print(f"Trigger detected: {category} - {original_line.strip()}")
    timestamp = int(time.time())
    recovery_file = os.path.join(RECOVERY_DIR, f"recovery_{timestamp}.sh")
    
    with open(recovery_file, "w") as f:
        f.write("#!/bin/bash\n")
        f.write(f"# Auto-recovery script for category: {category}\n")
        f.write(f"# Original error: {original_line.strip()}\n")
        f.write("echo 'Attempting automated recovery...'\n")
        # Logic to be fleshed out by Motherbrain
    
    os.chmod(recovery_file, 0o755)

if __name__ == "__main__":
    print("Trigger Watch active...")
    while True:
        scan_logs()
        time.sleep(30)
