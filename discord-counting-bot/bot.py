"""
Discord Counting Bot - Bot đếm số cho Discord Server
Sử dụng discord.py phiên bản mới nhất (2.x)

Cách dùng:
1. Cài đặt thư viện: pip install -r requirements.txt
2. Dán Discord Bot Token của bạn vào biến BOT_TOKEN bên dưới
3. Chạy bot: python bot.py
"""

import discord
from discord import app_commands
from discord.ext import commands
import json
import os

# ============================================================
# CẤU HÌNH BOT - THAY ĐỔI Ở ĐÂY
# ============================================================

# Dán Discord Bot Token của bạn vào đây
BOT_TOKEN = "THAY_THE_BOT_TOKEN_CUA_BAN_VAO_DAY"

# Tên file lưu dữ liệu
DATA_FILE = "data.json"

# ============================================================
# CÀI ĐẶT INTENTS VÀ BOT
# ============================================================

# Khai báo intents - cần bật Message Content Intent trên Discord Developer Portal
intents = discord.Intents.default()
intents.message_content = True  # Cần thiết để đọc nội dung tin nhắn

bot = commands.Bot(command_prefix="!", intents=intents)


# ============================================================
# HÀM ĐỌC / GHI DỮ LIỆU JSON
# ============================================================

def load_data() -> dict:
    """
    Đọc dữ liệu từ file data.json.
    Nếu file chưa tồn tại, tạo mới với giá trị mặc định.
    """
    if not os.path.exists(DATA_FILE):
        default = {"current_number": 0, "last_user_id": None}
        save_data(default)
        return default

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data: dict) -> None:
    """
    Ghi dữ liệu vào file data.json để lưu trữ lâu dài.
    Đảm bảo dữ liệu không bị mất khi bot restart.
    """
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def reset_count() -> None:
    """
    Reset bộ đếm về 0 và xóa ID người đếm cuối cùng.
    Được gọi khi có người đếm sai.
    """
    save_data({"current_number": 0, "last_user_id": None})


# ============================================================
# SỰ KIỆN KHI BOT SẴN SÀNG
# ============================================================

@bot.event
async def on_ready():
    """Được gọi khi bot đăng nhập thành công vào Discord."""
    print(f"✅ Bot đã đăng nhập thành công với tên: {bot.user}")
    print(f"📁 Dữ liệu hiện tại: {load_data()}")

    # Đồng bộ Slash Commands lên Discord
    try:
        synced = await bot.tree.sync()
        print(f"🔄 Đã đồng bộ {len(synced)} slash command(s).")
    except Exception as e:
        print(f"❌ Lỗi khi đồng bộ slash commands: {e}")


# ============================================================
# SỰ KIỆN XỬ LÝ TIN NHẮN - LOGIC ĐẾM SỐ CHÍNH
# ============================================================

@bot.event
async def on_message(message: discord.Message):
    """
    Được gọi mỗi khi có tin nhắn mới trong server.
    Đây là nơi xử lý toàn bộ logic đếm số.
    """

    # Bỏ qua tin nhắn từ chính bot để tránh vòng lặp vô hạn
    if message.author.bot:
        return

    # Cho phép các lệnh thường (prefix commands) vẫn hoạt động
    await bot.process_commands(message)

    # Chỉ xử lý tin nhắn chứa số nguyên dương
    content = message.content.strip()

    # Kiểm tra xem nội dung tin nhắn có phải là số hợp lệ không
    if not content.isdigit():
        # Không phải số → không làm gì, bỏ qua
        return

    # Chuyển đổi sang số nguyên để so sánh
    number_sent = int(content)

    # Đọc dữ liệu hiện tại từ file
    data = load_data()
    current_number = data["current_number"]
    last_user_id = data["last_user_id"]
    expected_number = current_number + 1

    # --- KIỂM TRA 1: Người dùng có đang cố đếm 2 lần liên tiếp không? ---
    if message.author.id == last_user_id:
        await message.reply(
            "⚠️ **Bạn không thể đếm 2 lần liên tiếp!** "
            "Hãy để người khác đếm trước nhé."
        )
        # Không thay đổi dữ liệu, giữ nguyên số cũ
        return

    # --- KIỂM TRA 2: Số nhập vào có đúng không? ---
    if number_sent == expected_number:
        # ✅ ĐÚNG: Cập nhật số và lưu ID người đếm
        data["current_number"] = number_sent
        data["last_user_id"] = message.author.id
        save_data(data)

        # Thả react tim để xác nhận đúng
        await message.add_reaction("❤️")

    else:
        # ❌ SAI: Thông báo và reset bộ đếm về 0
        await message.reply(
            f"❌ **Sai rồi!** Số tiếp theo phải là **{expected_number}**, "
            f"không phải **{number_sent}**.\n"
            f"😱 **Cả server phải đếm lại từ đầu!**"
        )
        reset_count()


# ============================================================
# SLASH COMMAND: /stats - XEM SỐ HIỆN TẠI
# ============================================================

@bot.tree.command(name="stats", description="Xem số hiện tại đang là bao nhiêu")
async def stats(interaction: discord.Interaction):
    """
    Slash command /stats: Hiển thị thông tin bộ đếm hiện tại.
    """
    data = load_data()
    current = data["current_number"]
    last_id = data["last_user_id"]

    # Tạo embed đẹp để hiển thị thông tin
    embed = discord.Embed(
        title="📊 Thống kê Counting Bot",
        color=discord.Color.blurple()
    )
    embed.add_field(name="🔢 Số hiện tại", value=f"**{current}**", inline=True)
    embed.add_field(
        name="⏭️ Số tiếp theo cần đếm",
        value=f"**{current + 1}**",
        inline=True
    )

    # Hiển thị người đếm cuối nếu có
    if last_id:
        embed.add_field(
            name="👤 Người đếm cuối",
            value=f"<@{last_id}>",
            inline=False
        )
    else:
        embed.add_field(
            name="👤 Người đếm cuối",
            value="Chưa có ai đếm",
            inline=False
        )

    embed.set_footer(text="Gõ số tiếp theo trong chat để đếm!")

    # Dùng ephemeral=False để mọi người đều thấy
    await interaction.response.send_message(embed=embed)


# ============================================================
# KHỞI CHẠY BOT
# ============================================================

if __name__ == "__main__":
    # Khởi tạo file data.json nếu chưa tồn tại
    load_data()
    print("🚀 Đang khởi động bot...")
    bot.run(BOT_TOKEN)
