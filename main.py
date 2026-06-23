"""
Counting Bot Dashboard — Entry Point
Chạy Flask web server (dashboard) VÀ Discord bot song song trong một process.
  - Flask chạy trong background thread, lắng nghe trên cổng PORT.
  - Discord bot chạy sau khi Flask đã khởi động.
  - Nếu không có DISCORD_TOKEN, chỉ web server chạy, dashboard báo "Offline".
"""

import os
import threading
import json
import asyncio
import sys

from flask import Flask, jsonify, send_from_directory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data.json")
PUBLIC_DIR = os.path.join(BASE_DIR, "public")

app = Flask(__name__, static_folder=PUBLIC_DIR)


def load_data() -> dict:
    if not os.path.exists(DATA_FILE):
        return {
            "current_number": 0,
            "last_user_id": None,
            "last_username": None,
            "counting_channel_id": None,
        }
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


@app.route("/")
def index():
    return send_from_directory(PUBLIC_DIR, "index.html")


@app.route("/healthz")
def healthz():
    """Health check — Replit dùng để xác nhận web server đang sống."""
    return jsonify({"status": "ok"}), 200


@app.route("/api/stats")
def stats():
    """Trả JSON trạng thái hiện tại. Dashboard HTML poll endpoint này mỗi 3 giây."""
    data = load_data()
    data["bot_online"] = bool(os.environ.get("DISCORD_TOKEN"))
    return jsonify(data)


def start_discord_bot(token: str):
    """Chạy Discord bot trong background thread với event loop riêng."""
    from bot import create_bot

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    bot_instance = create_bot(DATA_FILE)
    try:
        loop.run_until_complete(bot_instance.start(token))
    except Exception as e:
        print(f"[Bot] Lỗi: {e}", file=sys.stderr)
    finally:
        loop.close()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    token = os.environ.get("DISCORD_TOKEN", "")

    if token:
        print("[Bot] Đang khởi động Discord bot...")
        threading.Thread(
            target=start_discord_bot, args=(token,), daemon=True
        ).start()
    else:
        print("[Bot] Không có DISCORD_TOKEN — chạy ở chế độ web-only.")

    print(f"[Web] Khởi động dashboard tại cổng {port}...")
    app.run(host="0.0.0.0", port=port, threaded=True)
