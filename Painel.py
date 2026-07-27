import disnake
from disnake.ext import commands
import json
import os
import sys
from datetime import *
import asyncio

from Functions.CarregarEmojis import *
from Functions.VerificarPerms import *
from Functions.EmojiUtils import create_button, create_select_option
from disnake import ui

async def _edit_inter_message(inter, **kwargs):
    try:
        if hasattr(inter, "response") and not inter.response.is_done():
            return await inter.response.edit_message(**kwargs)
    except Exception:
        pass
    try:
        msg = getattr(inter, "message", None)
        if msg:
            return await msg.edit(**kwargs)
    except Exception:
        pass
    try:
        if hasattr(inter, "edit_original_message"):
            return await inter.edit_original_message(**kwargs)
    except Exception:
        return None

def adicionar_owner_perms(owner_id):
    """Adiciona o owner automaticamente nas permissões"""
    try:
        with open("Database/perms.json", "r", encoding="utf-8-sig") as f:
            perms = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        perms = {}
    
    # Adiciona o owner se não estiver
    if str(owner_id) not in perms:
        perms[str(owner_id)] = True
        with open("Database/perms.json", "w", encoding="utf-8") as f:
            json.dump(perms, f, indent=4)

def ObterPainelInicialBotoes(guild):
    # Carrega as configurações do config.json
    with open("config.json", "r", encoding="utf-8-sig") as f:
        config = json.load(f)
    
    # Obtém informações do config
    versao = config.get("versao", "N/A")
    expiration_str = config.get("EXPIRATION", "N/A")
    owner_id = os.getenv("OWNER") or config.get("owner", "N/A")
    
    # Converte a data de expiração para timestamp do Discord
    try:
        expiration_date = datetime.fromisoformat(expiration_str.replace('Z', '+00:00'))
        timestamp = int(expiration_date.timestamp())
        expiration_discord = f"<t:{timestamp}:f> (<t:{timestamp}:R>)"
    except:
        expiration_discord = "Ilimitado"
    
    # Criação do conteúdo em texto
    server_icon = f"<:{guild.name}:{guild.id}>" if guild.icon else "🏠"
    
    content = f"""{mao_oi} Seja bem-vindo(a) <@{owner_id}> a versão **{versao}** do seu Painel.
-# Seu bot vai **expirar em:** {expiration_discord}"""
    
    # Arquivo com o GIF (comentado - adicione o arquivo localmente se desejar)
    # file = disnake.File("assets/painel.gif", filename="painel.gif")  # Descomente se tiver o arquivo local
    file = None

    # Usando a função create_button do módulo EmojiUtils
    
    components = [
        [
            create_button(disnake.ButtonStyle.blurple, "Sua Loja", casa, "GerenciarPainelVendas"),
            create_button(disnake.ButtonStyle.blurple, "Ticket", ticket, "GerenciarPainelTicket"),
            create_button(disnake.ButtonStyle.blurple, "Boas Vindas", sino, "GerenciarPainelBoasVindas"),
            create_button(disnake.ButtonStyle.blurple, "Comunidade", users, "GerenciarPainelComunidade"),
        ],
        [
            create_button(disnake.ButtonStyle.grey, "Ações Automáticas", reload, "GerenciarAcoesAutomaticas"),
            create_button(disnake.ButtonStyle.blurple, "Personalização", wand, "GerenciarPainelPersonalizar"),
            create_button(disnake.ButtonStyle.blurple, "Meu EtxCloud", cloud, "GerenciarPainelECloud"),
            create_button(disnake.ButtonStyle.green, "Rendimento", carteira, "GerenciarPainelRendimento"),
        ],
        [
            create_button(disnake.ButtonStyle.grey, "Definições", config2, "GerenciarPainelConfigurar"),
            create_button(disnake.ButtonStyle.green, "Sistema de Giveaways", sino, "GerenciarPainelGiveaways"),
            create_button(disnake.ButtonStyle.grey, "Proteção", safety, "GerenciarProtecaoServidor"),
        ],
    ]

    return content, components, file

class ConfigurarCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.slash_command()
    async def panel(self, inter: disnake.ApplicationCommandInteraction):
        try:
            if not inter.response.is_done():
                await inter.response.defer(ephemeral=True)
        except disnake.NotFound:
            return
        except disnake.HTTPException:
            return

        async def _send_ephemeral(**kwargs):
            if hasattr(inter, "response") and not inter.response.is_done():
                return await inter.response.send_message(ephemeral=True, **kwargs)
            return await inter.followup.send(ephemeral=True, **kwargs)

        # Verifica se é o owner
        owner_id = os.getenv("OWNER") or None
        with open("config.json", "r", encoding="utf-8-sig") as f:
            config = json.load(f)
            if not owner_id:
                owner_id = config.get("owner")
        
        is_owner = str(inter.user.id) == str(owner_id)
        
        # Se for owner, automaticamente define servidor e adiciona permissão
        if is_owner:
            # Adiciona owner nas permissões automaticamente
            adicionar_owner_perms(inter.user.id)
            
            # Define o servidor automaticamente se não estiver definido
            server_id = config.get("server")
            if not server_id:
                with open("config.json", "r+", encoding="utf-8-sig") as f:
                    config = json.load(f)
                    config["server"] = str(inter.guild.id)
                    f.seek(0)
                    json.dump(config, f, indent=4)
                    f.truncate()
            
            # Mostra o painel direto
            if not getattr(self.bot, 'emojis_ready', False):
                return await _send_ephemeral(content=f"{carregarAnimado} O bot ainda está sendo configurado. Por favor, aguarde um momento e tente novamente.")
            
            content, components, file = ObterPainelInicialBotoes(inter.guild)
            if file:
                await _send_ephemeral(content=content, embed=None, components=components, file=file)
            else:
                await _send_ephemeral(content=content, embed=None, components=components)
            return
        
        # Para não-owners, verifica permissão normal
        if not verificar_permissao(inter.user.id):
            return await _send_ephemeral(content=f"{negativo} Faltam permissões para executar essa ação.")

        if not getattr(self.bot, 'emojis_ready', False):
            return await _send_ephemeral(content=f"{carregarAnimado} O bot ainda está sendo configurado. Por favor, aguarde um momento e tente novamente.")

        with open("config.json", "r", encoding="utf-8-sig") as f:
            config = json.load(f)
            server_id = config.get("server")

            if not server_id:
                return await _send_ephemeral(content=f"{negativo} Nenhum servidor principal foi definido. Apenas o owner pode definir.")
            
            if str(inter.guild.id) != str(server_id):
                return await _send_ephemeral(content=f"{negativo} O painel de controle só pode ser usado no servidor principal definido.")
            
            # Obtém o conteúdo, os botões e o arquivo da função, passando o guild
            content, components, file = ObterPainelInicialBotoes(inter.guild)
            if file:
                await _send_ephemeral(content=content, embed=None, components=components, file=file)
            else:
                await _send_ephemeral(content=content, embed=None, components=components)

    @commands.Cog.listener("on_button_click")
    async def PainelListener(self, inter: disnake.MessageInteraction):
        if inter.component.custom_id == "PainelInicial":
            await _edit_inter_message(inter, content=f"{carregarAnimado} Abrindo painel.", embed=None, components=[])
            content, components, file = ObterPainelInicialBotoes(inter.guild)
            if file:
                await _edit_inter_message(inter, content=content, embed=None, components=components, attachments=[file])
            else:
                await _edit_inter_message(inter, content=content, embed=None, components=components, attachments=[])

def setup(bot: commands.Bot):
    bot.add_cog(ConfigurarCommand(bot))