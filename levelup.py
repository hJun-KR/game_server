import discord
from discord.ext import commands
from discord import app_commands
from pymongo import MongoClient
import confirm
from setting import MONGODB


class LevelUp(commands.Cog):
    def __init__(self, client):
        self.bot = client
        self.base_exp = 10
        self.exp_increment = 5

        self.mongo_client = MongoClient(MONGODB)
        self.db = self.mongo_client['level_up_db']
        self.user_data_collection = self.db['user_data']

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return

        author_id = str(message.author.id)
        server_id = str(message.guild.id)
        user_data = self.user_data_collection.find_one({"_id": author_id, "server_id": server_id})

        if user_data is None:
            user_data = {"_id": author_id, "server_id": server_id, "count": 1, "level": 1}
            self.user_data_collection.insert_one(user_data)
        else:
            self.user_data_collection.update_one({"_id": author_id, "server_id": server_id}, {"$inc": {"count": 1}})

        count = user_data["count"]
        level = user_data["level"]
        if count >= self.get_level_up_threshold(level):
            self.user_data_collection.update_one({"_id": author_id, "server_id": server_id}, {"$set": {"count": 0, "level": level + 1}})
            await message.channel.send(f"<@{author_id}>님 축하합니다! 레벨이 {level + 1}로 올라갔습니다.")

    def get_level_up_threshold(self, level):
        return self.base_exp + (self.exp_increment * (level - 1))

    @commands.hybrid_command(name="레벨", description="자신 또는 다른 유저의 레벨을 확인합니다.")
    async def level(self, ctx: commands.Context, user: discord.Member = None):
        if user is None:
            user = ctx.author

        author_id = str(user.id)
        server_id = str(ctx.guild.id)
        user_data = self.user_data_collection.find_one({"_id": author_id, "server_id": server_id})

        if user_data is None:
            await ctx.send("해당 서버에서 데이터를 찾을 수 없습니다.", ephemeral=True)
            return

        level = user_data["level"]
        count = user_data["count"]
        remaining_exp = self.get_level_up_threshold(level) - count

        embed = discord.Embed(title="레벨", description=f"<@{author_id}>님의 현재 레벨은 {level}입니다.", color=discord.Color.green())
        embed.add_field(name="다음 레벨까지 남은 경험치", value=f"{remaining_exp}입니다.")
        await ctx.send(embed=embed)

    @app_commands.command(name="db", description="서버의 모든 유저 레벨 데이터를 보여줍니다.")
    @app_commands.checks.has_permissions(administrator=True)
    async def db(self, interaction: discord.Interaction):
        server_id = str(interaction.guild.id)
        data = self.user_data_collection.find({"server_id": server_id})
        result = []
        for item in data:
            count = item["count"]
            level = item["level"] + (count // self.get_level_up_threshold(item["level"]))
            count %= self.get_level_up_threshold(item["level"])
            result.append(f"서버 아이디: {item['server_id']}, 유저 아이디: <@{item['_id']}>, 레벨: {level}")

        if result:
            await interaction.response.send_message("\n".join(result))
        else:
            await interaction.response.send_message("데이터가 없습니다.")


    @app_commands.command(name="dbclear", description="서버의 모든 유저 레벨 데이터를 초기화합니다.")
    @app_commands.checks.has_permissions(administrator=True)
    async def dbclear(self, interaction: discord.Interaction):
        await interaction.response.defer()
        res = await confirm.confirm(interaction, "진짜로 db를 초기화 하시겠습니까?")
        if res:
            self.user_data_collection.delete_many({"server_id": str(interaction.guild.id)})
            await interaction.followup.send("DB가 초기화되었습니다.")
        elif res is False:
            await interaction.followup.send("초기화가 취소되었습니다.")
        else:
            await interaction.followup.send("응답 시간이 초과되었습니다. 초기화를 취소합니다.")

async def setup(client):
    await client.add_cog(LevelUp(client))
