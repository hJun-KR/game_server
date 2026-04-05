import discord
from discord.ext import commands
from discord.ui import Button, View

class HelpView(discord.ui.View):
    def __init__(self, ctx: commands.Context, **kwargs):
        super().__init__(timeout=None, **kwargs)
        self.ctx = ctx

        self.add_item(GenralButton())
        self.add_item(GameButton())
        self.add_item(MusicButton())
        self.add_item(PlaylistButton())
        self.add_item(CancelButton())
        
    async def interaction_check(self, interaction: discord.Interaction):
        if self.ctx.author != interaction.user:
            await interaction.response.send_message("다른 사람의 도움말 버튼은 누를 수 없습니다.", ephemeral=True)
            return False
        return True

class GenralButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.label = f"💬일반"
        self.style = discord.ButtonStyle.green
        self.custom_id = "genral_button"

    async def callback(self, interaction: discord.Interaction):
        embed = discord.Embed(title="💬일반 도움말", description="일반적인 도움말 정보입니다.")
        embed.add_field(name="/도움말 (!도움말)", value="도움말을 표시합니다.", inline=False)
        embed.add_field(name="/핑 (!핑)", value="현재 핑과 퐁을 출력합니다.", inline=False)
        await interaction.response.edit_message(content=" ", view=None, embed=embed)

class GameButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.label = f"🎮게임"
        self.style = discord.ButtonStyle.green
        self.custom_id = "game_button"

    async def callback(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🎮게임 도움말", description="게임 도움말 정보입니다.")
        embed.add_field(name="/레벨 (!레벨)", value="현재레벨과 다음 레벨까지의 필요한 경험치 량을 표시합니다. ", inline=False)
        await interaction.response.edit_message(content=" ", view=None, embed=embed)

class MusicButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.label = f"🎵음악"
        self.style = discord.ButtonStyle.green
        self.custom_id = "music_button"

    async def callback(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🎵음악 도움말", description="음악 도움말 정보입니다.")
        embed.add_field(name="/재생 <타이틀|URL> (!재생 <타이틀|URL>)", value="노래를 재생해요.", inline=False)
        embed.add_field(name="/대기리스트 (!대기리스트)", value="대기리스트를 보여줍니다.", inline=False)
        embed.add_field(name="/일시정지 (!일시정지)", value="음악을 일시정지합니다.", inline=False)
        embed.add_field(name="/계속재생 (!계속재생)", value="음악 일시정지를 해제합니다.", inline=False)
        embed.add_field(name="/정지 (!정지)", value="음악 재생을 멈추고 음성채팅방에서 나갑니다.", inline=False)
        embed.add_field(name="/스킵 (!스킵)", value="재생중인 음악을 스킵합니다.", inline=False)
        embed.add_field(name="/루프 (!루프)", value="재생중인 음악을 무한 반복하거나 무한 반복을 해제합니다.", inline=False)
        embed.add_field(name="/셔플 (!셔플)", value="대기 리스트에서 음악을 무작위로 재생합니다.", inline=False)
        embed.add_field(name="/볼륨 (!볼륨)", value="음악의 볼륨을 조절합니다.", inline=False)
        embed.add_field(name="/강제연결해제 (!강제연결해제)", value="봇 오류로 음악 재생에 문제가 발생했을 때 강제로 접속을 해제합니다.", inline=False)
        await interaction.response.edit_message(content=" ", view=None, embed=embed)

class PlaylistButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.label = f"📃플레이리스트"
        self.style = discord.ButtonStyle.green
        self.custom_id = "playlist_button"

    async def callback(self, interaction: discord.Interaction):
        embed = discord.Embed(title="📃플레이리스트 도움말", description="플레이리스트 도움말 정보입니다.")
        embed.add_field(name="/플레이리스트생성 (!플레이리스트생성)", value="플레이리스트를 생성합니다.", inline=False)
        embed.add_field(name="/플레이리스트삭제 (!플레이리스트삭제)", value="플레이리스트를 삭제합니다.", inline=False)
        embed.add_field(name="/플레이리스트추가 (!플레이리스트추가)", value="플레이리스트에 곡을 추가합니다.", inline=False)
        embed.add_field(name="/플레이리스트재생 (!플레이리스트재생)", value="플레이리스트의 곡을 재생합니다.", inline=False)
        embed.add_field(name="/플레이리스트목록 (!플레이리스트목록)", value="사용 가능한 플레이리스트 목록을 표시합니다.", inline=False)
        embed.add_field(name="/플레이리스트확인 (!플레이리스트확인)", value="특정 플레이리스트의 곡 목록을 표시합니다.", inline=False)
        await interaction.response.edit_message(content=" ", view=None, embed=embed)


class CancelButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.label = f"❌취소"
        self.style = discord.ButtonStyle.red
        self.custom_id = "cancel_button"

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.edit_message(content="요청이 취소 되었습니다.", view=None, embed=None)

class HelpCog(commands.Cog):
    def __init__(self, client):
        self.client = client

    @commands.hybrid_command(name='도움말', description="봇의 모든 명령어를 보여줍니다.")
    async def help_command(self, ctx: commands.Context):
        view = HelpView(ctx)
        embed = discord.Embed(title='도움말', description='카테고리를 선택하세요.', color=0x26FFC7)
        await ctx.send(embed=embed, view=view)
    
async def setup(client):
    await client.add_cog(HelpCog(client))
