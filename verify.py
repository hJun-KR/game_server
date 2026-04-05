import discord
from discord.ext import commands
from discord import app_commands
from discord.ui import Button, View

class VerifyButton(Button):
    def __init__(self, role: discord.Role, **kwargs):
        super().__init__(**kwargs)
        self.role = role
        self.label = f"인증하기"
        self.style = discord.ButtonStyle.green
        self.emoji = "✅"

    async def callback(self, interaction: discord.Interaction):
        user = interaction.user
        if self.role in user.roles:
            await interaction.response.send_message(f"{user.mention}, 이미 {self.role.mention} 역할을 보유하고 있습니다.", ephemeral=True)
        else:
            await user.add_roles(self.role)
            await interaction.response.send_message(f"{user.mention}, 정상적으로 {self.role.mention} 역할이 부여되었습니다.", ephemeral=True)

class VerifyCog(commands.Cog):
    def __init__(self, client):
        self.client = client

    @app_commands.command(name="인증", description="인증 메시지를 생성합니다.")
    @app_commands.describe(role="인증을 통해 부여할 역할")
    @commands.has_permissions(manage_roles=True)
    async def verify(self, interaction: discord.Interaction, role: discord.Role):
        description = f"아래 버튼을 눌러 {role.mention} 역할을 부여받으세요."
        embed = discord.Embed(
            title="인증",
            description=description,
            color=0x13B2FC
        )
        view = View()
        view.add_item(VerifyButton(role))
        await interaction.response.send_message(embed=embed, view=view)

async def setup(client):
    await client.add_cog(VerifyCog(client))
