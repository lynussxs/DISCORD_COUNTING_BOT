# 🔢 Discord Counting Bot

Bot đếm số cho Discord Server, viết bằng Python với `discord.py` phiên bản 2.x.

---

## ✨ Tính năng

- ✅ Xác nhận số đúng bằng react ❤️
- 🚫 Chặn người dùng đếm 2 lần liên tiếp
- ❌ Reset về 0 khi có người đếm sai
- 💾 Lưu tiến trình vào `data.json` — không mất khi bot restart
- 📊 Slash command `/stats` để xem số hiện tại

---

## 🛠️ Cài đặt

### Bước 1 — Tạo Discord Bot

1. Vào [Discord Developer Portal](https://discord.com/developers/applications)
2. Nhấn **New Application** → đặt tên bot
3. Vào tab **Bot** → nhấn **Reset Token** → copy Token
4. Bật **MESSAGE CONTENT INTENT** trong tab **Bot** → **Privileged Gateway Intents**
5. Vào **OAuth2 → URL Generator** → tích `bot` và `applications.commands`
6. Tích các quyền: `Send Messages`, `Read Messages/View Channels`, `Add Reactions`, `Read Message History`
7. Copy URL và mở trong trình duyệt để thêm bot vào server

### Bước 2 — Cài thư viện

```bash
pip install -r requirements.txt
```

### Bước 3 — Dán Bot Token

Mở file `bot.py`, tìm dòng:

```python
BOT_TOKEN = "THAY_THE_BOT_TOKEN_CUA_BAN_VAO_DAY"
```

Thay chuỗi đó bằng Token bạn đã copy ở Bước 1.

### Bước 4 — Chạy bot

```bash
python bot.py
```

---

## 📂 Cấu trúc file

```
discord-counting-bot/
├── bot.py          # Code chính của bot
├── data.json       # Lưu số hiện tại và ID người đếm cuối
├── requirements.txt
└── README.md
```

---

## 🎮 Cách dùng

| Hành động | Kết quả |
|---|---|
| Gõ đúng số tiếp theo | Bot react ❤️, lưu số mới |
| Gõ sai số | Bot cảnh báo, reset về 0 |
| Gõ 2 lần liên tiếp | Bot chặn, giữ nguyên số |
| `/stats` | Xem số hiện tại và người đếm cuối |

---

## ⚠️ Lưu ý bảo mật

- **Không** commit file `bot.py` chứa Token thật lên GitHub
- Nên dùng biến môi trường `.env` khi deploy lên server thật:

```python
import os
from dotenv import load_dotenv
load_dotenv()
BOT_TOKEN = os.getenv("DISCORD_TOKEN")
```
