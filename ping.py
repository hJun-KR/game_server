import discord
from discord.ext import commands

class PingCog(commands.Cog):
    def __init__(self, client):
        self.client = client

    @commands.Cog.listener()
    async def on_ready(self):
        print("PingCog가 준비되었습니다.")

    @commands.hybrid_command(name="핑", description="봇의 지연시간을 보여줍니다.")
    async def ping(self, ctx: commands.Context):
        bot_latency = round(self.client.latency * 1000)
        await ctx.send(f"퐁! {bot_latency}ms :ping_pong:")

async def setup(client):
    await client.add_cog(PingCog(client))
