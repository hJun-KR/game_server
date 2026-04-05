import discord
import asyncio
from discord.ext import commands

class ConfirmView(discord.ui.View):
    def __init__(self, author: discord.User, timeout: int = 30):
        super().__init__(timeout=timeout)
        self.value = None
        self.author = author

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user != self.author:
            await interaction.response.send_message("다른 사람의 확인 버튼은 누를 수 없습니다.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="⭕", style=discord.ButtonStyle.green)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.value = True
        self.stop()
        await interaction.response.defer()

    @discord.ui.button(label="❌", style=discord.ButtonStyle.red)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.value = False
        self.stop()
        await interaction.response.defer()

async def confirm(ctx, msg_content: str, time: int = 30):
    author = ctx.author if isinstance(ctx, commands.Context) else ctx.user
    view = ConfirmView(author, timeout=time)
    
    if isinstance(ctx, commands.Context):
        message = await ctx.send(msg_content, view=view)
    else:
        message = await ctx.followup.send(msg_content, view=view)
        
    await view.wait()
    await message.delete()
    return view.value
