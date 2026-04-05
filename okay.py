import discord
from discord.ext import commands

class AuthCog(commands.Cog):
    def __init__(self, client):
        self.client = client
        self.allowed_channel_id = 1104764073482133574

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return

        if message.channel.id == self.allowed_channel_id:
            try:
                await message.delete()
                await message.author.send(f"'{message.channel.name}' 채널에서는 슬래시 명령어만 사용할 수 있습니다.")
            except discord.Forbidden:
                pass

async def setup(client):
    await client.add_cog(AuthCog(client))
