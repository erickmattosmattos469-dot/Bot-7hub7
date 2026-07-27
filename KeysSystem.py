import disnake
from disnake.ext import commands
import json
import os
import uuid
import io
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any

# Assumimos que estes imports e suas respectivas funções existem no seu projeto.
from Functions.CarregarEmojis import *
from Functions.CarregarEmojis import safe_emoji
from Functions.VerificarPerms import *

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

os.makedirs("Database/Comunidade", exist_ok=True)

CORES_TEMAS = {
    "preto": 0x000000, "azul": 0x0066FF, "vermelho": 0xFF0000, "verde": 0x00FF00,
    "amarelo": 0xFFFF00, "roxo": 0x9900FF, "laranja": 0xFF6600, "branco": 0xFFFFFF
}

def carregar_json(caminho, default=None):
    if default is None: default = {}
    try:
        with open(caminho, "r", encoding='utf-8') as f: 
            data = json.load(f)
            if isinstance(data, dict):
                return data
            else:
                print(f"Aviso: {caminho} continha dados inválidos (não era um dicionário). Usando valor padrão.")
                return default
    except (FileNotFoundError, json.JSONDecodeError):
        salvar_json(caminho, default)
        return default

def salvar_json(caminho, data):
    with open(caminho, "w", encoding='utf-8') as f: json.dump(data, f, indent=4)

# ================================================================================= #
#                           ESTRUTURAS DE DADOS KEYS
# ================================================================================= #

def carregar_keys_config():
    """Carrega configuração geral do sistema de keys"""
    default = {
        "status": False,
        "canal_logs_id": None,
        "canal_resgate_id": None,
        "painel_resgate": {
            "titulo": f"{cadeado} Sistema de Ativação de Keys",
            "descricao": "*Clique no botão abaixo para resgatar sua key e ativar seu acesso premium.*",
            "imagem_url": None,
            "cor_embed": 0x2ecc71,
            "texto_botao": "Resgatar Key",
            "emoji_botao": caixa_presente if 'caixa_presente' in dir() else "🎁"
        },
        "blacklist": []
    }
    return carregar_json("Database/Comunidade/keys_config.json", default)

def salvar_keys_config(config):
    """Salva configuração geral do sistema de keys"""
    salvar_json("Database/Comunidade/keys_config.json", config)

def carregar_keys_ativas():
    """Carrega keys ativas com suas informações"""
    return carregar_json("Database/Comunidade/keys_ativas.json", {})

def salvar_keys_ativas(keys):
    """Salva keys ativas"""
    salvar_json("Database/Comunidade/keys_ativas.json", keys)

def carregar_acessos_ativos():
    """Carrega acessos ativos (usuários com cargos via key)"""
    return carregar_json("Database/Comunidade/acessos_ativos.json", {})

def salvar_acessos_ativos(acessos):
    """Salva acessos ativos"""
    salvar_json("Database/Comunidade/acessos_ativos.json", acessos)

# Criar arquivos se não existirem
os.makedirs("Database/Comunidade", exist_ok=True)
_ = carregar_keys_config()
_ = carregar_keys_ativas()
_ = carregar_acessos_ativos()

# ================================================================================= #
#                           CLASSE PRINCIPAL KEYS
# ================================================================================= #

class KeysSystemCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # Estado temporário para criação de keys
        self.keys_creation_state = {}  # {user_id: {"cargo_id": int, "quantidade": int, "expiracao": int}}
        # Paginação para listagem
        self.keys_list_page = {}  # {user_id: page_number}

    # ================================================================================= #
    #                           VERIFICAÇÃO DE PERMISSÕES
    # ================================================================================= #

    def verificar_staff_total(self, user_id: int) -> bool:
        """Verifica se o usuário tem permissões totais da staff (Owner ou permissão de Administrador)"""
        # Verificar se é o dono do bot (configurado no arquivo de config)
        config_bot = carregar_json("Database/Server/bot_config.json", {})
        owners = config_bot.get("owners", [])
        if user_id in owners:
            return True
        
        # Verificar via função existente do sistema
        try:
            from Functions.VerificarPerms import verificar_permissao
            return verificar_permissao(user_id)
        except:
            return False

    def verificar_canal_gerenciamento(self, channel_id: int) -> bool:
        """Verifica se o canal é o canal de gerenciamento de keys"""
        config = carregar_keys_config()
        canal_gerenciamento_id = config.get("canal_gerenciamento_id")
        if not canal_gerenciamento_id:
            return False
        return channel_id == canal_gerenciamento_id

    # ================================================================================= #
    #                           COMANDO SLASH DE SETUP
    # ================================================================================= #

    @commands.slash_command(name="setup-keys", description="Configura o canal exclusivo de gerenciamento de keys (Apenas Staff Total)")
    @commands.has_permissions(administrator=True)
    async def setup_keys(self, inter: disnake.ApplicationCommandInteraction):
        """Comando para configurar o canal de gerenciamento de keys"""
        # Verificar permissões totais
        if not self.verificar_staff_total(inter.author.id):
            return await inter.response.send_message(
                f"{negativo} Apenas staff com permissões totais pode usar este comando!",
                ephemeral=True
            )

        # Criar ou obter o canal #gerenciar-keys
        canal_gerenciamento = None
        
        # Procurar canal existente
        for channel in inter.guild.channels:
            if channel.name == "gerenciar-keys" and isinstance(channel, disnake.TextChannel):
                canal_gerenciamento = channel
                break
        
        # Criar canal se não existir
        if not canal_gerenciamento:
            try:
                # Configurar permissões - apenas staff pode ver
                overwrites = {
                    inter.guild.default_role: disnake.PermissionOverwrite(view_channel=False),
                    inter.guild.me: disnake.PermissionOverwrite(view_channel=True, send_messages=True, embed_links=True, attach_files=True)
                }
                
                # Adicionar permissão para cargos de staff (se houver)
                for role in inter.guild.roles:
                    if role.permissions.administrator or role.permissions.manage_guild:
                        overwrites[role] = disnake.PermissionOverwrite(view_channel=True, send_messages=True)
                
                canal_gerenciamento = await inter.guild.create_text_channel(
                    name="gerenciar-keys",
                    topic="Canal exclusivo para gerenciamento de keys - Apenas Staff",
                    overwrites=overwrites,
                    reason="Setup do sistema de keys"
                )
            except disnake.Forbidden:
                return await inter.response.send_message(
                    f"{negativo} Não tenho permissão para criar canais!",
                    ephemeral=True
                )
        
        # Salvar o ID do canal de gerenciamento
        config = carregar_keys_config()
        config["canal_gerenciamento_id"] = canal_gerenciamento.id
        salvar_keys_config(config)
        
        # Enviar painel de gerenciamento no canal
        await self.enviar_painel_no_canal(canal_gerenciamento)
        
        await inter.response.send_message(
            f"{positivo} Canal {canal_gerenciamento.mention} configurado com sucesso!\n"
            f"O painel de gerenciamento de keys foi enviado no canal.",
            ephemeral=True
        )

    async def enviar_painel_no_canal(self, canal: disnake.TextChannel):
        """Envia o painel de gerenciamento no canal especificado"""
        config = carregar_keys_config()
        keys = carregar_keys_ativas()
        acessos = carregar_acessos_ativos()

        status = config.get("status", False)
        canal_logs = self.bot.get_channel(config.get("canal_logs_id")) if config.get("canal_logs_id") else None
        canal_resgate = self.bot.get_channel(config.get("canal_resgate_id")) if config.get("canal_resgate_id") else None

        embed = disnake.Embed(
            title=f"{cadeado} Gestão de Keys",
            description="Bem-vindo ao painel de controle de keys. Escolha uma das opções abaixo para gerenciar os acessos do servidor.",
            color=0x2ecc71 if status else 0xe74c3c
        )

        if config.get("painel_resgate", {}).get("imagem_url"):
            embed.set_image(url=config["painel_resgate"]["imagem_url"])

        embed.add_field(
            name=f"{config2} Configuração",
            value=f"**Status:** {ligado if status else desligado} {'Ativo' if status else 'Inativo'}\n"
                  f"**Canal Logs:** {canal_logs.mention if canal_logs else desligado + ' Não definido'}\n"
                  f"**Canal Resgate:** {canal_resgate.mention if canal_resgate else desligado + ' Não definido'}",
            inline=False
        )

        embed.add_field(
            name=f"{fields} Estatísticas",
            value=f"**{mais2} Keys Ativas:** {len([k for k in keys.values() if not k.get('usada')])}\n"
                  f"**{users} Acessos Ativos:** {len(acessos)}\n"
                  f"**{negativo} Blacklist:** {len(config.get('blacklist', []))} usuários",
            inline=False
        )

        # Botão único para iniciar o gerenciamento
        components = [
            disnake.ui.Button(label="Gerenciar Keys", emoji=cadeado, style=disnake.ButtonStyle.primary, custom_id="gerenciar_keys")
        ]

        await canal.send(embed=embed, components=components)

    # ================================================================================= #
    #                           LISTENER DE BOTÕES
    # ================================================================================= #

    @commands.Cog.listener("on_button_click")
    async def KeysListener(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id

        # Lista de IDs que pertencem a este plugin
        ids_keys = (
            "gerenciar_keys", "keys_", "key_", "resgate_"
        )

        if not custom_id.startswith(ids_keys):
            return

        # Verificar se é o botão inicial "Gerenciar Keys"
        if custom_id == "gerenciar_keys":
            # Verificar permissões totais
            if not self.verificar_staff_total(inter.author.id):
                return await inter.response.send_message(
                    f"{negativo} Apenas staff com permissões totais pode gerenciar keys!",
                    ephemeral=True
                )
            
            # Verificar se está no canal correto (se configurado)
            config = carregar_keys_config()
            canal_gerenciamento_id = config.get("canal_gerenciamento_id")
            if canal_gerenciamento_id and inter.channel_id != canal_gerenciamento_id:
                canal = self.bot.get_channel(canal_gerenciamento_id)
                canal_mention = canal.mention if canal else f"<#{canal_gerenciamento_id}>"
                return await inter.response.send_message(
                    f"{negativo} O gerenciamento de keys só pode ser feito no canal {canal_mention}!",
                    ephemeral=True
                )
            
            await self.mostrar_painel_gerenciar_keys(inter)
            return

        # Para outros botões, verificar permissões básicas
        if not self.verificar_staff_total(inter.author.id):
            return await inter.response.send_message(f"{negativo} Faltam permissões para executar essa ação.", ephemeral=True)

        # Verificar canal de gerenciamento para ações administrativas
        if custom_id.startswith(("keys_", "key_")) and custom_id not in ["resgate_key_button"]:
            config = carregar_keys_config()
            canal_gerenciamento_id = config.get("canal_gerenciamento_id")
            if canal_gerenciamento_id and inter.channel_id != canal_gerenciamento_id:
                canal = self.bot.get_channel(canal_gerenciamento_id)
                canal_mention = canal.mention if canal else f"<#{canal_gerenciamento_id}>"
                return await inter.response.send_message(
                    f"{negativo} O gerenciamento de keys só pode ser feito no canal {canal_mention}!",
                    ephemeral=True
                )

        #region Configurações
        elif custom_id == "keys_config_canal_resgate":
            await inter.response.edit_message(components=[
                disnake.ui.ChannelSelect(custom_id="keys_select_canal_resgate", placeholder="Selecione o canal do painel de resgate", channel_types=[disnake.ChannelType.text]),
                disnake.ui.Button(label="Cancelar", style=disnake.ButtonStyle.grey, custom_id="gerenciar_keys")
            ])
        elif custom_id == "keys_config_canal_logs":
            await inter.response.edit_message(components=[
                disnake.ui.ChannelSelect(custom_id="keys_select_canal_logs", placeholder="Selecione o canal de logs", channel_types=[disnake.ChannelType.text]),
                disnake.ui.Button(label="Cancelar", style=disnake.ButtonStyle.grey, custom_id="gerenciar_keys")
            ])
        elif custom_id == "keys_config_visual":
            await self.mostrar_painel_config_visual(inter)
        elif custom_id == "keys_config_editar_textos":
            await self.mostrar_modal_editar_textos(inter)
        elif custom_id == "keys_config_editar_visual":
            await self.mostrar_modal_editar_visual(inter)
        elif custom_id == "keys_toggle_status":
            config = carregar_keys_config()
            config["status"] = not config.get("status", False)
            salvar_keys_config(config)
            await self.mostrar_painel_gerenciar_keys(inter)
        #endregion

        #region Criar Keys
        elif custom_id == "keys_criar_keys":
            await self.iniciar_criacao_keys(inter)
        elif custom_id == "keys_cancelar_criacao":
            if inter.author.id in self.keys_creation_state:
                del self.keys_creation_state[inter.author.id]
            await self.mostrar_painel_gerenciar_keys(inter)
        elif custom_id == "keys_confirmar_criacao":
            await self.confirmar_criacao_keys(inter)
        #endregion

        #region Listar Keys
        elif custom_id == "keys_listar_keys":
            self.keys_list_page[inter.author.id] = 0
            await self.mostrar_lista_keys(inter, 0)
        elif custom_id == "keys_lista_anterior":
            page = self.keys_list_page.get(inter.author.id, 0) - 1
            if page < 0: page = 0
            self.keys_list_page[inter.author.id] = page
            await self.mostrar_lista_keys(inter, page)
        elif custom_id == "keys_lista_proximo":
            page = self.keys_list_page.get(inter.author.id, 0) + 1
            self.keys_list_page[inter.author.id] = page
            await self.mostrar_lista_keys(inter, page)
        #endregion

        #region Deletar Keys
        elif custom_id == "keys_deletar_menu":
            await self.mostrar_menu_delecao(inter)
        elif custom_id == "keys_deletar_uma":
            await self.mostrar_selecao_deletar_uma(inter)
        elif custom_id == "keys_deletar_todas":
            await self.confirmar_deletar_todas(inter)
        elif custom_id == "keys_confirmar_deletar_todas":
            await self.executar_deletar_todas(inter)
        #endregion

        #region Blacklist
        elif custom_id == "keys_blacklist":
            await self.mostrar_painel_blacklist(inter)
        elif custom_id == "keys_blacklist_adicionar":
            await inter.response.send_modal(
                title="Adicionar à Blacklist",
                custom_id="modal_blacklist_adicionar",
                components=[
                    disnake.ui.TextInput(
                        label="ID do Usuário",
                        custom_id="user_id",
                        placeholder="Digite o ID do usuário",
                        required=True,
                        max_length=20
                    ),
                    disnake.ui.TextInput(
                        label="Motivo (opcional)",
                        custom_id="motivo",
                        placeholder="Motivo da adição à blacklist",
                        required=False,
                        style=disnake.TextInputStyle.paragraph
                    )
                ]
            )
        elif custom_id == "keys_blacklist_remover":
            await self.mostrar_selecao_remover_blacklist(inter)
        #endregion

        #region Enviar Painel de Resgate
        elif custom_id == "keys_enviar_painel":
            await self.enviar_painel_resgate(inter)
        #endregion

    # ================================================================================= #
    #                           LISTENER DE DROPDOWNS
    # ================================================================================= #

    @commands.Cog.listener("on_dropdown")
    async def KeysDropdownListener(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id
        values = inter.values

        if not custom_id.startswith(("keys_", "key_")):
            return

        if not verificar_permissao(inter.author.id):
            return await inter.response.send_message(f"{negativo} Faltam permissões para executar essa ação.", ephemeral=True)

        # Seleção de cargo para criação de keys
        if custom_id == "keys_select_cargo_criacao":
            cargo_id = int(values[0])
            self.keys_creation_state[inter.author.id] = {"cargo_id": cargo_id}
            await self.mostrar_modal_quantidade_expiracao(inter)

        # Seleção de canal de resgate
        elif custom_id == "keys_select_canal_resgate":
            config = carregar_keys_config()
            config["canal_resgate_id"] = int(values[0])
            salvar_keys_config(config)
            await self.mostrar_painel_gerenciar_keys(inter)

        # Seleção de canal de logs
        elif custom_id == "keys_select_canal_logs":
            config = carregar_keys_config()
            config["canal_logs_id"] = int(values[0])
            salvar_keys_config(config)
            await self.mostrar_painel_gerenciar_keys(inter)

        # Seleção de key para deletar
        elif custom_id == "keys_select_deletar":
            key = values[0]
            await self.confirmar_deletar_key(inter, key)

        # Seleção de usuário para remover da blacklist
        elif custom_id == "keys_select_remover_blacklist":
            user_id = int(values[0])
            await self.remover_da_blacklist(inter, user_id)

    # ================================================================================= #
    #                           LISTENER DE MODALS
    # ================================================================================= #

    @commands.Cog.listener("on_modal_submit")
    async def KeysModalListener(self, inter: disnake.ModalInteraction):
        custom_id = inter.custom_id

        if not custom_id.startswith(("keys_", "key_", "modal_keys_")):
            return

        # Modal de criação (quantidade e expiração)
        if custom_id == "modal_keys_criacao":
            await self.processar_modal_criacao(inter)

        # Modal de configuração de textos
        elif custom_id == "modal_keys_editar_textos":
            await self.processar_modal_editar_textos(inter)

        # Modal de configuração visual
        elif custom_id == "modal_keys_editar_visual":
            await self.processar_modal_editar_visual(inter)

        # Modal de adicionar à blacklist
        elif custom_id == "modal_blacklist_adicionar":
            await self.processar_adicionar_blacklist(inter)

    # ================================================================================= #
    #                           FUNÇÕES DE EXIBIÇÃO DE PAINÉIS
    # ================================================================================= #

    async def mostrar_painel_gerenciar_keys(self, inter: disnake.Interaction):
        """Painel principal de gerenciamento de keys"""
        config = carregar_keys_config()
        keys = carregar_keys_ativas()
        acessos = carregar_acessos_ativos()

        status = config.get("status", False)
        canal_logs = self.bot.get_channel(config.get("canal_logs_id")) if config.get("canal_logs_id") else None
        canal_resgate = self.bot.get_channel(config.get("canal_resgate_id")) if config.get("canal_resgate_id") else None

        embed = disnake.Embed(
            title=f"{cadeado} Gestão de Keys",
            description="Bem-vindo ao painel de controle de keys. Escolha uma das opções abaixo para gerenciar os acessos do servidor.",
            color=0x2ecc71 if status else 0xe74c3c
        )

        if config.get("painel_resgate", {}).get("imagem_url"):
            embed.set_image(url=config["painel_resgate"]["imagem_url"])

        embed.add_field(
            name=f"{config2} Configuração",
            value=f"**Status:** {ligado if status else desligado} {'Ativo' if status else 'Inativo'}\n"
                  f"**Canal Logs:** {canal_logs.mention if canal_logs else desligado + ' Não definido'}\n"
                  f"**Canal Resgate:** {canal_resgate.mention if canal_resgate else desligado + ' Não definido'}",
            inline=False
        )

        embed.add_field(
            name=f"{fields} Estatísticas",
            value=f"**{mais2} Keys Ativas:** {len([k for k in keys.values() if not k.get('usada')])}\n"
                  f"**{users} Acessos Ativos:** {len(acessos)}\n"
                  f"**{negativo} Blacklist:** {len(config.get('blacklist', []))} usuários",
            inline=False
        )

        components = [
            disnake.ui.Button(label="Criar Keys", emoji=mais2, style=disnake.ButtonStyle.success, custom_id="keys_criar_keys"),
            disnake.ui.Button(label="Listar Keys", emoji=lupa, style=disnake.ButtonStyle.primary, custom_id="keys_listar_keys"),
            disnake.ui.Button(label="Deletar Keys", emoji=apagar, style=disnake.ButtonStyle.danger, custom_id="keys_deletar_menu")
        ]
        
        row2 = [
            disnake.ui.Button(label="Configurações", emoji=config2, style=disnake.ButtonStyle.secondary, custom_id="keys_config_visual"),
            disnake.ui.Button(label="Blacklist", emoji=negativo, style=disnake.ButtonStyle.secondary, custom_id="keys_blacklist"),
            disnake.ui.Button(label="Enviar Painel", emoji=mensagem, style=disnake.ButtonStyle.secondary, custom_id="keys_enviar_painel")
        ]
        
        row3 = [
            disnake.ui.Button(label="Ativar" if not status else "Desativar", emoji=reload, style=disnake.ButtonStyle.success if not status else disnake.ButtonStyle.danger, custom_id="keys_toggle_status"),
            disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="GerenciarPainelComunidade")
        ]

        await _edit_inter_message(inter, embed=embed, components=[components, row2, row3])

    async def mostrar_painel_config_visual(self, inter: disnake.Interaction):
        """Painel de configuração visual do painel de resgate"""
        config = carregar_keys_config()
        painel = config.get("painel_resgate", {})
        
        embed = disnake.Embed(
            title=f"{personalizarE} Configuração Visual do Painel",
            description="Personalize como o painel de resgate aparece para os usuários.",
            color=painel.get("cor_embed", 0x2ecc71)
        )
        
        embed.add_field(
            name=f"{config2} Título",
            value=f"`{painel.get('titulo', 'Não definido')}`",
            inline=False
        )
        embed.add_field(
            name=f"{config2} Botão",
            value=f"`{painel.get('texto_botao', 'Resgatar Key')}`",
            inline=True
        )
        embed.add_field(
            name=f"{config2} Emoji",
            value=f"`{painel.get('emoji_botao', '🎁')}`",
            inline=True
        )
        embed.add_field(
            name=f"{mensagem} Descrição",
            value=f"`{painel.get('descricao', 'Não definida')[:100]}...`" if len(painel.get('descricao', '')) > 100 else f"`{painel.get('descricao', 'Não definida')}`",
            inline=False
        )
        
        if painel.get("imagem_url"):
            embed.set_image(url=painel["imagem_url"])
        
        components = [
            disnake.ui.Button(label="Editar Textos", emoji=editar, style=disnake.ButtonStyle.primary, custom_id="keys_config_editar_textos"),
            disnake.ui.Button(label="Editar Visual", emoji=personalizarE, style=disnake.ButtonStyle.primary, custom_id="keys_config_editar_visual"),
            disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="keys_voltar_gerenciar")
        ]
        
        await _edit_inter_message(inter, embed=embed, components=[components])

    async def mostrar_modal_editar_textos(self, inter: disnake.Interaction):
        """Mostra modal para editar textos do painel"""
        config = carregar_keys_config()
        painel = config.get("painel_resgate", {})
        
        await inter.response.send_modal(
            title="Editar Textos do Painel",
            custom_id="modal_keys_editar_textos",
            components=[
                disnake.ui.TextInput(
                    label="Título do Painel",
                    custom_id="titulo",
                    value=painel.get("titulo", f"{cadeado} Sistema de Ativação de Keys"),
                    max_length=256,
                    required=True
                ),
                disnake.ui.TextInput(
                    label="Descrição",
                    custom_id="descricao",
                    value=painel.get("descricao", "*Clique no botão abaixo para resgatar sua key e ativar seu acesso premium.*"),
                    style=disnake.TextInputStyle.paragraph,
                    max_length=2000,
                    required=True
                ),
                disnake.ui.TextInput(
                    label="Texto do Botão",
                    custom_id="texto_botao",
                    value=painel.get("texto_botao", "Resgatar Key"),
                    max_length=80,
                    required=True
                ),
                disnake.ui.TextInput(
                    label="Emoji do Botão",
                    custom_id="emoji_botao",
                    value=painel.get("emoji_botao", "🎁"),
                    max_length=50,
                    required=False
                )
            ]
        )

    async def mostrar_modal_editar_visual(self, inter: disnake.Interaction):
        """Mostra modal para editar visual do painel"""
        config = carregar_keys_config()
        painel = config.get("painel_resgate", {})
        
        await inter.response.send_modal(
            title="Editar Visual do Painel",
            custom_id="modal_keys_editar_visual",
            components=[
                disnake.ui.TextInput(
                    label="Cor do Embed (hexadecimal)",
                    custom_id="cor_embed",
                    value=hex(painel.get("cor_embed", 0x2ecc71)).replace("0x", "#"),
                    max_length=7,
                    required=True,
                    placeholder="#2ecc71"
                ),
                disnake.ui.TextInput(
                    label="URL da Imagem (opcional)",
                    custom_id="imagem_url",
                    value=painel.get("imagem_url", ""),
                    required=False,
                    placeholder="https://..."
                )
            ]
        )

    async def iniciar_criacao_keys(self, inter: disnake.Interaction):
        """Inicia o fluxo de criação de keys"""
        # Selecionar cargo
        await inter.response.edit_message(
            embed=disnake.Embed(
                title=f"{mais2} Criar Keys - Passo 1",
                description="Selecione o cargo que as keys darão acesso.",
                color=0x3498db
            ),
            components=[
                disnake.ui.RoleSelect(custom_id="keys_select_cargo_criacao", placeholder="Selecione o cargo..."),
                disnake.ui.Button(label="Cancelar", emoji=negativo, style=disnake.ButtonStyle.danger, custom_id="keys_cancelar_criacao")
            ]
        )

    async def mostrar_modal_quantidade_expiracao(self, inter: disnake.MessageInteraction):
        """Mostra modal para inserir quantidade e expiração"""
        await inter.response.send_modal(
            title="Criar Keys - Passo 2",
            custom_id="modal_keys_criacao",
            components=[
                disnake.ui.TextInput(
                    label="Quantidade (1-100)",
                    custom_id="quantidade",
                    placeholder="Ex: 10",
                    max_length=3,
                    required=True
                ),
                disnake.ui.TextInput(
                    label="Dias de Expiração (0 = Permanente)",
                    custom_id="expiracao",
                    placeholder="Ex: 30 (0 para nunca expirar)",
                    max_length=4,
                    required=True,
                    value="0"
                )
            ]
        )

    async def confirmar_criacao_keys(self, inter: disnake.Interaction):
        """Confirma e cria as keys"""
        state = self.keys_creation_state.get(inter.author.id)
        if not state or "cargo_id" not in state or "quantidade" not in state or "expiracao" not in state:
            return await inter.response.send_message(f"{negativo} Estado de criação inválido. Comece novamente.", ephemeral=True)
        
        cargo_id = state["cargo_id"]
        quantidade = state["quantidade"]
        expiracao = state["expiracao"]
        
        cargo = inter.guild.get_role(cargo_id)
        if not cargo:
            return await inter.response.send_message(f"{negativo} Cargo não encontrado.", ephemeral=True)
        
        # Gerar keys
        keys_ativas = carregar_keys_ativas()
        novas_keys = []
        
        for _ in range(quantidade):
            key_code = f"KEY-{uuid.uuid4().hex[:8].upper()}"
            keys_ativas[key_code] = {
                "cargo_id": cargo_id,
                "criada_por": inter.author.id,
                "criada_em": datetime.utcnow().isoformat(),
                "expiracao_dias": expiracao,
                "usada": False,
                "usada_por": None,
                "usada_em": None
            }
            novas_keys.append(key_code)
        
        salvar_keys_ativas(keys_ativas)
        
        # Limpar estado
        del self.keys_creation_state[inter.author.id]
        
        # Criar arquivo para download
        keys_text = "\n".join(novas_keys)
        keys_file = io.BytesIO(keys_text.encode('utf-8'))
        
        exp_text = f"{expiracao} dias" if expiracao > 0 else "Permanente"
        
        embed = disnake.Embed(
            title=f"{positivo} Keys Criadas com Sucesso!",
            description=f"Você criou **{quantidade}** keys para o cargo {cargo.mention}.",
            color=0x2ecc71
        )
        embed.add_field(name=f"{cargo} Cargo", value=cargo.mention, inline=True)
        embed.add_field(name=f"{clock} Expiração", value=exp_text, inline=True)
        embed.add_field(name=f"{fields} Keys", value=f"```{keys_text[:1000]}```" if len(keys_text) <= 1000 else f"```{keys_text[:997]}...```", inline=False)
        
        await inter.response.edit_message(
            embed=embed,
            components=[
                disnake.ui.Button(label="Download Keys", emoji=attach, custom_id="keys_download", disabled=True)
            ]
        )
        
        # Enviar arquivo
        await inter.followup.send(
            file=disnake.File(fp=keys_file, filename=f"keys_{cargo.name.replace(' ', '_')}.txt"),
            ephemeral=True
        )

    async def mostrar_lista_keys(self, inter: disnake.Interaction, page: int):
        """Mostra lista paginada de keys"""
        keys = carregar_keys_ativas()
        keys_nao_usadas = [(k, v) for k, v in keys.items() if not v.get("usada")]
        
        if not keys_nao_usadas:
            embed = disnake.Embed(
                title=f"{lupa} Keys Ativas",
                description="Não há keys ativas no momento.",
                color=0xe74c3c
            )
            await _edit_inter_message(inter, embed=embed, components=[
                disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="keys_voltar_gerenciar")
            ])
            return
        
        # Paginação
        total_pages = (len(keys_nao_usadas) - 1) // 5 + 1
        page = min(page, total_pages - 1)
        
        start = page * 5
        end = start + 5
        keys_pagina = keys_nao_usadas[start:end]
        
        embed = disnake.Embed(
            title=f"{lupa} Keys Ativas",
            description=f"Página {page + 1} de {total_pages} | Total: {len(keys_nao_usadas)}",
            color=0x3498db
        )
        
        for key, data in keys_pagina:
            cargo = inter.guild.get_role(data["cargo_id"])
            cargo_str = cargo.mention if cargo else f"Cargo {data['cargo_id']}"
            exp_str = f"{data['expiracao_dias']} dias" if data['expiracao_dias'] > 0 else "Permanente"
            
            embed.add_field(
                name=f"{cadeado} Key: `{key}`",
                value=f"**Cargo:** {cargo_str}\n**Expira:** {exp_str}",
                inline=False
            )
        
        components = []
        if total_pages > 1:
            nav_row = [
                disnake.ui.Button(label="Anterior", emoji=arrow, style=disnake.ButtonStyle.secondary, custom_id="keys_lista_anterior", disabled=page == 0),
                disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="keys_voltar_gerenciar"),
                disnake.ui.Button(label="Próximo", emoji=arrow, style=disnake.ButtonStyle.secondary, custom_id="keys_lista_proximo", disabled=page >= total_pages - 1)
            ]
            components.append(nav_row)
        else:
            components.append([disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="keys_voltar_gerenciar")])
        
        await _edit_inter_message(inter, embed=embed, components=components)

    async def mostrar_menu_delecao(self, inter: disnake.Interaction):
        """Menu de seleção para deletar keys"""
        embed = disnake.Embed(
            title=f"{menos} Menu de Deleção",
            description="Escolha como deseja remover as keys do sistema.",
            color=0xe74c3c
        )
        
        components = [
            disnake.ui.Button(label="Deletar Uma", emoji=menos, style=disnake.ButtonStyle.primary, custom_id="keys_deletar_uma"),
            disnake.ui.Button(label="Deletar TODAS", emoji=apagar, style=disnake.ButtonStyle.danger, custom_id="keys_deletar_todas"),
            disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="keys_voltar_gerenciar")
        ]
        
        await _edit_inter_message(inter, embed=embed, components=[components])

    async def mostrar_selecao_deletar_uma(self, inter: disnake.Interaction):
        """Mostra seleção para deletar uma key específica"""
        keys = carregar_keys_ativas()
        keys_nao_usadas = [(k, v) for k, v in keys.items() if not v.get("usada")]
        
        if not keys_nao_usadas:
            return await inter.response.send_message(f"{negativo} Não há keys para deletar.", ephemeral=True)
        
        # Limitar a 25 opções (máximo do Discord)
        options = [
            disnake.SelectOption(label=f"{key[:50]}", value=key, description=f"Cargo: {v.get('cargo_id', 'N/A')}")
            for key, v in keys_nao_usadas[:25]
        ]
        
        await inter.response.edit_message(
            embed=disnake.Embed(
                title=f"{apagar} Deletar Key",
                description="Selecione a key que deseja deletar.",
                color=0xe74c3c
            ),
            components=[
                disnake.ui.StringSelect(custom_id="keys_select_deletar", placeholder="Selecione uma key...", options=options),
                disnake.ui.Button(label="Cancelar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="keys_deletar_menu")
            ]
        )

    async def confirmar_deletar_key(self, inter: disnake.MessageInteraction, key: str):
        """Confirma e deleta uma key específica"""
        keys = carregar_keys_ativas()
        
        if key in keys:
            del keys[key]
            salvar_keys_ativas(keys)
            await inter.response.send_message(f"{positivo} Key `{key}` deletada com sucesso!", ephemeral=True)
        else:
            await inter.response.send_message(f"{negativo} Key não encontrada.", ephemeral=True)
        
        await self.mostrar_menu_delecao(inter)

    async def confirmar_deletar_todas(self, inter: disnake.Interaction):
        """Confirmação para deletar todas as keys"""
        embed = disnake.Embed(
            title=f"{warn} Confirmar Deleção",
            description="**Tem certeza que deseja deletar TODAS as keys?**\n\nEsta ação é irreversível e não poderá ser desfeita.",
            color=0xe74c3c
        )
        
        components = [
            disnake.ui.Button(label="Sim, Deletar TODAS", emoji=apagar, style=disnake.ButtonStyle.danger, custom_id="keys_confirmar_deletar_todas"),
            disnake.ui.Button(label="Cancelar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="keys_deletar_menu")
        ]
        
        await _edit_inter_message(inter, embed=embed, components=[components])

    async def executar_deletar_todas(self, inter: disnake.Interaction):
        """Executa a deleção de todas as keys"""
        salvar_keys_ativas({})
        await inter.response.send_message(f"{positivo} Todas as keys foram deletadas com sucesso!", ephemeral=True)
        await self.mostrar_painel_gerenciar_keys(inter)

    async def mostrar_painel_blacklist(self, inter: disnake.Interaction):
        """Painel de gerenciamento da blacklist"""
        config = carregar_keys_config()
        blacklist = config.get("blacklist", [])
        
        embed = disnake.Embed(
            title=f"{negativo} Gerenciamento de Blacklist",
            description="Usuários na blacklist não podem resgatar keys.",
            color=0xe74c3c
        )
        
        if blacklist:
            users_text = ""
            for entry in blacklist[:10]:
                user_id = entry.get("user_id", "N/A")
                motivo = entry.get("motivo", "Sem motivo")
                users_text += f"• <@{user_id}> (`{user_id}`) - {motivo}\n"
            embed.add_field(name=f"{users} Usuários Bloqueados", value=users_text or "Nenhum usuário na blacklist.", inline=False)
        else:
            embed.add_field(name=f"{users} Usuários Bloqueados", value="Nenhum usuário na blacklist.", inline=False)
        
        components = [
            disnake.ui.Button(label="Adicionar", emoji=mais2, style=disnake.ButtonStyle.success, custom_id="keys_blacklist_adicionar"),
            disnake.ui.Button(label="Remover", emoji=menos, style=disnake.ButtonStyle.danger, custom_id="keys_blacklist_remover", disabled=not blacklist),
            disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="keys_voltar_gerenciar")
        ]
        
        await _edit_inter_message(inter, embed=embed, components=[components])

    async def mostrar_selecao_remover_blacklist(self, inter: disnake.Interaction):
        """Mostra seleção para remover usuário da blacklist"""
        config = carregar_keys_config()
        blacklist = config.get("blacklist", [])
        
        if not blacklist:
            return await inter.response.send_message(f"{negativo} Não há usuários na blacklist.", ephemeral=True)
        
        options = [
            disnake.SelectOption(
                label=f"{entry.get('user_id', 'Desconhecido')}",
                value=str(entry.get("user_id", "0")),
                description=entry.get("motivo", "Sem motivo")[:50]
            )
            for entry in blacklist[:25]
        ]
        
        await inter.response.edit_message(
            embed=disnake.Embed(
                title=f"{negativo} Remover da Blacklist",
                description="Selecione o usuário que deseja remover da blacklist.",
                color=0xe74c3c
            ),
            components=[
                disnake.ui.StringSelect(custom_id="keys_select_remover_blacklist", placeholder="Selecione um usuário...", options=options),
                disnake.ui.Button(label="Cancelar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="keys_blacklist")
            ]
        )

    async def remover_da_blacklist(self, inter: disnake.MessageInteraction, user_id: int):
        """Remove usuário da blacklist"""
        config = carregar_keys_config()
        blacklist = config.get("blacklist", [])
        
        config["blacklist"] = [entry for entry in blacklist if entry.get("user_id") != user_id]
        salvar_keys_config(config)
        
        await inter.response.send_message(f"{positivo} Usuário <@{user_id}> removido da blacklist!", ephemeral=True)
        await self.mostrar_painel_blacklist(inter)

    async def enviar_painel_resgate(self, inter: disnake.Interaction):
        """Envia o painel de resgate no canal configurado"""
        config = carregar_keys_config()
        canal_id = config.get("canal_resgate_id")
        
        if not canal_id:
            return await inter.response.send_message(f"{negativo} Canal de resgate não configurado!", ephemeral=True)
        
        canal = self.bot.get_channel(canal_id)
        if not canal:
            return await inter.response.send_message(f"{negativo} Canal de resgate não encontrado!", ephemeral=True)
        
        painel = config.get("painel_resgate", {})
        
        embed = disnake.Embed(
            title=painel.get("titulo", f"{cadeado} Sistema de Ativação de Keys"),
            description=painel.get("descricao", "*Clique no botão abaixo para resgatar sua key.*"),
            color=painel.get("cor_embed", 0x2ecc71)
        )
        
        if painel.get("imagem_url"):
            embed.set_image(url=painel["imagem_url"])
        
        emoji_botao = painel.get("emoji_botao", "🎁") or "🎁"
        texto_botao = painel.get("texto_botao", "Resgatar Key")
        
        try:
            await canal.send(
                embed=embed,
                components=[disnake.ui.Button(label=texto_botao, emoji=emoji_botao, style=disnake.ButtonStyle.success, custom_id="resgate_key_button")]
            )
            await inter.response.send_message(f"{positivo} Painel de resgate enviado em {canal.mention}!", ephemeral=True)
        except Exception as e:
            await inter.response.send_message(f"{negativo} Erro ao enviar painel: {str(e)[:100]}", ephemeral=True)

    # ================================================================================= #
    #                           PROCESSAMENTO DE MODALS
    # ================================================================================= #

    async def processar_modal_criacao(self, inter: disnake.ModalInteraction):
        """Processa o modal de criação de keys"""
        try:
            quantidade = int(inter.text_values["quantidade"])
            if not 1 <= quantidade <= 100:
                return await inter.response.send_message(f"{negativo} A quantidade deve ser entre 1 e 100!", ephemeral=True)
        except ValueError:
            return await inter.response.send_message(f"{negativo} Quantidade inválida!", ephemeral=True)
        
        try:
            expiracao = int(inter.text_values["expiracao"])
            if expiracao < 0:
                expiracao = 0
        except ValueError:
            expiracao = 0
        
        # Armazenar estado
        self.keys_creation_state[inter.author.id]["quantidade"] = quantidade
        self.keys_creation_state[inter.author.id]["expiracao"] = expiracao
        
        cargo_id = self.keys_creation_state[inter.author.id]["cargo_id"]
        cargo = inter.guild.get_role(cargo_id)
        
        exp_text = f"{expiracao} dias" if expiracao > 0 else "Permanente"
        
        # Mostrar confirmação
        embed = disnake.Embed(
            title=f"{check} Confirmar Criação",
            description="Revise as informações antes de criar as keys:",
            color=0x3498db
        )
        embed.add_field(name=f"{cargo} Cargo", value=cargo.mention if cargo else f"ID: {cargo_id}", inline=True)
        embed.add_field(name=f"{mais2} Quantidade", value=str(quantidade), inline=True)
        embed.add_field(name=f"{clock} Expiração", value=exp_text, inline=True)
        
        await inter.response.edit_message(
            embed=embed,
            components=[
                disnake.ui.Button(label="Confirmar Criação", emoji=positivo, style=disnake.ButtonStyle.success, custom_id="keys_confirmar_criacao"),
                disnake.ui.Button(label="Cancelar", emoji=negativo, style=disnake.ButtonStyle.danger, custom_id="keys_cancelar_criacao")
            ]
        )

    async def processar_modal_editar_textos(self, inter: disnake.ModalInteraction):
        """Processa o modal de edição de textos"""
        config = carregar_keys_config()
        
        config["painel_resgate"]["titulo"] = inter.text_values["titulo"]
        config["painel_resgate"]["descricao"] = inter.text_values["descricao"]
        config["painel_resgate"]["texto_botao"] = inter.text_values["texto_botao"]
        config["painel_resgate"]["emoji_botao"] = inter.text_values.get("emoji_botao", "🎁")
        
        salvar_keys_config(config)
        await inter.response.send_message(f"{positivo} Textos atualizados com sucesso!", ephemeral=True)
        await self.mostrar_painel_config_visual(inter)

    async def processar_modal_editar_visual(self, inter: disnake.ModalInteraction):
        """Processa o modal de edição visual"""
        config = carregar_keys_config()
        
        # Processar cor
        try:
            cor_hex = inter.text_values["cor_embed"].replace("#", "")
            cor_int = int(cor_hex, 16)
            config["painel_resgate"]["cor_embed"] = cor_int
        except (ValueError, KeyError):
            pass
        
        # Processar imagem
        imagem_url = inter.text_values.get("imagem_url", "").strip()
        if imagem_url:
            config["painel_resgate"]["imagem_url"] = imagem_url
        else:
            config["painel_resgate"]["imagem_url"] = None
        
        salvar_keys_config(config)
        await inter.response.send_message(f"{positivo} Visual atualizado com sucesso!", ephemeral=True)
        await self.mostrar_painel_config_visual(inter)

    async def processar_adicionar_blacklist(self, inter: disnake.ModalInteraction):
        """Processa o modal de adicionar à blacklist"""
        try:
            user_id = int(inter.text_values["user_id"])
        except ValueError:
            return await inter.response.send_message(f"{negativo} ID de usuário inválido!", ephemeral=True)
        
        motivo = inter.text_values.get("motivo", "").strip() or "Sem motivo"
        
        config = carregar_keys_config()
        blacklist = config.get("blacklist", [])
        
        # Verificar se já está na blacklist
        if any(entry.get("user_id") == user_id for entry in blacklist):
            return await inter.response.send_message(f"{negativo} Este usuário já está na blacklist!", ephemeral=True)
        
        blacklist.append({
            "user_id": user_id,
            "motivo": motivo,
            "adicionado_por": inter.author.id,
            "adicionado_em": datetime.utcnow().isoformat()
        })
        
        config["blacklist"] = blacklist
        salvar_keys_config(config)
        
        await inter.response.send_message(f"{positivo} Usuário <@{user_id}> adicionado à blacklist!", ephemeral=True)
        await self.mostrar_painel_blacklist(inter)

def setup(bot: commands.Bot):
    bot.add_cog(KeysSystemCommand(bot))

