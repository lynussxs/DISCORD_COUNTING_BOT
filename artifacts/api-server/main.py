"""
Counting Bot Dashboard — Entry Point
Chạy Flask web server (giao diện dashboard) VÀ Discord bot song song.
- Flask chạy trong background thread, lắng nghe trên cổng PORT.
- Discord bot chạy trên main thread (asyncio event loop).
- Nếu không có DISCORD_TOKEN, chỉ web server chạy, bot hiển thị "Offline".
"""

import os
import threading
import json
import asyncio
import sys

from flask import Flask, jsonify, send_from_directory

# ── Đường dẫn tuyệt đối của thư mục này ──────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data.json")
PUBLIC_DIR = os.path.join(BASE_DIR, "public")

# ── Flask app ─────────────────────────────────────────────────────────────────
app = Flask(__name__, static_folder=PUBLIC_DIR)


def load_data() -> dict:
    """Đọc data.json, trả về dict mặc định nếu file chưa tồn tại."""
    if not os.path.exists(DATA_FILE):
        return {"current_number": 0, "last_user_id": None, "last_username": None}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


@app.route("/")
def index():
    """Phục vụ dashboard HTML chính."""
    return send_from_directory(PUBLIC_DIR, "index.html")


@app.route("/healthz")
def healthz():
    """Health check endpoint — Replit dùng để xác nhận web server đang hoạt động."""
    return jsonify({"status": "ok"}), 200


@app.route("/api/stats")
def stats():
    """
    API endpoint — trả về JSON trạng thái hiện tại.
    Dashboard HTML sẽ gọi endpoint này mỗi 3 giây (polling).
    """
    data = load_data()
    token = os.environ.get("DISCORD_TOKEN", "")
    data["bot_online"] = bool(token)
    return jsonify(data)


# ── Discord Bot Thread ────────────────────────────────────────────────────────

def start_discord_bot(token: str):
    """
    Chạy Discord bot trong một event loop riêng biệt ở background thread.
    Hàm này được gọi từ Thread(target=...) để không block Flask.
    """
    # Import ở đây để tránh lỗi nếu discord.py chưa cài
    from bot import create_bot

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    bot_instance = create_bot(DATA_FILE)

    try:
        loop.run_until_complete(bot_instance.start(token))
    except Exception as e:
        print(f"[Bot] Lỗi khi chạy bot: {e}", file=sys.stderr)
    finally:
        loop.close()


# ── Entrypoint ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    token = os.environ.get("DISCORD_TOKEN", "")

    # Khởi động Discord bot trong background thread (nếu có token)
    if token:
        print("[Bot] Đang khởi động Discord bot...")
        bot_thread = threading.Thread(
            target=start_discord_bot,
            args=(token,),
            daemon=True,   # Thread tự tắt khi process chính dừng
        )
        bot_thread.start()
    else:
        print("[Bot] Không tìm thấy DISCORD_TOKEN — bot chạy ở chế độ offline.")
        print("[Bot] Hãy thêm secret 'DISCORD_TOKEN' trong phần Secrets của Replit.")

    # Chạy Flask web server (blocking — giữ process sống)
    print(f"[Web] Khởi động dashboard trên cổng {port}...")
    app.run(host="0.0.0.0", port=port, threaded=True)
