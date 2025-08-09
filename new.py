#!/usr/bin/env python3
"""
bot_probe.py — Safe probe tool for authorized testing only.

USAGE (safe):
  python bot_probe.py --url http://localhost:5500/api/v1/auth/sign-in --mode botlike --count 5 --delay 0.5 --confirm

IMPORTANT:
 - Only run this against servers you own or have explicit permission to test.
 - Keep 'count' low and 'delay' nonzero to avoid overwhelming the target.
 - This script does NOT perform attacks. It sends regular HTTP requests.
"""

import argparse
import json
import time
import sys
from typing import Dict
import requests

# --- Configurable default payload for sign-in / sign-up ---
DEFAULT_PAYLOAD = {"username": "testuser", "password": "Test@1234"}

# --- Header presets ---
HUMAN_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
}

BOT_HEADERS = {
    # minimal / bot-like headers
    "User-Agent": "python-requests/2.x",
    # intentionally omit Accept-Language and others
}

# --- helper functions ---
def pretty_snippet(text: str, length: int = 300) -> str:
    txt = text.replace("\n", " ")
    return txt[:length] + ("..." if len(txt) > length else "")

def do_request(method: str, url: str, headers: Dict, json_body: Dict, timeout: float):
    try:
        if method.upper() == "GET":
            r = requests.get(url, headers=headers, timeout=timeout)
        else:
            r = requests.post(url, headers=headers, json=json_body, timeout=timeout)
        return r
    except requests.exceptions.RequestException as e:
        return e

def run_probe(url: str, mode: str, count: int, delay: float, timeout: float, payload: Dict, method: str):
    headers = HUMAN_HEADERS if mode == "human" else BOT_HEADERS
    print(f"[INFO] Mode: {mode} | Method: {method} | Count: {count} | Delay: {delay}s | Timeout: {timeout}s")
    print("[INFO] Target URL:", url)
    print("[INFO] Payload (JSON):", json.dumps(payload))

    for i in range(1, count + 1):
        print(f"\n--- Request {i}/{count} ---")
        resp = do_request(method, url, headers, payload, timeout)
        if isinstance(resp, Exception):
            print("[ERROR] Request failed:", repr(resp))
        else:
            print("Status:", resp.status_code)
            print("Headers (ct, server, acao):", {
                "content-type": resp.headers.get("content-type"),
                "server": resp.headers.get("server"),
                "access-control-allow-origin": resp.headers.get("access-control-allow-origin")
            })
            body_snip = pretty_snippet(resp.text or "", 400)
            print("Body snippet:", body_snip)
            # If JSON, try to show parsed message
            ctype = resp.headers.get("content-type", "")
            if "application/json" in ctype:
                try:
                    js = resp.json()
                    print("Parsed JSON:", json.dumps(js, indent=2)[:1200])
                except Exception:
                    pass
        if i < count:
            time.sleep(delay)

# --- CLI ---
def parse_args():
    p = argparse.ArgumentParser(description="Safe probe tool for authorized testing only.")
    p.add_argument("--url", required=True, help="Target URL (POST/GET).")
    p.add_argument("--mode", choices=("human", "botlike"), default="botlike",
                   help="Header profile to use.")
    p.add_argument("--count", type=int, default=3, help="Number of requests to send.")
    p.add_argument("--delay", type=float, default=1.0, help="Delay (seconds) between requests.")
    p.add_argument("--timeout", type=float, default=10.0, help="Request timeout (seconds).")
    p.add_argument("--method", choices=("GET", "POST"), default="POST", help="HTTP method.")
    p.add_argument("--payload", help="JSON payload string to send (overrides defaults).")
    p.add_argument("--confirm", action="store_true", help="Confirm you have permission to test the target.")
    return p.parse_args()

def main():
    args = parse_args()

    if not args.confirm:
        print("WARNING: You must confirm you have permission to test the target by passing --confirm")
        sys.exit(1)

    payload = DEFAULT_PAYLOAD
    if args.payload:
        try:
            payload = json.loads(args.payload)
        except Exception as e:
            print("Invalid --payload JSON:", e)
            sys.exit(1)

    # safety guards
    if args.count > 1000 or args.delay < 0:
        print("Safety limits: count <= 1000, delay >= 0.0")
        sys.exit(1)
    if args.count > 100 and args.delay < 0.1:
        print("Refusing to run: too many rapid requests. Increase delay or reduce count.")
        sys.exit(1)

    run_probe(args.url, args.mode, args.count, args.delay, args.timeout, payload, args.method)

if __name__ == "__main__":
    main()
