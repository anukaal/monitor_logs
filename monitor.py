import requests
import time
import logging
import sys
import itertools
import threading
import os
from datetime import datetime
from xml.etree import ElementTree as ET
from flask import Flask, jsonify

# ================= DEFAULT FEEDS =================
DEFAULT_FEEDS = {
    "OpenAI API": "https://status.openai.com/history.atom"
}
# =================================================

CHECK_INTERVAL = int(os.environ.get("CHECK_INTERVAL", 60))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    stream=sys.stdout
)

# ================= COLORS (disabled on Render logs) =================
USE_COLOR = sys.stdout.isatty()

class C:
    GREEN  = "\033[92m" if USE_COLOR else ""
    RED    = "\033[91m" if USE_COLOR else ""
    YELLOW = "\033[93m" if USE_COLOR else ""
    CYAN   = "\033[96m" if USE_COLOR else ""
    RESET  = "\033[0m"  if USE_COLOR else ""


# ================= FEED MONITOR =================
class FeedMonitor:
    def __init__(self, name, url):
        self.name = name
        self.url = url
        self.etag = None
        self.last_modified = None
        self.seen_ids = set()

    def fetch(self):
        headers = {}
        if self.etag:
            headers["If-None-Match"] = self.etag
        if self.last_modified:
            headers["If-Modified-Since"] = self.last_modified

        try:
            response = requests.get(self.url, headers=headers, timeout=15)

            if response.status_code == 304:
                logging.debug(f"{self.name}: No change (304)")
                return []

            if response.status_code != 200:
                logging.warning(f"{self.name}: HTTP {response.status_code}")
                return []

            self.etag = response.headers.get("ETag")
            self.last_modified = response.headers.get("Last-Modified")

            return self.parse(response.text)

        except Exception as e:
            logging.error(f"{self.name}: Fetch error → {e}")
            return []

    def parse(self, xml_text):
        updates = []
        try:
            root = ET.fromstring(xml_text)
            ns = {"atom": "http://www.w3.org/2005/Atom"}

            for entry in root.findall("atom:entry", ns):
                entry_id = entry.find("atom:id", ns).text

                if entry_id in self.seen_ids:
                    continue

                self.seen_ids.add(entry_id)

                title   = entry.find("atom:title",   ns).text
                updated = entry.find("atom:updated", ns).text

                updates.append({"title": title, "updated": updated})

        except Exception as e:
            logging.error(f"{self.name}: Parse error → {e}")

        return updates


# ================= DISPLAY =================
def print_update(service, update):
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    sep = "=" * 60
    print(f"\n{C.GREEN}{sep}{C.RESET}")
    print(f"{C.CYAN}[{now} UTC] Product:{C.RESET} {service}")
    print(f"{C.YELLOW}Status:{C.RESET}  {update['title']}")
    print(f"Updated: {update['updated']}")
    print(f"{C.GREEN}{sep}{C.RESET}", flush=True)


# ================= MONITOR LOOP (background thread) =================
def monitor_loop():
    monitors = [FeedMonitor(name, url) for name, url in DEFAULT_FEEDS.items()]

    logging.info("Status monitor started — checking every %d seconds", CHECK_INTERVAL)

    while True:
        for monitor in monitors:
            updates = monitor.fetch()
            if updates:
                for u in updates:
                    print_update(monitor.name, u)
            else:
                logging.debug(f"{monitor.name}: No new incidents")

        time.sleep(CHECK_INTERVAL)


# ================= FLASK APP (keeps Render web service alive) =================
app = Flask(__name__)

@app.route("/")
def health():
    return jsonify({
        "status": "running",
        "feeds": list(DEFAULT_FEEDS.keys()),
        "check_interval_seconds": CHECK_INTERVAL,
        "message": "OpenAI status monitor is active. Check Render logs for incident output."
    })

@app.route("/health")
def healthcheck():
    return jsonify({"ok": True}), 200


# ================= ENTRY POINT =================
if __name__ == "__main__":
    # Start monitor in a daemon thread
    t = threading.Thread(target=monitor_loop, daemon=True)
    t.start()

    # Start Flask (Render injects PORT via env var)
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
