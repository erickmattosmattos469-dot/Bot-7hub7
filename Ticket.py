import disnake
import json
import re
import asyncio
import os
import io
from disnake.ext import commands
from disnake import *
from disnake import ui
from Functions.CarregarEmojis import *
from Functions.CarregarEmojis import safe_emoji
from Functions.VerificarPerms import *
from Functions.Config.Repostagem.Ticket import *
from Functions.Transcript import generate_transcript
from datetime import datetime
import random
import string
from groq import Groq, RateLimitError

async def EnviarLogTicket(guild: disnake.Guild, embed: disnake.Embed, file: disnake.File = None, components: list = None):
    try:
        with open("Database/Server/canais.json", "r", encoding="utf-8-sig") as f:
            raw = f.read()
            canais = json.loads(raw) if raw else {}
    except (FileNotFoundError, json.JSONDecodeError):
        canais = {}
    logs_channel_id = canais.get("tickets")
    if logs_channel_id:
        try:
            channel = guild.get_channel(int(logs_channel_id))
            if channel:
                if file:
                    await channel.send(embed=embed, file=file, components=components)
                else:
                    await channel.send(embed=embed, components=components)
        except: pass

# ==================================================================================================================== #
#                                                CONFIGURAÇÃO DA IA (GROK)                                             #
# ==================================================================================================================== #

async def testar_api_groq(api_key: str) -> dict:
    """Testa se a API key do Groq é válida"""
    try:
        client = Groq(api_key=api_key)
        # Faz uma requisição simples para testar
        chat_completion = await asyncio.to_thread(
            client.chat.completions.create,
            messages=[{"role": "user", "content": "test"}],
            model="llama-3.3-70b-versatile",
            max_tokens=1
        )
        return {"valid": True, "error": None}
    except Exception as e:
        error_msg = str(e)
        if "invalid_api_key" in error_msg.lower() or "unauthorized" in error_msg.lower():
            return {"valid": False, "error": "API Key inválida"}
        elif "rate_limit" in error_msg.lower():
            return {"valid": True, "error": None}  # API válida, apenas rate limit
        return {"valid": False, "error": error_msg[:100]}

def get_grok_client(api_key: str = None):
    """Retorna cliente Groq com a API key fornecida"""
    if not api_key:
        return None
    try:
        return Groq(api_key=api_key)
    except Exception:
        return None

async def _edit_inter_message(inter: disnake.MessageInteraction, **kwargs):
    try:
        if not inter.response.is_done():
            return await inter.response.edit_message(**kwargs)
    except Exception:
        pass
    try:
        if hasattr(inter, "edit_original_response"):
            return await inter.edit_original_response(**kwargs)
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

async def _disable_selected_dropdown(inter: disnake.MessageInteraction, placeholder: str = "Seleção registrada"):
    try:
        msg = getattr(inter, "message", None)
        if not msg or not getattr(msg, "components", None):
            return

        target_custom_id = getattr(inter.component, "custom_id", None)
        if not target_custom_id:
            return

        new_rows = []
        for row in msg.components:
            children = getattr(row, "children", None)
            if not children:
                continue

            new_children = []
            for child in children:
                cid = getattr(child, "custom_id", None)
                if cid and cid == target_custom_id and hasattr(child, "options"):
                    try:
                        new_children.append(
                            disnake.ui.StringSelect(
                                custom_id=cid,
                                placeholder=placeholder,
                                options=list(getattr(child, "options", []) or []),
                                disabled=True,
                                min_values=getattr(child, "min_values", 1),
                                max_values=getattr(child, "max_values", 1),
                            )
                        )
                        continue
                    except Exception:
                        pass
                new_children.append(child)

            try:
                new_rows.append(disnake.ui.ActionRow(*new_children))
            except Exception:
                pass

        if new_rows:
            await msg.edit(components=new_rows)
    except Exception:
        return

# ==================================================================================================================== #
#                                              FUNÇÕES DO DATABASE (ORIGINAIS)                                         #
# ==================================================================================================================== #

def ObterDatabase():
    try:
        with open("Database/Tickets/ticket.json", "r", encoding="utf-8-sig") as f:
            raw = f.read()
            return json.loads(raw) if raw else {}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def SalvarDatabase(db):
    with open("Database/Tickets/ticket.json", 'w', encoding='utf-8-sig') as f:
        json.dump(db, f, indent=4)

def ObterTicketsAbertos():
    try:
        with open("Database/Tickets/ticketsAbertos.json", "r", encoding="utf-8-sig") as f:
            raw = f.read()
            return json.loads(raw) if raw else {}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def SalvarTicketsAbertos(db):
    with open("Database/Tickets/ticketsAbertos.json", 'w', encoding='utf-8-sig') as f:
        json.dump(db, f, indent=4)

def ObterTicket(ticketID: str):
    db = ObterDatabase()
    return db.get(ticketID)

def ObterCategoria(ticketID: str, categoriaID: str):
    ticket_template = ObterTicket(ticketID)
    if not ticket_template: return None
    return ticket_template.get("categorias", {}).get(categoriaID)

def ObterTicketAberto(ticketID: str):
    try:
        with open("Database/Tickets/ticketsAbertos.json", "r", encoding="utf-8-sig") as f:
            raw = f.read()
            ticket = json.loads(raw) if raw else {}
    except (FileNotFoundError, json.JSONDecodeError):
        ticket = {}
    try:
        if ticket[ticketID]:
            return ticket[ticketID]
        else:
            return None
    except: return None

def GerarString():
    return ''.join(random.choices(string.ascii_letters + string.digits, k=13))

def parse_time(time_str: str) -> int:
    if not time_str:
        return 3600
    
    time_str = time_str.lower().strip()
    total_seconds = 0
    
    # Regex to find numbers and their units (hours, minutes, seconds)
    import re
    # Match patterns like "50h", "20 minutos", "40m", "20s", "70 segundos"
    patterns = {
        'h': r'(\d+)\s*(?:h|hora|horas)',
        'm': r'(\d+)\s*(?:m|min|minuto|minutos)',
        's': r'(\d+)\s*(?:s|seg|segundo|segundos)'
    }
    
    found = False
    for unit, pattern in patterns.items():
        matches = re.findall(pattern, time_str)
        for match in matches:
            found = True
            value = int(match)
            if unit == 'h':
                total_seconds += value * 3600
            elif unit == 'm':
                total_seconds += value * 60
            elif unit == 's':
                total_seconds += value
                
    if not found:
        # Check if it's just a number (default to minutes)
        if time_str.isdigit():
            return int(time_str) * 60
        return 3600
        
    return total_seconds

def format_seconds(seconds: int) -> str:
    if seconds >= 3600:
        return f"{seconds // 3600}h"
    if seconds >= 60:
        return f"{seconds // 60}m"
    return f"{seconds}s"

def ObterPainelTicket(inter: disnake.MessageInteraction):
    db = ObterDatabase()

    embed = disnake.Embed(
        title="Gerenciar painel de Tickets",
        description="Utilize este painel para gerenciar o sistema de Ticket no seu servidor.",
        timestamp=datetime.now(),
        color=0x00FFFF
    )
    embed.set_footer(text=f"Tickets fornecidos: `{len(db)} ticket(s)`")

    options = []
    for ticketID, ticketData in (db or {}).items():
        if not isinstance(ticketData, dict):
            continue
        nome = ticketData.get("nome") or f"Ticket {ticketID}"
        categorias = ticketData.get("categorias")
        categorias_count = len(categorias) if isinstance(categorias, dict) else 0
        options.append(
            disnake.SelectOption(
                value=ticketID,
                label=f"{nome}"[:100],
                description=f"Categorias: {categorias_count}",
                emoji=config2
            )
        )

    if not options:
        options = [disnake.SelectOption(label="Nenhum ticket disponível")]

    components = [
        disnake.ui.StringSelect(
            custom_id="GerenciarTicket",
            placeholder="Selecione um Ticket para gerenciar",
            options=options,
            disabled=False if len(options) > 0 and options[0].label != "Nenhum ticket disponível" else True
        ),
        disnake.ui.Button(label="Criar Ticket", emoji=mais2, custom_id="CriarTicket", style=disnake.ButtonStyle.green),
        disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="PainelInicial"),
    ]

    return embed, components

def _painel_staff_v2(ticketIDAberto: str, author_mention: str):
    select = ui.StringSelect(
        placeholder="Escolha uma ação",
        custom_id=f"staff_actions_{ticketIDAberto}",
        options=[
            disnake.SelectOption(label="Adicionar Membro", description="Adicione um usuário ao ticket", value=f"manage_members_{ticketIDAberto}", emoji=user),
            disnake.SelectOption(label="Criar Call", description="Crie um canal de voz para o atendimento", value=f"criar_call_{ticketIDAberto}", emoji=phonecall),
            disnake.SelectOption(label="Renomear Ticket", description="Altere o nome do ticket", value=f"renomear_ticket_{ticketIDAberto}", emoji=editar),
        ],
    )
    text = (
        f"# {staff} Painel Staff\n\n"
        "Selecione uma ação abaixo para gerenciar o ticket:\n\n"
        f"{user} **Adicionar Membro** — Adicione um usuário ao ticket\n"
        f"{phonecall} **Criar Call** — Crie um canal de voz para o atendimento\n"
        f"{editar} **Renomear Ticket** — Altere o nome do ticket\n\n"
        f"{staff} Painel de bolso exclusivo para a equipe de suporte"
    )
    return [
        ui.Container(
            ui.TextDisplay(text),
            ui.ActionRow(select),
            ui.ActionRow(
                ui.Button(label="Notificar", emoji=sino, custom_id=f"NotifyUser_{ticketIDAberto}", style=disnake.ButtonStyle.blurple),
                ui.Button(label="Deletar e Salvar", custom_id=f"DeletarESalvar_{ticketIDAberto}", emoji=apagar, style=disnake.ButtonStyle.red),
            ),
        )
    ]

def _painel_membro_v2(ticketIDAberto: str):
    select = ui.StringSelect(
        placeholder="Escolha uma ação",
        custom_id=f"MemberActions_{ticketIDAberto}",
        options=[
            disnake.SelectOption(label="Adicionar Participante", description="Convide um usuário para o ticket", value=f"add_participant_{ticketIDAberto}", emoji=user),
            disnake.SelectOption(label="Chamar Atendente", description="Notifique o staff responsável", value=f"call_staff_{ticketIDAberto}", emoji=sino)
        ]
    )
    text = (
        f"# {user} Painel do Membro\n"
        "Selecione uma ação abaixo:\n\n"
        f"{mais2} **Adicionar Participante** — Convide alguém para o ticket\n"
        f"{sino} **Chamar Atendente** — Notifique o staff que assumiu seu ticket"
    )
    return [
        ui.Container(
            ui.TextDisplay(text),
            ui.ActionRow(select),
        )
    ]

def _painel_gerenciar_membros_v2(ticketIDAberto: str):
    select_add = disnake.ui.UserSelect(placeholder="Adicionar Membro", custom_id=f"AddMember_{ticketIDAberto}")
    select_rem = disnake.ui.UserSelect(placeholder="Remover Membro", custom_id=f"RemoveMember_{ticketIDAberto}")
    back_btn = ui.Button(label="Voltar", emoji=voltar, custom_id=f"staff_view_btn_{ticketIDAberto}")
    return [
        ui.Container(
            ui.TextDisplay("# Gerenciar Membros\nAdicione ou remova membros do ticket abaixo."),
            ui.ActionRow(select_add),
            ui.ActionRow(select_rem),
            ui.ActionRow(back_btn),
        )
    ]

def _painel_add_participante_v2(ticketIDAberto: str):
    select = disnake.ui.UserSelect(placeholder="Selecione o usuário", custom_id=f"AddParticipant_{ticketIDAberto}")
    return [
        ui.Container(
            ui.TextDisplay("# Adicionar Participante\nSelecione o usuário que deseja convidar para este ticket."),
            ui.ActionRow(select),
            ui.ActionRow(ui.Button(label="Voltar", emoji=voltar, custom_id=f"member_view_btn_{ticketIDAberto}")),
        )
    ]

# ==================================================================================================================== #
#                                              CLASSES DO TICKET (ORIGINAIS + IA)                                      #
# ==================================================================================================================== #

class Ticket():
    class CriarTicket(disnake.ui.Modal):
        def __init__(self):
            components = [
                disnake.ui.TextInput(label="Título", custom_id="name", style=TextInputStyle.short),
                disnake.ui.TextInput(label="Descrição", custom_id="description", required=False, style=TextInputStyle.paragraph),
                disnake.ui.TextInput(label="Banner", custom_id="banner", placeholder="Coloque o URL do banner", required=False, style=TextInputStyle.long),
                disnake.ui.TextInput(label="Ícone", custom_id="icon", placeholder="Coloque o URL do ícone", required=False, style=TextInputStyle.long),
                disnake.ui.TextInput(label="Hex", custom_id="hex", placeholder="#FFFFFF", min_length=7, max_length=7, required=False, style=TextInputStyle.short),
            ]
            super().__init__(title="Criar Ticket", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            name = inter.text_values["name"]
            desc = inter.text_values["description"] or None
            banner = inter.text_values["banner"] or None
            icon = inter.text_values["icon"] or None
            hex_val = inter.text_values["hex"] or None

            def verificar_hex(cor: str) -> str | None:
                if not cor or not re.fullmatch(r"^#(?:[0-9a-fA-F]{6})$", cor): return None
                return "#" + cor[1:].upper()

            if hex_val:
                hex_formatado = verificar_hex(hex_val)
                if not hex_formatado:
                    await inter.response.send_message(f"{negativo} O código hexadecimal fornecido é inválido. Use um formato como `#RRGGBB`.", ephemeral=True)
                    return
                hex_val = hex_formatado

            db = ObterDatabase()
            if len(db) >= 25:
                await inter.response.send_message(f"{negativo} Você não pode ter mais que 25 tickets.", ephemeral=True)
                return

            ticket_id = GerarString()
            db[ticket_id] = {
                "nome": name, "description": desc, "categorias": {},
                "embed": {"hex": hex_val, "banner": banner, "icon": icon},
                "ids": [],
                "ia": {
                    "enabled": False,
                    "api_key": "",
                    "prompt": "Você é um assistente de suporte prestativo e amigável.",
                    "model": "llama-3.3-70b-versatile",
                    "temperature": 0.7
                }
            }
            SalvarDatabase(db)
            embed, components = await Ticket.ObterPainel(inter, ticket_id)
            await inter.response.edit_message("", embed=embed, components=components)

    class EditarTicket(disnake.ui.Modal):
        def __init__(self, ticket_id: str):
            self.ticket_id = ticket_id
            db = ObterDatabase()
            ticket = db.get(ticket_id, {})
            nome = ticket.get("nome", "Sem título")
            descricao = ticket.get("description", "")
            banner = ticket.get("embed", {}).get("banner", "")
            icon = ticket.get("embed", {}).get("icon", "")
            hex_val = ticket.get("embed", {}).get("hex", "#FFFFFF")
            cooldown_val = format_seconds(ticket.get("cooldown_staff", 3600))
            
            components = [
                disnake.ui.TextInput(label="Título", custom_id="name", value=nome, style=TextInputStyle.short),
                disnake.ui.TextInput(label="Descrição", custom_id="description", value=descricao, required=False, style=TextInputStyle.paragraph),
                disnake.ui.TextInput(label="Banner", custom_id="banner", placeholder="Coloque o URL do banner", value=banner, required=False, style=TextInputStyle.long),
                disnake.ui.TextInput(label="Hex", custom_id="hex", placeholder="#FFFFFF", value=hex_val, min_length=7, max_length=7, required=False, style=TextInputStyle.short),
                disnake.ui.TextInput(label="Cooldown Staff (Ex: 1h, 20m, 30s)", custom_id="cooldown_staff", placeholder="Padrão: 60m", value=cooldown_val, required=False, style=TextInputStyle.short),
            ]
            super().__init__(title="Editar Ticket", components=components)
        
        async def callback(self, inter: disnake.ModalInteraction):
            name = inter.text_values["name"]
            desc = inter.text_values["description"] or None
            banner = inter.text_values["banner"] or None
            hex_val = inter.text_values["hex"] or None
            cooldown_input = inter.text_values["cooldown_staff"]

            def verificar_hex(cor: str) -> str | None:
                if not cor or not re.fullmatch(r"^#(?:[0-9a-fA-F]{6})$", cor): return None
                return "#" + cor[1:].upper()

            if hex_val:
                hex_formatado = verificar_hex(hex_val)
                if not hex_formatado:
                    await inter.response.send_message(f"{negativo} O código hexadecimal fornecido é inválido. Use um formato como `#RRGGBB`.", ephemeral=True)
                    return
                hex_val = hex_formatado
            
            db = ObterDatabase()
            if self.ticket_id not in db:
                await inter.response.send_message(f"{negativo} O ticket não foi encontrado!", ephemeral=True)
                return

            db[self.ticket_id]["nome"] = name
            db[self.ticket_id]["description"] = desc
            db[self.ticket_id]["embed"]["hex"] = hex_val
            db[self.ticket_id]["embed"]["banner"] = banner
            db[self.ticket_id]["cooldown_staff"] = parse_time(cooldown_input)

            SalvarDatabase(db)
            embed, components = await Ticket.ObterPainel(inter, self.ticket_id)
            await inter.response.edit_message("", embed=embed, components=components)

    @staticmethod
    async def ObterPainel(inter: disnake.MessageInteraction, ticketID: str):
        ticket = ObterTicket(ticketID)
        if not ticket:
            return await _edit_inter_message(inter, content=f"{negativo} Ticket não encontrado")

        # Helper para emojis com fallback
        def _get_emoji_str(emoji_obj, fallback):
            try:
                if not emoji_obj or str(emoji_obj).startswith(":") or str(emoji_obj).strip() == "":
                    return fallback
                return str(emoji_obj)
            except:
                return fallback

        # Garantir que as variáveis de emoji existem (fallback se não estiverem no CarregarEmojis)
        _msg = globals().get("mensagem", "✉️")
        _emb = globals().get("embedE", "🧩")
        _dir = globals().get("diretorio", "📁")
        _neg = globals().get("negativo", "❌")

        msg_emoji = _get_emoji_str(_msg, "💬")
        embed_emoji = _get_emoji_str(_emb, "🖼️")
        dir_emoji = _get_emoji_str(_dir, "📁")
        neg_emoji = _get_emoji_str(_neg, "❌")

        descricao = f"{ticket['description']}" if ticket.get("description") else f"{neg_emoji} `Não definida`"

        embed = disnake.Embed(
            title="Gerenciar Ticket", description=f"{msg_emoji} **Descrição:**\n{descricao}",
            color=disnake.Color(0x00FFFF), timestamp=datetime.now()
        )
        embed.set_author(name=f"Nome: {ticket['nome']}")
        cooldown_val = format_seconds(ticket.get("cooldown_staff", 3600))
        embed.add_field(
            name=f"{embed_emoji} Informações",
            value=f"""
-# Banner: {ticket["embed"]["banner"] if ticket["embed"]["banner"] else f"{neg_emoji} `Não definido`"}
-# Hex: {ticket["embed"]["hex"] if ticket["embed"]["hex"] else f"{neg_emoji} `Não definido`"}
-# Cooldown: `{cooldown_val}`
            """, inline=True
        )
        embed.add_field(name=f"{dir_emoji} Categorias", value=f"`{len(ticket['categorias'])} categoria(s)`", inline=True)
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon)

        components = [
            [
                disnake.ui.Button(label="Editar", emoji=editar, custom_id=f"EditarTicket_{ticketID}", style=disnake.ButtonStyle.blurple),
                disnake.ui.Button(label="IA", emoji=ia, custom_id=f"IACfg_{ticketID}", style=disnake.ButtonStyle.secondary),
                disnake.ui.Button(label="Categorias", emoji=diretorio, custom_id=f"GerenciarCategoriasTicket_{ticketID}", style=disnake.ButtonStyle.green),
                disnake.ui.Button(label="Apagar", custom_id=f"ApagarTicket_{ticketID}", emoji=apagar, style=disnake.ButtonStyle.red),
            ],
            [
                disnake.ui.Button(label="Enviar", custom_id=f"EnviarTicket_{ticketID}", emoji=arrow, style=disnake.ButtonStyle.blurple),
                disnake.ui.Button(label="Sincronizar", custom_id=f"SincronizarTicket_{ticketID}", emoji=reload),
                disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="GerenciarPainelTicket")
            ]
        ]

        return embed, components

    class IA:
        @staticmethod
        async def ObterPainelIA(inter: disnake.MessageInteraction, ticketID: str):
            ticket = ObterTicket(ticketID)
            ia_cfg = ticket.get("ia", {})
            status = "Ativado" if ia_cfg.get("enabled") else "Desativado"
            style = disnake.ButtonStyle.green if ia_cfg.get("enabled") else disnake.ButtonStyle.red
            
            # Helper para emojis com fallback
            def _get_emoji_str(emoji_obj, fallback):
                try:
                    if not emoji_obj or str(emoji_obj).startswith(":") or str(emoji_obj).strip() == "":
                        return fallback
                    return str(emoji_obj)
                except:
                    return fallback

            _pos = globals().get("positivo", "✅")
            _neg = globals().get("negativo", "❌")
            _rel = globals().get("reload", "🔄")
            _cha = globals().get("chave", "🔑")
            _pro = globals().get("prompt", "💬")
            _blo = globals().get("block", "⛔")
            _tem = globals().get("temperatura", "🌡️")
            _vol = globals().get("voltar", "◀️")

            pos_emoji = _get_emoji_str(_pos, "✅")
            neg_emoji = _get_emoji_str(_neg, "❌")

            # Verifica se a API key está configurada
            api_key = ia_cfg.get("api_key", "")
            api_status = f"{pos_emoji} Configurada" if api_key else f"{neg_emoji} Não configurada"
            
            embed = disnake.Embed(title="Configuração da Inteligência Artificial", description=f"Gerencie a IA para o ticket: **{ticket['nome']}**.", color=0x00FFFF)
            embed.add_field("Status", f"`{status}`", inline=False)
            embed.add_field("API Key", f"`{api_status}`", inline=False)
            embed.add_field("Modelo", f"`{ia_cfg.get('model', 'Não definido')}`", inline=True)
            embed.add_field("Temperatura", f"`{ia_cfg.get('temperature', 'Não definido')}`", inline=True)
            embed.add_field("Prompt do Sistema", f"```{ia_cfg.get('prompt', 'Não definido')}```", inline=False)
            components = [
                [
                    disnake.ui.Button(label=f"{status}", emoji=_rel, custom_id=f"IAToggle_{ticketID}", style=style),
                    disnake.ui.Button(label="API Key", emoji=_cha, custom_id=f"IAApiKey_{ticketID}", style=disnake.ButtonStyle.blurple),
                    disnake.ui.Button(label="Testar API", emoji=_pos, custom_id=f"IATestApi_{ticketID}", style=disnake.ButtonStyle.green),
                ],
                [
                    disnake.ui.Button(label="Prompt", emoji=_pro, custom_id=f"IAPrompt_{ticketID}", style=disnake.ButtonStyle.blurple),
                    disnake.ui.Button(label="Modelo", emoji=_blo, custom_id=f"IAModel_{ticketID}", style=disnake.ButtonStyle.blurple),
                    disnake.ui.Button(label="Temperatura", emoji=_tem, custom_id=f"IATemp_{ticketID}", style=disnake.ButtonStyle.blurple),
                ],
                [
                    disnake.ui.Button(label="Voltar", emoji=_vol, custom_id=f"GerenciarTicket_{ticketID}")
                ]
            ]
            return embed, components

        class SetApiKeyModal(disnake.ui.Modal):
            def __init__(self, ticket_id: str, current_key: str = ""):
                self.ticket_id = ticket_id
                components = [
                    disnake.ui.TextInput(
                        label="API Key do Groq",
                        custom_id="api_key",
                        style=TextInputStyle.short,
                        value=current_key,
                        placeholder="gsk_xxxxxxxxxxxxxxxx",
                        required=True,
                        max_length=100
                    )
                ]
                super().__init__(title="Configurar API Key", components=components)
            
            async def callback(self, inter: disnake.ModalInteraction):
                api_key = inter.text_values["api_key"].strip()
                
                # Testa a API key
                await inter.response.send_message(f"{carregarAnimado} Testando API Key...", ephemeral=True)
                result = await testar_api_groq(api_key)
                
                if result["valid"]:
                    db = ObterDatabase()
                    db[self.ticket_id]["ia"]["api_key"] = api_key
                    SalvarDatabase(db)
                    await inter.edit_original_message(content=f"{positivo} API Key válida e salva com sucesso!")
                else:
                    await inter.edit_original_message(content=f"{negativo} API Key inválida: {result['error']}")

        class SetPromptModal(disnake.ui.Modal):
            def __init__(self, ticket_id: str, current_prompt: str):
                self.ticket_id = ticket_id
                components = [disnake.ui.TextInput(label="Prompt do Sistema da IA", custom_id="prompt", style=TextInputStyle.paragraph, value=current_prompt, max_length=2000)]
                super().__init__(title="Configurar Prompt da IA", components=components)
            async def callback(self, inter: disnake.ModalInteraction):
                db = ObterDatabase()
                db[self.ticket_id]["ia"]["prompt"] = inter.text_values["prompt"]
                SalvarDatabase(db)
                
                # Responde ao modal com uma mensagem efêmera de confirmação.
                await inter.response.send_message(f"{positivo} Prompt atualizado com sucesso.", ephemeral=True)

                # Agora, edita a mensagem original do painel.
           #     try:
         #     $      if inter.message:
               #         embed, components = await Ticket.IA.ObterPainelIA(inter, self.ticket_id)
         # $#     $         await inter.message.edit(embed=embed, components=components)
        #    $    except disnake.NotFound:
             #       print(f"Não foi possível encontrar a mensagem original do painel de IA para editar (ticket {self.ticket_id}).")
              # except Exception as e:
               #    print(f"Ocorreu um erro ao tentar editar a mensagem do painel de IA: {e}")

        class SetTempModal(disnake.ui.Modal):
            def __init__(self, ticket_id: str, current_temp: float):
                self.ticket_id = ticket_id
                components = [disnake.ui.TextInput(label="Temperatura (0.0 a 2.0)", custom_id="temp", style=TextInputStyle.short, value=str(current_temp), max_length=4)]
                super().__init__(title="Configurar Temperatura da IA", components=components)
            async def callback(self, inter: disnake.ModalInteraction):
                try:
                    temp = float(inter.text_values["temp"].replace(",", "."))
                    if not (0.0 <= temp <= 2.0): raise ValueError
                except ValueError:
                    await inter.response.send_message("Temperatura inválida. Deve ser um número entre 0 e 2 (ex: 0.7).", ephemeral=True)
                    return
                
                db = ObterDatabase()
                db[self.ticket_id]["ia"]["temperature"] = temp
                SalvarDatabase(db)
                
                # Responde ao modal com uma mensagem efêmera de confirmação.
                await inter.response.send_message(f"{positivo} Temperatura definida como `{temp}`.", ephemeral=True)

                # Agora, edita a mensagem original do painel.
          #      try:
             #       if inter.message:
                #        embed, components = await Ticket.IA.ObterPainelIA(inter, self.ticket_id)
            #            await inter.message.edit(embed=embed, components=components)
         #       except disnake.NotFound:
               #     print(f"Não foi possível encontrar a mensagem original do painel de IA para editar (ticket {self.ticket_id}).")
         #       except Exception as e:
                #    print(f"Ocorreu um erro ao tentar editar a mensagem do painel de IA: {e}")

    @staticmethod
    async def ApagarTicket(ticketID: str):
        db = ObterDatabase()
        if ticketID in db:
            del db[ticketID]
            SalvarDatabase(db)

    @staticmethod
    async def EnviarMensagem(inter: disnake.MessageInteraction, ticketID: str):
        embed_loading = disnake.Embed(
            title=f"{carregarAnimado} Aguarde...",
            description=f"{carregarAnimado} Estamos enviando sua mensagem.",
            color=disnake.Color.orange(),
            timestamp=datetime.now()
        )
        await inter.response.edit_message(embed=embed_loading, components=[])
        channelID = inter.values[0]
        channel = inter.guild.get_channel(int(channelID))
        if channel is None:
            try:
                channel = await inter.guild.fetch_channel(int(channelID))
            except Exception:
                channel = None
        try:
            if channel is None:
                raise ValueError(f"Canal inválido ou não encontrado: {channelID}")

            me = inter.guild.me
            if me is not None:
                perms = channel.permissions_for(me)
                missing = []
                if not perms.view_channel:
                    missing.append("ver o canal")
                if not perms.send_messages:
                    missing.append("enviar mensagens")
                if not perms.embed_links:
                    missing.append("enviar embeds")
                if not perms.use_external_emojis:
                    missing.append("usar emojis externos")
                if missing:
                    raise disnake.Forbidden(channel=channel, response=None)

            embed, components = GerarMensagemTicket(inter, ticketID)
            msg = await channel.send(embed=embed, components=components)
        except disnake.Forbidden as e:
            embed_fail = disnake.Embed(
                title=f"{negativo} Falha ao enviar",
                description=(
                    f"{negativo} Não foi possível enviar a mensagem para o canal.\n\n"
                    f"{warn} Verifique as permissões do bot no canal selecionado (Ver Canal / Enviar Mensagens / Inserir Links)."
                ),
                color=disnake.Color.red(),
                timestamp=datetime.now(),
            )
            return await _edit_inter_message(inter, embed=embed_fail, components=[])
        except Exception as e:
            embed_fail = disnake.Embed(
                title=f"{negativo} Falha ao enviar",
                description=f"Não foi possível enviar a mensagem para o canal.\n\n**Erro:** `{e}`",
                color=disnake.Color.red(),
                timestamp=datetime.now()
            )
            return await _edit_inter_message(inter, embed=embed_fail, components=[])

        db = ObterDatabase()
        db[ticketID]["ids"].append(f"{channelID}_{msg.id}")
        SalvarDatabase(db)
        await _edit_inter_message(
            inter,
            content=f"{positivo} Mensagem enviada para o canal: {channel.jump_url} | {msg.jump_url}",
            embed=None,
            components=[],
        )

    class Categorias():
        class CriarCategoria(disnake.ui.Modal):
            def __init__(self, ticket_id: str):
                self.ticket_id = ticket_id
                components = [
                    disnake.ui.TextInput(label="Nome", placeholder="Suporte", custom_id="name", style=TextInputStyle.short, max_length=50),
                    disnake.ui.TextInput(label="Descrição", custom_id="description", placeholder="Irá aparecer quando o usuário abrir o Ticket", required=False, max_length=1024, style=TextInputStyle.paragraph),
                    disnake.ui.TextInput(label="Pré Descrição", custom_id="pre-description", max_length=100, placeholder="Irá aparecer no dropdown do Ticket", style=TextInputStyle.paragraph, required=False),
                    disnake.ui.TextInput(label="Emoji", placeholder="Emoji da categoria no dropdown", custom_id="emoji", required=False, style=TextInputStyle.short),
                ]
                super().__init__(title="Criar Categoria", components=components)
            async def callback(self, inter: disnake.ModalInteraction):
                db = ObterDatabase()
                nome = inter.text_values["name"]
                descricao = inter.text_values["description"]
                pre_descricao = inter.text_values["pre-description"]
                emoji = inter.text_values["emoji"]
                categoriaID = GerarString()
                db[self.ticket_id]["categorias"][categoriaID] = {"nome": nome, "descricao": descricao if descricao else None, "pre_descricao": pre_descricao if pre_descricao else None, "emoji": emoji if emoji else None}
                SalvarDatabase(db)
                embed, components = await Ticket.Categorias.ObterPainelCategoria(self.ticket_id, categoriaID)
                await inter.response.edit_message("", embed=embed, components=components)

        class EditarCategoria(disnake.ui.Modal):
            def __init__(self, ticket_id: str, categoria_id: str):
                self.ticket_id = ticket_id
                self.categoria_id = categoria_id
                db = ObterDatabase()
                categoria = db.get(ticket_id, {}).get("categorias", {}).get(categoria_id, {})
                components = [
                    disnake.ui.TextInput(label="Nome", placeholder="Suporte", custom_id="name", style=TextInputStyle.short, max_length=50, value=categoria.get("nome", "")),
                    disnake.ui.TextInput(label="Descrição", custom_id="description", placeholder="Irá aparecer quando o usuário abrir o Ticket", required=False, max_length=1024, style=TextInputStyle.paragraph, value=categoria.get("descricao", "") or ""),
                    disnake.ui.TextInput(label="Pré Descrição", custom_id="pre-description", max_length=100, placeholder="Irá aparecer no dropdown do Ticket", style=TextInputStyle.paragraph, required=False, value=categoria.get("pre_descricao", "") or ""),
                    disnake.ui.TextInput(label="Emoji", placeholder="Emoji da categoria no dropdown", custom_id="emoji", required=False, style=TextInputStyle.short, value=categoria.get("emoji", "") or ""),
                ]
                super().__init__(title="Editar Categoria", components=components)
            async def callback(self, inter: disnake.ModalInteraction):
                db = ObterDatabase()
                nome = inter.text_values.get("name", "")
                descricao = inter.text_values.get("description", "")
                pre_descricao = inter.text_values.get("pre-description", "")
                emoji = inter.text_values.get("emoji", "")
                db[self.ticket_id]["categorias"][self.categoria_id] = {"nome": nome, "descricao": descricao if descricao else None, "pre_descricao": pre_descricao if pre_descricao else None, "emoji": emoji if emoji else None}
                SalvarDatabase(db)
                embed, components = await Ticket.Categorias.ObterPainelCategoria(self.ticket_id, self.categoria_id)
                await inter.response.edit_message("", embed=embed, components=components)

        @staticmethod
        async def ObterPainelGerenciarCategorias(ticketID: str):
            db = ObterDatabase()
            ticket = ObterTicket(ticketID)
            options = []
            for categoriaID, categoriaData in ticket.get("categorias", {}).items():
                nome = categoriaData.get("nome", "Sem Nome")
                preDesc = categoriaData.get("pre_descricao")
                emoji = categoriaData.get("emoji")
                if not emoji: emoji = diretorio
                if not preDesc: preDesc = "Sem descrição"
                options.append(disnake.SelectOption(label=nome, value=categoriaID, description=preDesc, emoji=emoji))
            if len(options) == 0:
                options.append(disnake.SelectOption(label="Nenhuma categoria criada", value="placeholder"))
            components = [
                disnake.ui.StringSelect(placeholder="Selecione uma categoria para gerenciar", custom_id=f"GerenciarCategoriasTicket_{ticketID}", options=options, disabled=False if len(ticket["categorias"]) > 0 else True),
                disnake.ui.Button(label="Criar Categoria", emoji=mais2, custom_id=f"CriarCategoria_{ticketID}", style=disnake.ButtonStyle.green),
                disnake.ui.Button(label="Voltar", emoji=voltar, custom_id=f"GerenciarTicket_{ticketID}")
            ]
            return components
            
        @staticmethod
        async def ObterPainelCategoria(ticketID: str, categoriaID: str):
            categoria = ObterCategoria(ticketID, categoriaID)
            ticket = ObterTicket(ticketID)
            if not categoria: return None, None
            predesc = categoria["pre_descricao"] if categoria.get("pre_descricao") else f"{negativo} `Não definido`"
            descricao = categoria["descricao"] if categoria.get("descricao") else f"{negativo} `Não definido`"
            emoji = categoria["emoji"] if categoria.get("emoji") else f"{negativo} `Não definido`"
            embed = disnake.Embed(title="Gerenciar Categoria", description=f"**{mensagem} Pré-descrição:**\n{predesc}\n\n**{mensagem} Descrição:**\n{descricao}", color=disnake.Color(0x00FFFF), timestamp=datetime.now())
            embed.set_author(name=f"Nome: {ticket['nome']} | Categoria: {categoria['nome']}")
            embed.add_field(name=f"{config2} Informações:", value=f"""-# Pré-descrição: aparece na Dropdown da mensagem do Ticket\n-# Descrição: aparece no canal quando a categoria é criada""", inline=False)
            embed.add_field(name=f"{embedE} Informações da categoria", value=f"""`{ticket["nome"]}`\n`{categoria["nome"]}`""", inline=True)
            embed.add_field(name=f"{embedE} Emoji", value=f"{emoji}", inline=True)
            components = [
                disnake.ui.Button(label="Editar", emoji=editar, custom_id=f"EditarCategoria_{ticketID}_{categoriaID}", style=disnake.ButtonStyle.blurple),
                disnake.ui.Button(label="Apagar", custom_id=f"ApagarCategoria_{ticketID}_{categoriaID}", emoji=apagar, style=disnake.ButtonStyle.red),
                disnake.ui.Button(label="Voltar", custom_id=f"GerenciarCategoriasTicket_{ticketID}", emoji=voltar)
            ]
            return embed, components

        @staticmethod
        async def ApagarCategoria(ticketID: str, categoriaID: str):
            db = ObterDatabase()
            if categoriaID in db[ticketID]["categorias"]:
                del db[ticketID]["categorias"][categoriaID]
                SalvarDatabase(db)

class Abertura():
    def VerificarTicketAberto(userID: int):
        ticketsAbertos = ObterTicketsAbertos()
        for ticketData in ticketsAbertos.values():
            if ticketData["server"]["userID"] == userID: return True
        return False

    @staticmethod
    async def AbrirTicket(inter: disnake.MessageInteraction, ticketID: str, categoriaID: str):
        status_message = None
        try:
            if not inter.response.is_done():
                await inter.response.send_message(f"{carregarAnimado} Abrindo seu ticket", ephemeral=True)
            else:
                status_message = await inter.followup.send(f"{carregarAnimado} Abrindo seu ticket", ephemeral=True)
        except Exception:
            pass

        async def _update_status(**kwargs):
            nonlocal status_message
            try:
                if status_message is not None:
                    return await status_message.edit(**kwargs)
            except Exception:
                pass
            try:
                return await inter.edit_original_response(**kwargs)
            except Exception:
                return None
        ticket_data = ObterTicket(ticketID)
        categoria = ObterCategoria(ticketID, categoriaID)

        if not categoria or not ticket_data:
            await _update_status(content=f"{negativo} O ticket/categoria não foram encontrados")
            return
        if Abertura.VerificarTicketAberto(int(inter.user.id)):
            await _update_status(content=f"{negativo} Você já possui um ticket aberto.")
            return

        ticketIDAberto = GerarString()
        try:
            topic = await inter.channel.create_thread(
                name=f"{categoria['nome']}・{inter.user.name}・{inter.user.id}",
                type=disnake.ChannelType.private_thread, invitable=False
            )
        except Exception as e:
            await _update_status(content=f"{negativo} Não foi possível criar o canal do ticket. Erro: {e}")
            return
            
        # Em alguns servidores, o canal onde a thread é criada possui permissões bem restritas.
        # Para thread privada funcionar, o autor precisa:
        # - Ser membro da thread (add_user)
        # - Ter permissão no canal pai para enviar mensagens em threads
        # - Ter permissão de anexar arquivos / embeds (se quiser enviar mídias/links)
        missing_perms = []
        try:
            parent_perms = inter.channel.permissions_for(inter.user)
            if not getattr(parent_perms, "send_messages_in_threads", False):
                missing_perms.append("Enviar mensagens em threads")
            if not getattr(parent_perms, "attach_files", False):
                missing_perms.append("Anexar arquivos")
            if not getattr(parent_perms, "embed_links", False):
                missing_perms.append("Inserir links")
        except Exception:
            pass

        try:
            await topic.add_user(inter.user)
        except Exception:
            # Se falhar, normalmente é falta de permissão do bot ou o usuário sem permissão no canal pai.
            # Mantemos o ticket, mas avisamos via status.
            if not missing_perms:
                missing_perms.append("Adicionar o usuário na thread")

        if missing_perms:
            try:
                await _update_status(
                    content=(
                        f"{warn} Seu ticket foi criado, mas você não tem permissão suficiente para enviar mensagens/mídias.\n"
                        f"Permissões faltando no canal onde o ticket é criado: `{' / '.join(missing_perms)}`\n\n"
                        f"{positivo} Um staff deve ajustar as permissões do canal pai para você conseguir falar no ticket."
                    )
                )
            except Exception:
                pass

        if not isinstance(ticket_data, dict):
             print(f"DEBUG: ticket_data is not a dict! Value: {ticket_data} (Type: {type(ticket_data)})")
             print(f"DEBUG: ticketID: {ticketID}")
             await _update_status(content=f"{negativo} Erro interno: os dados do ticket são inválidos.")
             return

        ia_enabled = ticket_data.get("ia", {}).get("enabled", False)
        ticketsAbertos = ObterTicketsAbertos()
        
        ticketsAbertos[ticketIDAberto] = {
            "ticketID": ticketID, "categoriaID": categoriaID,
            "server": {"userID": inter.user.id, "topicID": topic.id},
            "ia": {"enabled": ia_enabled, "assumed": False},
            "opened_at": datetime.now().timestamp()
        }
        SalvarTicketsAbertos(ticketsAbertos)

        with open("Database/Server/cargos.json", "r", encoding="utf-8-sig") as f:
            cargos = json.load(f)
        suporte_id = cargos.get("suporte", "")
        suporte_cargo = f"<@&{suporte_id}>" if suporte_id else ""
        
        hex_color = ticket_data["embed"].get("hex")
        cor = int(hex_color.lstrip("#"), 16) if hex_color else 0x00FFFF
        
        _, componentes_controle = Abertura.ObterPainelAtendimento(inter.guild, ticketIDAberto)

        ping_txt = (f"{suporte_cargo} {inter.user.mention}").strip()
        if ping_txt:
            try:
                await topic.send(ping_txt)
            except Exception:
                pass
        msg_painel = await topic.send(components=componentes_controle)
        try:
            await msg_painel.pin()
        except: pass

        if ia_enabled:
            await topic.send(f"Olá {inter.user.mention}, sou um assistente de IA e estou aqui para uma primeira análise do seu caso. Por favor, descreva seu problema detalhadamente.")

        await _update_status(content=f"{positivo} Seu Ticket foi aberto em {topic.mention}", components=[disnake.ui.Button(label="Acessar", url=topic.jump_url, emoji=link)])

        embed_log = disnake.Embed(title="Ticket Aberto", color=0x34d399, timestamp=datetime.now())
        embed_log.add_field(name=f"{user} Usuário", value=f"{inter.user.mention} (`{inter.user.id}`)", inline=True)
        embed_log.add_field(name=f"{diretorio} Categoria", value=f"`{categoria['nome']}`", inline=True)
        embed_log.add_field(name=f"{clock} Aberto em", value=disnake.utils.format_dt(datetime.now(), 'F'), inline=False)
        embed_log.add_field(name=f"{canalText} Canal", value=f"{topic.mention}", inline=False)
        
        await EnviarLogTicket(inter.guild, embed_log, components=[disnake.ui.Button(label="Acessar", url=topic.jump_url, emoji=link)])

    @staticmethod
    def ObterPainelAtendimento(guild, ticketIDAberto):
        ticket_aberto = ObterTicketAberto(ticketIDAberto)
        if not ticket_aberto:
            return None, None

        ticketID = ticket_aberto["ticketID"]
        categoriaID = ticket_aberto["categoriaID"]
        userID = ticket_aberto["server"]["userID"]
        user_mention = f"<@{userID}>"
        
        ticket_data = ObterTicket(ticketID)
        categoria = ObterCategoria(ticketID, categoriaID)
        
        hex_color = ticket_data["embed"].get("hex")
        cor = int(hex_color.lstrip("#"), 16) if hex_color else 0x00FFFF
        
        assumed_by = ticket_aberto.get("assumed_by")

        opened_at_ts = int(ticket_aberto.get('opened_at', datetime.now().timestamp()))
        assumed_txt = f"<@{assumed_by}>" if assumed_by else "Não assumido"

        header = (
            f"# {editar} Atendimento: {categoria['nome']}\n\n"
            f"Olá {user_mention}, seja bem-vindo(a) ao seu ticket!\n\n"
            "Para agilizar o seu atendimento, por favor, **descreva detalhadamente o seu problema ou dúvida** abaixo.\n\n"
            f"{user} **Solicitante:** {user_mention}\n"
            f"{diretorio} **Categoria:** `{categoria['nome']}`\n"
            f"{clock} **Aberto em:** <t:{opened_at_ts}:F>\n"
            f"{safety} **Assumido por:** {assumed_txt}\n\n"
            "> *Lembre-se: O atendimento é privado e seguro.*"
        )

        select_painel = ui.StringSelect(
            placeholder="Selecione uma opção do painel",
            custom_id=f"TicketOptionsPanel_{ticketIDAberto}",
            options=[
                disnake.SelectOption(label="Painel Staff", description="Ferramentas exclusivas para a equipe", value=f"staff_view_{ticketIDAberto}", emoji=staff),
                disnake.SelectOption(label="Painel Membro", description="Opções disponíveis para você", value=f"member_view_{ticketIDAberto}", emoji=user)
            ]
        )

        assumir_label = "Assumido" if assumed_by else "Assumir Ticket"
        assumir_disabled = True if assumed_by else False
        assumir_style = disnake.ButtonStyle.secondary if not assumed_by else disnake.ButtonStyle.gray

        componentes_controle = [
            ui.Container(
                ui.TextDisplay(header),
                ui.ActionRow(select_painel),
                ui.ActionRow(
                    ui.Button(label="Notificar", emoji=sino, custom_id=f"NotifyUser_{ticketIDAberto}", style=disnake.ButtonStyle.blurple),
                    ui.Button(label="Renomear", emoji=editar, custom_id=f"RenomearTicketAberto_{ticketIDAberto}", style=disnake.ButtonStyle.green),
                    ui.Button(label=assumir_label, emoji=safety, custom_id=f"AssumirTicket_{ticketIDAberto}", style=assumir_style, disabled=assumir_disabled)
                ),
                ui.ActionRow(
                    ui.Button(label="Deletar e Salvar", custom_id=f"DeletarESalvar_{ticketIDAberto}", emoji=apagar, style=disnake.ButtonStyle.red)
                ),
            )
        ]
        
        
        return None, componentes_controle

class TicketCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def verificar_permissao_staff(self, member: disnake.Member):
        try:
            with open("Database/Server/cargos.json", "r", encoding="utf-8-sig") as f:
                cargos = json.load(f)
            
            # Verifica cargo de suporte
            suporte_cargo_id = cargos.get("suporte")
            if suporte_cargo_id:
                suporte_role = member.guild.get_role(int(suporte_cargo_id))
                if suporte_role and suporte_role in member.roles:
                    return True
            
            # Verifica cargo de administrador
            admin_cargo_id = cargos.get("administrador")
            if admin_cargo_id:
                admin_role = member.guild.get_role(int(admin_cargo_id))
                if admin_role and admin_role in member.roles:
                    return True
            
            return False
        except:
            return False

    @commands.Cog.listener("on_message")
    async def on_ticket_message(self, message: disnake.Message):
        if message.author.bot or not message.guild or not isinstance(message.channel, disnake.Thread):
            return

        tickets_abertos = ObterTicketsAbertos()
        ticket_info, ticket_aberto_id = None, None
        for tid, tinfo in tickets_abertos.items():
            if tinfo.get("server", {}).get("topicID") == message.channel.id:
                ticket_info, ticket_aberto_id = tinfo, tid
                break
        if not ticket_info: return

        if self.verificar_permissao_staff(message.author):
            if not ticket_info.get("ia", {}).get("assumed"):
                # Apenas avisa se a IA estava realmente habilitada
                if ticket_info.get("ia", {}).get("enabled"):
                    ticket_info["ia"]["assumed"] = True
                    SalvarTicketsAbertos(tickets_abertos)
                    embed = disnake.Embed(title="Atendimento Assumido", description=f"{message.author.mention} assumiu este ticket. A IA foi desativada.", color=disnake.Color.orange())
                    components = [disnake.ui.Button(label="Resumir Atendimento", custom_id=f"SummarizeAI_{ticket_aberto_id}", emoji=ia)]
                    await message.channel.send(embed=embed, components=components)
                    
                    # Log
                    embed_log = disnake.Embed(title="Atendimento Assumido", description=f"O staff {message.author.mention} assumiu o atendimento do ticket {message.channel.mention} ao enviar uma mensagem.", color=disnake.Color.orange(), timestamp=datetime.now())
                    embed_log.add_field(name="Ticket", value=message.channel.mention, inline=True)
                    embed_log.add_field(name="Staff", value=message.author.mention, inline=True)
                    await EnviarLogTicket(message.guild, embed_log)
            return

        if not ticket_info.get("ia", {}).get("enabled") or ticket_info.get("ia", {}).get("assumed"):
            return

        if ticket_info.get("server", {}).get("userID") == message.author.id:
            async with message.channel.typing():
                ticket_config = ObterTicket(ticket_info["ticketID"])
                if not ticket_config:
                    return
                ia_config = ticket_config.get("ia", {})
                api_key = ia_config.get("api_key", "")
                
                if not api_key:
                    return
                
                client = get_grok_client(api_key)
                if not client: return
                try:
                    history = await message.channel.history(limit=20).flatten()
                    history.reverse()
                    messages_for_api = [{"role": "system", "content": ia_config.get("prompt", "Você é um assistente de suporte prestativo.")}]
                    for msg in history:
                        if msg.embeds and "Atendimento Assumido" in msg.embeds[0].title:
                            messages_for_api = [{"role": "system", "content": ia_config.get("prompt", "Você é um assistente de suporte prestativo.")}]
                            continue
                        role = "assistant" if msg.author.bot else "user"
                        messages_for_api.append({"role": role, "content": msg.content})
                    chat_completion = await asyncio.to_thread(client.chat.completions.create, messages=messages_for_api, model=ia_config.get("model", "llama-3.3-70b-versatile"), temperature=ia_config.get("temperature", 0.7))
                    response = chat_completion.choices[0].message.content
                    await message.channel.send(response)
                except Exception as e:
                    print(f"Erro na API Grok: {e}")
                    await message.channel.send("Ocorreu um erro ao processar sua solicitação com a IA.")

    class RenomearTicketModal(disnake.ui.Modal):
        def __init__(self, thread: disnake.Thread):
            self.thread = thread
            partes_nome = thread.name.split('・')
            self.sufixo = ""
            if len(partes_nome) >= 3:
                self.sufixo = f"・{partes_nome[-2].strip()}・{partes_nome[-1].strip()}"

            components = [
                disnake.ui.TextInput(
                    label="Novo nome do Ticket",
                    custom_id="novo_nome",
                    style=TextInputStyle.short,
                    placeholder="Digite o novo título aqui...",
                    max_length=50
                )
            ]
            super().__init__(title="Renomear Ticket", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            novo_titulo = inter.text_values["novo_nome"].strip()
            novo_nome_canal = f"{novo_titulo}{self.sufixo}"
            
            await inter.response.defer(ephemeral=True)
            try:
                await self.thread.edit(name=novo_nome_canal)
                
                # Sincronizar nome da call se existir
                tickets_abertos = ObterTicketsAbertos()
                ticket_aberto_id = None
                for tid, tinfo in tickets_abertos.items():
                    if tinfo.get("server", {}).get("topicID") == self.thread.id:
                        ticket_aberto_id = tid
                        break
                
                if ticket_aberto_id and "voiceChannelID" in tickets_abertos[ticket_aberto_id]:
                    vc_id = tickets_abertos[ticket_aberto_id]["voiceChannelID"]
                    vc = inter.guild.get_channel(int(vc_id))
                    if vc:
                        try:
                            await vc.edit(name=novo_nome_canal)
                        except: pass

                await inter.edit_original_response(f"{positivo} Ticket renomeado para: `{novo_nome_canal}`")
                
                # Log
                embed_log = disnake.Embed(title="Ticket Renomeado", description=f"O staff {inter.author.mention} renomeou o ticket {self.thread.mention}.", color=disnake.Color.blue(), timestamp=datetime.now())
                embed_log.add_field(name="Novo Nome", value=f"`{novo_nome_canal}`")
                await EnviarLogTicket(inter.guild, embed_log)
            except Exception as e:
                await inter.edit_original_response(f"{negativo} Não foi possível renomear o ticket. Erro: {e}")

    @commands.Cog.listener("on_button_click")
    async def TicketButtonListener(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id

        if custom_id.startswith("ConfirmDeleteAllTickets_"):
            author_id = custom_id.replace("ConfirmDeleteAllTickets_", "")

            if str(inter.author.id) != str(author_id):
                return await inter.response.send_message(
                    f"{negativo} Apenas quem solicitou a confirmação pode clicar aqui.",
                    ephemeral=True
                )

            if not verificar_owner(inter.author.id):
                embed_negado = disnake.Embed(
                    title=f"{negativo} Acesso negado",
                    description=f"{warn} Apenas o **owner** pode executar esta ação.",
                    color=disnake.Color.red(),
                    timestamp=datetime.now()
                )
                await inter.response.send_message(embed=embed_negado, ephemeral=True)

                embed_log = disnake.Embed(
                    title="Tentativa negada (botão) — Deletar todos os tickets",
                    color=disnake.Color.red(),
                    timestamp=datetime.now()
                )
                embed_log.add_field(name=f"{user} Usuário", value=f"{inter.author.mention} (`{inter.author.id}`)", inline=True)
                await EnviarLogTicket(inter.guild, embed_log)
                return

            embed_loading = disnake.Embed(
                title=f"{carregarAnimado} Processando...",
                description=f"{carregarAnimado} Deletando todos os tickets abertos...",
                color=disnake.Color.orange(),
                timestamp=datetime.now()
            )
            await inter.response.edit_message(embed=embed_loading, components=[])

            tickets_db = ObterTicketsAbertos()
            if not tickets_db or len(tickets_db) == 0:
                embed_vazio = disnake.Embed(
                    title=f"{negativo} Nenhum ticket encontrado",
                    description=f"{ticket} No momento, **não há nenhum ticket aberto** para deletar.",
                    color=disnake.Color.blurple(),
                    timestamp=datetime.now()
                )
                embed_vazio.set_footer(text=f"{inter.guild.name}", icon_url=inter.guild.icon.url if inter.guild.icon else None)
                await _edit_inter_message(inter, embed=embed_vazio, components=[])

                embed_log = disnake.Embed(
                    title="Limpeza geral de tickets — Sem tickets",
                    color=disnake.Color.greyple(),
                    timestamp=datetime.now()
                )
                embed_log.add_field(name=f"{user} Owner", value=f"{inter.author.mention} (`{inter.author.id}`)", inline=True)
                await EnviarLogTicket(inter.guild, embed_log)
                return
            total = len(tickets_db)
            deletados = 0
            falhas = 0
            detalhes_falhas = []

            for ticket_id, info in list(tickets_db.items()):
                topic_id = None
                try:
                    topic_id = int(info.get("server", {}).get("topicID"))
                except Exception:
                    topic_id = None

                # Antes de deletar, tenta gerar transcript/log e avisar o usuário via DM
                try:
                    user_id = info.get("server", {}).get("userID")
                    ticketID_ref = info.get("ticketID")
                    categoriaID_ref = info.get("categoriaID")
                    
                    category_name = "Desconhecida"
                    try:
                        categoria_cfg = ObterCategoria(ticketID_ref, categoriaID_ref) if ticketID_ref and categoriaID_ref else None
                        if categoria_cfg and isinstance(categoria_cfg, dict):
                            category_name = categoria_cfg.get("nome") or category_name
                    except Exception:
                        pass

                    thread_for_export = None
                    try:
                        thread_for_export = self.bot.get_channel(topic_id) if topic_id else None
                        if thread_for_export is None and topic_id:
                            thread_for_export = await self.bot.fetch_channel(topic_id)
                    except Exception:
                        thread_for_export = None

                    file_log = None
                    if thread_for_export is not None:
                        try:
                            transcript_html = await generate_transcript(thread_for_export, self.bot)
                            if transcript_html:
                                file_log = disnake.File(
                                    io.BytesIO(transcript_html.encode("utf-8")),
                                    filename=f"transcript-{ticket_id}.html",
                                )
                        except Exception as e:
                            print(f"Erro ao gerar transcript (deltickets) {ticket_id}: {e}")

                    try:
                        embed_ticket_log = disnake.Embed(
                            title="Ticket Finalizado — Sobrecarga",
                            description=(
                                f"{warn} Este ticket foi encerrado automaticamente devido a **sobrecarregamento total** do sistema.\n"
                                f"{clock} Encerrado em: {disnake.utils.format_dt(datetime.now(), 'F')}"
                            ),
                            color=disnake.Color.red(),
                            timestamp=datetime.now(),
                        )
                        if user_id:
                            embed_ticket_log.add_field(name=f"{user} Usuário", value=f"<@{user_id}> (`{user_id}`)", inline=True)
                        embed_ticket_log.add_field(name=f"{diretorio} Categoria", value=f"`{category_name}`", inline=True)
                        embed_ticket_log.add_field(name=f"{canalText} Ticket", value=f"`{ticket_id}`", inline=True)
                        await EnviarLogTicket(inter.guild, embed_ticket_log, file=file_log)
                    except Exception:
                        pass

                    if user_id:
                        try:
                            user_target = await self.bot.fetch_user(int(user_id))
                        except Exception:
                            user_target = None

                        if user_target:
                            try:
                                embed_dm = disnake.Embed(
                                    title=f"{warn} Atendimento Pausado — Sobrecarga Total",
                                    description=(
                                        f"Olá **{user_target.name}**!\n\n"
                                        "No momento estamos com **sobrecarregamento total** e, para organizar a fila de atendimento, "
                                        "**todos os tickets abertos foram encerrados automaticamente**.\n\n"
                                        "Se você ainda precisar de ajuda, abra um novo ticket e descreva seu caso novamente."
                                    ),
                                    color=disnake.Color.orange(),
                                    timestamp=datetime.now(),
                                )
                                embed_dm.add_field(name=f"{diretorio} Categoria", value=f"```{category_name}```", inline=False)
                                embed_dm.add_field(name=f"{clock} Encerrado", value=f"{disnake.utils.format_dt(datetime.now(), 'R')}", inline=False)
                                embed_dm.set_footer(
                                    text=f"Equipe de Suporte - {inter.guild.name}",
                                    icon_url=inter.guild.icon.url if inter.guild.icon else None,
                                )

                                # Tenta montar um link para reabrir pelo painel do ticket
                                panel_url = None
                                try:
                                    ticket_data_ref = ObterTicket(ticketID_ref) if ticketID_ref else None
                                    if ticket_data_ref and isinstance(ticket_data_ref, dict) and ticket_data_ref.get("ids"):
                                        last_id = ticket_data_ref["ids"][-1]
                                        cid, mid = last_id.split("_")
                                        panel_url = f"https://discord.com/channels/{inter.guild.id}/{cid}/{mid}"
                                except Exception:
                                    panel_url = None

                                if not panel_url:
                                    try:
                                        with open("Database/Server/canais.json", "r", encoding="utf-8-sig") as f:
                                            canais = json.load(f)
                                        tickets_channel_id = canais.get("tickets")
                                        tickets_channel = inter.guild.get_channel(int(tickets_channel_id)) if tickets_channel_id else None
                                        if tickets_channel:
                                            panel_url = tickets_channel.jump_url
                                    except Exception:
                                        panel_url = None

                                components_dm = []
                                if panel_url:
                                    components_dm.append(
                                        disnake.ui.Button(
                                            label="Abrir Ticket Novamente",
                                            url=panel_url,
                                            style=disnake.ButtonStyle.link,
                                            emoji=ticket,
                                        )
                                    )

                                await user_target.send(embed=embed_dm, components=components_dm)
                            except Exception:
                                pass
                except Exception:
                    pass

                try:
                    voice_id = info.get("voiceChannelID")
                    if voice_id:
                        vc = inter.guild.get_channel(int(voice_id))
                        if vc:
                            try:
                                await vc.delete()
                            except Exception:
                                pass
                except Exception:
                    pass

                try:
                    thread = self.bot.get_channel(topic_id) if topic_id else None
                    if thread:
                        await thread.delete()
                    deletados += 1
                    del tickets_db[ticket_id]
                except Exception as e:
                    falhas += 1
                    detalhes_falhas.append(f"`{ticket_id}`: {str(e)[:120]}")

            try:
                SalvarTicketsAbertos(tickets_db)
            except Exception:
                pass

            embed_resultado = disnake.Embed(
                title=f"{positivo} Limpeza concluída",
                description=f"{ticket} Tickets encontrados: `{total}`\n{apagar} Tickets deletados: `{deletados}`\n{negativo} Falhas: `{falhas}`",
                color=disnake.Color.green() if falhas == 0 else disnake.Color.orange(),
                timestamp=datetime.now()
            )
            embed_resultado.set_footer(text=f"{inter.guild.name}", icon_url=inter.guild.icon.url if inter.guild.icon else None)
            await _edit_inter_message(inter, embed=embed_resultado, components=[])

            embed_log = disnake.Embed(
                title="Limpeza geral de tickets",
                color=disnake.Color.orange(),
                timestamp=datetime.now()
            )
            embed_log.add_field(name=f"{user} Owner", value=f"{inter.author.mention} (`{inter.author.id}`)", inline=True)
            embed_log.add_field(name=f"{ticket} Total", value=f"`{total}`", inline=True)
            embed_log.add_field(name=f"{apagar} Deletados", value=f"`{deletados}`", inline=True)
            embed_log.add_field(name=f"{negativo} Falhas", value=f"`{falhas}`", inline=True)

            if detalhes_falhas:
                embed_log.add_field(
                    name=f"{warn} Detalhes (parcial)",
                    value="\n".join(detalhes_falhas[:10]),
                    inline=False
                )

            await EnviarLogTicket(inter.guild, embed_log)
            return

        elif custom_id.startswith("CancelDeleteAllTickets_"):
            author_id = custom_id.replace("CancelDeleteAllTickets_", "")
            if str(inter.author.id) != str(author_id):
                return await inter.response.send_message(
                    f"{negativo} Apenas quem solicitou a confirmação pode cancelar.",
                    ephemeral=True
                )

            embed_cancelado = disnake.Embed(
                title=f"{voltar} Ação cancelada",
                description=f"{positivo} Nenhum ticket foi deletado.",
                color=disnake.Color.green(),
                timestamp=datetime.now()
            )
            await inter.response.edit_message(embed=embed_cancelado, components=[])

            embed_log = disnake.Embed(
                title="Limpeza geral de tickets — Cancelada",
                color=disnake.Color.greyple(),
                timestamp=datetime.now()
            )
            embed_log.add_field(name=f"{user} Owner", value=f"{inter.author.mention} (`{inter.author.id}`)", inline=True)
            await EnviarLogTicket(inter.guild, embed_log)
            return

        if custom_id.startswith("VoltarMainPanel_"):
            # Este botão geralmente serve para fechar o painel efêmero ou dar instruções
            components = [
                ui.Container(
                    ui.TextDisplay("Painel finalizado. Use o menu no canal do ticket para abrir novamente."),
                )
            ]
            await inter.response.edit_message(components=components)
        
        elif custom_id.startswith("staff_view_btn_"):
            # Volta para a visualização inicial do painel staff
            ticketIDAberto = custom_id.replace("staff_view_btn_", "")
            ticket_aberto = ObterTicketAberto(ticketIDAberto)
            if not ticket_aberto:
                return await inter.response.edit_message(
                    components=[ui.Container(ui.TextDisplay(f"{negativo} Ticket não encontrado."))]
                )

            select = ui.StringSelect(
                placeholder="Ferramentas da Equipe",
                custom_id=f"staff_actions_{ticketIDAberto}",
                options=[
                    disnake.SelectOption(label="Criar Chamada", description="Crie um canal de voz privado", value=f"criar_call_{ticketIDAberto}", emoji=phonecall),
                    disnake.SelectOption(label="Gerenciar Membros", description="Adicione ou remova membros", value=f"manage_members_{ticketIDAberto}", emoji=config2)
                ]
            )
            components = [
                ui.Container(
                    ui.TextDisplay(f"# {staff} Painel Staff\nOlá {inter.author.mention}, selecione a ferramenta desejada abaixo."),
                    ui.ActionRow(select),
                )
            ]
            await inter.response.edit_message(components=components)

        elif custom_id.startswith("member_view_btn_"):
            # Volta para a visualização inicial do painel de membro
            ticketIDAberto = custom_id.replace("member_view_btn_", "")
            ticket_aberto = ObterTicketAberto(ticketIDAberto)
            if not ticket_aberto:
                return await inter.response.edit_message(
                    components=[ui.Container(ui.TextDisplay(f"{negativo} Ticket não encontrado."))]
                )

            creator_id = ticket_aberto.get("server", {}).get("userID")
            if creator_id is None or inter.author.id != int(creator_id):
                return await inter.response.send_message(f"{negativo} | Apenas o dono do ticket pode usar o Painel Membro.", ephemeral=True)

            select = ui.StringSelect(
                placeholder="Escolha uma ação",
                custom_id=f"MemberActions_{ticketIDAberto}",
                options=[
                    disnake.SelectOption(label="Adicionar Participante", description="Convide um usuário para o ticket", value=f"add_participant_{ticketIDAberto}", emoji=user),
                    disnake.SelectOption(label="Chamar Atendente", description="Notifique o staff responsável", value=f"call_staff_{ticketIDAberto}", emoji=sino)
                ]
            )
            text = (
                f"# {user} Painel do Membro\n"
                "Selecione uma ação abaixo:\n\n"
                f"{mais2} **Adicionar Participante** — Convide alguém para o ticket\n"
                f"{sino} **Chamar Atendente** — Notifique o staff que assumiu seu ticket"
            )
            components = [
                ui.Container(
                    ui.TextDisplay(text),
                    ui.ActionRow(select),
                )
            ]
            await inter.response.edit_message(components=components)

        elif custom_id == "GerenciarPainelTicket":
            embed_loading = disnake.Embed(
                title=f"{carregarAnimado} Carregando...",
                description=f"{carregarAnimado} Carregando informações do painel de tickets.",
                color=disnake.Color.orange(),
                timestamp=datetime.now()
            )
            await inter.response.edit_message(embed=embed_loading, components=[])
            try:
                embed, components = ObterPainelTicket(inter)
                await _edit_inter_message(inter, embed=embed, components=components)
            except Exception as e:
                await _edit_inter_message(
                    inter,
                    content=f"{negativo} Ocorreu um erro ao carregar o painel de tickets.\n`{type(e).__name__}: {e}`",
                    embed=None,
                    components=[disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="PainelInicial")],
                )
        elif custom_id == "CriarTicket":
            await inter.response.send_modal(Ticket.CriarTicket())
        elif custom_id.startswith("GerenciarTicket_"):
            ticketID = custom_id.replace("GerenciarTicket_", "")
            if not ObterTicket(ticketID): return await inter.response.send_message(f"{negativo} Ticket não encontrado")
            embed_loading = disnake.Embed(
                title=f"{carregarAnimado} Carregando...",
                description=f"{carregarAnimado} Carregando informações do ticket.",
                color=disnake.Color.orange(),
                timestamp=datetime.now()
            )
            await inter.response.edit_message(embed=embed_loading, components=[])
            embed, components = await Ticket.ObterPainel(inter, ticketID)
            await _edit_inter_message(inter, embed=embed, components=components)
        elif custom_id.startswith("EditarTicket_"):
            ticketID = custom_id.replace("EditarTicket_", "")
            if not ObterTicket(ticketID): return await inter.response.send_message(f"{negativo} Ticket não encontrado.")
            await inter.response.send_modal(Ticket.EditarTicket(ticketID))
        elif custom_id.startswith("ApagarTicket_"):
            ticketID = custom_id.replace("ApagarTicket_", "")
            await Ticket.ApagarTicket(ticketID)
            embed_loading = disnake.Embed(
                title=f"{carregarAnimado} Carregando...",
                description=f"{carregarAnimado} Atualizando painel de tickets.",
                color=disnake.Color.orange(),
                timestamp=datetime.now()
            )
            await inter.response.edit_message(embed=embed_loading, components=[])
            embed, components = ObterPainelTicket(inter)
            await _edit_inter_message(inter, embed=embed, components=components)
        elif custom_id.startswith("GerenciarCategoriasTicket_"):
            embed_loading = disnake.Embed(
                title=f"{carregarAnimado} Carregando...",
                description=f"{carregarAnimado} Carregando categorias do ticket.",
                color=disnake.Color.orange(),
                timestamp=datetime.now()
            )
            await inter.response.edit_message(embed=embed_loading, components=[])
            ticketID = custom_id.replace("GerenciarCategoriasTicket_", "")
            components = await Ticket.Categorias.ObterPainelGerenciarCategorias(ticketID)
            await _edit_inter_message(inter, embed=None, components=components)
        elif custom_id.startswith("CriarCategoria_"):
            ticketID = custom_id.replace("CriarCategoria_", "")
            await inter.response.send_modal(Ticket.Categorias.CriarCategoria(ticketID))
        elif custom_id.startswith("EditarCategoria_"):
            _, ticketID, categoriaID = custom_id.split("_")
            await inter.response.send_modal(Ticket.Categorias.EditarCategoria(ticketID, categoriaID))
        elif custom_id.startswith("ApagarCategoria_"):
            _, ticketID, categoriaID = custom_id.split("_")
            await Ticket.Categorias.ApagarCategoria(ticketID, categoriaID)
            embed_loading = disnake.Embed(
                title=f"{carregarAnimado} Carregando...",
                description=f"{carregarAnimado} Atualizando categorias.",
                color=disnake.Color.orange(),
                timestamp=datetime.now()
            )
            await inter.response.edit_message(embed=embed_loading, components=[])
            components = await Ticket.Categorias.ObterPainelGerenciarCategorias(ticketID)
            await _edit_inter_message(inter, embed=None, components=components)
        elif custom_id.startswith("EnviarTicket_"):
            ticketID = custom_id.replace("EnviarTicket_", "")
            dropdown = disnake.ui.ChannelSelect(custom_id=f"SelecionarCanalTicket_{ticketID}", channel_types=[ChannelType.text], placeholder="Selecione um canal para enviar a mensagem")
            await inter.response.send_message(components=dropdown, ephemeral=True)
        elif custom_id.startswith("SincronizarTicket_"):
            ticketID = custom_id.replace("SincronizarTicket_", "")
            await inter.response.send_message(f"{carregarAnimado} Sincronizando mensagens...", ephemeral=True)
            await SincronizarTicket(inter, ticketID)
        elif custom_id.startswith("AbrirTicketCategoria_"):
            _, ticketID, categoriaID = custom_id.split("_")
            try:
                if not inter.response.is_done():
                    await inter.response.defer()
            except Exception:
                pass

            # Atualiza o painel (mesmo sendo botão) para manter consistência e evitar estado preso
            try:
                embed_panel, components_panel = GerarMensagemTicket(inter, ticketID)
                if inter.message and embed_panel and components_panel is not None:
                    await inter.message.edit(embed=embed_panel, components=components_panel)
            except Exception:
                pass
            await Abertura.AbrirTicket(inter, ticketID, categoriaID)
        elif custom_id.startswith("StaffPainel_"):
            if not self.verificar_permissao_staff(inter.author):
                return await inter.response.send_message(f"{negativo} Você não tem permissão para usar esta função.", ephemeral=True)
            
            ticketIDAberto = custom_id.replace("StaffPainel_", "")
            components = [
                ui.Container(
                    ui.TextDisplay(f"# {staff} Painel Staff\n{mensagem} Olá {inter.author.mention}, selecione a opção desejada abaixo."),
                    ui.ActionRow(
                        ui.Button(label="Chamada", emoji=phonecall, custom_id=f"CreateCall_{ticketIDAberto}"),
                        ui.Button(label="Gerenciar", emoji=config2, custom_id=f"ManageMembers_{ticketIDAberto}"),
                    ),
                )
            ]

            if inter.message.flags.ephemeral:
                await inter.response.edit_message(components=components)
            else:
                await inter.response.send_message(components=components, ephemeral=True)

        elif custom_id.startswith("NotifyUser_"):
            # Verifica se o usuário tem permissão de staff
            if not self.verificar_permissao_staff(inter.author):
                return await inter.response.send_message(f"{negativo} Apenas membros da equipe de suporte e administradores podem notificar usuários.", ephemeral=True)
            
            ticketIDAberto = custom_id.replace("NotifyUser_", "")
            ticket_aberto = ObterTicketAberto(ticketIDAberto)
            if not ticket_aberto:
                return await inter.response.send_message(f"{negativo} Ticket não encontrado.", ephemeral=True)

            # Evita erro de timeout/unknown interaction em operações mais demoradas
            if not inter.response.is_done():
                await inter.response.defer(ephemeral=True)
            
            userID = ticket_aberto["server"]["userID"]
            user_target = await self.bot.fetch_user(int(userID))
            
            # Notificar na DM
            try:
                embed_dm = disnake.Embed(
                    title=f"{sino} Notificação de Atendimento", 
                    description=(
                        f"Olá {user_target.mention}, um membro da equipe está te chamando no seu ticket **#{ticketIDAberto}** "
                        f"no servidor **{inter.guild.name}**.\n\nPor favor, compareça ao canal para prosseguir com o atendimento."
                    ), 
                    color=disnake.Color.orange(),
                    timestamp=datetime.now()
                )
                embed_dm.set_footer(text=inter.guild.name, icon_url=inter.guild.icon.url if inter.guild.icon else None)
                
                await user_target.send(
                    embed=embed_dm, 
                    components=[disnake.ui.Button(label="Ir para o Ticket", url=inter.channel.jump_url, style=disnake.ButtonStyle.link, emoji=link)]
                )
            except Exception:
                # Usuário pode ter DM fechada; seguimos apenas com a notificação no canal
                pass
            
            # Notificar no Canal
            await inter.channel.send(
                f"{user_target.mention}, estamos aguardando sua resposta para prosseguir com o atendimento! {carregarAnimado}"
            )

            # Envia confirmação efêmera via followup (após o defer)
            try:
                await inter.followup.send(f"{positivo} Usuário notificado com sucesso!", ephemeral=True)
            except Exception:
                # Se por algum motivo o followup falhar, apenas ignora para não quebrar o handler
                pass

        elif custom_id.startswith("RenomearTicketAberto_"):
            await inter.response.send_modal(self.RenomearTicketModal(inter.channel))

        elif custom_id.startswith("AssumirTicket_"):
            if not self.verificar_permissao_staff(inter.author):
                return await inter.response.send_message(f"{negativo} Você não tem permissão.", ephemeral=True)
            
            ticketIDAberto = custom_id.replace("AssumirTicket_", "")
            tickets_abertos = ObterTicketsAbertos()
            if ticketIDAberto in tickets_abertos:
                if tickets_abertos[ticketIDAberto]["ia"]["assumed"]:
                    return await inter.response.send_message(f"{negativo} Este ticket já foi assumido.", ephemeral=True)
                
                tickets_abertos[ticketIDAberto]["ia"]["assumed"] = True
                tickets_abertos[ticketIDAberto]["assumed_by"] = inter.author.id
                SalvarTicketsAbertos(tickets_abertos)
                
                # Atualizar o painel com as novas informações
                try:
                    _, componentes_controle = Abertura.ObterPainelAtendimento(inter.guild, ticketIDAberto)
                    await inter.message.edit(components=componentes_controle)
                except: pass

                embed_info = disnake.Embed(title="Ticket Assumido", description=f"{positivo} O atendente {inter.author.mention} assumiu este ticket.", color=disnake.Color.green())
                await inter.channel.send(embed=embed_info)
                await inter.response.send_message(f"{positivo} Você assumiu este ticket.", ephemeral=True)
                
                # Log
                embed_log = disnake.Embed(title="Atendimento Assumido", color=0x3b82f6, timestamp=datetime.now())
                embed_log.add_field(name=f"{canalText} Ticket", value=inter.channel.mention, inline=True)
                embed_log.add_field(name=f"{staff} Atendente", value=f"{inter.author.mention} (`{inter.author.id}`)", inline=True)
                embed_log.add_field(name=f"{clock} Horário", value=disnake.utils.format_dt(datetime.now(), 'F'), inline=False)
                
                await EnviarLogTicket(inter.guild, embed_log, components=[disnake.ui.Button(label="Ir para o Ticket", url=inter.channel.jump_url, style=disnake.ButtonStyle.link, emoji=link)])
            else:
                await inter.response.send_message(f"{negativo} Ticket não encontrado.", ephemeral=True)

        elif custom_id.startswith("DeletarESalvar_"):
            if not self.verificar_permissao_staff(inter.author):
                return await inter.response.send_message(f"{negativo} Sem permissão.", ephemeral=True)
            
            ticketIDAberto = custom_id.replace("DeletarESalvar_", "")
            await inter.response.send_message(f"{carregarAnimado} Gerando transcript e finalizando atendimento...", ephemeral=True)
            
            ticket_info = ObterTicketAberto(ticketIDAberto)
            if not ticket_info: return await inter.edit_original_response("Ticket não encontrado.")

            # Gerar Transcript
            try:
                transcript_html = await generate_transcript(inter.channel, inter.bot)
                if transcript_html:
                    file_log = disnake.File(io.BytesIO(transcript_html.encode("utf-8")), filename=f"transcript-{ticketIDAberto}.html")
                else:
                    file_log = None
            except Exception as e:
                print(f"Erro ao gerar transcript: {e}")
                file_log = None

            user_id = ticket_info["server"]["userID"]
            opened_at = ticket_info.get("opened_at", datetime.now().timestamp())
            closed_at = datetime.now().timestamp()
            assumed_by = ticket_info.get("assumed_by", "Não assumido")
            category_id = ticket_info.get("categoriaID")
            
            category_config = ObterCategoria(ticket_info["ticketID"], category_id) if category_id else None
            category_name = category_config["nome"] if category_config else "Desconhecida"

            embed_log = disnake.Embed(title="Ticket Finalizado", color=disnake.Color.red(), timestamp=datetime.now())
            embed_log.add_field(name=f"{user} Usuário", value=f"<@{user_id}> (`{user_id}`)", inline=True)
            embed_log.add_field(name=f"{staff} Staff", value=f"<@{assumed_by}>" if isinstance(assumed_by, int) else f"`{assumed_by}`", inline=True)
            embed_log.add_field(name=f"{diretorio} Categoria", value=f"`{category_name}`", inline=True)
            embed_log.add_field(name=f"{clock} Aberto em", value=f"<t:{int(opened_at)}:F>", inline=True)
            embed_log.add_field(name=f"{clock} Fechado em", value=f"<t:{int(closed_at)}:F>", inline=True)
            
            await EnviarLogTicket(inter.guild, embed_log, file=file_log)
            
            # Enviar DM para o usuário
            user_target = await self.bot.fetch_user(int(user_id))
            if user_target:
                try:
                    embed_dm = disnake.Embed(
                        title=f"{ticket} Seu Ticket foi Encerrado", 
                        description=f"Olá **{user_target.name}**! Seu ticket foi encerrado e aqui está o resumo:",
                        color=disnake.Color.red(),
                        timestamp=datetime.now()
                    )
                    embed_dm.add_field(name=f"{diretorio} Categoria", value=f"```{category_name}```", inline=True)
                    embed_dm.add_field(name=f"{user} Fechado por", value=f"```{inter.author.name}```", inline=True)
                    embed_dm.add_field(name=f"{clock} Encerrado", value=f"{disnake.utils.format_dt(datetime.now(), 'R')}", inline=False)
                    
                    embed_dm.set_footer(text=f"Equipe de Suporte - {inter.guild.name}", icon_url=inter.guild.icon.url if inter.guild.icon else None)
                    
                    # Obter o link direto para a mensagem do painel
                    ticket_data = ObterTicket(ticket_info["ticketID"])
                    panel_url = None
                    if ticket_data and ticket_data.get("ids"):
                        try:
                            # Pega o último ID cadastrado (mais recente)
                            last_id = ticket_data["ids"][-1]
                            cid, mid = last_id.split("_")
                            panel_url = f"https://discord.com/channels/{inter.guild.id}/{cid}/{mid}"
                        except: pass
                    
                    # Fallback para o canal se não conseguir o link da mensagem
                    if not panel_url:
                        with open("Database/Server/canais.json", "r", encoding="utf-8-sig") as f:
                            canais = json.load(f)
                        tickets_channel_id = canais.get("tickets")
                        tickets_channel = inter.guild.get_channel(int(tickets_channel_id)) if tickets_channel_id else None
                        if tickets_channel:
                            panel_url = tickets_channel.jump_url

                    components = []
                    if panel_url:
                        components.append(disnake.ui.Button(label="Abrir Ticket Novamente", url=panel_url, style=disnake.ButtonStyle.link, emoji=ticket))
                    
                    await user_target.send(embed=embed_dm, components=components)
                except Exception as e:
                    print(f"Erro ao enviar DM de fechamento: {e}")
                    pass

            # Apagar call se existir
            try:
                existing_vc = disnake.utils.get(inter.guild.voice_channels, name=f"{inter.channel.name}")
                if existing_vc: await existing_vc.delete()
            except: pass

            # Deletar do DB e Canal
            try:
                tickets_db = ObterTicketsAbertos()
                if ticketIDAberto in tickets_db:
                    del tickets_db[ticketIDAberto]
                    SalvarTicketsAbertos(tickets_db)
                await inter.channel.delete()
            except: pass


        elif custom_id.startswith("CreateCall_"):
            ticketIDAberto = custom_id.replace("CreateCall_", "")
            ticket_info = ObterTicketAberto(ticketIDAberto)
            
            # Verificar se já existe call
            existing_vc = disnake.utils.get(inter.guild.voice_channels, name=f"Call-{ticketIDAberto}")
            if existing_vc:
                return await inter.response.send_message(f"{negativo} Já existe uma chamada criada para este ticket: {existing_vc.mention}", ephemeral=True)

            await inter.response.defer(ephemeral=True)
            guild = inter.guild
            autor_ticket = guild.get_member(ticket_info["server"]["userID"])
            
            with open("Database/Server/cargos.json", "r", encoding="utf-8-sig") as f:
                cargos = json.load(f)
            cargo_suporte = guild.get_role(int(cargos["suporte"]))

            overwrites = {
                guild.default_role: disnake.PermissionOverwrite(view_channel=False),
                autor_ticket: disnake.PermissionOverwrite(view_channel=True, connect=True, speak=True),
                cargo_suporte: disnake.PermissionOverwrite(view_channel=True, connect=True, speak=True, manage_channels=True)
            }
            
            try:
                categoria_call = disnake.utils.get(guild.categories, name="Calls Tickets")
                if not categoria_call:
                     categoria_call = await guild.create_category("Calls Tickets", overwrites={guild.default_role: disnake.PermissionOverwrite(view_channel=False)})

                vc = await guild.create_voice_channel(
                    name=f"{inter.channel.name}",
                    category=categoria_call,
                    overwrites=overwrites
                )
                await inter.edit_original_response(
                    components=[
                        ui.Container(
                            ui.TextDisplay(f"{positivo} Canal de voz criado: {vc.mention}"),
                        )
                    ]
                )

                call_text = (
                    f"# Chamada de Voz Privada\n\n"
                    f"{phonecall} Olá {autor_ticket.mention}, um canal de voz foi criado especialmente para o seu atendimento.\n\n"
                    f"> **Canal:** {vc.mention}\n\n"
                    "Clique no botão abaixo para se conectar imediatamente."
                )

                await inter.channel.send(
                    components=[
                        ui.Container(
                            ui.TextDisplay(call_text),
                            ui.ActionRow(
                                ui.Button(label="Entrar na Chamada", url=vc.jump_url, emoji=phonecall)
                            ),
                        )
                    ]
                )
                
                # Log
                embed_log = disnake.Embed(title="Chamada Criada", description=f"O staff {inter.author.mention} criou uma chamada de voz para o ticket {inter.channel.mention}.", color=disnake.Color.greyple(), timestamp=datetime.now())
                embed_log.add_field(name="Canal de Voz", value=vc.mention)
                await EnviarLogTicket(inter.guild, embed_log)
            except Exception as e:
                await inter.edit_original_response(
                    components=[
                        ui.Container(
                            ui.TextDisplay(f"{negativo} Erro: {e}"),
                        )
                    ]
                )

        elif custom_id.startswith("ManageMembers_"):
            ticketIDAberto = custom_id.replace("ManageMembers_", "")
            await inter.response.edit_message(components=_painel_gerenciar_membros_v2(ticketIDAberto))

        elif custom_id.startswith("ApagarTicketAberto_"):
            ticketID = custom_id.replace("ApagarTicketAberto_", "")
            if not self.verificar_permissao_staff(inter.author):
                return await inter.response.send_message(f"{negativo} Faltam permissões", ephemeral=True)
            
            await inter.response.defer(ephemeral=True)
            ticket_aberto_data = ObterTicketAberto(ticketID)
            if not ticket_aberto_data:
                return await inter.edit_original_response("Este ticket já foi fechado ou não foi encontrado.")

            user_target = None
            try:
                user_target = await self.bot.fetch_user(int(ticket_aberto_data["server"]["userID"]))
            except: pass

            try:
                await inter.channel.delete()
            except Exception as e:
                print(f"{negativo} Não foi possível apagar o ticket: {e}")
        
            if user_target:
                try:
                    embed = disnake.Embed(title="Ticket Fechado", description="Seu ticket foi fechado por um moderador.", timestamp=datetime.now(), color=disnake.Color.red())
                    await user_target.send(embed=embed)
                except: pass
            
            with open("Database/Server/canais.json", "r", encoding="utf-8-sig") as f:
                canais = json.load(f)
            logs_channel_id = canais.get("tickets")
            
            if logs_channel_id:
                try:
                    embed_log = disnake.Embed(title="Ticket Fechado", description="Um ticket foi fechado por um moderador.", timestamp=datetime.now(), color=disnake.Color.red())
                    user_mention = user_target.mention if user_target else f"`{ticket_aberto_data['server']['userID']}`"
                    embed_log.add_field(name="Usuário", value=user_mention)
                    embed_log.add_field(name="Moderador", value=inter.user.mention)
                    await EnviarLogTicket(inter.guild, embed_log)
                except: pass

            try:
                db = ObterTicketsAbertos()
                if ticketID in db:
                    del db[ticketID]
                    SalvarTicketsAbertos(db)
            except: pass
        elif custom_id.startswith("IACfg_"):
            ticketID = custom_id.split("_")[1]
            await inter.response.defer()
            embed, components = await Ticket.IA.ObterPainelIA(inter, ticketID)
            await _edit_inter_message(inter, embed=embed, components=components)
        elif custom_id.startswith("IAToggle_"):
            ticketID = custom_id.split("_")[1]
            db = ObterDatabase()
            ticket = db.get(ticketID, {})
            ia_cfg = ticket.get("ia", {})
            
            # Se está tentando ativar, verifica se a API está configurada
            if not ia_cfg.get("enabled", False):
                api_key = ia_cfg.get("api_key", "")
                if not api_key:
                    await inter.response.send_message(f"{negativo} Configure uma API Key válida antes de ativar a IA.", ephemeral=True)
                    return
                
                # Testa a API antes de ativar
                await inter.response.send_message(f"{carregarAnimado} Verificando API Key...", ephemeral=True)
                result = await testar_api_groq(api_key)
                if not result["valid"]:
                    await inter.edit_original_message(content=f"{negativo} API Key inválida! Corrija antes de ativar a IA.\nErro: {result['error']}")
                    return
                
                # API válida, ativa a IA
                db[ticketID]["ia"]["enabled"] = True
                SalvarDatabase(db)
                await inter.edit_original_message(content=f"{positivo} API validada! IA ativada com sucesso.")
            else:
                # Desativa a IA
                db[ticketID]["ia"]["enabled"] = False
                SalvarDatabase(db)
                await inter.response.send_message(f"{negativo} IA desativada.", ephemeral=True)
            
            # Atualiza o painel
            try:
                embed, components = await Ticket.IA.ObterPainelIA(inter, ticketID)
                if inter.response.is_done():
                    await inter.followup.edit_message(inter.message.id, embed=embed, components=components)
                else:
                    await inter.edit_original_message(embed=embed, components=components)
            except:
                pass
        elif custom_id.startswith("IAPrompt_"):
            ticketID = custom_id.split("_")[1]
            await inter.response.send_modal(Ticket.IA.SetPromptModal(ticketID, ObterTicket(ticketID)["ia"]["prompt"]))
        elif custom_id.startswith("IAApiKey_"):
            ticketID = custom_id.split("_")[1]
            current_key = ObterTicket(ticketID)["ia"].get("api_key", "")
            await inter.response.send_modal(Ticket.IA.SetApiKeyModal(ticketID, current_key))
        elif custom_id.startswith("IATestApi_"):
            ticketID = custom_id.split("_")[1]
            ticket = ObterTicket(ticketID)
            api_key = ticket.get("ia", {}).get("api_key", "")
            if not api_key:
                await inter.response.send_message(f"{negativo} Nenhuma API Key configurada para testar.", ephemeral=True)
                return
            await inter.response.send_message(f"{carregarAnimado} Testando API Key...", ephemeral=True)
            result = await testar_api_groq(api_key)
            if result["valid"]:
                await inter.edit_original_message(content=f"{positivo} API Key válida! Pronto para uso.")
            else:
                await inter.edit_original_message(content=f"{negativo} API Key inválida: {result['error']}")
        elif custom_id.startswith("IATemp_"):
            ticketID = custom_id.split("_")[1]
            await inter.response.send_modal(Ticket.IA.SetTempModal(ticketID, ObterTicket(ticketID)["ia"]["temperature"]))
        elif custom_id.startswith("IAModel_"):
            ticketID = custom_id.split("_")[1]
            model_list = [
                {"label": "llama-3.3-70b-versatile", "description": "Modelo versátil recomendado"},
                {"label": "llama-3.1-8b-instant", "description": "Respostas rápidas"},
                {"label": "llama3-70b-8192", "description": "8,192 tokens (legado)"},
                {"label": "mixtral-8x7b-32768", "description": "32,768 tokens"},
                {"label": "gemma2-9b-it", "description": "8,192 tokens"}
            ]
            options = []
            for m in model_list:
                try:
                    emoji = self.bot.get_emoji(int(m.get("emoji", 0))) or ia
                except: emoji = ia
                options.append(disnake.SelectOption(label=m["label"], description=m["description"], value=m["label"]))
            
            select = disnake.ui.StringSelect(custom_id=f"IAModelSelect_{ticketID}", placeholder="Selecione um modelo de IA", options=options)
            await inter.response.send_message(components=[select], ephemeral=True)
        elif custom_id.startswith("SummarizeAI_"):
            await inter.response.defer(ephemeral=True)
            ticket_aberto_id = custom_id.split("_")[1]
            ticket_data = ObterTicketAberto(ticket_aberto_id)
            if not ticket_data:
                return await _edit_inter_message(inter, content="Ticket não encontrado.")
            
            # Busca a API key do ticket
            ticket_config = ObterTicket(ticket_data.get("ticket_id", ""))
            api_key = ticket_config.get("ia", {}).get("api_key", "") if ticket_config else ""
            
            history = await inter.channel.history(limit=100).flatten()
            history.reverse()
            conversation = ""
            for msg in history:
                if msg.embeds and "Atendimento Assumido" in msg.embeds[0].title: break
                conversation += f"{msg.author.display_name}: {msg.content}\n"
            client = get_grok_client(api_key)
            if not client or not conversation.strip():
                return await _edit_inter_message(inter, content="Não há conversa para resumir ou a IA não está configurada.")
            try:
                model = ticket_config.get("ia", {}).get("model", "llama-3.3-70b-versatile") if ticket_config else "llama-3.3-70b-versatile"
                prompt = f"Resuma a seguinte conversa de um ticket de suporte em português, em terceira pessoa e de forma concisa:\n\n{conversation}"
                chat_completion = await asyncio.to_thread(client.chat.completions.create, messages=[{"role": "user", "content": prompt}], model=model)
                summary = chat_completion.choices[0].message.content
                embed = disnake.Embed(title=f"{ia} Resumo do Atendimento", description=summary, color=disnake.Color.blue())
                await _edit_inter_message(inter, content=None, embed=embed, components=None)
            except Exception as e:
                await _edit_inter_message(inter, content=f"Não foi possível gerar o resumo. Erro: {e}")

    @commands.Cog.listener("on_dropdown")
    async def TicketDropdownListener(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id

        if custom_id.startswith("GerenciarTicket"):
            ticketID = inter.values[0]
            if not ObterTicket(ticketID): return await inter.response.send_message(f"{negativo} Ticket não encontrado.", ephemeral=True)
            embed_loading = disnake.Embed(
                title=f"{carregarAnimado} Carregando...",
                description=f"{carregarAnimado} Carregando informações do ticket.",
                color=disnake.Color.orange(),
                timestamp=datetime.now()
            )
            await inter.response.edit_message(embed=embed_loading, components=[])
            embed, components = await Ticket.ObterPainel(inter, ticketID)
            await _edit_inter_message(inter, embed=embed, components=components)
        elif custom_id.startswith("GerenciarCategoriasTicket_"):
            ticketID = custom_id.replace("GerenciarCategoriasTicket_", "")
            categoriaID = inter.values[0]
            if categoriaID == "placeholder": return await inter.response.defer()
            embed, components = await Ticket.Categorias.ObterPainelCategoria(ticketID, categoriaID)
            if not embed: return await inter.response.send_message(f"{negativo} Ticket ou categoria não encontrados.")
            await inter.response.edit_message(embed=embed, components=components)
        elif custom_id.startswith("SelecionarCanalTicket_"):
            ticketID = custom_id.replace("SelecionarCanalTicket_", "")
            await Ticket.EnviarMensagem(inter, ticketID)
        elif custom_id.startswith("AbrirCategoriaDropdown_"):
            ticketID = custom_id.replace("AbrirCategoriaDropdown_", "")
            categoriaID = inter.values[0]
            try:
                if not inter.response.is_done():
                    await inter.response.defer()
            except Exception:
                pass

            # Re-renderiza o painel para limpar o select menu (sem desabilitar)
            try:
                embed_panel, components_panel = GerarMensagemTicket(inter, ticketID)
                if inter.message and embed_panel and components_panel is not None:
                    await inter.message.edit(embed=embed_panel, components=components_panel)
            except Exception:
                pass

            await Abertura.AbrirTicket(inter, ticketID, categoriaID)

        elif custom_id.startswith("TicketOptionsPanel_"):
            action = inter.values[0]
            ticketIDAberto = custom_id.replace("TicketOptionsPanel_", "")
            ticket_aberto = ObterTicketAberto(ticketIDAberto)
            if not ticket_aberto: return await inter.response.send_message(f"{negativo} Ticket não encontrado.", ephemeral=True)

            # Auto-refresh do painel principal para limpar o select menu
            try:
                _, componentes_controle = Abertura.ObterPainelAtendimento(inter.guild, ticketIDAberto)
                if componentes_controle is not None:
                    await inter.message.edit(components=componentes_controle)
            except:  # noqa: E722
                pass

            if action.startswith("staff_view_"):
                if not self.verificar_permissao_staff(inter.author):
                    return await inter.response.send_message(f"{negativo} | Apenas membros da equipe podem acessar o Painel Staff.\n\n{warn} Você precisa ter o cargo de Administrador ou Suporte.", ephemeral=True)

                await inter.response.send_message(
                    components=_painel_staff_v2(ticketIDAberto, inter.author.mention),
                    ephemeral=True,
                )

            elif action.startswith("member_view_"):
                creator_id = ticket_aberto["server"]["userID"]
                if inter.author.id != int(creator_id):
                    return await inter.response.send_message(f"{negativo} | Apenas o dono do ticket pode acessar o Painel Membro.", ephemeral=True)

                await inter.response.send_message(
                    components=_painel_membro_v2(ticketIDAberto),
                    ephemeral=True,
                )

        elif custom_id.startswith("MemberActions_"):
            action = inter.values[0]
            ticketIDAberto = custom_id.replace("MemberActions_", "")
            ticket_aberto = ObterTicketAberto(ticketIDAberto)
            if not ticket_aberto:
                return await inter.response.send_message(f"{negativo} Ticket não encontrado.", ephemeral=True)

            creator_id = ticket_aberto.get("server", {}).get("userID")
            if creator_id is None or inter.author.id != int(creator_id):
                return await inter.response.send_message(f"{negativo} | Apenas o dono do ticket pode usar este painel.", ephemeral=True)
            
            if action.startswith("add_participant_"):
                await inter.response.edit_message(components=_painel_add_participante_v2(ticketIDAberto))
            
            elif action.startswith("call_staff_"):
                await inter.response.edit_message(components=_painel_membro_v2(ticketIDAberto))
                assumed_by = ticket_aberto.get("assumed_by")
                if assumed_by:
                    # Check cooldown
                    last_call = ticket_aberto.get("last_staff_call", 0)
                    now = datetime.now().timestamp()
                    
                    ticket_config = ObterTicket(ticket_aberto["ticketID"])
                    cooldown = ticket_config.get("cooldown_staff", 3600)
                    
                    if now - last_call < cooldown:
                        diff = int(cooldown - (now - last_call))
                        if diff >= 3600:
                            remaining = f"**{diff // 3600} horas**"
                        elif diff >= 60:
                            remaining = f"**{diff // 60} minutos**"
                        else:
                            remaining = f"**{diff} segundos**"

                        await inter.followup.send(
                            components=[
                                ui.Container(
                                    ui.TextDisplay(f"{negativo} | Você já chamou o staff recentemente. Aguarde mais {remaining} para chamar novamente."),
                                )
                            ],
                            ephemeral=True,
                        )
                        return

                    staff_member = inter.guild.get_member(int(assumed_by))
                    if staff_member:
                        try:
                            embed_staff = disnake.Embed(title=f"{sino} Chamada no Ticket", description=f"O usuário {inter.author.mention} está te chamando no ticket {inter.channel.mention}.", color=disnake.Color.orange())
                            await staff_member.send(embed=embed_staff, components=[disnake.ui.Button(label="Ir para o Ticket", url=inter.channel.jump_url, style=disnake.ButtonStyle.link, emoji=link)])
                        except: pass
                    
                    # Update cooldown timestamp
                    tickets_db = ObterTicketsAbertos()
                    if ticketIDAberto in tickets_db:
                        tickets_db[ticketIDAberto]["last_staff_call"] = now
                        SalvarTicketsAbertos(tickets_db)

                    await inter.channel.send(f"{sino} {inter.author.mention} está chamando o staff responsável <@{assumed_by}>!")
                    await inter.followup.send(
                        components=[
                            ui.Container(
                                ui.TextDisplay(f"{positivo} O staff responsável foi notificado!"),
                            )
                        ],
                        ephemeral=True,
                    )
                else:
                    await inter.followup.send(
                        components=[
                            ui.Container(
                                ui.TextDisplay(f"{negativo} | Este ticket ainda não foi assumido por nenhum membro da equipe."),
                            )
                        ],
                        ephemeral=True,
                    )
        elif custom_id.startswith("staff_actions_"):
            valor_selecionado = inter.values[0]
            ticketIDAberto = valor_selecionado.split("_")[-1]
            ticket_aberto = ObterTicketAberto(ticketIDAberto)
            if not ticket_aberto:
                return await inter.response.send_message(f"{negativo} Não foi possível encontrar os dados deste ticket.", ephemeral=True)

            if valor_selecionado.startswith("manage_members_"):
                components = _painel_gerenciar_membros_v2(ticketIDAberto)
                await inter.response.edit_message(components=components)

            elif valor_selecionado.startswith("renomear_ticket_"):
                # Auto-refresh do painel ephemeral para limpar o select antes do modal
                try:
                    await inter.message.edit(components=_painel_staff_v2(ticketIDAberto, inter.author.mention))
                except:  # noqa: E722
                    pass
                await inter.response.send_modal(self.RenomearTicketModal(inter.channel))
            elif valor_selecionado.startswith("criar_call_"):
                await inter.response.edit_message(components=_painel_staff_v2(ticketIDAberto, inter.author.mention))
                guild = inter.guild
                autor_ticket = guild.get_member(ticket_aberto["server"]["userID"])
                
                with open("Database/Server/cargos.json", "r", encoding="utf-8-sig") as f:
                    cargos = json.load(f)
                cargo_suporte = guild.get_role(int(cargos["suporte"]))

                if not autor_ticket or not cargo_suporte:
                    await inter.followup.send(
                        components=[
                            ui.Container(
                                ui.TextDisplay(f"{negativo} Não foi possível encontrar o autor do ticket ou o cargo de suporte."),
                            )
                        ],
                        ephemeral=True,
                    )
                    return

                overwrites = {
                    guild.default_role: disnake.PermissionOverwrite(view_channel=False),
                    autor_ticket: disnake.PermissionOverwrite(view_channel=True, connect=True, speak=True),
                    cargo_suporte: disnake.PermissionOverwrite(view_channel=True, connect=True, speak=True, manage_channels=True)
                }
                
                try:
                    categoria_call = disnake.utils.get(guild.categories, name="Calls Tickets")
                    if categoria_call:
                        # Verifica se já existe um canal com esse nome na categoria
                        existing_vc = disnake.utils.get(categoria_call.voice_channels, name=inter.channel.name)
                        if existing_vc:
                            await inter.followup.send(
                                components=[
                                    ui.Container(
                                        ui.TextDisplay(f"{negativo} Já existe uma chamada de voz aberta para este ticket: {existing_vc.mention}"),
                                    )
                                ],
                                ephemeral=True,
                            )
                            return
                    else:
                         categoria_call = await guild.create_category("Calls Tickets", overwrites={guild.default_role: disnake.PermissionOverwrite(view_channel=False)})

                    vc = await guild.create_voice_channel(
                        name=inter.channel.name,
                        category=categoria_call,
                        overwrites=overwrites
                    )

                    # Salvar o ID da call no cache dos tickets abertos
                    db_abertos = ObterTicketsAbertos()
                    db_abertos[ticketIDAberto]["voiceChannelID"] = vc.id
                    SalvarTicketsAbertos(db_abertos)

                    embed_call = disnake.Embed(
                        description=f"### Chamada de Voz Privada\n\n{phonecall} Olá {autor_ticket.mention}, um canal de voz foi criado especialmente para o seu atendimento.\n\n> **Canal:** {vc.mention}\n\n*Clique no botão abaixo para se conectar imediatamente.*",
                        color=0x2b2d31,
                        timestamp=datetime.now()
                    )
                    embed_call.set_author(name=f"Atendimento: {inter.channel.name}", icon_url=inter.guild.icon.url if inter.guild.icon else None)
                    embed_call.set_footer(text=f"Criado por: {inter.author.name}", icon_url=inter.author.avatar.url if inter.author.avatar else None)

                    await inter.followup.send(
                        components=[
                            ui.Container(
                                ui.TextDisplay(f"{positivo} Canal de voz criado!"),
                            )
                        ],
                        ephemeral=True,
                    )
                    call_text = (
                        f"# Chamada de Voz Privada\n\n"
                        f"{phonecall} Olá {autor_ticket.mention}, um canal de voz foi criado especialmente para o seu atendimento.\n\n"
                        f"> **Canal:** {vc.mention}\n\n"
                        "Clique no botão abaixo para se conectar imediatamente."
                    )

                    await inter.channel.send(
                        components=[
                            ui.Container(
                                ui.TextDisplay(call_text),
                                ui.ActionRow(
                                    ui.Button(label="Entrar na Chamada", url=vc.jump_url, emoji=phonecall)
                                ),
                            )
                        ]
                    )
                except Exception as e:
                    await inter.followup.send(
                        components=[
                            ui.Container(
                                ui.TextDisplay(f"{negativo} Erro ao criar canal de voz: {e}"),
                            )
                        ],
                        ephemeral=True,
                    )


        elif custom_id.startswith("IAModelSelect_"):
            ticketID = custom_id.split("_")[1]
            selected_model = inter.values[0]
            db = ObterDatabase()
            db[ticketID]["ia"]["model"] = selected_model
            SalvarDatabase(db)
            await inter.response.send_message(f"{positivo} O Modelo foi definido como `{selected_model}`.", ephemeral=True)
            try:
                original_message = await inter.original_message()
                if original_message.embeds and "Configuração da Inteligência Artificial" in original_message.embeds[0].title:
                    embed, components = await Ticket.IA.ObterPainelIA(inter, ticketID)
                    await original_message.edit(embed=embed, components=components)
            except disnake.NotFound: pass
            
            # Resetar o select menu
            try:
                await inter.message.edit(components=inter.message.components)
            except: pass
        
        elif custom_id.startswith("AddMember_"):
            member_to_add = inter.values[0] # inter.values contém o ID do usuário selecionado
            member = inter.guild.get_member(int(member_to_add))
            if member:
                await inter.channel.add_user(member)
                await inter.response.send_message(f"{positivo} Membro {member.mention} adicionado ao ticket com sucesso!", ephemeral=True)
                await inter.channel.send(f"{positivo} {inter.author.mention} adicionou {member.mention} ao ticket.")
                
                # Log
                embed_log = disnake.Embed(title="Membro Adicionado", description=f"O staff {inter.author.mention} adicionou um membro ao ticket {inter.channel.mention}.", color=disnake.Color.blue(), timestamp=datetime.now())
                embed_log.add_field(name="Membro", value=member.mention)
                await EnviarLogTicket(inter.guild, embed_log)
                try:
                    ticketIDAberto = inter.component.custom_id.replace("AddMember_", "")
                    await inter.message.edit(components=_painel_gerenciar_membros_v2(ticketIDAberto))
                except Exception:
                    pass
            else:
                await inter.response.send_message(f"{negativo} Membro não encontrado.", ephemeral=True)


        elif custom_id.startswith("RemoveMember_"):
            member_to_rem = inter.values[0]
            member = inter.guild.get_member(int(member_to_rem))
            if member:
                if member.id == inter.author.id:
                    return await inter.response.send_message(f"{negativo} Você não pode se remover do ticket.", ephemeral=True)
                await inter.channel.remove_user(member)
                await inter.response.send_message(f"{positivo} Membro {member.mention} removido do ticket com sucesso!", ephemeral=True)
                await inter.channel.send(f"{negativo} {inter.author.mention} removeu {member.mention} do ticket.")
                
                # Log
                embed_log = disnake.Embed(title="Membro Removido", description=f"O staff {inter.author.mention} removeu um membro do ticket {inter.channel.mention}.", color=disnake.Color.red(), timestamp=datetime.now())
                embed_log.add_field(name="Membro", value=member.mention)
                await EnviarLogTicket(inter.guild, embed_log)
                try:
                    ticketIDAberto = inter.component.custom_id.replace("RemoveMember_", "")
                    await inter.message.edit(components=_painel_gerenciar_membros_v2(ticketIDAberto))
                except Exception:
                    pass
            else:
                await inter.response.send_message(f"{negativo} Membro não encontrado.", ephemeral=True)


        elif custom_id.startswith("AddParticipant_"):
            ticketIDAberto = custom_id.replace("AddParticipant_", "")
            ticket_aberto = ObterTicketAberto(ticketIDAberto)
            if not ticket_aberto:
                return await inter.response.send_message(f"{negativo} Ticket não encontrado.", ephemeral=True)

            creator_id = ticket_aberto.get("server", {}).get("userID")
            if creator_id is None or inter.author.id != int(creator_id):
                return await inter.response.send_message(f"{negativo} | Apenas o dono do ticket pode solicitar adicionar participante.", ephemeral=True)

            member_to_add = inter.values[0]
            member = inter.guild.get_member(int(member_to_add))
            if member:
                # Envia mensagem no ticket com botão de aprovação para staff
                embed_solicitacao = disnake.Embed(
                    title=f"{user} Solicitação de Adição de Participante",
                    description=(
                        f"O usuário {inter.author.mention} solicitou adicionar {member.mention} ao ticket.\n\n"
                        f"**Solicitante:** {inter.author.mention} (`{inter.author.id}`)\n"
                        f"**Usuário a ser adicionado:** {member.mention} (`{member.id}`)\n\n"
                        f"Apenas membros da equipe de suporte e administradores podem aprovar esta solicitação."
                    ),
                    color=disnake.Color.orange(),
                    timestamp=datetime.now()
                )
                
                # Botão que só staff pode usar
                botao_aprovar = disnake.ui.Button(
                    label="Aprovar Adição",
                    emoji=positivo,
                    custom_id=f"ApproveAdd_{ticketIDAberto}_{member.id}",
                    style=disnake.ButtonStyle.green
                )
                
                botao_rejeitar = disnake.ui.Button(
                    label="Rejeitar",
                    emoji=negativo,
                    custom_id=f"RejectAdd_{ticketIDAberto}_{member.id}",
                    style=disnake.ButtonStyle.red
                )
                
                await inter.channel.send(
                    embed=embed_solicitacao,
                    components=[disnake.ui.ActionRow(botao_aprovar, botao_rejeitar)]
                )
                
                await inter.response.send_message(
                    f"{positivo} Solicitação enviada! Aguardando aprovação da equipe de suporte.", 
                    ephemeral=True
                )
                
                try:
                    await inter.message.edit(components=_painel_membro_v2(ticketIDAberto))
                except Exception:
                    pass
            else:
                await inter.response.send_message(f"{negativo} Membro não encontrado.", ephemeral=True)

        elif custom_id.startswith("ApproveAdd_"):
            # Verifica se o usuário tem permissão de staff
            if not self.verificar_permissao_staff(inter.author):
                return await inter.response.send_message(f"{negativo} Apenas membros da equipe de suporte e administradores podem aprovar solicitações.", ephemeral=True)
            
            parts = custom_id.split("_")
            ticketIDAberto = parts[2]
            member_id_to_add = parts[3]
            
            member_to_add = inter.guild.get_member(int(member_id_to_add))
            if member_to_add:
                try:
                    await inter.channel.add_user(member_to_add)
                    
                    # Edita a mensagem original para mostrar que foi aprovado
                    embed_aprovado = disnake.Embed(
                        title=f"{positivo} Solicitação Aprovada",
                        description=f"{member_to_add.mention} foi adicionado ao ticket por {inter.author.mention}.",
                        color=disnake.Color.green(),
                        timestamp=datetime.now()
                    )
                    
                    await inter.message.edit(embed=embed_aprovado, components=[])
                    await inter.response.send_message(f"{positivo} {member_to_add.mention} adicionado ao ticket com sucesso!", ephemeral=True)
                    
                    # Log
                    embed_log = disnake.Embed(title="Membro Adicionado", description=f"O staff {inter.author.mention} aprovou e adicionou um membro ao ticket {inter.channel.mention}.", color=disnake.Color.blue(), timestamp=datetime.now())
                    embed_log.add_field(name="Membro Adicionado", value=member_to_add.mention)
                    embed_log.add_field(name="Aprovado por", value=inter.author.mention)
                    await EnviarLogTicket(inter.guild, embed_log)
                    
                except Exception as e:
                    await inter.response.send_message(f"{negativo} Erro ao adicionar membro: {str(e)}", ephemeral=True)
            else:
                await inter.response.send_message(f"{negativo} Membro não encontrado.", ephemeral=True)

        elif custom_id.startswith("RejectAdd_"):
            # Verifica se o usuário tem permissão de staff
            if not self.verificar_permissao_staff(inter.author):
                return await inter.response.send_message(f"{negativo} Apenas membros da equipe de suporte e administradores podem rejeitar solicitações.", ephemeral=True)
            
            parts = custom_id.split("_")
            ticketIDAberto = parts[2]
            member_id_to_add = parts[3]
            
            member_to_add = inter.guild.get_member(int(member_id_to_add))
            
            # Edita a mensagem original para mostrar que foi rejeitado
            embed_rejeitado = disnake.Embed(
                title=f"{negativo} Solicitação Rejeitada",
                description=f"A solicitação para adicionar {member_to_add.mention if member_to_add else 'o usuário'} ao ticket foi rejeitada por {inter.author.mention}.",
                color=disnake.Color.red(),
                timestamp=datetime.now()
            )
            
            await inter.message.edit(embed=embed_rejeitado, components=[])
            await inter.response.send_message(f"{positivo} Solicitação rejeitada com sucesso!", ephemeral=True)

def setup(bot: commands.Bot):
    bot.add_cog(TicketCommand(bot))