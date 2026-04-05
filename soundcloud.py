import discord
from discord.ext import commands
import yt_dlp
import asyncio
import random

class SoundcloudMusicCog(commands.Cog):
    def __init__(self, client):
        self.bot = client
        self.now_playing = None
        self.queues = {}
        self.default_volume = 0.5

        self.before_args = (
            "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 "
            "-nostdin -hide_banner -loglevel panic"
        )

    async def ensure_voice(self, ctx: commands.Context):
        if not ctx.author.voice:
            await ctx.send("🎧 먼저 음성 채널에 들어가주세요.", ephemeral=True)
            return None
        if not ctx.guild.voice_client:
            return await ctx.author.voice.channel.connect()
        return ctx.guild.voice_client

    async def play_next(self, ctx: commands.Context):
        if not self.queues.get(ctx.guild.id):
            await ctx.channel.send("✅ 재생할 노래가 없습니다. 음성 채널을 떠납니다.")
            await ctx.guild.voice_client.disconnect()
            return

        next_track = self.queues[ctx.guild.id].pop(0)
        await self.play_track(ctx, next_track, autoplay=True)

    async def play_track(self, ctx: commands.Context, track, autoplay=False):
        try:
            voice_client = await self.ensure_voice(ctx)
            if not voice_client:
                return
            
            source = discord.FFmpegPCMAudio(track["url"], before_options=self.before_args)
            
            def after_playing(error):
                coro = self.play_next(ctx)
                fut = asyncio.run_coroutine_threadsafe(coro, self.bot.loop)
                try:
                    fut.result()
                except Exception as e:
                    print(f"Error in after_playing: {e}")

            voice_client.play(source, after=after_playing)

            voice_client.source = discord.PCMVolumeTransformer(voice_client.source)
            voice_client.source.volume = self.default_volume

            self.now_playing = track

            embed = discord.Embed(
                title="🎵 지금 재생 중",
                description=f"[{track['title']}]({track['webpage_url']})",
                color=discord.Color.orange()
            )
            if track.get("thumbnail"):
                embed.set_thumbnail(url=track["thumbnail"])
            
            await ctx.send(embed=embed)

        except Exception as e:
            await ctx.send(f"❌ 재생 중 오류 발생: `{e}`")

    @commands.hybrid_command(name="ps", description="사운드클라우드 또는 유튜브 노래를 재생합니다.")
    async def play_command(self, ctx: commands.Context, *, query: str):
        voice_client = await self.ensure_voice(ctx)
        if not voice_client:
            return

        track = await self.get_youtube_info(query)
        
        if ctx.guild.id not in self.queues:
            self.queues[ctx.guild.id] = []

        if not voice_client.is_playing():
            await self.play_track(ctx, track)
        else:
            self.queues[ctx.guild.id].append(track)
            await ctx.send(f"📦 `{track['title']}`이(가) 대기열에 추가되었습니다. (현재 {len(self.queues[ctx.guild.id])}곡 대기 중)")

    @commands.hybrid_command(name="ss", description="현재 재생 중인 노래를 건너뜁니다.")
    async def skip_command(self, ctx: commands.Context):
        voice_client = ctx.guild.voice_client
        if voice_client and voice_client.is_playing():
            await ctx.send("⏭️ 현재 노래를 스킵합니다.")
            voice_client.stop()
        else:
            await ctx.send("❌ 재생 중인 노래가 없습니다.", ephemeral=True)

    @commands.hybrid_command(name="lss", description="봇을 음성 채널에서 내보냅니다.")
    async def leave_command(self, ctx: commands.Context):
        if ctx.guild.voice_client:
            self.queues.pop(ctx.guild.id, None)
            await ctx.guild.voice_client.disconnect()
            await ctx.send("👋 음성 채널을 나갑니다.")
        else:
            await ctx.send("❌ 음성 채널에 연결되어 있지 않습니다.", ephemeral=True)

    @commands.hybrid_command(name="vs", description="봇의 음량을 조절합니다.")
    async def volume_command(self, ctx: commands.Context, volume: int):
        if not ctx.guild.voice_client or not ctx.guild.voice_client.source:
            await ctx.send("❌ 현재 재생 중인 노래가 없습니다.", ephemeral=True)
            return

        volume = max(0, min(200, volume))
        ctx.guild.voice_client.source.volume = volume / 100.0
        await ctx.send(f"🔊 볼륨을 {volume}%로 설정했습니다.")

    async def get_youtube_info(self, query):
        ydl_opts = {"format": "bestaudio/best", "quiet": True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            if not query.startswith(("http://", "https://")):
                query = f"ytsearch1:{query}"
            info = ydl.extract_info(query, download=False)
            if "entries" in info:
                info = info["entries"][0]
            return {
                "title": info.get("title"),
                "webpage_url": info.get("webpage_url"),
                "url": info["url"],
                "thumbnail": info.get("thumbnail"),
            }

async def setup(bot):
    await bot.add_cog(SoundcloudMusicCog(bot))
