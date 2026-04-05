import discord
import time
import asyncio
import random
from discord.ext import commands
import get_youtube
import page
import confirm
import logging

log = logging.getLogger(__name__)


class MusicCog(commands.Cog):
    def __init__(self, client):
        self.client = client
        self.queues = {}
        log.debug("MusicCog 로드됨")

    def play_after(self, ctx: commands.Context, err):
        log.debug(f"guild {ctx.guild.id}에서 play_after 진입. 오류: {err}")
        if err:
            log.error(f"guild {ctx.guild.id}에서 플레이어 오류: {err}")
        
        coro = self.play_next(ctx)
        fut = asyncio.run_coroutine_threadsafe(coro, self.client.loop)
        try:
            fut.result()
        except Exception as e:
            log.error(f"guild {ctx.guild.id}의 play_after에서 play_next 실행 중 오류 발생: {e}", exc_info=True)
        log.debug(f"guild {ctx.guild.id}에서 play_after 종료")

    async def play_next(self, ctx: commands.Context):
        log.debug(f"guild {ctx.guild.id}에서 play_next 진입")
        voice = ctx.guild.voice_client
        if voice is None:
            log.debug(f"play_next: guild {ctx.guild.id}의 음성 클라이언트가 None입니다. 반환합니다.")
            return

        queue = self.queues.get(str(ctx.guild.id))

        if not queue:
            log.debug(f"play_next: guild {ctx.guild.id}의 대기열을 찾을 수 없습니다. 연결을 해제합니다.")
            try:
                await voice.disconnect(force=True)
            except Exception as e:
                log.warning(f"play_next 중 guild {ctx.guild.id}에서 연결 해제 오류 발생: {e}")
            log.debug(f"guild {ctx.guild.id}에서 play_next 종료 (대기열 없음)")
            return

        songs_in_queue = [k for k in queue.keys() if k != 'playing']
        loop_enabled = queue.get('playing', {}).get('loop')

        log.debug(f"play_next: guild {ctx.guild.id} 대기열 상태: {len(queue.keys())}개 항목. 루프: {loop_enabled}")
        if not loop_enabled and not songs_in_queue:
            log.info(f"guild {ctx.guild.id}의 재생 목록이 끝났습니다. 연결을 해제합니다.")
            try:
                await ctx.send(f"음악이 끝났어요. `{voice.channel}`에서 나갈께요.")
                await voice.disconnect(force=True)
                if str(ctx.guild.id) in self.queues:
                    del self.queues[str(ctx.guild.id)]
                    log.debug(f"play_next: guild {ctx.guild.id}의 대기열을 삭제했습니다.")
            except Exception as e:
                log.warning(f"guild {ctx.guild.id}에서 최종 연결 해제 중 오류 발생: {e}")
            log.debug(f"guild {ctx.guild.id}에서 play_next 종료 (재생 목록 종료)")
            return

        vol = queue["playing"]["vol"]

        if queue["playing"]["loop"] is True:
            log.info(f"guild {ctx.guild.id}에서 현재 곡을 반복 재생합니다.")
            tgt_url = queue["playing"]["tgt_url"]
            try:
                source = discord.FFmpegPCMAudio(
                    tgt_url,
                    before_options=get_youtube.before_args,
                    options="-vn"
                )
                voice.play(source, after=lambda e: self.play_after(ctx, e))
                voice.source = discord.PCMVolumeTransformer(voice.source)
                voice.source.volume = vol
            except Exception as e:
                log.error(f"guild {ctx.guild.id}에서 곡 반복 재생 중 오류 발생: {e}", exc_info=True)
                await ctx.send(f"재생 중 오류가 발생했습니다: {e}")
                if str(ctx.guild.id) in self.queues:
                    del self.queues[str(ctx.guild.id)]
                await voice.disconnect(force=True)
            log.debug(f"guild {ctx.guild.id}에서 play_next 종료 (반복 재생)")
            return

        log.debug(f"play_next: guild {ctx.guild.id}에 {len(songs_in_queue)}곡이 남았습니다.")

        if not songs_in_queue:
            log.warning(f"play_next: guild {ctx.guild.id}에서 곡 선택에 도달했지만 songs_in_queue가 비어 있습니다. 발생하면 안 되는 상황입니다.")
            if not queue.get("playing", {}).get("loop"):
                try:
                    await ctx.send(f"음악이 끝났어요. `{voice.channel}`에서 나갈께요.")
                    await voice.disconnect(force=True)
                    if str(ctx.guild.id) in self.queues:
                        del self.queues[str(ctx.guild.id)]
                except Exception:
                    pass
            log.debug(f"guild {ctx.guild.id}에서 play_next 종료 (대기열에 곡 없음)")
            return

        if queue["playing"]["random"]:
            log.info(f"guild {ctx.guild.id}에서 무작위 곡 선택 중")
            tgt_name = random.choice(songs_in_queue)
        else:
            log.info(f"guild {ctx.guild.id}에서 다음 곡 순차 선택 중")
            tgt_name = songs_in_queue[0]
        
        log.debug(f"play_next: guild {ctx.guild.id}의 다음 곡 키는 '{tgt_name}'입니다.")
        tgt_queue = queue[tgt_name]

        vid_url = tgt_queue["vid_url"]
        vid_title = tgt_queue["vid_title"]
        vid_author = tgt_queue["vid_author"]
        vid_channel_url = tgt_queue["vid_channel_url"]
        tgt_url = tgt_queue["tgt_url"]
        thumb = tgt_queue["thumb"]
        req_by = self.client.get_user(int(tgt_queue["req_by"]))

        log.info(f"guild {ctx.guild.id}에서 다음 곡 재생: '{vid_title}'")
        before_opts = f'{get_youtube.before_args} -user_agent "{get_youtube.USER_AGENT}" -referer "https://www.youtube.com/"'
        ffmpeg_headers = tgt_queue.get("http_headers") or get_youtube.default_http_headers
        if ffmpeg_headers:
            header_str = "".join(f"{k}: {v}\\r\\n" for k, v in ffmpeg_headers.items()) + "\\r\\n"
            before_opts = f'{before_opts} -headers "{header_str}"'
        try:
            source = discord.FFmpegPCMAudio(
                tgt_url,
                before_options=before_opts,
                options="-vn"
            )
            voice.play(source, after=lambda e: self.play_after(ctx, e))
            voice.source = discord.PCMVolumeTransformer(voice.source)
            voice.source.volume = vol
        except Exception as e:
            log.error(f"guild {ctx.guild.id}에서 다음 곡 재생 중 오류 발생: {e}", exc_info=True)
            await ctx.send(f"재생 시작 중 오류: {e}")
            if str(ctx.guild.id) in self.queues:
                del self.queues[str(ctx.guild.id)]
            await voice.disconnect(force=True)
            log.debug(f"guild {ctx.guild.id}에서 play_next 종료 (오류 발생)")
            return

        embed = discord.Embed(title="유튜브 음악 재생", color=discord.Colour.from_rgb(255, 0, 0))
        uploader_text = f"[`{vid_author}`]({vid_channel_url})" if vid_channel_url else f"`{vid_author}`"
        title_text = f"[`{vid_title}`]({vid_url})" if vid_url else f"`{vid_title}`"
        embed.add_field(name="재생 시작",
                        value=f"업로더: {uploader_text}\n제목: {title_text}",
                        inline=False)
        embed.add_field(name="요청자", value=f"{req_by.mention} (`{req_by}`)", inline=False)
        if thumb:
            embed.set_image(url=str(thumb))

        queue["playing"].update({
            "vid_url": vid_url,
            "vid_title": vid_title,
            "vid_author": vid_author,
            "vid_channel_url": vid_channel_url,
            "thumb": thumb,
            "tgt_url": tgt_url,
            "req_by": tgt_queue["req_by"]
        })

        await ctx.send(embed=embed)
        del queue[tgt_name]
        log.debug(f"play_next: guild {ctx.guild.id} 대기열에서 '{tgt_name}'을(를) 제거했습니다. 새로운 대기열 크기: {len(queue.keys())}.")
        log.debug(f"guild {ctx.guild.id}에서 play_next 종료")

    @staticmethod
    async def check_voice(ctx: commands.Context, resume=False):
        log.debug(f"guild {ctx.guild.id}에서 check_voice 진입")
        voice = ctx.guild.voice_client
        user_voice = ctx.author.voice
        if user_voice is None:
            await ctx.send(f"{ctx.author.mention} 먼저 음성 채널에 들어와주세요.", ephemeral=True)
            log.debug(f"guild {ctx.guild.id}에서 check_voice 종료 (사용자가 음성 채널에 없음)")
            return False
        if voice is None:
            await ctx.send(f"{ctx.author.mention} 재생을 먼저 해주세요.", ephemeral=True)
            log.debug(f"guild {ctx.guild.id}에서 check_voice 종료 (봇이 음성 채널에 없음)")
            return False
        if not voice.is_playing() and not voice.is_paused():
            if resume is True:
                log.debug(f"guild {ctx.guild.id}에서 check_voice 종료 (resume=True, 재생 중 아님)")
                return True
            await ctx.send(f"{ctx.author.mention} 현재 재생중인 노래가 없습니다.", ephemeral=True)
            log.debug(f"guild {ctx.guild.id}에서 check_voice 종료 (재생 중 아님)")
            return None
        log.debug(f"guild {ctx.guild.id}에서 check_voice 종료 (성공)")
        return True

    @commands.hybrid_command(name="재생", description="음악을 재생합니다.", aliases=["play", "p", "ㅔ"])
    async def play(self, ctx: commands.Context, *, url: str):
        log.debug(f"guild {ctx.guild.id}에서 url '{url}'로 play() 진입")
        await ctx.defer()
        user_voice = ctx.author.voice
        if user_voice is None:
            await ctx.send(content=f"{ctx.author.mention} 먼저 음성 채널에 들어와주세요.")
            log.debug(f"guild {ctx.guild.id}에서 play() 종료 (작성자가 음성 채널에 없음)")
            return
        voice_channel = user_voice.channel
        
        voice = ctx.guild.voice_client
        if voice is None:
            log.info(f"guild {ctx.guild.id}의 음성 채널 {voice_channel.id}에 연결 중")
            try:
                await voice_channel.connect(self_deaf=True)
                voice = ctx.guild.voice_client
            except Exception as e:
                log.error(f"guild {ctx.guild.id}의 음성 채널 연결 실패: {e}", exc_info=True)
                await ctx.send(content=f"음성 채널 접속에 실패했습니다: {e}")
                return
        
        log.debug(f"play: guild {ctx.guild.id}의 음성 채널이 연결되었습니다.")

        is_active = voice.is_playing() or voice.is_paused()
        queue = self.queues.get(str(ctx.guild.id))

        if not is_active or not queue:
            log.info(f"guild {ctx.guild.id}의 대기열이 비어 있거나 활성화되지 않았습니다. 새 대기열을 생성합니다.")
            if is_active:
                log.warning(f"guild {ctx.guild.id}의 상태 불일치: 재생 중이지만 대기열이 없습니다. 재생을 중단합니다.")
                voice.stop()
            self.queues[str(ctx.guild.id)] = {}
        
        queue = self.queues[str(ctx.guild.id)]
        log.debug(f"play: guild {ctx.guild.id}의 대기열을 가져왔습니다. 크기: {len(queue.keys())}")

        try:
            log.debug(f"play: guild {ctx.guild.id}에서 유튜브에서 '{url}' 검색 중")
            search_res = await get_youtube.get_youtube(url)
        except Exception as e:
            log.error(f"guild {ctx.guild.id}의 유튜브 검색 실패: {e}", exc_info=True)
            await ctx.send(content=f"{ctx.author.mention} 유튜브 검색/추출 중 오류가 발생했습니다: {e}")
            return

        log.debug(f"play: guild {ctx.guild.id}에서 유튜브 응답 정보 추출 중")
        try:
            vid_title = search_res.get("title", "제목 없음")
            vid_url = search_res.get("webpage_url")
            vid_author = search_res.get("uploader") or search_res.get("channel") or "알 수 없음"
            vid_channel_url = search_res.get("uploader_url") or search_res.get("channel_url")

            thumb = search_res.get("thumbnail")
            if not thumb and "thumbnails" in search_res:
                if len(search_res["thumbnails"]) > 0:
                    thumb = search_res["thumbnails"][-1].get("url")

            tgt_url = search_res.get("url")
            if not tgt_url:
                if "formats" in search_res and len(search_res["formats"]) > 0:
                    for f in reversed(search_res.get("formats", [])):
                        if f.get("acodec") != "none" and f.get("url"):
                            tgt_url = f["url"]
                            break
            
            if not tgt_url:
                log.error(f"guild {ctx.guild.id}에서 '{url}'의 스트림 URL을 찾을 수 없습니다.")
                await ctx.send(content=f"{ctx.author.mention} 스트림 URL을 가져오지 못했습니다. 다른 노래를 시도해 주세요.")
                return

        except Exception as e:
            log.error(f"guild {ctx.guild.id}의 응답 처리 오류: {e}", exc_info=True)
            await ctx.send(content=f"{ctx.author.mention} 응답 처리 중 오류가 발생했습니다: {e}")
            return

        default_vol = 0.3
        embed = discord.Embed(title="유튜브 음악 재생", color=discord.Colour.from_rgb(255, 0, 0))
        
        uploader_text = f"[`{vid_author}`]({vid_channel_url})" if vid_channel_url else f"`{vid_author}`"
        title_text = f"[`{vid_title}`]({vid_url})" if vid_url else f"`{vid_title}`"

        ffmpeg_headers = search_res.get("http_headers") or get_youtube.default_http_headers

        if voice.is_playing() or voice.is_paused():
            log.info(f"guild {ctx.guild.id}의 대기열에 곡 추가: '{vid_title}'")
            current_time = round(time.time())
            queue[str(current_time)] = {
                "vid_url": vid_url, "vid_title": vid_title, "vid_author": vid_author,
                "vid_channel_url": vid_channel_url, "thumb": thumb, "tgt_url": tgt_url,
                "req_by": ctx.author.id, "http_headers": ffmpeg_headers
            }
            embed.add_field(name="재생 목록에 추가됨", value=f"업로더: {uploader_text}\n제목: {title_text}", inline=False)
            embed.add_field(name="요청자", value=f"{ctx.author.mention} (`{ctx.author}`)", inline=False)
            if thumb:
                embed.set_image(url=thumb)
            await ctx.send(embed=embed)
            log.debug(f"guild {ctx.guild.id}에서 play() 종료 (곡 대기열 추가됨)")
            return

        log.info(f"guild {ctx.guild.id}에서 재생 시작: '{vid_title}'")
        before_opts = f'{get_youtube.before_args} -user_agent "{get_youtube.USER_AGENT}" -referer "https://www.youtube.com/"'
        if ffmpeg_headers:
            header_str = "".join(f"{k}: {v}\\r\\n" for k, v in ffmpeg_headers.items()) + "\\r\\n"
            before_opts = f'{before_opts} -headers "{header_str}"'
        try:
            source = discord.FFmpegPCMAudio(tgt_url, before_options=before_opts, options="-vn")
            voice.play(source, after=lambda e: self.play_after(ctx, e))
            voice.source = discord.PCMVolumeTransformer(voice.source)
            voice.source.volume = default_vol
        except Exception as e:
            log.error(f"guild {ctx.guild.id}에서 voice.play() 실패: {e}", exc_info=True)
            await ctx.send(content=f"{ctx.author.mention} 재생을 시작하지 못했습니다: {e}")
            return

        embed.add_field(name="재생 시작", value=f"업로더: {uploader_text}\n제목: {title_text}", inline=False)
        embed.add_field(name="요청자", value=f"{ctx.author.mention} (`{ctx.author}`)", inline=False)
        if thumb:
            embed.set_image(url=thumb)
        await ctx.send(embed=embed)

        if "playing" not in queue:
            queue["playing"] = {}
        queue["playing"].update({
            "vid_url": vid_url, "vid_title": vid_title, "vid_author": vid_author,
            "vid_channel_url": vid_channel_url, "thumb": thumb, "tgt_url": tgt_url,
            "vol": default_vol, "req_by": ctx.author.id, "loop": False, "random": False,
            "http_headers": ffmpeg_headers
        })
        log.debug(f"play: guild {ctx.guild.id}의 'playing' 정보를 업데이트했습니다.")
        log.debug(f"guild {ctx.guild.id}에서 play() 종료")

    @commands.hybrid_command(name='루프', description="재생중인 음악을 무한 반복하거나 무한 반복을 해제합니다.", aliases=["무한반복", "loop", "repeat", "u"])
    async def music_loop(self, ctx: commands.Context):
        log.debug(f"guild {ctx.guild.id}에서 music_loop 진입")
        await ctx.defer()
        if not await self.check_voice(ctx):
            return
        queue = self.queues[str(ctx.guild.id)]
        
        new_loop_state = not queue["playing"].get("loop", False)
        log.info(f"guild {ctx.guild.id}의 루프 상태를 {new_loop_state}(으)로 설정 중")
        
        res = await confirm.confirm(ctx, f"{ctx.author.mention} 정말로 이 음악을 무한반복{'할까요' if new_loop_state else '을 해제할까요'}?")
        if not res:
            await ctx.send(content=f"{ctx.author.mention} 무한반복이 취소되었습니다.")
            return

        queue["playing"]["loop"] = new_loop_state
        await ctx.send(content=f"{ctx.author.mention} 이 음악을 무한반복{'할께요' if new_loop_state else '이 해제되었습니다'}.")
        log.debug(f"guild {ctx.guild.id}에서 music_loop 종료")

    @commands.hybrid_command(name="셔플", description="대기 리스트에서 음악을 무작위로 재생합니다.", aliases=["랜덤", "random", "shuffle", "sf", "ㄶ", "ㄴㅎ"])
    async def shuffle(self, ctx: commands.Context):
        log.debug(f"guild {ctx.guild.id}에서 shuffle 진입")
        await ctx.defer()
        if not await self.check_voice(ctx):
            return
        queue = self.queues[str(ctx.guild.id)]

        new_random_state = not queue["playing"].get("random", False)
        log.info(f"guild {ctx.guild.id}의 랜덤 상태를 {new_random_state}(으)로 설정 중")

        res = await confirm.confirm(ctx, f"{ctx.author.mention} 정말로 랜덤 재생을 {'켤까요' if new_random_state else '해제할까요'}?")
        if not res:
            await ctx.send(content=f"{ctx.author.mention} 랜덤 재생이 취소되었습니다.")
            return
            
        queue["playing"]["random"] = new_random_state
        await ctx.send(content=f"{ctx.author.mention} 랜덤 재생이 {'켜졌어요' if new_random_state else '해제되었습니다'}.")
        log.debug(f"guild {ctx.guild.id}에서 shuffle 종료")

    @commands.hybrid_command(name="스킵", description="재생중인 음악을 스킵합니다.", aliases=["s", "skip", "ㄴ"])
    async def skip(self, ctx: commands.Context):
        log.debug(f"guild {ctx.guild.id}에서 skip 진입")
        voice = ctx.guild.voice_client
        if not await self.check_voice(ctx):
            return
        log.info(f"guild {ctx.guild.id}에서 곡 스킵 중")
        voice.stop()
        await ctx.send("음악을 스킵했습니다.")
        log.debug(f"guild {ctx.guild.id}에서 skip 종료")

    @commands.hybrid_command(name="정지", description="음악 재생을 멈춥니다.", aliases=["stop", "ㄴ새ㅔ", "st"])
    async def stop(self, ctx: commands.Context):
        log.debug(f"guild {ctx.guild.id}에서 stop 진입")
        voice = ctx.guild.voice_client
        if not await self.check_voice(ctx):
            return
        
        log.info(f"guild {ctx.guild.id}에서 재생 중단 중")
        if str(ctx.guild.id) in self.queues:
            del self.queues[str(ctx.guild.id)]
            log.debug(f"stop: guild {ctx.guild.id}의 대기열을 삭제했습니다.")
        voice.stop()
        await ctx.send("음악 재생을 멈췄습니다.")
        log.debug(f"guild {ctx.guild.id}에서 stop 종료")

    @commands.hybrid_command(name="일시정지", description="음악을 일시정지합니다.", aliases=["pause", "i"])
    async def pause(self, ctx: commands.Context):
        log.debug(f"guild {ctx.guild.id}에서 pause 진입")
        voice = ctx.guild.voice_client
        if not await self.check_voice(ctx):
            return
        log.info(f"guild {ctx.guild.id}에서 플레이어 일시정지 중")
        voice.pause()
        await ctx.send(f"{ctx.author.mention} 플레이어를 일시정지했습니다.")
        log.debug(f"guild {ctx.guild.id}에서 pause 종료")

    @commands.hybrid_command(name="계속재생", description="음악 일시정지를 해제합니다.", aliases=["resume", "r", "ㄱ"])
    async def resume(self, ctx: commands.Context):
        log.debug(f"guild {ctx.guild.id}에서 resume 진입")
        voice = ctx.guild.voice_client
        if not await self.check_voice(ctx, resume=True):
            return
        log.info(f"guild {ctx.guild.id}에서 플레이어 재생 재개 중")
        voice.resume()
        await ctx.send(f"{ctx.author.mention} 음악을 계속 재생합니다.")
        log.debug(f"guild {ctx.guild.id}에서 resume 종료")

    @commands.hybrid_command(name="강제연결해제", description="봇 오류로 음악 재생에 문제가 발생했을 때 강제로 접속을 해제합니다.", aliases=["나가", "제발나가", "quit", "leave", "l", "ㅣ", "dc"])
    async def force_quit(self, ctx: commands.Context):
        log.debug(f"guild {ctx.guild.id}에서 force_quit 진입")
        voice = ctx.guild.voice_client
        if voice:
            log.info(f"guild {ctx.guild.id}에서 강제 연결 해제 중")
            if str(ctx.guild.id) in self.queues:
                del self.queues[str(ctx.guild.id)]
            await voice.disconnect(force=True)
        await ctx.send("강제 연결 해제가 완료되었습니다.")
        log.debug(f"guild {ctx.guild.id}에서 force_quit 종료")

    @commands.hybrid_command(name="볼륨", description="음악의 볼륨을 조절합니다.", aliases=["volume", "vol", "v", "패ㅣㅕㅡㄷ", "ㅍ"])
    async def volume(self, ctx: commands.Context, vol: int = None):
        log.debug(f"guild {ctx.guild.id}에서 volume 진입")
        if vol is not None and (vol > 100 or vol <= 0):
            await ctx.send("볼륨은 1에서 100 사이로 설정해주세요.", ephemeral=True)
            return

        if str(ctx.guild.id) not in self.queues:
            await ctx.send("현재 재생중이 아닙니다.", ephemeral=True)
            return

        queue = self.queues[str(ctx.guild.id)]
        if not await self.check_voice(ctx):
            return

        current_vol = float(queue.get("playing", {}).get("vol", 0.3))
        if vol is None:
            await ctx.send(f"{ctx.author.mention} 현재 볼륨은 `{current_vol * 100:.0f}%` 입니다.")
            return
        
        log.info(f"guild {ctx.guild.id}의 볼륨을 {vol}%로 설정 중")
        new_vol = vol / 100
        if "playing" in queue:
            queue["playing"]["vol"] = new_vol
        if ctx.guild.voice_client and ctx.guild.voice_client.source:
            ctx.guild.voice_client.source.volume = new_vol
        await ctx.send(f"{ctx.author.mention} 볼륨이 `{vol}%`로 변경되었습니다.")
        log.debug(f"guild {ctx.guild.id}에서 volume 종료")

    @commands.hybrid_command(name="대기리스트", description="현재 대기 리스트를 보여줍니다.", aliases=["q", "ㅂ", "대기열", "재생리스트", "pl", "ql", "queuelist", "비", "ㅔㅣ"])
    async def queue_list(self, ctx: commands.Context):
        log.debug(f"guild {ctx.guild.id}에서 queue_list 진입")
        await ctx.defer()
        
        queue = self.queues.get(str(ctx.guild.id))
        if not queue:
            await ctx.send("현재 재생중이 아닙니다.", ephemeral=True)
            return

        playing_data = queue.get("playing")
        if not playing_data:
            await ctx.send("현재 재생중인 곡 정보가 없습니다.", ephemeral=True)
            return

        one_embed = discord.Embed(title="현재 재생중", colour=discord.Color.green())
        try:
            one_embed.set_author(name=ctx.guild.name, icon_url=ctx.guild.icon.url)
        except Exception:
            one_embed.set_author(name=ctx.guild.name)

        if playing_data.get("thumb"):
            one_embed.set_image(url=playing_data.get("thumb"))
        
        req_by = self.client.get_user(int(playing_data["req_by"]))
        uploader_text = f"[`{playing_data['vid_author']}`]({playing_data['vid_channel_url']})" if playing_data.get('vid_channel_url') else f"`{playing_data['vid_author']}`"
        title_text = f"[`{playing_data['vid_title']}`]({playing_data['vid_url']})" if playing_data.get('vid_url') else f"`{playing_data['vid_title']}`"
        
        one_embed.add_field(name="정보", value=f"업로더: {uploader_text}\n제목: {title_text}", inline=False)
        one_embed.add_field(name="요청자", value=f"{req_by.mention} (`{req_by}`)", inline=False)
        one_embed.add_field(name="현재 볼륨", value=f"{float(playing_data['vol']) * 100:.0f}%", inline=False)
        
        songs_in_queue = [k for k in queue.keys() if k != 'playing']
        one_embed.add_field(name="대기중인 음악 개수", value=f"{len(songs_in_queue)}개")

        if ctx.guild.voice_client and ctx.guild.voice_client.is_paused():
            one_embed.add_field(name="플레이어 상태", value="현재 일시정지 상태입니다.", inline=False)
        elif playing_data.get("random", False):
            one_embed.add_field(name="플레이어 상태", value="랜덤 재생 기능이 켜져있습니다.", inline=False)

        embed_list = [one_embed]

        if not songs_in_queue:
            await ctx.send(embed=one_embed)
            log.debug(f"guild {ctx.guild.id}에서 queue_list 종료 (대기열에 곡 없음)")
            return

        next_song_data = queue[songs_in_queue[0]]
        next_embed = discord.Embed(title="다음곡", color=discord.Colour.red())
        try:
            next_embed.set_author(name=ctx.guild.name, icon_url=ctx.guild.icon.url)
        except Exception:
            next_embed.set_author(name=ctx.guild.name)
        if next_song_data.get("thumb"):
            next_embed.set_image(url=next_song_data.get("thumb"))
        
        next_req_by = self.client.get_user(int(next_song_data["req_by"]))
        next_uploader_text = f"[`{next_song_data['vid_author']}`]({next_song_data['vid_channel_url']})" if next_song_data.get('vid_channel_url') else f"`{next_song_data['vid_author']}`"
        next_title_text = f"[`{next_song_data['vid_title']}`]({next_song_data['vid_url']})" if next_song_data.get('vid_url') else f"`{next_song_data['vid_title']}`"
        
        next_embed.add_field(name="정보", value=f"업로더: {next_uploader_text}\n제목: {next_title_text}", inline=False)
        next_embed.add_field(name="요청자", value=f"{next_req_by.mention} (`{next_req_by}`)", inline=False)
        embed_list.append(next_embed)
        
        temp_ql_embed = discord.Embed(title="뮤직 대기 리스트", color=discord.Colour.from_rgb(225, 225, 225))
        temp_ql_embed.set_author(name=ctx.guild.name)
        page_size = 5
        
        current_page = None
        for i, song_key in enumerate(songs_in_queue):
            if i % page_size == 0:
                if current_page is not None:
                    embed_list.append(current_page)
                current_page = temp_ql_embed.copy()

            song_data = queue[song_key]
            queue_req_by = self.client.get_user(int(song_data["req_by"]))
            queue_title_text = f"[`{song_data['vid_title']}`]({song_data['vid_url']})" if song_data.get('vid_url') else f"`{song_data['vid_title']}`"
            current_page.add_field(name=f"대기리스트 {i + 1}", value=f"제목: {queue_title_text}\n요청자: {queue_req_by.mention} (`{queue_req_by}`)", inline=False)
        
        if current_page is not None and len(current_page.fields) > 0:
            embed_list.append(current_page)
        
        await page.start_page(ctx, embed_list, embed=True)
        log.debug(f"guild {ctx.guild.id}에서 queue_list 종료")


async def setup(client):
    await client.add_cog(MusicCog(client))
    log.info("MusicCog 로드됨.")
