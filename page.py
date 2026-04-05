import discord
import asyncio
from discord.ext import commands

class PageView(discord.ui.View):
    def __init__(self, author: discord.User, lists: list, time: int = 30, embed: bool = False):
        super().__init__(timeout=time)
        self.author = author
        self.lists = lists
        self.embed = embed
        self.current_page = 0
        self.message = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user != self.author:
            await interaction.response.send_message("다른 사람의 페이지 버튼은 누를 수 없습니다.", ephemeral=True)
            return False
        return True

    async def update_message(self, interaction: discord.Interaction):
        if self.embed:
            await interaction.response.edit_message(embed=self.lists[self.current_page])
        else:
            await interaction.response.edit_message(content=self.lists[self.current_page])

    @discord.ui.button(label="⬅", style=discord.ButtonStyle.blurple)
    async def prev_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.current_page > 0:
            self.current_page -= 1
            await self.update_message(interaction)
        else:
            await interaction.response.send_message("이미 첫번째 페이지입니다.", ephemeral=True)

    @discord.ui.button(label="⏹", style=discord.ButtonStyle.red)
    async def stop_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.stop()
        await interaction.response.edit_message(view=None)

    @discord.ui.button(label="➡", style=discord.ButtonStyle.blurple)
    async def next_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.current_page < len(self.lists) - 1:
            self.current_page += 1
            await self.update_message(interaction)
        else:
            await interaction.response.send_message("이미 마지막 페이지입니다.", ephemeral=True)
            
    async def on_timeout(self):
        if self.message:
            try:
                await self.message.edit(view=None)
            except discord.errors.NotFound:
                pass


async def start_page(ctx, lists: list, time: int = 30, embed: bool = False):
    author = ctx.author if isinstance(ctx, commands.Context) else ctx.user
    view = PageView(author, lists, time, embed)
    
    args = {"view": view}
    if embed:
        args["embed"] = lists[0]
    else:
        args["content"] = lists[0]

    if isinstance(ctx, commands.Context):
        message = await ctx.send(**args)
    else:
        if ctx.response.is_done():
            message = await ctx.followup.send(**args)
        else:
            await ctx.response.send_message(**args)
            message = await ctx.original_response()

    view.message = message
    
    await view.wait()
    if view.is_finished() and not view.is_stopped():
        try:
            await message.edit(view=None)
        except discord.errors.NotFound:
            pass
