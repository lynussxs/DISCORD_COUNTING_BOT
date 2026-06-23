"""
Discord Counting Bot — Logic chính
Được import bởi main.py và chạy trong background thread.
Mọi logic đếm số và slash commands nằm ở đây.
"""

import json
import os
import discord
from discord import app_commands
from discord.ext import commands as ext_commands


def load_data(data_file: str) -> dict:
    """Đọc dữ liệu từ file JSON."""
    if not os.path.exists(data_file):
        default = {
            "current_number": 0,
            "last_user_id": None,
            "last_username": None,
            "counting_channel_id": None,
        }
        save_data(data_file, default)
        return default
    with open(data_file, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data_file: str, data: dict) -> None:
    """Ghi dữ liệu vào file JSON để lưu trữ lâu dài."""
    with open(data_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def reset_count(data_file: str, keep_channel: bool = True) -> None:
    """
    Reset bộ đếm về 0.
    keep_channel=True: giữ nguyên counting_channel_id (dùng khi đếm sai).
    keep_channel=False: xóa luôn channel (dùng khi /stop).
    """
    data = load_data(data_file)
    channel_id = data.get("counting_channel_id") if keep_channel else None
    save_data(data_file, {
        "current_number": 0,
        "last_user_id": None,
        "last_username": None,
        "counting_channel_id": channel_id,
    })


def create_bot(data_file: str) -> ext_commands.Bot:
    """
    Tạo và trả về một instance Bot đã cấu hình đầy đủ.
    Tham số data_file: đường dẫn tuyệt đối đến data.json.
    """
    intents = discord.Intents.default()
    intents.message_content = True  # Cần bật Message Content Intent trên Developer Portal

    bot = ext_commands.Bot(command_prefix="!", intents=intents)

    # ── Sự kiện on_ready ───────────────────────────────────────────────────────

    @bot.event
    async def on_ready():
        print(f"[Bot] Đã đăng nhập: {bot.user} (ID: {bot.user.id})")
        data = load_data(data_file)
        print(f"[Bot] Số hiện tại: {data['current_number']}")
        ch = data.get("counting_channel_id")
        print(f"[Bot] Kênh đếm số: {ch if ch else 'Chưa thiết lập (dùng /start)'}")

        try:
            synced = await bot.tree.sync()
            print(f"[Bot] Đã đồng bộ {len(synced)} slash command(s).")
        except Exception as e:
            print(f"[Bot] Lỗi đồng bộ slash commands: {e}")

        activity = discord.Game(name=f"Đang đếm: {data['current_number']} | /stats")
        await bot.change_presence(status=discord.Status.online, activity=activity)

    # ── Xử lý tin nhắn — Logic đếm số chính ───────────────────────────────────

    @bot.event
    async def on_message(message: discord.Message):
        """Được gọi mỗi khi có tin nhắn mới trong server."""

        # Bỏ qua tin nhắn từ chính bot
        if message.author.bot:
            return

        # Cho phép prefix commands vẫn hoạt động
        await bot.process_commands(message)

        # ── Kiểm tra kênh được chỉ định ────────────────────────────────────────
        data = load_data(data_file)
        counting_channel_id = data.get("counting_channel_id")

        # Nếu chưa thiết lập kênh, hoặc tin nhắn không ở đúng kênh → bỏ qua hoàn toàn
        if counting_channel_id is None or message.channel.id != counting_channel_id:
            return

        content = message.content.strip()

        # Bỏ qua nếu không phải số nguyên
        if not content.isdigit():
            return

        number_sent = int(content)

        # Bỏ qua số 0
        if number_sent == 0:
            return

        current_number = data.get("current_number", 0)
        last_user_id = data.get("last_user_id")
        expected_number = current_number + 1

        # ── Kiểm tra 1: Đếm 2 lần liên tiếp ──────────────────────────────────
        if message.author.id == last_user_id:
            await message.reply(
                "⚠️ **Bạn không thể đếm 2 lần liên tiếp!**\n"
                "Hãy để người khác đếm trước nhé."
            )
            return

        # ── Kiểm tra 2: Số có đúng không? ─────────────────────────────────────
        if number_sent == expected_number:
            # ✅ ĐÚNG — cập nhật số và lưu thông tin người đếm
            data["current_number"] = number_sent
            data["last_user_id"] = message.author.id
            data["last_username"] = str(message.author.display_name)
            save_data(data_file, data)

            activity = discord.Game(name=f"Đang đếm: {number_sent} | /stats")
            await bot.change_presence(status=discord.Status.online, activity=activity)

            await message.add_reaction("❤️")

        else:
            # ❌ SAI — thông báo và reset (giữ lại counting_channel_id)
            await message.reply(
                f"❌ **Sai rồi!** Số tiếp theo phải là **{expected_number}**, "
                f"không phải **{number_sent}**.\n"
                f"😱 **Cả server phải đếm lại từ đầu!**"
            )
            reset_count(data_file, keep_channel=True)

            activity = discord.Game(name="Đang đếm: 0 | /stats")
            await bot.change_presence(status=discord.Status.online, activity=activity)

    # ── Slash Command: /stats ──────────────────────────────────────────────────

    @bot.tree.command(name="stats", description="Xem số hiện tại đang là bao nhiêu")
    async def slash_stats(interaction: discord.Interaction):
        """Hiển thị thống kê bộ đếm hiện tại dưới dạng embed đẹp."""
        data = load_data(data_file)
        current = data.get("current_number", 0)
        last_username = data.get("last_username")
        channel_id = data.get("counting_channel_id")

        embed = discord.Embed(
            title="📊 Thống kê Counting Bot",
            color=discord.Color.blurple(),
        )
        embed.add_field(name="🔢 Số hiện tại", value=f"**{current}**", inline=True)
        embed.add_field(name="⏭️ Số tiếp theo", value=f"**{current + 1}**", inline=True)
        embed.add_field(
            name="👤 Người đếm cuối",
            value=last_username if last_username else "Chưa có ai đếm",
            inline=False,
        )
        embed.add_field(
            name="📌 Kênh đếm số",
            value=f"<#{channel_id}>" if channel_id else "⚠️ Chưa thiết lập — Admin dùng `/start`",
            inline=False,
        )
        embed.set_footer(text="Admin dùng /start để bắt đầu trò chơi tại kênh bất kỳ.")

        await interaction.response.send_message(embed=embed)

    # ── Slash Command: /start (Admin) — Bắt đầu trò chơi tại kênh hiện tại ───

    @bot.tree.command(
        name="start",
        description="[Admin] Bắt đầu trò chơi đếm số tại kênh này, reset về 0",
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def slash_start(interaction: discord.Interaction):
        """Khóa kênh đếm số vào kênh hiện tại và reset bộ đếm về 0."""
        data = load_data(data_file)
        data["current_number"] = 0
        data["last_user_id"] = None
        data["last_username"] = None
        data["counting_channel_id"] = interaction.channel_id
        save_data(data_file, data)

        activity = discord.Game(name="Đang đếm: 0 | /stats")
        await bot.change_presence(status=discord.Status.online, activity=activity)

        await interaction.response.send_message(
            "🎮 **Trò chơi đếm số chính thức bắt đầu tại kênh này!**\n"
            "Hãy bắt đầu từ số **1**. Bot chỉ nhận số tại kênh này thôi nhé!\n"
            "*(Admin dùng `/stop` để kết thúc trò chơi)*"
        )

    @slash_start.error
    async def start_error(interaction: discord.Interaction, error):
        if isinstance(error, app_commands.MissingPermissions):
            await interaction.response.send_message(
                "🚫 Bạn không có quyền sử dụng lệnh này!", ephemeral=True
            )

    # ── Slash Command: /stop (Admin) — Dừng trò chơi ─────────────────────────

    @bot.tree.command(
        name="stop",
        description="[Admin] Dừng trò chơi đếm số, xóa kênh được chỉ định",
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def slash_stop(interaction: discord.Interaction):
        """Xóa counting_channel_id và dừng trò chơi."""
        reset_count(data_file, keep_channel=False)

        activity = discord.Game(name="Đã dừng | /start để chơi lại")
        await bot.change_presence(status=discord.Status.online, activity=activity)

        await interaction.response.send_message(
            "🛑 **Trò chơi đếm số đã kết thúc!**\n"
            "Dữ liệu đã được reset. Admin dùng `/start` ở bất kỳ kênh nào để chơi lại."
        )

    @slash_stop.error
    async def stop_error(interaction: discord.Interaction, error):
        if isinstance(error, app_commands.MissingPermissions):
            await interaction.response.send_message(
                "🚫 Bạn không có quyền sử dụng lệnh này!", ephemeral=True
            )

    return bot
