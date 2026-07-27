import disnake
from disnake.ext import commands
import json
import os
import asyncio
import random
import aiohttp
from datetime import datetime
from typing import Optional

try:
    from Functions.CarregarEmojis import *
    from Functions.CarregarEmojis import safe_emoji
except ImportError:
    # Fallback com todos os emojis necessários
    tools = check = voltar = carregarAnimado = negativo = positivo = editar = apagar = preview = arrow = cargo = logs = ""
    warn = fields = duvida = caixa = ligado = desligado = ""
    sino = mensagem = clock = mais = menos = mais2 = reload = ""
    trofeu = buscar = config2 = embedE = money = link = presente = ""
    users = canalText = canalText2 = check = ""
    caixa_presente = lupa = ""
    def safe_emoji(emoji_var):
        return None

CAMINHO_CONFIG = os.path.join("Database", "Vendas", "configuracao.json")

def obter_config_e_garantir_estrutura():
    os.makedirs(os.path.dirname(CAMINHO_CONFIG), exist_ok=True)
    config_padrao = {
        "extensoes": {
            "tools": {
                "instalado": False,
                "modulos_instalados": [],
                "ferramentas_system": {
                    "instalado": False,
                    "idCargoPermissao": None,
                    "idCanalLogs": None,
                    "config_msg": {
                        "content": None,
                        "embed": {},
                        "select_emoji": str(tools) if tools else "",
                    },
                },
                "estoque_system": {
                    "instalado": False,
                    "idCanalLogs": None,
                    "config_msg": {
                        "content": None,
                        "embed": {},
                        "button": {"label": "Pedir Estoque", "emoji": str(caixa) if caixa else "", "style": "green"},
                    },
                },
                "invite_tracker_system": {
                    "instalado": False,
                    "enabled": False,
                    "idCanalLogs": None,
                    "fake_days": 7,
                    "rewards": [],
                },
            }
        }
    }

    if not os.path.exists(CAMINHO_CONFIG):
        with open(CAMINHO_CONFIG, "w", encoding="utf-8") as wf:
            json.dump(config_padrao, wf, indent=4, ensure_ascii=False)
        config = config_padrao
    else:
        try:
            with open(CAMINHO_CONFIG, "r", encoding="utf-8-sig") as rf:
                config = json.load(rf)
        except (OSError, json.JSONDecodeError):
            with open(CAMINHO_CONFIG, "w", encoding="utf-8") as wf:
                json.dump(config_padrao, wf, indent=4, ensure_ascii=False)
            config = config_padrao

    with open(CAMINHO_CONFIG, "w", encoding="utf-8") as f:
        tools_ext = config.get("extensoes", {}).setdefault("tools", {})
        if "instalado" not in tools_ext: tools_ext["instalado"] = False
        if "modulos_instalados" not in tools_ext: tools_ext["modulos_instalados"] = []
        
        ferramentas_system_config = tools_ext.setdefault("ferramentas_system", {})
        if "instalado" not in ferramentas_system_config: ferramentas_system_config["instalado"] = False
        if "idCargoPermissao" not in ferramentas_system_config: ferramentas_system_config["idCargoPermissao"] = None
        if "idCanalLogs" not in ferramentas_system_config: ferramentas_system_config["idCanalLogs"] = None
        ferramentas_msg_config = ferramentas_system_config.setdefault("config_msg", {})
        if "content" not in ferramentas_msg_config: ferramentas_msg_config["content"] = None
        if "embed" not in ferramentas_msg_config: ferramentas_msg_config["embed"] = {}
        if "select_emoji" not in ferramentas_msg_config: ferramentas_msg_config["select_emoji"] = str(tools) if tools else ""

        estoque_system_config = tools_ext.setdefault("estoque_system", {})
        if "instalado" not in estoque_system_config: estoque_system_config["instalado"] = False
        if "idCanalLogs" not in estoque_system_config: estoque_system_config["idCanalLogs"] = None
        estoque_msg_config = estoque_system_config.setdefault("config_msg", {})
        if "content" not in estoque_msg_config: estoque_msg_config["content"] = None
        if "embed" not in estoque_msg_config: estoque_msg_config["embed"] = {}
        if "button" not in estoque_msg_config: estoque_msg_config["button"] = {"label": "Pedir Estoque", "emoji": str(caixa) if caixa else "", "style": "green"}

        invites_system_config = tools_ext.setdefault("invite_tracker_system", {})
        if "instalado" not in invites_system_config: invites_system_config["instalado"] = False
        if "enabled" not in invites_system_config: invites_system_config["enabled"] = False
        if "idCanalLogs" not in invites_system_config: invites_system_config["idCanalLogs"] = None
        if "fake_days" not in invites_system_config: invites_system_config["fake_days"] = 7
        if "rewards" not in invites_system_config: invites_system_config["rewards"] = []
        
        # Configuração do Reestock System
        reestock_system_config = tools_ext.setdefault("reestock_system", {})
        if "instalado" not in reestock_system_config: reestock_system_config["instalado"] = False
        if "enabled" not in reestock_system_config: reestock_system_config["enabled"] = False
        if "idCanalLogs" not in reestock_system_config: reestock_system_config["idCanalLogs"] = None
        if "mensagens" not in reestock_system_config: reestock_system_config["mensagens"] = {}
        if "cargos_notificacao" not in reestock_system_config: reestock_system_config["cargos_notificacao"] = []

        # Configuração do Keys System
        keys_system_config = tools_ext.setdefault("keys_system", {})
        if "instalado" not in keys_system_config: keys_system_config["instalado"] = False
        if "enabled" not in keys_system_config: keys_system_config["enabled"] = False
        if "canal_resgate_id" not in keys_system_config: keys_system_config["canal_resgate_id"] = None
        if "canal_logs_id" not in keys_system_config: keys_system_config["canal_logs_id"] = None
        keys_painel_config = keys_system_config.setdefault("painel_resgate", {})
        if "titulo" not in keys_painel_config: keys_painel_config["titulo"] = "Sistema de Ativação de Keys"
        if "descricao" not in keys_painel_config: keys_painel_config["descricao"] = "*Clique no botão abaixo para resgatar sua key.*"
        if "imagem_url" not in keys_painel_config: keys_painel_config["imagem_url"] = None
        if "cor_embed" not in keys_painel_config: keys_painel_config["cor_embed"] = 0x2ecc71
        if "texto_botao" not in keys_painel_config: keys_painel_config["texto_botao"] = "Resgatar Key"
        if "emoji_botao" not in keys_painel_config: keys_painel_config["emoji_botao"] = "🎁"
        if "blacklist" not in keys_system_config: keys_system_config["blacklist"] = []
        
        json.dump(config, f, indent=4)
    return config

def salvar_config(data):
    with open(CAMINHO_CONFIG, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

class ModalEditarContent(disnake.ui.Modal):
    def __init__(self, key_modulo):
        self.key_modulo = key_modulo
        config = obter_config_e_garantir_estrutura()
        content_atual = config["extensoes"]["tools"][key_modulo]["config_msg"].get("content", "")
        super().__init__(title=f"{key_modulo.replace('_system','').capitalize()}: Editar Conteúdo", components=[disnake.ui.TextInput(label="Conteúdo da Mensagem", custom_id="content", style=disnake.TextInputStyle.paragraph, placeholder="Digite a mensagem...", value=content_atual or "")])

    async def callback(self, inter: disnake.ModalInteraction):
        config = obter_config_e_garantir_estrutura()
        config["extensoes"]["tools"][self.key_modulo]["config_msg"]["content"] = inter.text_values["content"]
        salvar_config(config)
        await inter.response.send_message(f"{positivo} Conteúdo salvo!", ephemeral=True)
        try:
            if self.key_modulo == "estoque_system": embed, components = obter_painel_configurar_aparencia_estoque()
            await inter.message.edit(embed=None, components=components)
        except disnake.NotFound: pass

class ModalEditarEmbed(disnake.ui.Modal):
    def __init__(self, key_modulo):
        self.key_modulo = key_modulo
        config = obter_config_e_garantir_estrutura()
        embed_config = config["extensoes"]["tools"][key_modulo]["config_msg"].get("embed", {})
        cor_hex = str(hex(embed_config.get('color', 0))).replace('0x', '#') if embed_config.get('color') else ''
        super().__init__(title=f"{key_modulo.replace('_system','').capitalize()}: Configurar Embed", components=[
            disnake.ui.TextInput(label="Título", custom_id="title", value=embed_config.get('title', '')),
            disnake.ui.TextInput(label="Descrição", custom_id="description", value=embed_config.get('description', ''), style=disnake.TextInputStyle.paragraph),
            disnake.ui.TextInput(label="URL da Thumbnail", custom_id="thumb_url", value=embed_config.get('thumbnail_url', ''), required=False),
            disnake.ui.TextInput(label="URL do Banner", custom_id="image_url", value=embed_config.get('image_url', ''), required=False),
            disnake.ui.TextInput(label="Cor (Hex: #FF0000)", custom_id="color", value=cor_hex, required=False),
        ])
    
    async def callback(self, inter: disnake.ModalInteraction):
        config = obter_config_e_garantir_estrutura()
        embed_config = config["extensoes"]["tools"][self.key_modulo]["config_msg"]["embed"]
        embed_config.update({k: v for k, v in inter.text_values.items() if k != 'color'})
        cor = inter.text_values["color"]
        if cor.startswith("#") and len(cor) == 7:
            try: embed_config['color'] = int(cor[1:], 16)
            except ValueError: embed_config.pop('color', None)
        else: embed_config.pop('color', None)
        salvar_config(config)
        await inter.response.send_message(f"{positivo} Embed salva!", ephemeral=True)
        try:
            if self.key_modulo == "estoque_system": embed, components = obter_painel_configurar_aparencia_estoque()
            await inter.message.edit(embed=embed, components=components)
        except disnake.NotFound: pass

class ModalConfigBotaoEstoque(disnake.ui.Modal):
    def __init__(self):
        config = obter_config_e_garantir_estrutura()
        btn_config = config["extensoes"]["tools"]["estoque_system"]["config_msg"].get("button", {})
        super().__init__(title="Estoque: Configurar Botão", components=[
            disnake.ui.TextInput(label="Texto do Botão (Label)", custom_id="label", value=btn_config.get('label', '')),
            disnake.ui.TextInput(label="Emoji do Botão", custom_id="emoji", value=btn_config.get('emoji', ''), required=False),
        ])

    async def callback(self, inter: disnake.ModalInteraction):
        config = obter_config_e_garantir_estrutura()
        btn_config = config["extensoes"]["tools"]["estoque_system"]["config_msg"].setdefault("button", {})
        
        for key, value in inter.text_values.items():
            if key == "label":
                btn_config["label"] = value
            elif key == "emoji":
                btn_config["emoji"] = value
                
        salvar_config(config)
        embed, components = obter_painel_configurar_aparencia_estoque()
        await inter.response.edit_message(embed=embed, components=components)


class ModalPedirEstoque(disnake.ui.Modal):
    def __init__(self):
        super().__init__(
            title=f"{caixa} Pedir Estoque",
            custom_id="estoque_pedir_modal",
            components=[
                disnake.ui.TextInput(
                    label="Título",
                    custom_id="titulo",
                    placeholder="Ex: Placa de vídeo RTX 4060",
                    max_length=100,
                    required=True,
                ),
                disnake.ui.TextInput(
                    label="Descrição",
                    custom_id="descricao",
                    placeholder="Detalhes do produto (opcional)",
                    style=disnake.TextInputStyle.paragraph,
                    max_length=800,
                    required=False,
                ),
                disnake.ui.TextInput(
                    label="Imagem de referência (URL)",
                    custom_id="imagem",
                    placeholder="https://... (opcional)",
                    max_length=250,
                    required=False,
                ),
                disnake.ui.TextInput(
                    label="Preço desejado",
                    custom_id="preco",
                    placeholder="Ex: 1999.90 (opcional)",
                    max_length=20,
                    required=False,
                ),
            ],
        )


class ModalEditarMensagemReestock(disnake.ui.Modal):
    def __init__(self, chave_mensagem=None, conteudo_atual=""):
        self.chave_mensagem = chave_mensagem
        
        # Se for uma edição, usa o título de edição, senão de adição
        titulo = f"Editar Mensagem: {chave_mensagem}" if chave_mensagem else "Adicionar Nova Mensagem"
        
        components = [
            disnake.ui.TextInput(
                label="Chave da Mensagem (sem espaços, ex: produto_esgotado)",
                custom_id="chave",
                value=chave_mensagem.replace("_", " ").title() if chave_mensagem else "",
                style=disnake.TextInputStyle.short,
                max_length=50,
                required=True
            ),
            disnake.ui.TextInput(
                label="Conteúdo da Mensagem",
                custom_id="conteudo",
                value=conteudo_atual,
                style=disnake.TextInputStyle.paragraph,
                placeholder=f"Ex: O produto {{produto}} voltou ao estoque! {positivo}" if positivo else "Ex: O produto {produto} voltou ao estoque!",
                required=True
            )
        ]
        
        super().__init__(title=titulo, components=components, custom_id=f"reestock_modal_{chave_mensagem or 'nova'}")
    
    async def callback(self, inter: disnake.ModalInteraction):
        config = obter_config_e_garantir_estrutura()
        reestock_cfg = config["extensoes"]["tools"].setdefault("reestock_system", {})
        mensagens = reestock_cfg.setdefault("mensagens", {})
        
        valores = {k: v for k, v in inter.text_values.items()}
        chave = valores["chave"].lower().replace(" ", "_")
        conteudo = valores["conteudo"]
        
        # Se for uma edição e a chave mudou, remove a chave antiga
        if self.chave_mensagem and self.chave_mensagem != chave and self.chave_mensagem in mensagens:
            del mensagens[self.chave_mensagem]
        
        # Adiciona/atualiza a mensagem
        mensagens[chave] = conteudo
        
        salvar_config(config)
        
        # Volta para o painel de gerenciamento de mensagens
        embed = disnake.Embed(
            title=f"{mensagem} Mensagem de Reestock " + ("Atualizada" if self.chave_mensagem else "Adicionada"),
            description=f"**Chave:** `{chave}`\n**Conteúdo:**\n```{conteudo}```",
            color=0x2ecc71
        )
        
        await inter.response.send_message(embed=embed, ephemeral=True)
        
        # Atualiza a mensagem original com o painel de gerenciamento de mensagens
        embed, components = await self.get_mensagens_panel(inter, reestock_cfg)
        await inter.message.edit(embed=embed, components=components)
    
    @staticmethod
    async def get_mensagens_panel(inter, reestock_cfg):
        # Recria o painel de gerenciamento de mensagens
        embed = disnake.Embed(
            title=f"{mensagem} Gerenciar Mensagens de Reestock",
            description="Configure as mensagens que serão enviadas quando um produto voltar ao estoque.",
            color=0x2b2d31
        )
        
        # Adiciona as mensagens atuais
        mensagens = reestock_cfg.get("mensagens", {})
        if mensagens:
            for chave, texto in mensagens.items():
                embed.add_field(
                    name=f"{fields} {chave.capitalize()}",
                    value=f"```{texto[:100]}{'...' if len(texto) > 100 else ''}```",
                    inline=False
                )
        else:
            embed.add_field(
                name=f"{warn} Nenhuma mensagem configurada",
                value="Use os botões abaixo para adicionar mensagens.",
                inline=False
            )
        
        # Botões de ação
        components = [
            disnake.ui.Button(
                label="Adicionar Mensagem",
                emoji=mais2,
                style=disnake.ButtonStyle.success,
                custom_id="reestock_adicionar_mensagem"
            ),
            disnake.ui.Button(
                label="Editar Mensagem",
                emoji=editar,
                style=disnake.ButtonStyle.primary,
                custom_id="reestock_editar_mensagem",
                disabled=not mensagens
            ),
            disnake.ui.Button(
                label="Remover Mensagem",
                emoji=apagar,
                style=disnake.ButtonStyle.danger,
                custom_id="reestock_remover_mensagem",
                disabled=not mensagens
            ),
            disnake.ui.Button(
                label="Voltar",
                emoji=voltar,
                style=disnake.ButtonStyle.grey,
                custom_id="reestock_voltar_geral"
            )
        ]
        
        return embed, components

def gerar_painel_estoque(preview_mode=True):
    config = obter_config_e_garantir_estrutura()
    estoque_config = config["extensoes"]["tools"]["estoque_system"]["config_msg"]
    content = estoque_config.get("content")
    embed_data = estoque_config.get("embed")
    embed = None
    if embed_data and (embed_data.get('title') or embed_data.get('description')):
        try: embed = disnake.Embed.from_dict(embed_data)
        except Exception: embed = None
    btn_data = estoque_config.get("button", {})
    style_map = {"green": disnake.ButtonStyle.success, "red": disnake.ButtonStyle.danger, "blurple": disnake.ButtonStyle.primary, "grey": disnake.ButtonStyle.secondary}
    btn = disnake.ui.Button(
        label=btn_data.get("label", "Pedir Estoque"), emoji=btn_data.get("emoji"),
        style=style_map.get(btn_data.get("style", "green")), custom_id="estoque_pedir_btn", disabled=preview_mode
    )
    return content, embed, [btn]

def obter_painel_gerenciar_estoque():
    config = obter_config_e_garantir_estrutura()
    estoque_info = config["extensoes"]["tools"]["estoque_system"]
    log_id = estoque_info.get("idCanalLogs")
    status_logs = f"<#{log_id}>" if log_id else f"{negativo} Nenhum canal"
    embed = disnake.Embed(title=f"{tools} Gerenciar Módulo: Pedir Estoque", description="Configure a aparência e logs do seu sistema.", color=disnake.Color.green())
    embed.add_field("Canal de Logs", status_logs, inline=True)
    components = [
        disnake.ui.Button(label="Aparência", emoji=safe_emoji(preview), style=disnake.ButtonStyle.primary, custom_id="estoque_gerenciar_aparencia"),
        disnake.ui.Button(label="Logs", emoji=safe_emoji(logs), style=disnake.ButtonStyle.secondary, custom_id="estoque_gerenciar_logs"),
        disnake.ui.Button(label="Apagar Módulo", emoji=safe_emoji(apagar), style=disnake.ButtonStyle.danger, custom_id="estoque_apagar_modulo"),
        disnake.ui.Button(label="Voltar", emoji=safe_emoji(voltar), style=disnake.ButtonStyle.grey, custom_id="VoltarGerenciar_tools")
    ]
    return embed, [components]

def obter_painel_configurar_aparencia_estoque():
    config = obter_config_e_garantir_estrutura()
    embed = disnake.Embed(title="Estoque: Configurar Aparência", description="Use os botões abaixo para definir o conteúdo, embed e o botão.", color=disnake.Color.blurple())
    tem_content = bool(config["extensoes"]["tools"]["estoque_system"]["config_msg"].get("content"))
    tem_embed = bool(config["extensoes"]["tools"]["estoque_system"]["config_msg"].get("embed"))
    return embed, [
        disnake.ui.ActionRow(
            disnake.ui.Button(label="Editar Content", emoji=safe_emoji(mensagem), custom_id="estoque_editar_content"),
            disnake.ui.Button(emoji=safe_emoji(apagar), custom_id="estoque_limpar_content", style=disnake.ButtonStyle.danger, disabled=not tem_content)
        ),
        disnake.ui.ActionRow(
            disnake.ui.Button(label="Editar Embed", emoji=safe_emoji(embedE), custom_id="estoque_editar_embed"),
            disnake.ui.Button(emoji=safe_emoji(apagar), custom_id="estoque_limpar_embed", style=disnake.ButtonStyle.danger, disabled=not tem_embed)
        ),
        disnake.ui.ActionRow(
            disnake.ui.Button(label="Configurar Botão", emoji=safe_emoji(editar), custom_id="estoque_configurar_botao"),
            disnake.ui.Button(label="Preview", emoji=safe_emoji(preview), custom_id="estoque_preview", style=disnake.ButtonStyle.secondary),
            disnake.ui.Button(label="Enviar", emoji=safe_emoji(arrow), custom_id="estoque_enviar", style=disnake.ButtonStyle.success)
        ),
        disnake.ui.ActionRow(disnake.ui.Button(label="Voltar", emoji=safe_emoji(voltar), custom_id="estoque_voltar_para_gerenciar", style=disnake.ButtonStyle.grey))
    ]


def obter_painel_configurar_aparencia_reestock():
    config = obter_config_e_garantir_estrutura()
    reestock_cfg = config["extensoes"]["tools"].get("reestock_system", {})
    
    embed = disnake.Embed(
        title=f"{config2} Configurações de Aparência - Reestock",
        description="Personalize a aparência das notificações de reestoque.",
        color=0x2b2d31
    )
    
    # Adiciona informações sobre o canal de logs
    canal_logs = reestock_cfg.get("idCanalLogs")
    embed.add_field(
        name=f"{canalText} Canal de Logs",
        value=f"<#{canal_logs}>" if canal_logs else "*Não configurado*",
        inline=False
    )
    
    # Adiciona informações sobre os cargos de notificação
    cargos = reestock_cfg.get("cargos_notificacao", [])
    if cargos:
        cargos_text = " ".join([f"<@&{c}>" for c in cargos])
        embed.add_field(
            name=f"{sino} Cargos Notificados",
            value=cargos_text,
            inline=False
        )
    else:
        embed.add_field(
            name=f"{sino} Cargos Notificados",
            value="*Nenhum cargo configurado*",
            inline=False
        )
    
    # Adiciona informações sobre as mensagens
    mensagens = reestock_cfg.get("mensagens", {})
    if mensagens:
        embed.add_field(
            name=f"{canalText} Mensagens Configuradas ({len(mensagens)})",
            value="\n".join([f"• `{chave}`" for chave in mensagens.keys()]),
            inline=False
        )
    else:
        embed.add_field(
            name=f"{canalText} Mensagens Configuradas",
            value="*Nenhuma mensagem configurada*",
            inline=False
        )
    
    # Cria os botões de ação
    components = [
        disnake.ui.Button(
            label="Configurar Canal de Logs",
            custom_id="reestock_config_logs",
            style=disnake.ButtonStyle.primary,
            emoji=safe_emoji(logs)
        ),
        disnake.ui.Button(
            label="Gerenciar Cargos",
            custom_id="reestock_gerenciar_cargos",
            style=disnake.ButtonStyle.primary,
            emoji=safe_emoji(users)
        ),
        disnake.ui.Button(
            label="Gerenciar Mensagens",
            custom_id="reestock_gerenciar_mensagens",
            style=disnake.ButtonStyle.primary,
            emoji=safe_emoji(canalText)
        ),
        disnake.ui.Button(
            label="Voltar",
            custom_id="reestock_voltar_geral",
            style=disnake.ButtonStyle.grey,
            emoji=safe_emoji(voltar)
        )
    ]
    
    return embed, components

def obter_painel_instalar_tools():
    embed = disnake.Embed(
        title=f"{tools} Instalar Tools",
        description=f"# Extensão Oficial\n- Use essa extensão para gerenciar o sistema de Tools e Pedir Estoque do bot\n\n> **A Tools CL depende da API online, então em alguns momentos ela poderá ficar offline !**",
        color=0x00BFFF
    )
    components = [
        disnake.ui.ActionRow(
        disnake.ui.Button(label="Instalar", emoji=safe_emoji(check), style=disnake.ButtonStyle.success, custom_id="instalar_extensao_tools"),
        disnake.ui.Button(label="Apresentação", style=disnake.ButtonStyle.link, url="https://google.com")
        ),
        disnake.ui.ActionRow(disnake.ui.Button(emoji=safe_emoji(voltar), label="Voltar para loja", style=disnake.ButtonStyle.grey, custom_id="VoltarParaLoja"))
    ]
    return embed, components

class ToolsExtension(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def handle_novo_pedido_estoque_modal(
        self,
        inter: disnake.ModalInteraction,
        config,
        titulo: str,
        descricao: Optional[str],
        imagem_url: Optional[str],
        preco_desejado: Optional[str],
    ):
        # Get the logs channel
        canal_logs_id = config["extensoes"]["tools"]["estoque_system"].get("idCanalLogs")
        if not canal_logs_id:
            return await inter.response.send_message(
                f"{negativo} Sistema de logs não configurado! Contate um administrador.",
                ephemeral=True,
            )

        canal_logs = inter.guild.get_channel(int(canal_logs_id)) if inter.guild else None
        if not canal_logs:
            return await inter.response.send_message(
                f"{negativo} Canal de logs não encontrado! Contate um administrador.",
                ephemeral=True,
            )

        await inter.response.defer(ephemeral=True)

        embed = disnake.Embed(
            title=f"{caixa} Novo Pedido de Estoque",
            description=f"{fields} **Produto:** {titulo}",
            color=0x3498DB,
            timestamp=datetime.now(),
        )

        embed.add_field(
            name=f"{users} Solicitante",
            value=f"{inter.user.mention} (`{inter.user.id}`)",
            inline=False,
        )

        if descricao:
            embed.add_field(
                name=f"{mensagem} Descrição",
                value=descricao[:1024],
                inline=False,
            )

        if preco_desejado:
            embed.add_field(
                name=f"{money} Preço desejado",
                value=f"`{preco_desejado}`",
                inline=True,
            )

        embed.add_field(
            name=f"{clock} Status",
            value=f"{warn} Pendente de aprovação",
            inline=False,
        )

        if imagem_url and (imagem_url.startswith("http://") or imagem_url.startswith("https://")):
            embed.set_image(url=imagem_url)

        components = [
            disnake.ui.ActionRow(
                disnake.ui.Button(
                    label="Aprovar",
                    emoji=safe_emoji(positivo),
                    custom_id=f"estoque_approve_{inter.user.id}_{int(datetime.now().timestamp())}",
                    style=disnake.ButtonStyle.success,
                ),
                disnake.ui.Button(
                    label="Reprovar",
                    emoji=safe_emoji(negativo),
                    custom_id=f"estoque_reject_{inter.user.id}_{int(datetime.now().timestamp())}",
                    style=disnake.ButtonStyle.danger,
                ),
            )
        ]

        try:
            await canal_logs.send(embed=embed, components=components)
            await inter.followup.send(
                f"{positivo} Seu pedido foi enviado para análise! Aguarde a aprovação.",
                ephemeral=True,
            )
        except Exception as e:
            print(f"[Estoque] Erro ao enviar log: {e}")
            await inter.followup.send(
                f"{negativo} Erro ao processar seu pedido. Tente novamente mais tarde.",
                ephemeral=True,
            )

    async def _handle_module_installation(self, inter, nome_modulo, key_modulo):
        config = obter_config_e_garantir_estrutura()
        if config["extensoes"]["tools"][key_modulo].get("instalado"):
            if key_modulo == "estoque_system": 
                embed, components = obter_painel_gerenciar_estoque()
            elif key_modulo == "invite_tracker_system": 
                embed, components = obter_painel_gerenciar_invite_tracker()
            elif key_modulo == "reestock_system":
                embed, components = obter_painel_gerenciar_reestock()
            elif key_modulo == "keys_system":
                embed, components = obter_painel_gerenciar_keys()
            await inter.response.edit_message(content=None, embed=embed, components=components)
        else:
            tempo = random.randint(3, 7)
            await inter.response.edit_message(content=f"{carregarAnimado} Instalando **{nome_modulo}**...", embed=None, components=[])
            await asyncio.sleep(tempo)
            config["extensoes"]["tools"][key_modulo]["instalado"] = True
            if key_modulo not in config["extensoes"]["tools"]["modulos_instalados"]:
                config["extensoes"]["tools"]["modulos_instalados"].append(key_modulo)
            salvar_config(config)
            
            if key_modulo == "estoque_system": 
                embed, components = obter_painel_gerenciar_estoque()
            elif key_modulo == "invite_tracker_system": 
                embed, components = obter_painel_gerenciar_invite_tracker()
                # Carrega o módulo de convites dinamicamente
                try:
                    self.bot.load_extension("Commands.Admin.Plugins.InviteTracker")
                except Exception as e:
                    print(f"Erro ao carregar InviteTracker: {e}")
            elif key_modulo == "reestock_system":
                embed, components = obter_painel_gerenciar_reestock()
            elif key_modulo == "keys_system":
                embed, components = obter_painel_gerenciar_keys()
                
            await inter.edit_original_message(content=None, embed=embed, components=components)

    async def _send_panel_to_channel(self, inter, key_modulo):
        await inter.response.defer(ephemeral=True)
        channel_id = int(inter.values[0])
        channel = self.bot.get_channel(channel_id)
        if not channel: return await inter.edit_original_response(content=f"{negativo} Canal não encontrado.", view=None)

        if key_modulo == "estoque": content, embed, components = gerar_painel_estoque(preview_mode=False)
        else: return

        try:
            kwargs = {"content": content, "components": components}
            if embed: kwargs["embed"] = embed
            await channel.send(**kwargs)
            await inter.edit_original_response(content=f"{positivo} Painel enviado em {channel.mention}!", view=None)
        except Exception as e:
            await inter.edit_original_response(content=f"{negativo} Falha ao enviar: {e}", view=None)

    @commands.Cog.listener("on_button_click")
    async def tools_button_listener(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id
        
        if custom_id == "instalar_extensao_tools":
            await inter.response.edit_message(content=f"{carregarAnimado} Instalando Extensão...", embed=None, components=[])
            await asyncio.sleep(5)
            config = obter_config_e_garantir_estrutura()
            config["extensoes"]["tools"]["instalado"] = True
            salvar_config(config)
            embed, components = obter_painel_gerenciar_tools()
            await inter.edit_original_message(content=None,embed=None, components=components)
            return

        if custom_id == "VoltarGerenciar_tools":
            embed, components = obter_painel_gerenciar_tools()
            await inter.response.edit_message(embed=None,content=None, components=components)
            return
        
        if custom_id == "excluir_extensao_tools":
            config = obter_config_e_garantir_estrutura()
            if config["extensoes"]["tools"].get("modulos_instalados"):
                tempo = random.randint(3, 7)
                await inter.response.edit_message(content=f"{carregarAnimado} Apagando módulos e a extensão...", embed=None, components=[])
                await asyncio.sleep(tempo)
            else:
                await inter.response.defer()
            
            config["extensoes"]["tools"] = {"instalado": False, "modulos_instalados": [], "estoque_system": {"instalado": False}, "reestock_system": {"instalado": False}, "invite_tracker_system": {"instalado": False}}
            salvar_config(config)
            
            embed, components = obter_painel_instalar_tools()
            await inter.edit_original_message(content=None, embed=embed, components=components)
            return

        if custom_id.startswith("estoque_approve_") or custom_id.startswith("estoque_reject_"):
            await self.handle_estoque_approval_buttons(inter)
            return

        module_handlers = {
            "estoque_": self.handle_estoque_buttons,
            "reestock_": self.handle_reestock_buttons
        }
        for prefix, handler in module_handlers.items():
            if custom_id.startswith(prefix):
                await handler(inter)
                return

        if custom_id.startswith("invite_tracker_") or custom_id.startswith("invite_"):
            await self.handle_invite_tracker_buttons(inter)
            return

        # --- KEYS SYSTEM BUTTONS ---
        if custom_id.startswith("keys_"):
            await self.handle_keys_buttons(inter)
            return

        # --- MANAGE MODULES BUTTONS ---
        if custom_id == "manage_modules_revenda":
            from Commands.Admin.Plugins.Vendas import obter_painel_revenda_membros
            embed, components = obter_painel_revenda_membros()
            if not inter.response.is_done():
                await inter.response.edit_message(embed=embed, components=components)
            else:
                await inter.edit_original_message(embed=embed, components=components)
            return
            
        if custom_id == "manage_modules_extras":
            from Commands.Admin.Plugins.Vendas import obter_painel_modulos_extras
            embed, components = obter_painel_modulos_extras()
            if not inter.response.is_done():
                await inter.response.edit_message(embed=embed, components=components)
            else:
                await inter.edit_original_message(embed=embed, components=components)
            return
            
        if custom_id == "manage_modules_voltar":
            from Commands.Admin.Plugins.Vendas import obter_painel_gerenciar_modulos
            embed, components = obter_painel_gerenciar_modulos()
            if not inter.response.is_done():
                await inter.response.edit_message(embed=embed, components=components)
            else:
                await inter.edit_original_message(embed=embed, components=components)
            return
            
        if custom_id == "manage_modules_toggle_revenda":
            from Commands.Admin.Plugins.Vendas import obter_painel_revenda_membros
            config = obter_config_e_garantir_estrutura()
            revenda_cfg = config.setdefault("revenda_membros", {})
            current_status = revenda_cfg.get("enabled", False)
            revenda_cfg["enabled"] = not current_status
            salvar_config(config)
            
            status_text = "ativada" if not current_status else "desativada"
            await inter.response.send_message(
                f"{positivo if not current_status else negativo} Sistema de revenda de membros **{status_text}**!",
                ephemeral=True
            )
            
            embed, components = obter_painel_revenda_membros()
            await inter.message.edit(embed=embed, components=components)
            return

    @commands.Cog.listener("on_modal_submit")
    async def tools_modal_listener(self, inter: disnake.ModalInteraction):
        global obter_config_e_garantir_estrutura, salvar_config
        custom_id = inter.custom_id

        if custom_id == "estoque_pedir_modal":
            config = obter_config_e_garantir_estrutura()

            titulo = (inter.text_values.get("titulo") or "").strip()
            descricao = (inter.text_values.get("descricao") or "").strip() or None
            imagem_url = (inter.text_values.get("imagem") or "").strip() or None
            preco_raw = (inter.text_values.get("preco") or "").strip() or None

            if not titulo:
                return await inter.response.send_message(
                    f"{negativo} O **título** é obrigatório!",
                    ephemeral=True,
                )

            # valida preço se informado (aceita vírgula)
            preco_fmt = None
            if preco_raw:
                try:
                    preco_fmt = f"R$ {float(preco_raw.replace(',', '.')):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                except ValueError:
                    return await inter.response.send_message(
                        f"{negativo} Preço inválido. Ex: `1999.90`",
                        ephemeral=True,
                    )

            await self.handle_novo_pedido_estoque_modal(
                inter=inter,
                config=config,
                titulo=titulo,
                descricao=descricao,
                imagem_url=imagem_url,
                preco_desejado=preco_fmt,
            )
            return

        if custom_id == "invite_set_fake_days_modal":
            config = obter_config_e_garantir_estrutura()
            invites_cfg = config["extensoes"]["tools"].setdefault("invite_tracker_system", {})
            try:
                dias = int(inter.text_values["fake_days"])
                if dias < 1 or dias > 365:
                    return await inter.response.send_message(
                        f"{negativo} O valor deve estar entre 1 e 365 dias!",
                        ephemeral=True,
                    )

                invites_cfg["fake_days"] = dias
                salvar_config(config)

                await inter.response.send_message(
                    f"{positivo} Dias para fake configurado para `{dias} dias`!",
                    ephemeral=True,
                )

                if inter.message:
                    try:
                        embed, components = obter_painel_gerenciar_invite_tracker()
                        await inter.message.edit(embed=embed, components=components)
                    except disnake.NotFound:
                        pass
            except ValueError:
                return await inter.response.send_message(
                    f"{negativo} Por favor, insira um número válido!",
                    ephemeral=True,
                )
            return

        if custom_id == "invite_add_reward_modal":
            config = obter_config_e_garantir_estrutura()
            invites_cfg = config["extensoes"]["tools"].setdefault("invite_tracker_system", {})
            invites_cfg.setdefault("rewards", [])

            try:
                invites_needed = int(inter.text_values["invites_needed"])
                role_id = int(inter.text_values["role_id"])

                if invites_needed < 1:
                    return await inter.response.send_message(
                        f"{negativo} A quantidade de convites deve ser maior que 0!",
                        ephemeral=True,
                    )

                role = inter.guild.get_role(role_id) if inter.guild else None
                if not role:
                    return await inter.response.send_message(
                        f"{negativo} Cargo não encontrado! Verifique o ID.",
                        ephemeral=True,
                    )

                invites_cfg["rewards"].append({"invites": invites_needed, "role_id": role_id})
                salvar_config(config)

                await inter.response.send_message(
                    f"{positivo} Recompensa adicionada: `{invites_needed} convites` = {role.mention}",
                    ephemeral=True,
                )

                if inter.message:
                    try:
                        embed, components = obter_painel_recompensas(invites_cfg)
                        await inter.message.edit(embed=embed, components=components)
                    except disnake.NotFound:
                        pass
            except ValueError:
                return await inter.response.send_message(
                    f"{negativo} Por favor, insira valores numéricos válidos!",
                    ephemeral=True,
                )
            return

        if custom_id == "invite_search_modal":
            user_query = inter.text_values.get("user_query", "")
            user_id = None

            if user_query.startswith("<@") and user_query.endswith(">"):
                user_id = user_query.strip("<@!>")
            elif user_query.isdigit():
                user_id = user_query

            if not user_id:
                return await inter.response.send_message(
                    f"{negativo} Formato inválido. Use o ID do usuário ou uma menção.",
                    ephemeral=True,
                )

            try:
                with open("Database/Convites/invites.json", "r", encoding="utf-8") as f:
                    invites_data = json.load(f)

                guild_id = str(inter.guild.id) if inter.guild else "0"
                guild_data = invites_data.get(guild_id, {})
                user_data = guild_data.get(str(user_id))

                if not user_data:
                    return await inter.response.send_message(
                        f"{negativo} Nenhum dado de convite encontrado para <@{user_id}>.",
                        ephemeral=True,
                    )

                member = inter.guild.get_member(int(user_id)) if inter.guild else None
                username = member.display_name if member else f"Usuário {user_id}"

                embed = disnake.Embed(
                    title=f"{users} Estatísticas de Convites - {username}",
                    color=0x3498DB,
                )

                total = user_data.get("total", 0)
                valid = user_data.get("valid", 0)
                left = user_data.get("left", 0)
                fake = user_data.get("fake", 0)

                embed.add_field(name=f"{users} Total de Convites", value=f"`{total}`", inline=True)
                embed.add_field(name=f"{positivo} Convites Válidos", value=f"`{valid}`", inline=True)
                embed.add_field(name=f"{negativo} Membros que Saíram", value=f"`{left}`", inline=True)
                embed.add_field(name=f"{warn} Convites Fakes", value=f"`{fake}`", inline=True)

                components = [
                    disnake.ui.ActionRow(
                        disnake.ui.Button(
                            style=disnake.ButtonStyle.secondary,
                            label="Voltar",
                            custom_id="invite_search_back",
                            emoji=safe_emoji(voltar),
                        )
                    )
                ]

                await inter.response.send_message(embed=embed, components=components, ephemeral=True)
            except (FileNotFoundError, json.JSONDecodeError):
                return await inter.response.send_message(
                    f"{negativo} Erro ao carregar os dados de convites.",
                    ephemeral=True,
                )
            return
            
        if custom_id == "manage_modules_config_preco":
            await inter.response.send_modal(
                title=f"{money} Configurar Preço",
                custom_id="manage_modules_preco_modal",
                components=[
                    disnake.ui.TextInput(
                        label="Preço por membro (R$)",
                        custom_id="preco",
                        placeholder="Ex: 5.00",
                        max_length=10,
                        required=True
                    )
                ]
            )
            return
            
        if custom_id == "manage_modules_config_cargo":
            embed = inter.message.embeds[0] if inter.message and inter.message.embeds else None
            components = [
                disnake.ui.RoleSelect(
                    custom_id="manage_modules_select_cargo",
                    placeholder="Selecione o cargo de revenda",
                ),
                disnake.ui.Button(label="Cancelar", emoji=safe_emoji(voltar), style=disnake.ButtonStyle.danger, custom_id="manage_modules_voltar_revenda"),
            ]
            await inter.response.edit_message(embed=embed, components=components)
            return
            
        if custom_id == "manage_modules_config_canal":
            embed = inter.message.embeds[0] if inter.message and inter.message.embeds else None
            components = [
                disnake.ui.ChannelSelect(
                    custom_id="manage_modules_select_canal",
                    channel_types=[disnake.ChannelType.text],
                    placeholder="Selecione o canal de transações",
                ),
                disnake.ui.Button(label="Cancelar", emoji=safe_emoji(voltar), style=disnake.ButtonStyle.danger, custom_id="manage_modules_voltar_revenda"),
            ]
            await inter.response.edit_message(embed=embed, components=components)
            return
            
        if custom_id == "manage_modules_voltar_revenda":
            from Commands.Admin.Plugins.Vendas import obter_painel_revenda_membros
            embed, components = obter_painel_revenda_membros()
            await inter.response.edit_message(embed=embed, components=components)
            return
            
        if custom_id.startswith("manage_modules_toggle_"):
            from Commands.Admin.Plugins.Vendas import obter_painel_modulos_extras
            module_key = custom_id.replace("manage_modules_toggle_", "")
            config = obter_config_e_garantir_estrutura()
            modulos_cfg = config.setdefault("modulos_extras", {})
            modulo_cfg = modulos_cfg.setdefault(module_key, {})
            
            current_status = modulo_cfg.get("enabled", False)
            modulo_cfg["enabled"] = not current_status
            salvar_config(config)
            
            status_text = "ativado" if not current_status else "desativado"
            await inter.response.send_message(
                f"{positivo if not current_status else negativo} Módulo **{module_key}** {status_text}!",
                ephemeral=True
            )
            
            embed, components = obter_painel_modulos_extras()
            await inter.message.edit(embed=embed, components=components)
            return

    async def handle_estoque_buttons(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id
        config = obter_config_e_garantir_estrutura()
        action_map = {"estoque_gerenciar_aparencia": obter_painel_configurar_aparencia_estoque, "estoque_voltar_para_gerenciar": obter_painel_gerenciar_estoque, "estoque_cancelar_selecao": obter_painel_gerenciar_estoque}
        if custom_id in action_map:
            embed, components = action_map[custom_id](); await inter.response.edit_message(embed=embed, components=components)
        elif custom_id == "estoque_editar_content": await inter.response.send_modal(ModalEditarContent("estoque_system"))
        elif custom_id == "estoque_limpar_content":
            config["extensoes"]["tools"]["estoque_system"]["config_msg"]["content"] = None; salvar_config(config)
            embed, components = obter_painel_configurar_aparencia_estoque(); await inter.response.edit_message(embed=None, components=components)
        elif custom_id == "estoque_editar_embed": await inter.response.send_modal(ModalEditarEmbed("estoque_system"))
        elif custom_id == "estoque_limpar_embed":
            config["extensoes"]["tools"]["estoque_system"]["config_msg"]["embed"] = {}; salvar_config(config)
            embed, components = obter_painel_configurar_aparencia_estoque(); await inter.response.edit_message(embed=None, components=components)
        elif custom_id == "estoque_configurar_botao": await inter.response.send_modal(ModalConfigBotaoEstoque())
        elif custom_id == "estoque_preview":
            content, embed, components = gerar_painel_estoque(preview_mode=True)
            if not content and not embed: return await inter.response.send_message(f"{negativo} Nada para pré-visualizar.", ephemeral=True)
            kwargs = {"content": content, "components": components, "ephemeral": True}; 
            if embed: kwargs["embed"] = embed
            await inter.response.send_message(**kwargs)
        elif custom_id == "estoque_enviar":
            view = disnake.ui.View().add_item(disnake.ui.ChannelSelect(custom_id="select_canal_enviar_estoque", placeholder="Selecione o canal para envio"))
            await inter.response.send_message("Onde devo enviar o painel?", view=view, ephemeral=True)
        elif custom_id == "estoque_gerenciar_logs":
            embed = inter.message.embeds[0]; embed.description = "Selecione o canal de logs."
            components = [disnake.ui.ChannelSelect(custom_id="select_canal_logs_estoque", channel_types=[disnake.ChannelType.text], placeholder="Selecione o canal"), disnake.ui.Button(label="Cancelar", emoji=safe_emoji(voltar), style=disnake.ButtonStyle.danger, custom_id="estoque_cancelar_selecao")]
            await inter.response.edit_message(embed=None, components=components)
        elif custom_id == "estoque_apagar_modulo":
            config["extensoes"]["tools"]["estoque_system"]["instalado"] = False
            config["extensoes"]["tools"]["estoque_system"]["idCanalLogs"] = None
            if "estoque_system" in config["extensoes"]["tools"]["modulos_instalados"]: config["extensoes"]["tools"]["modulos_instalados"].remove("estoque_system")
            salvar_config(config)
            embed, components = obter_painel_gerenciar_tools()
            await inter.response.edit_message(embed=None, components=components)
        elif custom_id == "estoque_pedir_btn":
            await inter.response.send_modal(ModalPedirEstoque())
            return

    async def handle_novo_pedido_estoque(self, inter: disnake.MessageInteraction, config):
        """Handle new stock request - sends log with approve/reject buttons"""
        from Functions.VerificarPerms import verificar_permissao
        
        # Get the logs channel
        canal_logs_id = config["extensoes"]["tools"]["estoque_system"].get("idCanalLogs")
        if not canal_logs_id:
            return await inter.response.send_message(
                f"{negativo} Sistema de logs não configurado! Contate um administrador.",
                ephemeral=True
            )
        
        canal_logs = inter.guild.get_channel(int(canal_logs_id))
        if not canal_logs:
            return await inter.response.send_message(
                f"{negativo} Canal de logs não encontrado! Contate um administrador.",
                ephemeral=True
            )
        
        # Defer the response
        await inter.response.defer(ephemeral=True)
        
        # Create the log embed with custom emojis
        embed = disnake.Embed(
            title=f"{caixa} Novo Pedido de Estoque",
            description=f"Um novo pedido de estoque foi solicitado.",
            color=0x3498db,
            timestamp=datetime.now()
        )
        
        # Add requester info with custom emojis
        embed.add_field(
            name=f"{users} Solicitante",
            value=f"{inter.user.mention} (`{inter.user.id}`)",
            inline=False
        )
        
        # Add server info
        embed.add_field(
            name=f"{link} Servidor",
            value=f"{inter.guild.name} (`{inter.guild.id}`)",
            inline=False
        )
        
        # Add status field
        embed.add_field(
            name=f"{clock} Status",
            value=f"{warn} Pendente de aprovação",
            inline=False
        )
        
        # Create approve/reject buttons with custom emojis
        components = [
            disnake.ui.ActionRow(
                disnake.ui.Button(
                    label="Aprovar",
                    emoji=safe_emoji(positivo),
                    custom_id=f"estoque_approve_{inter.user.id}_{int(datetime.now().timestamp())}",
                    style=disnake.ButtonStyle.success
                ),
                disnake.ui.Button(
                    label="Reprovar",
                    emoji=safe_emoji(negativo),
                    custom_id=f"estoque_reject_{inter.user.id}_{int(datetime.now().timestamp())}",
                    style=disnake.ButtonStyle.danger
                )
            )
        ]
        
        # Send the log message
        try:
            log_message = await canal_logs.send(embed=embed, components=components)
            
            # Confirm to the user
            await inter.followup.send(
                f"{positivo} Seu pedido de estoque foi enviado para análise! Aguarde a aprovação.",
                ephemeral=True
            )
        except Exception as e:
            print(f"[Estoque] Erro ao enviar log: {e}")
            await inter.followup.send(
                f"{negativo} Erro ao processar seu pedido. Tente novamente mais tarde.",
                ephemeral=True
            )

    async def handle_estoque_approval_buttons(self, inter: disnake.MessageInteraction):
        """Handle approve/reject buttons for stock requests"""
        from Functions.VerificarPerms import verificar_permissao
        
        # Check if user has admin permissions
        if not verificar_permissao(inter.user.id):
            return await inter.response.send_message(
                f"{negativo} Apenas administradores com permissão podem aprovar/reprovar pedidos!",
                ephemeral=True
            )
        
        custom_id = inter.component.custom_id
        is_approve = custom_id.startswith("estoque_approve_")
        
        # Extract user_id from custom_id: estoque_approve_USERID_TIMESTAMP
        parts = custom_id.split("_")
        if len(parts) >= 3:
            requester_id = int(parts[2])
        else:
            return await inter.response.send_message(
                f"{negativo} Erro ao processar o pedido. ID inválido.",
                ephemeral=True
            )
        
        # Defer response
        await inter.response.defer(ephemeral=True)
        
        try:
            # Get the original embed
            original_embed = inter.message.embeds[0] if inter.message.embeds else None
            if not original_embed:
                return await inter.followup.send(
                    f"{negativo} Erro ao atualizar a mensagem de log.",
                    ephemeral=True
                )
            
            # Create updated embed
            new_embed = disnake.Embed(
                title=f"{check} Pedido de Estoque - {'Aprovado' if is_approve else 'Reprovado'}",
                description=original_embed.description,
                color=0x2ecc71 if is_approve else 0xe74c3c,
                timestamp=datetime.now()
            )
            
            # Copy fields from original embed
            for field in original_embed.fields:
                if field.name == f"{clock} Status":
                    # Update status field
                    new_embed.add_field(
                        name=field.name,
                        value=f"{'{positivo} Aprovado' if is_approve else '{negativo} Reprovado'}",
                        inline=field.inline
                    )
                else:
                    new_embed.add_field(name=field.name, value=field.value, inline=field.inline)
            
            # Add approver to footer
            new_embed.set_footer(
                text=f"{'Aprovado' if is_approve else 'Reprovado'} por {inter.user.display_name}",
                icon_url=inter.user.display_avatar.url if inter.user.display_avatar else None
            )
            
            # Disable both buttons (remove components)
            await inter.message.edit(embed=new_embed, components=[])
            
            # Send confirmation to admin
            await inter.followup.send(
                f"{positivo} Pedido {'aprovado' if is_approve else 'reprovado'} com sucesso!",
                ephemeral=True
            )
            
            # Send DM to requester
            try:
                requester = await self.bot.fetch_user(requester_id)
                if requester:
                    dm_message = f"""
{positivo if is_approve else negativo} **Pedido de Estoque {'Aprovado' if is_approve else 'Reprovado'}**

Olá! Seu pedido de estoque foi {'aprovado' if is_approve else 'reprovado'} pela administração.

**Detalhes:**
• Status: {'Aprovado - Em breve o produto estará disponível em nossa loja!' if is_approve else 'Reprovado - Infelizmente nossa loja não tem condições de ter esse produto no momento.'}
• {'Aprovado' if is_approve else 'Reprovado'} por: {inter.user.mention}
• Data: <t:{int(datetime.now().timestamp())}:f>

{'Agradecemos sua paciência! O produto estará disponível em breve.' if is_approve else 'Agradecemos seu interesse. Entre em contato caso tenha dúvidas.'}
                    """
                    await requester.send(dm_message)
            except Exception as e:
                print(f"[Estoque] Erro ao enviar DM para solicitante: {e}")
                
        except Exception as e:
            print(f"[Estoque] Erro no processamento de aprovação: {e}")
            await inter.followup.send(
                f"{negativo} Erro ao processar o pedido. Tente novamente.",
                ephemeral=True
            )

    async def handle_reestock_buttons(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id
        config = obter_config_e_garantir_estrutura()
        reestock_cfg = config["extensoes"]["tools"].setdefault("reestock_system", {})
        reestock_cfg.setdefault("instalado", True)
        reestock_cfg.setdefault("enabled", False)
        reestock_cfg.setdefault("idCanalLogs", None)
        reestock_cfg.setdefault("mensagens", {})
        reestock_cfg.setdefault("cargos_notificacao", [])

        if custom_id == "reestock_toggle":
            # Alterna o status
            new_status = not bool(reestock_cfg.get("enabled", False))
            reestock_cfg["enabled"] = new_status
            salvar_config(config)
            
            # Feedback visual via embed atualizado
            embed, components = obter_painel_gerenciar_reestock()
            try:
                await inter.response.edit_message(embed=embed, components=components)
            except disnake.NotFound:
                # Mensagem foi deletada, envia ephemeral como fallback
                status_text = "ativado" if new_status else "desativado"
                await inter.response.send_message(
                    f"{positivo if new_status else negativo} Sistema de reestock **{status_text}**!",
                    ephemeral=True
                )
            return

        elif custom_id == "reestock_config_logs":
            # Mostra o seletor de canais para logs
            embed = inter.message.embeds[0] if inter.message and inter.message.embeds else None
            components = [
                disnake.ui.ChannelSelect(
                    custom_id="reestock_select_logs",
                    channel_types=[disnake.ChannelType.text],
                    placeholder="Selecione o canal de logs",
                ),
                disnake.ui.Button(
                    label="Cancelar", 
                    emoji=safe_emoji(voltar), 
                    style=disnake.ButtonStyle.danger, 
                    custom_id="reestock_cancelar_selecao"
                ),
            ]
            return await inter.response.edit_message(embed=embed, components=components)

        elif custom_id == "reestock_gerenciar_cargos":
            # Mostra o seletor de cargos para notificação
            guild = inter.guild
            current_roles = reestock_cfg.get("cargos_notificacao", [])
            
            # Cria um menu de seleção de cargos
            options = [
                disnake.SelectOption(
                    label=role.name,
                    value=str(role.id),
                    default=role.id in current_roles
                )
                for role in sorted(guild.roles, key=lambda r: r.position, reverse=True)
                if not role.is_bot_managed() and role != guild.default_role
            ]
            
            if not options:
                return await inter.response.send_message(
                    f"{negativo} Não há cargos disponíveis para seleção.",
                    ephemeral=True
                )
            
            select = disnake.ui.Select(
                custom_id="reestock_select_cargos",
                placeholder="Selecione os cargos para notificação",
                options=options[:25],  # Limite do Discord
                min_values=0,
                max_values=min(25, len(options)),
            )
            
            view = disnake.ui.View()
            view.add_item(select)
            view.add_item(disnake.ui.Button(
                label="Cancelar",
                emoji=safe_emoji(voltar),
                style=disnake.ButtonStyle.danger,
                custom_id="reestock_cancelar_selecao"
            ))
            
            await inter.response.edit_message(embed=inter.message.embeds[0], view=view)
            return

        elif custom_id == "reestock_gerenciar_mensagens":
            # Mostra o painel de gerenciamento de mensagens
            embed = disnake.Embed(
                title=f"{canalText} Gerenciar Mensagens de Reestock",
                description="Configure as mensagens que serão enviadas quando um produto voltar ao estoque.",
                color=0x2b2d31
            )
            
            # Adiciona as mensagens atuais
            mensagens = reestock_cfg.get("mensagens", {})
            if mensagens:
                for chave, texto in mensagens.items():
                    embed.add_field(
                        name=f"{fields} {chave.capitalize()}",
                        value=f"```{texto[:100]}{'...' if len(texto) > 100 else ''}```",
                        inline=False
                    )
            else:
                embed.add_field(
                    name=f"{warn} Nenhuma mensagem configurada",
                    value="Use os botões abaixo para adicionar mensagens.",
                    inline=False
                )
            
            # Botões de ação
            components = [
                disnake.ui.Button(
                    label="Adicionar Mensagem",
                    emoji=safe_emoji(mais2),
                    style=disnake.ButtonStyle.success,
                    custom_id="reestock_adicionar_mensagem"
                ),
                disnake.ui.Button(
                    label="Editar Mensagem",
                    emoji=safe_emoji(editar),
                    style=disnake.ButtonStyle.primary,
                    custom_id="reestock_editar_mensagem",
                    disabled=not mensagens
                ),
                disnake.ui.Button(
                    label="Remover Mensagem",
                    emoji=safe_emoji(apagar),
                    style=disnake.ButtonStyle.danger,
                    custom_id="reestock_remover_mensagem",
                    disabled=not mensagens
                ),
                disnake.ui.Button(
                    label="Voltar",
                    emoji=safe_emoji(voltar),
                    style=disnake.ButtonStyle.grey,
                    custom_id="reestock_voltar_geral"
                )
            ]
            
            await inter.response.edit_message(embed=embed, components=components)
            return

        elif custom_id == "reestock_adicionar_mensagem":
            # Abre o modal para adicionar nova mensagem
            await inter.response.send_modal(ModalEditarMensagemReestock())
            return
            
        elif custom_id == "reestock_editar_mensagem":
            # Mostra seleção de mensagens para editar
            mensagens = reestock_cfg.get("mensagens", {})
            if not mensagens:
                return await inter.response.send_message(
                    f"{negativo} Não há mensagens para editar!",
                    ephemeral=True
                )
            
            # Cria um menu de seleção de mensagens
            options = [
                disnake.SelectOption(
                    label=chave.replace("_", " ").title(),
                    value=chave,
                    description=texto[:50] if len(texto) > 50 else texto
                )
                for chave, texto in mensagens.items()
            ]
            
            select = disnake.ui.Select(
                custom_id="reestock_select_editar_mensagem",
                placeholder="Selecione a mensagem para editar",
                options=options[:25]
            )
            
            view = disnake.ui.View()
            view.add_item(select)
            view.add_item(disnake.ui.Button(
                label="Cancelar",
                emoji=safe_emoji(voltar),
                style=disnake.ButtonStyle.danger,
                custom_id="reestock_cancelar_selecao"
            ))
            
            await inter.response.edit_message(
                embed=inter.message.embeds[0] if inter.message.embeds else None,
                view=view
            )
            return

        elif custom_id == "reestock_remover_mensagem":
            # Mostra seleção de mensagens para remover
            mensagens = reestock_cfg.get("mensagens", {})
            if not mensagens:
                return await inter.response.send_message(
                    f"{negativo} Não há mensagens para remover!",
                    ephemeral=True
                )
            
            # Cria um menu de seleção de mensagens
            options = [
                disnake.SelectOption(
                    label=chave.replace("_", " ").title(),
                    value=chave,
                    description=texto[:50] if len(texto) > 50 else texto
                )
                for chave, texto in mensagens.items()
            ]
            
            select = disnake.ui.Select(
                custom_id="reestock_select_remover_mensagem",
                placeholder="Selecione a mensagem para remover",
                options=options[:25]
            )
            
            view = disnake.ui.View()
            view.add_item(select)
            view.add_item(disnake.ui.Button(
                label="Cancelar",
                emoji=safe_emoji(voltar),
                style=disnake.ButtonStyle.danger,
                custom_id="reestock_cancelar_selecao"
            ))
            
            await inter.response.edit_message(
                embed=inter.message.embeds[0] if inter.message.embeds else None,
                view=view
            )
            return

        elif custom_id == "reestock_testar_notificacao":
            # Envia uma notificação de teste real
            canal_logs_id = reestock_cfg.get("idCanalLogs")
            if not canal_logs_id:
                return await inter.response.send_message(
                    f"{negativo} Configure um canal de aviso primeiro!",
                    ephemeral=True
                )
            
            canal_logs = inter.guild.get_channel(int(canal_logs_id))
            if not canal_logs:
                return await inter.response.send_message(
                    f"{negativo} Canal de aviso não encontrado! Verifique se o canal ainda existe.",
                    ephemeral=True
                )
            
            # Obtém mensagens configuradas
            mensagens = reestock_cfg.get("mensagens", {})
            if not mensagens:
                return await inter.response.send_message(
                    f"{negativo} Configure pelo menos uma mensagem primeiro!",
                    ephemeral=True
                )
            
            # Cria embed de teste
            embed_teste = disnake.Embed(
                title=f"{caixa} RESTOCK! O produto Produto Exemplo acabou de receber novos itens!",
                description="Esta é uma notificação de **TESTE** para verificar se o sistema está funcionando corretamente.",
                color=0x2ecc71,
                timestamp=datetime.now()
            )
            
            # Adiciona campos informativos
            embed_teste.add_field(
                name=f"{fields} Campo", 
                value="`Variação Teste`", 
                inline=True
            )
            embed_teste.add_field(
                name=f"{mais2} Adicionados", 
                value="`50x`", 
                inline=True
            )
            embed_teste.add_field(
                name=f"{check} Estoque total", 
                value="`150x`", 
                inline=True
            )
            embed_teste.add_field(
                name=f"{clock} Data", 
                value=f"{datetime.now().strftime('%d de %B de %Y às %H:%M')}",
                inline=False
            )
            
            # Menciona os cargos configurados
            cargos_notificacao = reestock_cfg.get("cargos_notificacao", [])
            mencoes = " ".join([f"<@&{cargo_id}>" for cargo_id in cargos_notificacao]) if cargos_notificacao else ""
            
            try:
                await canal_logs.send(
                    content=mencoes if mencoes else None,
                    embed=embed_teste
                )
                
                # Incrementa contador de notificações
                reestock_cfg["notificacoes_count"] = reestock_cfg.get("notificacoes_count", 0) + 1
                salvar_config(config)
                
                await inter.response.send_message(
                    f"{positivo} Notificação de teste enviada com sucesso para {canal_logs.mention}!",
                    ephemeral=True
                )
            except Exception as e:
                await inter.response.send_message(
                    f"{negativo} Erro ao enviar notificação de teste: {str(e)}",
                    ephemeral=True
                )

        elif custom_id == "reestock_resetar_contador":
            # Reseta o contador de notificações
            reestock_cfg["notificacoes_count"] = 0
            salvar_config(config)
            
            await inter.response.send_message(
                f"{positivo} Contador de notificações resetado com sucesso!",
                ephemeral=True
            )
            
            # Atualiza o painel
            embed, components = obter_painel_gerenciar_reestock()
            try:
                await inter.message.edit(embed=embed, components=components)
            except disnake.NotFound:
                pass

        elif custom_id == "reestock_ajuda":
            # Mostra a ajuda do sistema
            embed = disnake.Embed(
                title=f"{duvida} Ajuda do Sistema de Reestock",
                description=(
                    "**Como usar o Sistema de Reestock:**\n"
                    "1. **Ative** o sistema no painel principal\n"
                    "2. Configure o **canal de aviso** para receber notificações\n"
                    "3. Configure os **cargos** que devem ser notificados\n"
                    "4. Personalize as **mensagens** de notificação\n\n"
                    "**Recursos disponíveis:**\n"
                    "• Notificações automáticas quando produtos voltam ao estoque\n"
                    "• Menções a cargos específicos\n"
                    "• Mensagens personalizáveis\n"
                    "• Contador de notificações enviadas"
                ),
                color=0x3498db
            )
            
            await inter.response.send_message(embed=embed, ephemeral=True)

        elif custom_id == "reestock_apagar_modulo":
            # Remove o módulo
            config["extensoes"]["tools"]["reestock_system"]["instalado"] = False
            config["extensoes"]["tools"]["reestock_system"]["enabled"] = False
            config["extensoes"]["tools"]["reestock_system"]["idCanalLogs"] = None
            
            if "reestock_system" in config["extensoes"]["tools"]["modulos_instalados"]:
                config["extensoes"]["tools"]["modulos_instalados"].remove("reestock_system")
                
            salvar_config(config)
            
            # Volta para o painel principal
            embed, components = obter_painel_gerenciar_tools()
            return await inter.response.edit_message(embed=embed, components=components)
            
        elif custom_id == "reestock_voltar" or custom_id == "reestock_voltar_geral" or custom_id == "reestock_cancelar_selecao":
            # Volta para o painel principal de Tools (painel de seleção de módulos)
            embed, components = obter_painel_gerenciar_tools()
            await inter.response.edit_message(embed=embed, components=components)

    async def handle_keys_buttons(self, inter: disnake.MessageInteraction):
        """Handle buttons for keys system"""
        custom_id = inter.component.custom_id
        config = obter_config_e_garantir_estrutura()
        keys_cfg = config["extensoes"]["tools"].setdefault("keys_system", {})
        keys_cfg.setdefault("instalado", True)
        keys_cfg.setdefault("enabled", False)
        keys_cfg.setdefault("canal_resgate_id", None)
        keys_cfg.setdefault("canal_logs_id", None)
        keys_cfg.setdefault("blacklist", [])

        if custom_id == "keys_toggle":
            # Alterna o status
            new_status = not bool(keys_cfg.get("enabled", False))
            keys_cfg["enabled"] = new_status
            salvar_config(config)
            
            # Feedback visual via embed atualizado
            embed, components = obter_painel_gerenciar_keys()
            try:
                await inter.response.edit_message(embed=embed, components=components)
            except disnake.NotFound:
                # Mensagem foi deletada, envia ephemeral como fallback
                status_text = "ativado" if new_status else "desativado"
                await inter.response.send_message(
                    f"{positivo if new_status else negativo} Sistema de keys **{status_text}**!",
                    ephemeral=True
                )
            return

        elif custom_id == "keys_configurar":
            # Mostra painel de configuração do sistema de keys
            embed = disnake.Embed(
                title=f"{config2} Configurar Sistema de Keys",
                description="Configure os canais e a aparência do painel de resgate.",
                color=0x3498db
            )
            
            canal_resgate = keys_cfg.get("canal_resgate_id")
            canal_logs = keys_cfg.get("canal_logs_id")
            painel_cfg = keys_cfg.get("painel_resgate", {})
            
            embed.add_field(
                name=f"{canalText} Canal de Resgate",
                value=f"<#{canal_resgate}>" if canal_resgate else f"{negativo} Não configurado",
                inline=True
            )
            embed.add_field(
                name=f"{logs} Canal de Logs",
                value=f"<#{canal_logs}>" if canal_logs else f"{negativo} Não configurado",
                inline=True
            )
            embed.add_field(
                name=f"{embedE} Título do Painel",
                value=f"`{painel_cfg.get('titulo', 'Sistema de Ativação de Keys')}`",
                inline=False
            )
            
            components = [
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        label="Canal de Resgate",
                        emoji=safe_emoji(canalText),
                        style=disnake.ButtonStyle.primary,
                        custom_id="keys_config_canal_resgate"
                    ),
                    disnake.ui.Button(
                        label="Canal de Logs",
                        emoji=safe_emoji(logs),
                        style=disnake.ButtonStyle.primary,
                        custom_id="keys_config_canal_logs"
                    ),
                    disnake.ui.Button(
                        label="Personalizar Painel",
                        emoji=safe_emoji(embedE),
                        style=disnake.ButtonStyle.primary,
                        custom_id="keys_config_personalizar"
                    )
                ),
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        label="Voltar",
                        emoji=safe_emoji(voltar),
                        style=disnake.ButtonStyle.grey,
                        custom_id="keys_voltar_gerenciar"
                    )
                )
            ]
            return await inter.response.edit_message(embed=embed, components=components)

        elif custom_id == "keys_gerenciar":
            # Mostra painel de gerenciamento de keys
            embed = disnake.Embed(
                title=f"{cadeado} Gerenciar Keys",
                description="Gerencie as keys do sistema.",
                color=0x2b2d31
            )
            
            # Conta as keys existentes
            try:
                import os, json
                keys_file = "Database/Vendas/keys.json"
                if os.path.exists(keys_file):
                    with open(keys_file, "r", encoding="utf-8") as f:
                        keys_data = json.load(f)
                    total_keys = len(keys_data.get("keys", []))
                    usadas = len([k for k in keys_data.get("keys", []) if k.get("usada")])
                    disponiveis = total_keys - usadas
                else:
                    total_keys = 0
                    usadas = 0
                    disponiveis = 0
            except:
                total_keys = 0
                usadas = 0
                disponiveis = 0
            
            embed.add_field(name=f"{mais2} Total de Keys", value=f"`{total_keys}`", inline=True)
            embed.add_field(name=f"{positivo} Disponíveis", value=f"`{disponiveis}`", inline=True)
            embed.add_field(name=f"{negativo} Usadas", value=f"`{usadas}`", inline=True)
            
            components = [
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        label="Criar Key",
                        emoji=safe_emoji(mais2),
                        style=disnake.ButtonStyle.success,
                        custom_id="keys_criar"
                    ),
                    disnake.ui.Button(
                        label="Listar Keys",
                        emoji=safe_emoji(fields),
                        style=disnake.ButtonStyle.primary,
                        custom_id="keys_listar"
                    ),
                    disnake.ui.Button(
                        label="Excluir Key",
                        emoji=safe_emoji(apagar),
                        style=disnake.ButtonStyle.danger,
                        custom_id="keys_excluir"
                    )
                ),
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        label="Blacklist",
                        emoji=safe_emoji(negativo),
                        style=disnake.ButtonStyle.secondary,
                        custom_id="keys_blacklist"
                    ),
                    disnake.ui.Button(
                        label="Voltar",
                        emoji=safe_emoji(voltar),
                        style=disnake.ButtonStyle.grey,
                        custom_id="keys_voltar_gerenciar"
                    )
                )
            ]
            return await inter.response.edit_message(embed=embed, components=components)

        elif custom_id == "keys_apagar_modulo":
            # Remove o módulo
            config["extensoes"]["tools"]["keys_system"]["instalado"] = False
            config["extensoes"]["tools"]["keys_system"]["enabled"] = False
            config["extensoes"]["tools"]["keys_system"]["canal_resgate_id"] = None
            config["extensoes"]["tools"]["keys_system"]["canal_logs_id"] = None
            
            if "keys_system" in config["extensoes"]["tools"]["modulos_instalados"]:
                config["extensoes"]["tools"]["modulos_instalados"].remove("keys_system")
                
            salvar_config(config)
            
            # Volta para o painel principal
            embed, components = obter_painel_gerenciar_tools()
            return await inter.response.edit_message(embed=embed, components=components)

        elif custom_id == "keys_enviar_painel":
            # Envia o painel de resgate no canal configurado
            canal_resgate_id = keys_cfg.get("canal_resgate_id")
            if not canal_resgate_id:
                return await inter.response.send_message(
                    f"{negativo} Canal de resgate não configurado! Configure nas opções do módulo.",
                    ephemeral=True
                )
            
            canal = inter.guild.get_channel(int(canal_resgate_id))
            if not canal:
                return await inter.response.send_message(
                    f"{negativo} Canal de resgate não encontrado! Verifique se o canal ainda existe.",
                    ephemeral=True
                )
            
            # Cria o embed do painel de resgate
            painel_cfg = keys_cfg.get("painel_resgate", {})
            embed = disnake.Embed(
                title=painel_cfg.get("titulo", "Sistema de Ativação de Keys"),
                description=painel_cfg.get("descricao", "Clique no botão abaixo para resgatar sua key."),
                color=int(painel_cfg.get("cor_embed", 0x2ecc71))
            )
            
            # Adiciona imagem se configurada
            imagem_url = painel_cfg.get("imagem_url")
            if imagem_url:
                embed.set_image(url=imagem_url)
            
            # Cria o botão de resgate
            components = [
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        label=painel_cfg.get("texto_botao", "Resgatar Key"),
                        emoji=painel_cfg.get("emoji_botao", "🎁"),
                        style=disnake.ButtonStyle.success,
                        custom_id="keys_resgatar_botao"
                    )
                )
            ]
            
            try:
                await canal.send(embed=embed, components=components)
                await inter.response.send_message(
                    f"{positivo} Painel de resgate enviado com sucesso em {canal.mention}!",
                    ephemeral=True
                )
            except Exception as e:
                await inter.response.send_message(
                    f"{negativo} Erro ao enviar painel: {str(e)[:100]}",
                    ephemeral=True
                )
            return

        elif custom_id == "keys_cancelar_selecao" or custom_id == "keys_voltar_gerenciar" or custom_id == "VoltarGerenciar_tools":
            # Volta para o painel de gerenciamento de keys
            embed, components = obter_painel_gerenciar_keys()
            await inter.response.edit_message(embed=embed, components=components)
            return

        # --- HANDLERS DE CONFIGURAÇÃO ---
        elif custom_id == "keys_config_canal_resgate":
            embed = inter.message.embeds[0] if inter.message and inter.message.embeds else None
            components = [
                disnake.ui.ChannelSelect(
                    custom_id="keys_select_canal_resgate",
                    channel_types=[disnake.ChannelType.text],
                    placeholder="Selecione o canal de resgate",
                ),
                disnake.ui.Button(
                    label="Cancelar", 
                    emoji=safe_emoji(voltar), 
                    style=disnake.ButtonStyle.danger, 
                    custom_id="keys_voltar_config"
                ),
            ]
            return await inter.response.edit_message(embed=embed, components=components)

        elif custom_id == "keys_config_canal_logs":
            embed = inter.message.embeds[0] if inter.message and inter.message.embeds else None
            components = [
                disnake.ui.ChannelSelect(
                    custom_id="keys_select_canal_logs",
                    channel_types=[disnake.ChannelType.text],
                    placeholder="Selecione o canal de logs",
                ),
                disnake.ui.Button(
                    label="Cancelar", 
                    emoji=safe_emoji(voltar), 
                    style=disnake.ButtonStyle.danger, 
                    custom_id="keys_voltar_config"
                ),
            ]
            return await inter.response.edit_message(embed=embed, components=components)

        elif custom_id == "keys_voltar_config":
            # Volta para o painel de configuração
            embed = disnake.Embed(
                title=f"{config2} Configurar Sistema de Keys",
                description="Configure os canais e a aparência do painel de resgate.",
                color=0x3498db
            )
            
            canal_resgate = keys_cfg.get("canal_resgate_id")
            canal_logs = keys_cfg.get("canal_logs_id")
            painel_cfg = keys_cfg.get("painel_resgate", {})
            
            embed.add_field(
                name=f"{canalText} Canal de Resgate",
                value=f"<#{canal_resgate}>" if canal_resgate else f"{negativo} Não configurado",
                inline=True
            )
            embed.add_field(
                name=f"{logs} Canal de Logs",
                value=f"<#{canal_logs}>" if canal_logs else f"{negativo} Não configurado",
                inline=True
            )
            embed.add_field(
                name=f"{embedE} Título do Painel",
                value=f"`{painel_cfg.get('titulo', 'Sistema de Ativação de Keys')}`",
                inline=False
            )
            
            components = [
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        label="Canal de Resgate",
                        emoji=safe_emoji(canalText),
                        style=disnake.ButtonStyle.primary,
                        custom_id="keys_config_canal_resgate"
                    ),
                    disnake.ui.Button(
                        label="Canal de Logs",
                        emoji=safe_emoji(logs),
                        style=disnake.ButtonStyle.primary,
                        custom_id="keys_config_canal_logs"
                    ),
                    disnake.ui.Button(
                        label="Personalizar Painel",
                        emoji=safe_emoji(embedE),
                        style=disnake.ButtonStyle.primary,
                        custom_id="keys_config_personalizar"
                    )
                ),
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        label="Voltar",
                        emoji=safe_emoji(voltar),
                        style=disnake.ButtonStyle.grey,
                        custom_id="keys_voltar_gerenciar"
                    )
                )
            ]
            return await inter.response.edit_message(embed=embed, components=components)

        elif custom_id == "keys_config_personalizar":
            # Abre modal para personalizar o painel
            await inter.response.send_modal(
                title=f"{embedE} Personalizar Painel de Resgate",
                custom_id="keys_modal_personalizar",
                components=[
                    disnake.ui.TextInput(
                        label="Título do Painel",
                        custom_id="painel_titulo",
                        placeholder="Ex: Sistema de Ativação de Keys",
                        value=keys_cfg.get("painel_resgate", {}).get("titulo", "Sistema de Ativação de Keys"),
                        max_length=100,
                        required=True
                    ),
                    disnake.ui.TextInput(
                        label="Descrição",
                        custom_id="painel_descricao",
                        placeholder="Ex: Clique no botão abaixo para resgatar sua key.",
                        value=keys_cfg.get("painel_resgate", {}).get("descricao", "Clique no botão abaixo para resgatar sua key."),
                        max_length=500,
                        required=False
                    ),
                    disnake.ui.TextInput(
                        label="Cor do Embed (hex)",
                        custom_id="painel_cor",
                        placeholder="Ex: #2ecc71",
                        value=hex(keys_cfg.get("painel_resgate", {}).get("cor_embed", 0x2ecc71)).replace("0x", "#"),
                        max_length=7,
                        required=False
                    ),
                    disnake.ui.TextInput(
                        label="Texto do Botão",
                        custom_id="painel_botao_texto",
                        placeholder="Ex: Resgatar Key",
                        value=keys_cfg.get("painel_resgate", {}).get("texto_botao", "Resgatar Key"),
                        max_length=50,
                        required=False
                    )
                ]
            )
            return

    async def handle_invite_tracker_buttons(self, inter: disnake.MessageInteraction):
        global obter_config_e_garantir_estrutura, salvar_config
        custom_id = inter.component.custom_id
        config = obter_config_e_garantir_estrutura()
        invites_cfg = config["extensoes"]["tools"].setdefault("invite_tracker_system", {})
        invites_cfg.setdefault("instalado", True)
        invites_cfg.setdefault("enabled", False)
        invites_cfg.setdefault("idCanalLogs", None)
        invites_cfg.setdefault("fake_days", 7)
        invites_cfg.setdefault("rewards", [])

        if custom_id == "invite_tracker_toggle":
            # Alterna o status
            new_status = not bool(invites_cfg.get("enabled", False))
            invites_cfg["enabled"] = new_status
            salvar_config(config)
            
            # Feedback visual via embed atualizado
            embed, components = obter_painel_gerenciar_invite_tracker()
            try:
                await inter.response.edit_message(embed=embed, components=components)
            except disnake.NotFound:
                # Mensagem foi deletada, envia ephemeral como fallback
                status_text = "ativado" if new_status else "desativado"
                await inter.response.send_message(
                    f"{positivo if new_status else negativo} Sistema de convites **{status_text}**!",
                    ephemeral=True
                )
            
            # Carrega/descarrega o cog conforme necessário
            try:
                # Primeiro tenta descarregar se já estiver carregado
                try:
                    self.bot.unload_extension("Commands.Admin.Plugins.InviteTracker")
                except:
                    pass
                    
                # Se estiver ativando, carrega o cog novamente
                if new_status:
                    self.bot.load_extension("Commands.Admin.Plugins.InviteTracker")
                    
            except Exception as e:
                print(f"Erro ao {'ativar' if new_status else 'desativar'} InviteTracker: {e}")
            return

        if custom_id == "invite_tracker_config_logs":
            embed = inter.message.embeds[0] if inter.message and inter.message.embeds else None
            components = [
                disnake.ui.ChannelSelect(
                    custom_id="invite_tracker_select_logs",
                    channel_types=[disnake.ChannelType.text],
                    placeholder="Selecione o canal de logs",
                ),
                disnake.ui.Button(label="Cancelar", emoji=safe_emoji(voltar), style=disnake.ButtonStyle.danger, custom_id="invite_tracker_cancel"),
            ]
            return await inter.response.edit_message(embed=embed, components=components)

        if custom_id == "invite_tracker_apagar_modulo":
            config["extensoes"]["tools"]["invite_tracker_system"]["instalado"] = False
            config["extensoes"]["tools"]["invite_tracker_system"]["enabled"] = False
            config["extensoes"]["tools"]["invite_tracker_system"]["idCanalLogs"] = None
            if "invite_tracker_system" in config["extensoes"]["tools"]["modulos_instalados"]:
                config["extensoes"]["tools"]["modulos_instalados"].remove("invite_tracker_system")
            salvar_config(config)

            # Tenta descarregar o cog (remove /convites ao reiniciar/sync)
            try:
                self.bot.unload_extension("Commands.Admin.Plugins.InviteTracker")
            except Exception:
                pass

            embed, components = obter_painel_gerenciar_tools()
            return await inter.response.edit_message(embed=None, components=components)

        if custom_id == "invite_tracker_rewards":
            # Implementação do menu de recompensas com emojis custom
            embed = disnake.Embed(
                title=f"{presente} Recompensas de Convites",
                description="Configure recompensas automáticas por convites realizados.",
                color=0x2b2d31
            )
            
            # Lista as recompensas atuais
            rewards = invites_cfg.get("rewards", [])
            if rewards:
                recompensas_text = "\n".join([f"{presente} `{r['invites']} convites`: <@&{r['role_id']}>" for r in rewards])
                embed.add_field(
                    name=f"{positivo} Recompensas Ativas",
                    value=recompensas_text,
                    inline=False
                )
            else:
                embed.add_field(
                    name=f"{negativo} Nenhuma Recompensa",
                    value="Use os botões abaixo para adicionar recompensas.",
                    inline=False
                )
            
            # Botões de ação com emojis custom
            components = [
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        style=disnake.ButtonStyle.success,
                        label="Adicionar Recompensa",
                        custom_id="invite_add_reward",
                        emoji=safe_emoji(mais)
                    ),
                    disnake.ui.Button(
                        style=disnake.ButtonStyle.danger,
                        label="Remover Recompensa",
                        custom_id="invite_remove_reward",
                        emoji=safe_emoji(menos),
                        disabled=not rewards
                    )
                ),
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        style=disnake.ButtonStyle.secondary,
                        label="Voltar",
                        custom_id="invite_rewards_back",
                        emoji=safe_emoji(voltar)
                    )
                )
            ]
            
            await inter.response.edit_message(embed=embed, components=components)
            return
        
        elif custom_id == "invite_tracker_top":
            # Implementação do ranking de convites com emojis custom
            try:
                # Tenta carregar os convites do arquivo
                with open("Database/Convites/invites.json", "r", encoding="utf-8") as f:
                    invites_data = json.load(f)
                
                # Filtra os dados do servidor atual
                guild_invites = invites_data.get(str(inter.guild.id), {})
                
                # Ordena por quantidade de convites (do maior para o menor)
                sorted_invites = sorted(
                    guild_invites.items(),
                    key=lambda x: x[1].get("total", 0),
                    reverse=True
                )
                
                # Cria o embed com o ranking
                embed = disnake.Embed(
                    title=f"{trofeu} Top Convidadores",
                    description="Ranking dos membros que mais convidaram para o servidor.",
                    color=0xf1c40f
                )
                
                # Adiciona os 10 primeiros ao ranking
                for i, (user_id, data) in enumerate(sorted_invites[:10], 1):
                    member = inter.guild.get_member(int(user_id))
                    username = member.display_name if member else f"Usuário {user_id}"
                    total = data.get("total", 0)
                    valid = data.get("valid", 0)
                    left = data.get("left", 0)
                    fake = data.get("fake", 0)
                    
                    medalha = "1." if i == 1 else "2." if i == 2 else "3." if i == 3 else f"{i}."
                    
                    embed.add_field(
                        name=f"{medalha} {username}",
                        value=f"{positivo} **Válidos:** `{valid}` | {negativo} **Saíram:** `{left}` | {warn} **Fakes:** `{fake}` | {users} **Total:** `{total}`",
                        inline=False
                    )
                
                if not sorted_invites:
                    embed.add_field(
                        name=f"{negativo} Sem dados",
                        value="Ainda não há dados de convites registrados.",
                        inline=False
                    )
                
                # Botão para voltar
                components = [
                    disnake.ui.ActionRow(
                        disnake.ui.Button(
                            style=disnake.ButtonStyle.secondary,
                            label="Voltar",
                            custom_id="invite_top_back",
                            emoji=safe_emoji(voltar)
                        )
                    )
                ]
                
                await inter.response.edit_message(embed=embed, components=components)
                return
                
            except (FileNotFoundError, json.JSONDecodeError):
                embed = disnake.Embed(
                    title=f"{negativo} Sem Dados",
                    description="Ainda não há dados de convites registrados.",
                    color=0xe74c3c
                )
                components = [
                    disnake.ui.ActionRow(
                        disnake.ui.Button(
                            style=disnake.ButtonStyle.secondary,
                            label="Voltar",
                            custom_id="invite_top_back",
                            emoji=safe_emoji(voltar)
                        )
                    )
                ]
                await inter.response.edit_message(embed=embed, components=components)
                return
        
        elif custom_id == "invite_tracker_search":
            # Implementação da busca de usuário com emoji custom
            await inter.response.send_modal(
                title=f"{buscar} Buscar Usuário",
                custom_id="invite_search_modal",
                components=[
                    disnake.ui.TextInput(
                        label="ID ou Menção do Usuário",
                        custom_id="user_query",
                        placeholder="Ex: 123456789012345678 ou @usuário",
                        required=True
                    )
                ]
            )
            return
        
        elif custom_id == "invite_tracker_settings":
            # Implementação das configurações com emojis custom
            embed = disnake.Embed(
                title=f"{config2} Configurações do Invite Tracker",
                description="Ajustes avançados do sistema de convites.",
                color=0x3498db
            )
            
            # Configurações atuais
            fake_days = invites_cfg.get("fake_days", 7)
            log_channel = invites_cfg.get("idCanalLogs")
            
            embed.add_field(
                name=f"{clock} Dias para considerar fake",
                value=f"Atual: `{fake_days} dias`\n\nMembros que saírem após este período não serão considerados fakes.",
                inline=False
            )
            
            embed.add_field(
                name=f"{canalText} Canal de Logs",
                value=f"Atual: {f'<#{log_channel}>' if log_channel else 'Não configurado'}",
                inline=False
            )
            
            # Componentes com emojis custom
            components = [
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        style=disnake.ButtonStyle.primary,
                        label="Alterar Dias",
                        custom_id="invite_set_fake_days",
                        emoji=safe_emoji(editar)
                    ),
                    disnake.ui.Button(
                        style=disnake.ButtonStyle.secondary,
                        label="Alterar Canal de Logs",
                        custom_id="invite_set_log_channel",
                        emoji=safe_emoji(canalText)
                    )
                ),
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        style=disnake.ButtonStyle.secondary,
                        label="Voltar",
                        custom_id="invite_settings_back",
                        emoji=safe_emoji(voltar)
                    )
                )
            ]
            
            await inter.response.edit_message(embed=embed, components=components)
            return

        # Tratamento para os botões de voltar/cancelar
        if custom_id in ("invite_tracker_voltar", "invite_tracker_cancel", 
                        "invite_rewards_back", "invite_top_back", "invite_settings_back", "invite_search_back"):
            try:
                embed, components = obter_painel_gerenciar_invite_tracker()
                return await inter.response.edit_message(embed=embed, components=components)
            except Exception as e:
                print(f"[InviteTracker] Erro ao voltar: {e}")
                return await inter.response.send_message(
                    f"{negativo} Erro ao voltar: {str(e)[:100]}",
                    ephemeral=True
                )
        
        # Handler para alterar dias para fake (abre modal)
        if custom_id == "invite_set_fake_days":
            await inter.response.send_modal(
                title=f"{clock} Configurar Dias para Fake",
                custom_id="invite_set_fake_days_modal",
                components=[
                    disnake.ui.TextInput(
                        label="Dias",
                        custom_id="fake_days",
                        placeholder="Ex: 7",
                        value=str(invites_cfg.get("fake_days", 7)),
                        max_length=3,
                        required=True
                    )
                ]
            )
            return
        
        # Handler para alterar canal de logs via botão
        if custom_id == "invite_set_log_channel":
            embed = inter.message.embeds[0] if inter.message and inter.message.embeds else None
            components = [
                disnake.ui.ChannelSelect(
                    custom_id="invite_tracker_select_logs",
                    channel_types=[disnake.ChannelType.text],
                    placeholder="Selecione o canal de logs",
                ),
                disnake.ui.Button(label="Cancelar", emoji=safe_emoji(voltar), style=disnake.ButtonStyle.danger, custom_id="invite_tracker_cancel"),
            ]
            return await inter.response.edit_message(embed=embed, components=components)
        
        # Handler para adicionar recompensa (abre modal)
        if custom_id == "invite_add_reward":
            await inter.response.send_modal(
                title=f"{presente} Adicionar Recompensa",
                custom_id="invite_add_reward_modal",
                components=[
                    disnake.ui.TextInput(
                        label="Quantidade de Convites",
                        custom_id="invites_needed",
                        placeholder="Ex: 5",
                        max_length=10,
                        required=True
                    ),
                    disnake.ui.TextInput(
                        label="ID do Cargo",
                        custom_id="role_id",
                        placeholder="Ex: 123456789012345678",
                        max_length=20,
                        required=True
                    )
                ]
            )
            return
        
        # Handler para remover recompensa
        if custom_id == "invite_remove_reward":
            rewards = invites_cfg.get("rewards", [])
            if not rewards:
                return await inter.response.send_message(
                    f"{negativo} Não há recompensas para remover!",
                    ephemeral=True
                )
            
            # Cria um menu de seleção de recompensas
            options = [
                disnake.SelectOption(
                    label=f"{r['invites']} convites",
                    value=str(i),
                    description=f"Cargo: <@&{r['role_id']}>",
                )
                for i, r in enumerate(rewards[:25])
            ]
            
            select = disnake.ui.Select(
                custom_id="invite_remove_reward_select",
                placeholder="Selecione a recompensa para remover",
                options=options
            )
            
            view = disnake.ui.View()
            view.add_item(select)
            view.add_item(disnake.ui.Button(
                label="Cancelar",
                emoji=voltar,
                style=disnake.ButtonStyle.danger,
                custom_id="invite_rewards_back"
            ))
            
            await inter.response.edit_message(
                embed=disnake.Embed(
                    title=f"{negativo} Remover Recompensa",
                    description="Selecione a recompensa que deseja remover.",
                    color=0xe74c3c
                ),
                view=view
            )
            return
        
        # Handler para buscar usuário (abre modal)
        if custom_id == "invite_tracker_search":
            await inter.response.send_modal(
                title=f"{buscar} Buscar Usuário",
                custom_id="invite_search_modal",
                components=[
                    disnake.ui.TextInput(
                        label="ID ou Menção do Usuário",
                        custom_id="user_query",
                        placeholder="Ex: 123456789012345678 ou @usuário",
                        required=True
                    )
                ]
            )
            return
        
        # --- MANAGE MODULES MODALS ---
        if custom_id == "manage_modules_preco_modal":
            from Commands.Admin.Plugins.Vendas import obter_painel_revenda_membros
            try:
                preco = float(inter.text_values["preco"])
                if preco < 0.01:
                    return await inter.response.send_message(
                        f"{negativo} O preço deve ser maior que R$ 0,01!",
                        ephemeral=True
                    )
                
                config = obter_config_e_garantir_estrutura()
                revenda_cfg = config.setdefault("revenda_membros", {})
                revenda_cfg["preco_membro"] = preco
                salvar_config(config)
                
                await inter.response.send_message(
                    f"{positivo} Preço configurado para R$ {preco:.2f} por membro!",
                    ephemeral=True
                )
                
                embed, components = obter_painel_revenda_membros()
                await inter.message.edit(embed=embed, components=components)
            except ValueError:
                await inter.response.send_message(
                    f"{negativo} Por favor, insira um valor numérico válido!",
                    ephemeral=True
                )

    @commands.Cog.listener("on_dropdown")
    async def tools_dropdown_listener(self, inter: disnake.MessageInteraction):
        global obter_config_e_garantir_estrutura, salvar_config
        custom_id = inter.component.custom_id
        config = obter_config_e_garantir_estrutura()
        
        # Menu de seleção de módulos
        if custom_id == "SelecionarModuloTools":
            modulo_selecionado = inter.values[0]
            if modulo_selecionado == "instalar_modulo_estoque": 
                await self._handle_module_installation(inter, "Pedir Estoque", "estoque_system")
            elif modulo_selecionado == "instalar_modulo_invite_tracker": 
                await self._handle_module_installation(inter, "Invite Tracker", "invite_tracker_system")
            elif modulo_selecionado == "instalar_modulo_reestock":
                await self._handle_module_installation(inter, "Sistema de Reestock", "reestock_system")
            elif modulo_selecionado == "instalar_modulo_keys":
                await self._handle_module_installation(inter, "Sistema de Keys", "keys_system")
        
        # Dropdowns de canais
        elif custom_id.startswith("select_canal_enviar_"):
            if custom_id.endswith("_estoque"):
                await self._send_panel_to_channel(inter, "estoque")
            
        # Configurações do Estoque
        elif custom_id == "select_cor_botao_estoque":
            config["extensoes"]["tools"]["estoque_system"]["config_msg"]["button"]["style"] = inter.values[0]
            salvar_config(config)
            await inter.response.send_message(f"{positivo} Cor do botão definida!", ephemeral=True)
            
        elif custom_id == "select_canal_logs_estoque":
            channel_id = int(inter.values[0])
            config["extensoes"]["tools"]["estoque_system"]["idCanalLogs"] = channel_id
            salvar_config(config)
            embed, components = obter_painel_gerenciar_estoque()
            await inter.response.edit_message(embed=embed, components=components)
            await inter.followup.send(f"{positivo} Canal de logs <#{channel_id}> definido!", ephemeral=True)

        # Configurações do Invite Tracker
        elif custom_id == "invite_tracker_select_logs":
            channel_id = int(inter.values[0])
            config["extensoes"]["tools"]["invite_tracker_system"]["idCanalLogs"] = channel_id
            salvar_config(config)
            embed, components = obter_painel_gerenciar_invite_tracker()
            await inter.response.edit_message(embed=embed, components=components)
            await inter.followup.send(f"{positivo} Canal de logs <#{channel_id}> definido!", ephemeral=True)
        
        # Handler para remover recompensa via select
        elif custom_id == "invite_remove_reward_select":
            config = obter_config_e_garantir_estrutura()
            invites_cfg = config["extensoes"]["tools"]["invite_tracker_system"]
            rewards = invites_cfg.get("rewards", [])
            
            try:
                index = int(inter.values[0])
                if 0 <= index < len(rewards):
                    removed = rewards.pop(index)
                    salvar_config(config)
                    
                    await inter.response.send_message(
                        f"{positivo} Recompensa de `{removed['invites']} convites` removida com sucesso!",
                        ephemeral=True
                    )
                    
                    # Atualiza o painel de recompensas
                    embed, components = obter_painel_recompensas(invites_cfg)
                    await inter.response.edit_message(embed=embed, components=components)
                else:
                    await inter.response.send_message(
                        f"{negativo} Recompensa não encontrada!",
                        ephemeral=True
                    )
            except (ValueError, IndexError):
                await inter.response.send_message(
                    f"{negativo} Erro ao remover recompensa.",
                    ephemeral=True
                )
            
        # Configurações do Reestock System
        elif custom_id == "reestock_select_logs":
            channel_id = int(inter.values[0])
            config["extensoes"]["tools"]["reestock_system"]["idCanalLogs"] = channel_id
            salvar_config(config)
            embed, components = obter_painel_gerenciar_reestock()
            await inter.response.edit_message(embed=embed, components=components)
            await inter.followup.send(f"{positivo} Canal de logs <#{channel_id}> definido!", ephemeral=True)
        
        # Configurações do Keys System
        elif custom_id == "keys_select_canal_resgate":
            channel_id = int(inter.values[0])
            config["extensoes"]["tools"]["keys_system"]["canal_resgate_id"] = channel_id
            salvar_config(config)
            
            # Volta para o painel de configuração
            embed = disnake.Embed(
                title=f"{config2} Configurar Sistema de Keys",
                description="Configure os canais e a aparência do painel de resgate.",
                color=0x3498db
            )
            
            canal_resgate = config["extensoes"]["tools"]["keys_system"].get("canal_resgate_id")
            canal_logs = config["extensoes"]["tools"]["keys_system"].get("canal_logs_id")
            painel_cfg = config["extensoes"]["tools"]["keys_system"].get("painel_resgate", {})
            
            embed.add_field(
                name=f"{canalText} Canal de Resgate",
                value=f"<#{canal_resgate}>" if canal_resgate else f"{negativo} Não configurado",
                inline=True
            )
            embed.add_field(
                name=f"{logs} Canal de Logs",
                value=f"<#{canal_logs}>" if canal_logs else f"{negativo} Não configurado",
                inline=True
            )
            embed.add_field(
                name=f"{embedE} Título do Painel",
                value=f"`{painel_cfg.get('titulo', 'Sistema de Ativação de Keys')}`",
                inline=False
            )
            
            components = [
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        label="Canal de Resgate",
                        emoji=safe_emoji(canalText),
                        style=disnake.ButtonStyle.primary,
                        custom_id="keys_config_canal_resgate"
                    ),
                    disnake.ui.Button(
                        label="Canal de Logs",
                        emoji=safe_emoji(logs),
                        style=disnake.ButtonStyle.primary,
                        custom_id="keys_config_canal_logs"
                    ),
                    disnake.ui.Button(
                        label="Personalizar Painel",
                        emoji=safe_emoji(embedE),
                        style=disnake.ButtonStyle.primary,
                        custom_id="keys_config_personalizar"
                    )
                ),
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        label="Voltar",
                        emoji=safe_emoji(voltar),
                        style=disnake.ButtonStyle.grey,
                        custom_id="keys_voltar_gerenciar"
                    )
                )
            ]
            await inter.response.edit_message(embed=embed, components=components)
            await inter.followup.send(f"{positivo} Canal de resgate <#{channel_id}> definido!", ephemeral=True)
        
        elif custom_id == "keys_select_canal_logs":
            channel_id = int(inter.values[0])
            config["extensoes"]["tools"]["keys_system"]["canal_logs_id"] = channel_id
            salvar_config(config)
            
            # Volta para o painel de configuração
            embed = disnake.Embed(
                title=f"{config2} Configurar Sistema de Keys",
                description="Configure os canais e a aparência do painel de resgate.",
                color=0x3498db
            )
            
            canal_resgate = config["extensoes"]["tools"]["keys_system"].get("canal_resgate_id")
            canal_logs = config["extensoes"]["tools"]["keys_system"].get("canal_logs_id")
            painel_cfg = config["extensoes"]["tools"]["keys_system"].get("painel_resgate", {})
            
            embed.add_field(
                name=f"{canalText} Canal de Resgate",
                value=f"<#{canal_resgate}>" if canal_resgate else f"{negativo} Não configurado",
                inline=True
            )
            embed.add_field(
                name=f"{logs} Canal de Logs",
                value=f"<#{canal_logs}>" if canal_logs else f"{negativo} Não configurado",
                inline=True
            )
            embed.add_field(
                name=f"{embedE} Título do Painel",
                value=f"`{painel_cfg.get('titulo', 'Sistema de Ativação de Keys')}`",
                inline=False
            )
            
            components = [
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        label="Canal de Resgate",
                        emoji=safe_emoji(canalText),
                        style=disnake.ButtonStyle.primary,
                        custom_id="keys_config_canal_resgate"
                    ),
                    disnake.ui.Button(
                        label="Canal de Logs",
                        emoji=safe_emoji(logs),
                        style=disnake.ButtonStyle.primary,
                        custom_id="keys_config_canal_logs"
                    ),
                    disnake.ui.Button(
                        label="Personalizar Painel",
                        emoji=safe_emoji(embedE),
                        style=disnake.ButtonStyle.primary,
                        custom_id="keys_config_personalizar"
                    )
                ),
                disnake.ui.ActionRow(
                    disnake.ui.Button(
                        label="Voltar",
                        emoji=safe_emoji(voltar),
                        style=disnake.ButtonStyle.grey,
                        custom_id="keys_voltar_gerenciar"
                    )
                )
            ]
            await inter.response.edit_message(embed=embed, components=components)
            await inter.followup.send(f"{positivo} Canal de logs <#{channel_id}> definido!", ephemeral=True)
        
        # --- MANAGE MODULES DROPDOWNS ---
        elif custom_id == "manage_modules_select_cargo":
            from Commands.Admin.Plugins.Vendas import obter_painel_revenda_membros
            role_id = int(inter.values[0])
            config = obter_config_e_garantir_estrutura()
            revenda_cfg = config.setdefault("revenda_membros", {})
            revenda_cfg["cargo_revenda"] = role_id
            salvar_config(config)
            
            embed, components = obter_painel_revenda_membros()
            await inter.response.edit_message(embed=embed, components=components)
            await inter.followup.send(f"{positivo} Cargo de revenda <@&{role_id}> definido!", ephemeral=True)
            
        elif custom_id == "manage_modules_select_canal":
            from Commands.Admin.Plugins.Vendas import obter_painel_revenda_membros
            channel_id = int(inter.values[0])
            config = obter_config_e_garantir_estrutura()
            revenda_cfg = config.setdefault("revenda_membros", {})
            revenda_cfg["canal_transacoes"] = channel_id
            salvar_config(config)
            
            embed, components = obter_painel_revenda_membros()
            await inter.response.edit_message(embed=embed, components=components)
            await inter.followup.send(f"{positivo} Canal de transações <#{channel_id}> definido!", ephemeral=True)
            
        # Seleção de mensagem para editar no Reestock
        elif custom_id == "reestock_select_editar_mensagem":
            chave_selecionada = inter.values[0]
            config = obter_config_e_garantir_estrutura()
            reestock_cfg = config["extensoes"]["tools"].get("reestock_system", {})
            mensagens = reestock_cfg.get("mensagens", {})
            
            if chave_selecionada in mensagens:
                conteudo_atual = mensagens[chave_selecionada]
                await inter.response.send_modal(ModalEditarMensagemReestock(chave_selecionada, conteudo_atual))
            else:
                await inter.response.send_message(
                    f"{negativo} Mensagem não encontrada!",
                    ephemeral=True
                )
        
        # Seleção de mensagem para remover no Reestock
        elif custom_id == "reestock_select_remover_mensagem":
            chave_selecionada = inter.values[0]
            config = obter_config_e_garantir_estrutura()
            reestock_cfg = config["extensoes"]["tools"].get("reestock_system", {})
            if chave_selecionada in mensagens:
                conteudo_atual = mensagens[chave_selecionada]
                await inter.response.send_modal(ModalEditarMensagemReestock(chave_selecionada, conteudo_atual))
            else:
                await inter.response.send_message(
                    f"{negativo} Mensagem não encontrada!",
                    ephemeral=True
                )
        
        # Seleção de mensagem para remover no Reestock
        elif custom_id == "reestock_select_remover_mensagem":
            chave_selecionada = inter.values[0]
            config = obter_config_e_garantir_estrutura()
            reestock_cfg = config["extensoes"]["tools"].get("reestock_system", {})
            mensagens = reestock_cfg.get("mensagens", {})
            
            if chave_selecionada in mensagens:
                del mensagens[chave_selecionada]
                salvar_config(config)
                
                await inter.response.send_message(
                    f"{positivo} Mensagem `{chave_selecionada}` removida com sucesso!",
                    ephemeral=True
                )
                
                # Atualiza o painel de mensagens
                embed, components = await ModalEditarMensagemReestock.get_mensagens_panel(inter, reestock_cfg)
                await inter.message.edit(embed=embed, components=components)
            else:
                await inter.response.send_message(
                    f"{negativo} Mensagem não encontrada!",
                    ephemeral=True
                )
        
        # Seleção de cargos para notificação no Reestock
        elif custom_id == "reestock_select_cargos":
            selected_roles = [int(role_id) for role_id in inter.values]
            config = obter_config_e_garantir_estrutura()
            config["extensoes"]["tools"]["reestock_system"]["cargos_notificacao"] = selected_roles
            salvar_config(config)
            
            # Atualiza a mensagem com os cargos selecionados
            roles_mentions = [f"<@&{role_id}>" for role_id in selected_roles]
            roles_text = ", ".join(roles_mentions) if roles_mentions else "Nenhum cargo selecionado"
            
            embed = inter.message.embeds[0]
            for i, field in enumerate(embed.fields):
                if field.name == f"{sino} Menção":
                    embed.set_field_at(
                        i, 
                        name=field.name, 
                        value=roles_text,
                        inline=field.inline
                    )
                    break
                    
            await inter.response.edit_message(embed=embed)
            await inter.followup.send(f"{positivo} Cargos de notificação atualizados!", ephemeral=True)
    
def obter_painel_recompensas(invites_cfg):
    """Retorna o painel de recompensas do Invite Tracker"""
    embed = disnake.Embed(
        title=f"{presente} Recompensas de Convites",
        description="Configure recompensas automáticas por convites realizados.",
        color=0x2b2d31
    )
    
    rewards = invites_cfg.get("rewards", [])
    if rewards:
        recompensas_text = "\n".join([f"{presente} `{r['invites']} convites`: <@&{r['role_id']}>" for r in rewards])
        embed.add_field(
            name=f"{positivo} Recompensas Ativas",
            value=recompensas_text,
            inline=False
        )
    else:
        embed.add_field(
            name=f"{negativo} Nenhuma Recompensa",
            value="Use os botões abaixo para adicionar recompensas.",
            inline=False
        )
    
    components = [
        disnake.ui.ActionRow(
            disnake.ui.Button(
                style=disnake.ButtonStyle.success,
                label="Adicionar Recompensa",
                custom_id="invite_add_reward",
                emoji=safe_emoji(mais)
            ),
            disnake.ui.Button(
                style=disnake.ButtonStyle.danger,
                label="Remover Recompensa",
                custom_id="invite_remove_reward",
                emoji=safe_emoji(menos),
                disabled=not rewards
            )
        ),
        disnake.ui.ActionRow(
            disnake.ui.Button(
                style=disnake.ButtonStyle.secondary,
                label="Voltar",
                custom_id="invite_rewards_back",
                emoji=safe_emoji(voltar)
            )
        )
    ]
    
    return embed, components

def obter_painel_gerenciar_tools():
    config = obter_config_e_garantir_estrutura()
    reestock_instalado = config["extensoes"]["tools"].get("reestock_system", {}).get("instalado", False)
    
    embed = disnake.Embed(title=f"{tools} Gerenciar Extensão Tools", description="Selecione um módulo abaixo para instalar ou configurar.", color=disnake.Color.blue())
    
    options = [
        disnake.SelectOption(label="Sistema de Pedir Estoque", value="instalar_modulo_estoque", emoji=safe_emoji(caixa), description="Painel para usuários pedirem estoque."),
        disnake.SelectOption(label="Invite Tracker", value="instalar_modulo_invite_tracker", emoji=safe_emoji(link), description="Sistema de rastreamento de convites + /convites."),
        disnake.SelectOption(
            label="Sistema de Reestock", 
            value="instalar_modulo_reestock", 
            emoji=safe_emoji(caixa), 
            description="Sistema de notificação de reabastecimento de produtos."
        ),
        disnake.SelectOption(
            label="Sistema de Keys", 
            value="instalar_modulo_keys", 
            emoji=safe_emoji(cadeado), 
            description="Sistema de resgate de keys com painel configurável."
        )
    ]
    select_menu = disnake.ui.StringSelect(custom_id="SelecionarModuloTools", placeholder="Escolha um módulo", options=options)
    components = [
        [select_menu],
        disnake.ui.ActionRow(
            disnake.ui.Button(label="Excluir Extensão", emoji=safe_emoji(apagar), style=disnake.ButtonStyle.danger, custom_id="excluir_extensao_tools"),
            disnake.ui.Button(label="Voltar para loja", emoji=safe_emoji(voltar), style=disnake.ButtonStyle.grey, custom_id="VoltarParaLoja")
        )
    ]
    return embed, components


def obter_painel_gerenciar_invite_tracker():
    config = obter_config_e_garantir_estrutura()
    invites_info = config["extensoes"]["tools"].get("invite_tracker_system", {})
    
    # Configurações do status usando emojis custom
    is_enabled = bool(invites_info.get("enabled", False))
    status_emoji = ligado if is_enabled else desligado
    status_text = f"{status_emoji} {'Ativado' if is_enabled else 'Desativado'}"
    
    # Informações adicionais com emojis custom
    log_id = invites_info.get("idCanalLogs")
    status_logs = f"<#{log_id}>" if log_id else f"{negativo} Não configurado"
    
    rewards = invites_info.get("rewards", [])
    rewards_count = len(rewards)
    rewards_text = f"{positivo} {rewards_count} recompensa(s)" if rewards_count > 0 else f"{negativo} Nenhuma"
    
    # Total de convites registrados (se disponível)
    total_convites = invites_info.get("total_convites", 0)
    
    # Cria o embed mais bonito e organizado
    embed = disnake.Embed(
        title=f"{link} Sistema de Rastreamento de Convites",
        description="Gerencie e acompanhe os convites do servidor em tempo real.",
        color=0x3498db if is_enabled else 0xe74c3c,
        timestamp=datetime.now(),
    )
    
    # Adiciona os campos com emojis custom
    embed.add_field(name=f"{config2} Status", value=status_text, inline=True)
    embed.add_field(name=f"{canalText} Canal de Logs", value=status_logs, inline=True)
    embed.add_field(name=f"{presente} Recompensas", value=rewards_text, inline=True)
    
    # Total de convites registrados
    embed.add_field(
        name=f"{users} Total de Convites",
        value=f"`{total_convites}x`",
        inline=True
    )
    
    # Dias para fake (configuração)
    fake_days = invites_info.get("fake_days", 7)
    embed.add_field(
        name=f"{clock} Dias para Fake",
        value=f"`{fake_days} dias`",
        inline=True
    )
    
    # Guia de uso quando desativado
    if not is_enabled:
        embed.add_field(
            name=f"{warn} Como usar",
            value=(
                "1. **Ative** o sistema\n"
                "2. Configure o **canal de logs**\n" 
                "3. Ajuste os **dias para fake**\n"
                "4. Configure **recompensas** (opcional)"
            ),
            inline=False
        )
    
    # Configura os botões com emojis custom
    toggle_btn = disnake.ui.Button(
        label="Habilitar" if not is_enabled else "Desabilitar",
        emoji=safe_emoji(positivo) if not is_enabled else safe_emoji(negativo),
        custom_id="invite_tracker_toggle",
        style=disnake.ButtonStyle.success if not is_enabled else disnake.ButtonStyle.danger
    )
    
    row1 = disnake.ui.ActionRow(
        toggle_btn,
        disnake.ui.Button(
            label="Selecionar canal de logs", 
            emoji=safe_emoji(canalText), 
            custom_id="invite_tracker_config_logs", 
            style=disnake.ButtonStyle.primary
        ),
        disnake.ui.Button(
            label="Configurações", 
            emoji=safe_emoji(config2), 
            custom_id="invite_tracker_settings", 
            style=disnake.ButtonStyle.primary
        ),
    )
    
    row2 = disnake.ui.ActionRow(
        disnake.ui.Button(
            label="Recompensas", 
            emoji=safe_emoji(caixa_presente), 
            custom_id="invite_tracker_rewards", 
            style=disnake.ButtonStyle.secondary
        ),
        disnake.ui.Button(
            label="Top 10", 
            emoji=safe_emoji(trofeu), 
            custom_id="invite_tracker_top", 
            style=disnake.ButtonStyle.secondary
        ),
        disnake.ui.Button(
            label="Buscar Usuário", 
            emoji=safe_emoji(lupa), 
            custom_id="invite_tracker_search", 
            style=disnake.ButtonStyle.secondary
        ),
    )
    
    row3 = disnake.ui.ActionRow(
        disnake.ui.Button(
            label="Apagar Módulo", 
            emoji=safe_emoji(apagar), 
            custom_id="invite_tracker_apagar_modulo", 
            style=disnake.ButtonStyle.danger
        ),
        disnake.ui.Button(
            label="Voltar", 
            emoji=safe_emoji(voltar), 
            custom_id="invite_tracker_voltar", 
            style=disnake.ButtonStyle.grey
        ),
    )
    
    return embed, [row1, row2, row3]


def obter_painel_gerenciar_reestock():
    config = obter_config_e_garantir_estrutura()
    reestock_info = config["extensoes"]["tools"].get("reestock_system", {})
    
    # Configurações do status usando emojis custom
    is_enabled = bool(reestock_info.get("enabled", False))
    status_emoji = ligado if is_enabled else desligado
    status_text = f"{status_emoji} {'Ativado' if is_enabled else 'Desativado'}"
    
    # Informações adicionais com emojis custom
    log_id = reestock_info.get("idCanalLogs")
    status_logs = f"<#{log_id}>" if log_id else f"{negativo} Não configurado"
    
    cargos = reestock_info.get("cargos_notificacao", [])
    cargos_count = len(cargos)
    cargos_text = f"{positivo} {cargos_count} cargo(s)" if cargos_count > 0 else f"{negativo} Nenhum"
    
    mensagens = reestock_info.get("mensagens", {})
    mensagens_count = len(mensagens)
    mensagens_text = f"{positivo} {mensagens_count} configurada(s)" if mensagens_count > 0 else f"{negativo} Nenhuma"
    
    # Cria o embed mais bonito e organizado
    embed = disnake.Embed(
        title=f"{caixa} Sistema de Alerta de Restock",
        description="Configure notificações automáticas sempre que o estoque de um produto for reposto.",
        color=0x2ecc71 if is_enabled else 0xe74c3c,
        timestamp=datetime.now(),
    )
    
    # Adiciona os campos com emojis custom
    embed.add_field(name=f"{ligado} Status", value=status_text, inline=True)
    embed.add_field(name=f"{canalText} Canal de Aviso", value=status_logs, inline=True)
    embed.add_field(name=f"{sino} Menção", value=cargos_text, inline=True)
    
    # Notificações enviadas (se houver dados)
    notificacoes_enviadas = reestock_info.get("notificacoes_count", 0)
    embed.add_field(
        name=f"{mensagem} Notificações Enviadas", 
        value=f"`{notificacoes_enviadas}x`", 
        inline=True
    )
    
    # Configuração de mensagens
    embed.add_field(
        name=f"{editar} Mensagens Configuradas", 
        value=mensagens_text, 
        inline=True
    )
    
    # Guia de uso quando desativado
    if not is_enabled:
        embed.add_field(
            name=f"{warn} Como usar",
            value=(
                "1. **Ative** o sistema\n"
                "2. Configure o **canal de aviso**\n" 
                "3. Configure a **menção** (cargos)\n"
                "4. Personalize as **mensagens**"
            ),
            inline=False
        )
    
    # Configura os botões com emojis custom
    toggle_btn = disnake.ui.Button(
        label="Habilitar" if not is_enabled else "Desabilitar",
        emoji=safe_emoji(positivo) if not is_enabled else safe_emoji(negativo),
        custom_id="reestock_toggle",
        style=disnake.ButtonStyle.success if not is_enabled else disnake.ButtonStyle.danger
    )
    
    row1 = disnake.ui.ActionRow(
        toggle_btn,
        disnake.ui.Button(
            label="Selecionar canal de aviso", 
            emoji=safe_emoji(canalText), 
            custom_id="reestock_config_logs", 
            style=disnake.ButtonStyle.primary
        ),
        disnake.ui.Button(
            label="Configurar Menção", 
            emoji=safe_emoji(users), 
            custom_id="reestock_gerenciar_cargos", 
            style=disnake.ButtonStyle.primary
        ),
    )
    
    row2 = disnake.ui.ActionRow(
        disnake.ui.Button(
            label="Mensagens", 
            emoji=safe_emoji(mensagem), 
            custom_id="reestock_gerenciar_mensagens", 
            style=disnake.ButtonStyle.secondary,
            disabled=not is_enabled
        ),
        disnake.ui.Button(
            label="Testar Notificação", 
            emoji=safe_emoji(sino), 
            custom_id="reestock_testar_notificacao", 
            style=disnake.ButtonStyle.secondary,
            disabled=not is_enabled
        ),
    )
    
    row3 = disnake.ui.ActionRow(
        disnake.ui.Button(
            label="Resetar Contador", 
            emoji=safe_emoji(reload), 
            custom_id="reestock_resetar_contador", 
            style=disnake.ButtonStyle.secondary
        ),
        disnake.ui.Button(
            label="Voltar", 
            emoji=safe_emoji(voltar), 
            custom_id="reestock_voltar", 
            style=disnake.ButtonStyle.grey
        ),
    )
    
    return embed, [row1, row2, row3]

def obter_painel_gerenciar_keys():
    """Retorna o painel de gerenciamento do sistema de keys"""
    config = obter_config_e_garantir_estrutura()
    keys_cfg = config["extensoes"]["tools"].get("keys_system", {})
    
    is_enabled = keys_cfg.get("enabled", False)
    canal_resgate_id = keys_cfg.get("canal_resgate_id")
    canal_logs_id = keys_cfg.get("canal_logs_id")
    blacklist_count = len(keys_cfg.get("blacklist", []))
    
    status_text = f"{ligado} Ativado" if is_enabled else f"{desligado} Desativado"
    
    embed = disnake.Embed(
        title=f"{cadeado} Gerenciar Módulo: Sistema de Keys",
        description="Configure o sistema de resgate de keys.",
        color=0x2ecc71 if is_enabled else 0xe74c3c
    )
    
    embed.add_field(
        name=f"{config2} Status",
        value=status_text,
        inline=True
    )
    embed.add_field(
        name=f"{canalText} Canal de Resgate",
        value=f"<#{canal_resgate_id}>" if canal_resgate_id else f"{negativo} Não configurado",
        inline=True
    )
    embed.add_field(
        name=f"{logs} Canal de Logs",
        value=f"<#{canal_logs_id}>" if canal_logs_id else f"{negativo} Não configurado",
        inline=True
    )
    embed.add_field(
        name=f"{negativo} Blacklist",
        value=f"{blacklist_count} usuários",
        inline=True
    )
    
    components = [
        disnake.ui.Button(
            label="Desativar" if is_enabled else "Ativar",
            emoji=negativo if is_enabled else positivo,
            style=disnake.ButtonStyle.danger if is_enabled else disnake.ButtonStyle.success,
            custom_id="keys_toggle"
        ),
        disnake.ui.Button(
            label="Configurar",
            emoji=safe_emoji(config2),
            style=disnake.ButtonStyle.primary,
            custom_id="keys_configurar"
        ),
        disnake.ui.Button(
            label="Gerenciar Keys",
            emoji=safe_emoji(cadeado),
            style=disnake.ButtonStyle.primary,
            custom_id="keys_gerenciar"
        ),
        disnake.ui.Button(
            label="Enviar Painel",
            emoji=safe_emoji(arrow),
            style=disnake.ButtonStyle.success,
            custom_id="keys_enviar_painel",
            disabled=not canal_resgate_id
        ),
        disnake.ui.Button(
            label="Apagar Módulo",
            emoji=safe_emoji(apagar),
            style=disnake.ButtonStyle.danger,
            custom_id="keys_apagar_modulo"
        ),
        disnake.ui.Button(
            label="Voltar",
            emoji=safe_emoji(voltar),
            style=disnake.ButtonStyle.grey,
            custom_id="VoltarGerenciar_tools"
        )
    ]
    
    return embed, components

def setup(bot):
    bot.add_cog(ToolsExtension(bot))                                                