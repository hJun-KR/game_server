import discord
from discord.ext import commands
import json
import os
import asyncio
import yt_dlp
import random

class PlaylistCog(commands.Cog):
    def __init__(self, client):
        self.bot = client
        self.path = "./playlist/"
        self.before_args = (
            "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 "
            "-nostdin -hide_banner -loglevel panic"
        )
        self.queues = {}

    async def leave_channel(self, ctx: commands.Context):
        voice = ctx.guild.voice_client
        if voice:
            voice.stop()
            await voice.disconnect()
            self.queues.pop(str(ctx.guild.id), None)
            await ctx.send("음성 채널에서 나갔습니다.")
        else:
            await ctx.send("봇이 음성 채널에 연결되어 있지 않습니다.", ephemeral=True)

    async def skip(self, ctx: commands.Context):
        voice = ctx.guild.voice_client
        if voice and voice.is_playing():
            voice.stop()
            await ctx.send("음악을 건너뛰었습니다.")
        else:
            await ctx.send("재생 중인 음악이 없습니다.", ephemeral=True)


    async def play_next(self, ctx: commands.Context):
        guild_id = str(ctx.guild.id)
        queue = self.queues.get(guild_id, [])

        if not queue:
            voice = ctx.guild.voice_client
            if voice:
                await voice.disconnect()
            return

        song = queue.pop(0)
        await self.play(ctx, song, autoplay=True)

    async def play(self, ctx: commands.Context, song, autoplay=False):
        voice_channel = ctx.author.voice.channel
        if not ctx.guild.voice_client:
            voice_client = await voice_channel.connect()
        else:
            voice_client = ctx.guild.voice_client

        source = discord.FFmpegPCMAudio(song['url'], before_options=self.before_args)
        
        def after_playing(error):
            coro = self.play_next(ctx)
            fut = asyncio.run_coroutine_threadsafe(coro, self.bot.loop)
            try:
                fut.result()
            except Exception as e:
                print(f"Error in after_playing: {e}")

        voice_client.play(source, after=after_playing)

        voice_client.source = discord.PCMVolumeTransformer(voice_client.source)
        voice_client.source.volume = 0.5

        embed = discord.Embed(
            title="🎵 노래 재생 중",
            description=f"[{song['title']}]({song['webpage_url']})",
            color=discord.Color.red()
        )
        embed.set_image(url=song.get('thumbnail', ""))
        
        await ctx.send(embed=embed)


        if not autoplay:
            guild_id = str(ctx.guild.id)
            if guild_id not in self.queues:
                self.queues[guild_id] = []
            self.queues[guild_id].append(song)

    def _get_youtube(self, url):
        ydl_opts = {'format': 'bestaudio/best', 'quiet': True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            if not url.startswith(("http://", "https://")):
                url = f"ytsearch1:{url}"
            info = ydl.extract_info(url, download=False)
            if "entries" in info:
                info = info["entries"][0]
            return {
                "title": info.get("title", "Unknown"),
                "webpage_url": info.get("webpage_url"),
                "url": info["url"],
                "thumbnail": info.get("thumbnail", "")
            }

    async def get_youtube_info(self, query):
        return await self.bot.loop.run_in_executor(None, self._get_youtube, query)

    @commands.hybrid_command(name="노래재생", description="노래를 재생합니다.")
    async def play_command(self, ctx: commands.Context, *, query: str):
        song = await self.get_youtube_info(query)
        guild_id = str(ctx.guild.id)
        if guild_id not in self.queues:
            self.queues[guild_id] = []
        
        if not ctx.guild.voice_client or not ctx.guild.voice_client.is_playing():
            await self.play(ctx, song)
        else:
            self.queues[guild_id].append(song)
            await ctx.send(f"✅ `{song['title']}`이(가) 대기열에 추가되었습니다.")

    @commands.hybrid_command(name="건너뛰기", description="현재 재생 중인 노래를 건너뜁니다.")
    async def skip_command(self, ctx: commands.Context):
        await self.skip(ctx)

    @commands.hybrid_command(name="나가기", description="봇을 음성 채널에서 내보냅니다.")
    async def leave_command(self, ctx: commands.Context):
        await self.leave_channel(ctx)

async def setup(client):
    await client.add_cog(PlaylistCog(client))
