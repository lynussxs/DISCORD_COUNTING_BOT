# Discord Counting Bot

Bot đếm số cho Discord Server với dashboard web realtime, viết bằng Python (Flask + discord.py).

## Run & Operate

- `python3 main.py` — chạy web server + Discord bot (cổng 5000)
- Required secret: `DISCORD_TOKEN` — Token Discord Bot (thêm trong tab Secrets)

## Stack

- Python 3.12
- Web: Flask 3.x (phục vụ dashboard HTML + REST API)
- Bot: discord.py 2.x (slash commands, event handling)
- Storage: `data.json` (lưu trạng thái bền vững qua restart)

## Where things live

- `main.py` — entrypoint: Flask server + khởi động bot trong background thread
- `bot.py` — toàn bộ logic Discord bot (on_message, slash commands)
- `data.json` — persistent state (current_number, last_user, counting_channel_id)
- `public/index.html` — dashboard UI gaming style, poll /api/stats mỗi 3 giây
- `requirements.txt` — discord.py, flask
- `pyproject.toml` — uv/pip project config

## Architecture decisions

- Flask chạy trong **background thread** (daemon), Discord bot chạy ở main thread để giữ process sống.
- `data.json` là source of truth cho cả web dashboard lẫn bot — không dùng DB để giữ đơn giản.
- Bot chỉ xử lý số ở **kênh được chỉ định** (`counting_channel_id`) — phải dùng `/start` để kích hoạt.
- Deployment target phải là **VM** (không phải autoscale) vì Discord bot cần luôn online.

## Product

- **Dashboard web** (`/`): hiển thị trạng thái bot, số hiện tại, người đếm cuối — tự cập nhật 3 giây/lần.
- **Discord bot**: nhận và kiểm tra số đếm, chặn đếm 2 lần liên tiếp, reset khi sai.
- **Slash commands**: `/stats` (xem thống kê), `/start` (Admin — bắt đầu tại kênh hiện tại), `/stop` (Admin — dừng trò chơi).

## User preferences

- Giao diện dark gaming style với màu Discord blurple.
- Comment code bằng tiếng Việt.

## Gotchas

- Khi publish, **phải chọn VM** (không phải Autoscale) trong Publishing UI — Discord bot cần always-on.
- `/start` phải được gõ trong kênh muốn dùng để đếm — bot sẽ khóa vào kênh đó.
- File `data.json` được ghi thẳng vào disk — trong môi trường Autoscale sẽ mất dữ liệu khi scale.
- `DISCORD_TOKEN` lấy từ Secrets tab, không ghi vào code.
