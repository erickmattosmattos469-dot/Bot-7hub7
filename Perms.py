import disnake
from disnake.ext import commands
import json
import os
import re
from Functions.CarregarEmojis import *

_CUSTOM_EMOJI_RE = re.compile(r"^<a?:[A-Za-z0-9_]{2,32}:[0-9]{17,20}>$")


def _safe_emoji_text(value: object) -> str:
    if isinstance(value, str) and _CUSTOM_EMOJI_RE.match(value):
        return value
    return ""


def _safe_emoji_param(value: object):
    v = _safe_emoji_text(value)
    return v or None

try:
    with open("config.json", "r", encoding="utf-8-sig") as config:
        db = json.load(config)
except (FileNotFoundError, json.JSONDecodeError):
    db = {}
owner = os.getenv("OWNER") or db.get("owner")

def ObterMensagemPerm():
    try:
        with open("Database/perms.json", "r", encoding="utf-8-sig") as permsFile:
            perms = json.load(permsFile)
    except (FileNotFoundError, json.JSONDecodeError):
        perms = {}
    usuarios = "\n".join([f"<@{user_id}>" for user_id in perms.keys()])
    if not usuarios:
        usuarios = f"{_safe_emoji_text(negativo)} Nenhum usuário possui permissões no momento.".lstrip()
    embed = disnake.Embed(description=f"`🔧` Usuários com permissão para usar o Bot:\n{usuarios}", color=disnake.Color.dark_theme())
    components = [
        disnake.ui.Button(style=disnake.ButtonStyle.gray, label="Adicionar", emoji=_safe_emoji_param(mais2), custom_id="addMemberPerm"),
        disnake.ui.Button(style=disnake.ButtonStyle.gray, label="Remover", emoji=_safe_emoji_param(menos2), custom_id="removeMemberPerm"),
    ]
    return embed, components

class PermsCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.slash_command()
    async def perms(self, inter):
        if not getattr(self.bot, 'emojis_ready', False):
            return await inter.response.send_message(f"{carregarAnimado} O bot ainda está sendo configurado. Por favor, aguarde um momento.", ephemeral=True)
        
        if not inter.response.is_done():
            await inter.response.defer(ephemeral=True)
        if str(inter.author.id) != owner:
            prefix = _safe_emoji_text(negativo)
            return await inter.followup.send(f"{prefix} Faltam permissões para executar essa ação".lstrip(), ephemeral=True)
        
        embed, components = ObterMensagemPerm()
        await inter.followup.send(embed=embed, components=components, ephemeral=True)

    @commands.Cog.listener("on_button_click")
    async def permsListener(self, inter: disnake.MessageInteraction):
        if not inter.component.custom_id.startswith(("addMemberPerm", "removeMemberPerm")): return
        if not getattr(self.bot, 'emojis_ready', False):
            return await inter.response.send_message(f"{carregarAnimado} O bot ainda está sendo configurado. Por favor, aguarde um momento.", ephemeral=True)

        if str(inter.author.id) != owner:
            prefix = _safe_emoji_text(negativo)
            return await inter.response.send_message(f"{prefix} Faltam permissões para executar essa ação.".lstrip(), ephemeral=True)
        
        if inter.component.custom_id == "addMemberPerm":
            components = disnake.ui.UserSelect(custom_id="addMemberPermDropdown", placeholder="Escolha uma pessoa para adicionar", max_values=1, min_values=1)
        elif inter.component.custom_id == "removeMemberPerm":
            components = disnake.ui.UserSelect(custom_id="removeMemberPermDropdown", placeholder="Escolha uma pessoa para remover", max_values=1, min_values=1)
        if inter.response.is_done():
            await inter.edit_original_message(components=components)
        else:
            await inter.response.edit_message(components=components)

    @commands.Cog.listener("on_dropdown")
    async def addMemberListenerDropdown(self, inter: disnake.MessageInteraction):
        if not inter.component.custom_id.startswith(("addMemberPermDropdown", "removeMemberPermDropdown")): return
        if not getattr(self.bot, 'emojis_ready', False):
            return await inter.response.send_message(f"{carregarAnimado} O bot ainda está sendo configurado. Por favor, aguarde um momento.", ephemeral=True)
        if str(inter.author.id) != owner:
            prefix = _safe_emoji_text(negativo)
            msg = f"{prefix} Faltam permissões para executar essa ação.".lstrip()
            if inter.response.is_done():
                return await inter.followup.send(msg, ephemeral=True)
            return await inter.response.send_message(msg, ephemeral=True)
        
        try:
            with open("Database/perms.json", "r", encoding="utf-8-sig") as config:
                dadosPerms = json.load(config)
        except (FileNotFoundError, json.JSONDecodeError):
            dadosPerms = {}

        user_id = inter.values[0]
        if inter.component.custom_id == "addMemberPermDropdown":
            dadosPerms[user_id] = user_id
        elif inter.component.custom_id == "removeMemberPermDropdown":
            if user_id in dadosPerms:
                del dadosPerms[user_id]
            else:
                embed, components = ObterMensagemPerm()
                if inter.response.is_done():
                    await inter.edit_original_message(embed=embed, components=components)
                else:
                    await inter.response.edit_message(embed=embed, components=components)
                prefix = _safe_emoji_text(negativo)
                return await inter.followup.send(f"{prefix} O usuário não possui permissões".lstrip(), ephemeral=True)
        
        with open("Database/perms.json", "w", encoding="utf-8") as json_file:
            json.dump(dadosPerms, json_file, indent=4)
        embed, components = ObterMensagemPerm()
        if inter.response.is_done():
            await inter.edit_original_message(embed=embed, components=components)
        else:
            await inter.response.edit_message(embed=embed, components=components)

def setup(bot: commands.Bot):
    bot.add_cog(PermsCommand(bot))
