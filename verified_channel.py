import discord
from discord.ext import commands
from discord import app_commands

class VerifiedChannelCog(commands.Cog):
    def __init__(self, client):
        self.client = client

    @app_commands.command(name="clear", description="채널의 메시지를 삭제합니다.")
    @app_commands.describe(channel="메시지를 삭제할 채널 (기본값: 현재 채널)")
    @commands.has_permissions(manage_messages=True)
    async def clear(self, interaction: discord.Interaction, channel: discord.TextChannel = None):
        if channel is None:
            channel = interaction.channel

        deleted_messages = await channel.purge(limit=None)
        await interaction.response.send_message(f'{len(deleted_messages)}개의 메시지를 삭제했습니다.', ephemeral=True, delete_after=5)

async def setup(client):
    await client.add_cog(VerifiedChannelCog(client))
