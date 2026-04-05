import discord
from discord.ext import commands, tasks
from itertools import cycle
import asyncio
from setting import TOKEN
import logging
import os

logging.basicConfig(level=logging.DEBUG, format='%(asctime)s:%(levelname)s:%(name)s: %(message)s')

try:
    if not discord.opus.is_loaded():
        m2_opus_path = "/opt/homebrew/lib/libopus.dylib"
        
        if os.path.exists(m2_opus_path):
            discord.opus.load_opus(m2_opus_path)
            logging.info(f"Opus 로딩 완료: {m2_opus_path}")
        else:
            discord.opus.load_opus("libopus.dylib")
            
except Exception as e:
    logging.warning(f"Opus 로딩 안됨: {e}")

from ping import PingCog
from help import HelpCog
from verify import VerifyCog
from verified_channel import VerifiedChannelCog
from entry import EntryCog
from exit import ExitCog
from music import MusicCog
from okay import AuthCog
from playlist import PlaylistCog
from soundcloud import SoundcloudMusicCog

intents = discord.Intents.all()
intents.members = True

client = commands.Bot(command_prefix="!", intents=intents)
BotName = "테스트봇"
bot_status = cycle(["접두사는 !", "모든 명령어는 !도움말", "봇은 상시로 업데이트 됩니다!"])

@tasks.loop(seconds=3)
async def change_status():
    await client.change_presence(status=discord.Status.online, activity=discord.Game(next(bot_status)))

@client.event
async def on_ready():
    logging.info(f"봇이 정상적으로 실행되었습니다. 사용이 가능합니다. 봇 이름은 : {client.user} 입니다.")
    logging.info(f"----------------------------------------------")
    if not change_status.is_running():
        change_status.start()
    await client.tree.sync()
    logging.info("슬래시 명령어가 성공적으로 동기화되었습니다.")

@client.before_invoke
async def before_invoke(ctx: commands.Context):
    logging.info(f"'{ctx.command}' 명령어가 '{ctx.author}'에 의해 실행되었습니다.")

async def setup_cogs():
    await client.add_cog(PingCog(client))
    logging.info("PingCog가 로드되었습니다.")
    await client.add_cog(HelpCog(client))
    logging.info("HelpCog가 로드되었습니다.")
    await client.add_cog(VerifyCog(client))
    logging.info("VerifyCog가 로드되었습니다.")
    await client.add_cog(VerifiedChannelCog(client))
    logging.info("VerifiedChannelCog가 로드되었습니다.")
    await client.add_cog(EntryCog(client))
    logging.info("EntryCog가 로드되었습니다.")
    await client.add_cog(ExitCog(client))
    logging.info("ExitCog가 로드되었습니다.")
    await client.add_cog(MusicCog(client))
    logging.info("MusicCog가 로드되었습니다.")
    await client.add_cog(AuthCog(client))
    logging.info("AuthCog가 로드되었습니다.")
    await client.add_cog(PlaylistCog(client))
    logging.info("PlaylistCog가 로드되었습니다.")
    await client.add_cog(SoundcloudMusicCog(client))
    logging.info("SoundcloudMusicCog가 로드되었습니다.")
    #await client.add_cog(LevelUp(client))
    #logging.info("LevelUpCog가 로드되었습니다.")

async def main():
    async with client:
        await setup_cogs()
        try:
            await client.start(TOKEN)
        except discord.errors.LoginFailure as e:
            logging.error("토큰이 일치하지 않습니다.")

if __name__ == "__main__":
    asyncio.run(main())
