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
        default = {"current_number": 0, "last_user_id": None, "last_username": None}
        save_data(data_file, default)
        return default
    with open(data_file, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data_file: str, data: dict) -> None:
    """Ghi dữ liệu vào file JSON để lưu trữ lâu dài."""
    with open(data_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def reset_count(data_file: str) -> None:
    """Reset bộ đếm về 0 — gọi khi có người đếm sai."""
    save_data(data_file, {
        "current_number": 0,
        "last_user_id": None,
        "last_username": None,
    })


def create_bot(data_file: str) -> ext_commands.Bot:
    """
    Tạo và trả về một instance Bot đã cấu hình đầy đủ.
    Tham số data_file: đường dẫn tuyệt đối đến data.json.
    """
    # Intents — cần bật Message Content Intent trên Developer Portal
    intents = discord.Intents.default()
    intents.message_content = True

    bot = ext_commands.Bot(command_prefix="!", intents=intents)

    # ── Sự kiện on_ready ───────────────────────────────────────────────────────

    @bot.event
    async def on_ready():
        print(f"[Bot] Đã đăng nhập: {bot.user} (ID: {bot.user.id})")
        data = load_data(data_file)
        print(f"[Bot] Số hiện tại: {data['current_number']}")

        # Đồng bộ Slash Commands lên Discord
        try:
            synced = await bot.tree.sync()
            print(f"[Bot] Đã đồng bộ {len(synced)} slash command(s).")
        except Exception as e:
            print(f"[Bot] Lỗi đồng bộ slash commands: {e}")

        # Cập nhật trạng thái hiển thị của bot
        data = load_data(data_file)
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

        content = message.content.strip()

        # Bỏ qua nếu không phải số nguyên dương
        if not content.isdigit():
            return

        number_sent = int(content)

        # Bỏ qua số 0 — không ai đếm từ 0
        if number_sent == 0:
            return

        data = load_data(data_file)
        current_number = data.get("current_number", 0)
        last_user_id = data.get("last_user_id")
        expected_number = current_number + 1

        # ── Kiểm tra 1: Đếm 2 lần liên tiếp ──────────────────────────────────
        if message.author.id == last_user_id:
            await message.reply(
                "⚠️ **Bạn không thể đếm 2 lần liên tiếp!**\n"
                "Hãy để người khác đếm trước nhé."
            )
            return  # Giữ nguyên số cũ

        # ── Kiểm tra 2: Số có đúng không? ─────────────────────────────────────
        if number_sent == expected_number:
            # ✅ ĐÚNG — cập nhật số và lưu thông tin người đếm
            data["current_number"] = number_sent
            data["last_user_id"] = message.author.id
            data["last_username"] = str(message.author.display_name)
            save_data(data_file, data)

            # Cập nhật trạng thái bot
            activity = discord.Game(name=f"Đang đếm: {number_sent} | /stats")
            await bot.change_presence(status=discord.Status.online, activity=activity)

            # React tim để xác nhận
            await message.add_reaction("❤️")

        else:
            # ❌ SAI — thông báo và reset
            await message.reply(
                f"❌ **Sai rồi!** Số tiếp theo phải là **{expected_number}**, "
                f"không phải **{number_sent}**.\n"
                f"😱 **Cả server phải đếm lại từ đầu!**"
            )
            reset_count(data_file)

            # Cập nhật activity về 0
            activity = discord.Game(name="Đang đếm: 0 | /stats")
            await bot.change_presence(status=discord.Status.online, activity=activity)

    # ── Slash Command: /stats ──────────────────────────────────────────────────

    @bot.tree.command(name="stats", description="Xem số hiện tại đang là bao nhiêu")
    async def slash_stats(interaction: discord.Interaction):
        """Hiển thị thống kê bộ đếm hiện tại dưới dạng embed đẹp."""
        data = load_data(data_file)
        current = data.get("current_number", 0)
        last_username = data.get("last_username")

        embed = discord.Embed(
            title="📊 Thống kê Counting Bot",
            color=discord.Color.blurple(),
        )
        embed.add_field(name="🔢 Số hiện tại", value=f"**{current}**", inline=True)
        embed.add_field(
            name="⏭️ Số tiếp theo",
            value=f"**{current + 1}**",
            inline=True,
        )
        embed.add_field(
            name="👤 Người đếm cuối",
            value=last_username if last_username else "Chưa có ai đếm",
            inline=False,
        )
        embed.set_footer(text="Gõ số tiếp theo trong chat để đếm!")

        await interaction.response.send_message(embed=embed)

    # ── Slash Command: /reset (chỉ Admin) ─────────────────────────────────────

    @bot.tree.command(name="reset", description="[Admin] Reset bộ đếm về 0")
    @app_commands.checks.has_permissions(administrator=True)
    async def slash_reset(interaction: discord.Interaction):
        """Cho phép Admin reset bộ đếm về 0."""
        reset_count(data_file)
        await interaction.response.send_message(
            "🔄 Bộ đếm đã được reset về **0**. Hãy bắt đầu lại từ **1**!",
            ephemeral=False,
        )
        activity = discord.Game(name="Đang đếm: 0 | /stats")
        await bot.change_presence(status=discord.Status.online, activity=activity)

    @slash_reset.error
    async def reset_error(interaction: discord.Interaction, error):
        if isinstance(error, app_commands.MissingPermissions):
            await interaction.response.send_message(
                "🚫 Bạn không có quyền sử dụng lệnh này!", ephemeral=True
            )

    return bot
