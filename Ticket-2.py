import disnake
from disnake.ext import commands
from datetime import *
from disnake import *

from Functions.CarregarEmojis import *
from Functions.VerificarPerms import *
from Database.Tickets.TicketDB import *
from Functions.Utilidades import *
from Functions.Utilidades import _edit_inter_message
from Functions.EmojiUtils import create_button, create_select_option, get_emoji

async def _edit_inter_message(inter: disnake.MessageInteraction, **kwargs):
    try:
        if hasattr(inter, "response") and not inter.response.is_done():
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

def ObterDatabase():
    try:
        with open("Database/Tickets/ticket.json", "r", encoding="utf-8-sig") as f:
            raw = f.read()
            return json.loads(raw) if raw else {}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def ObterTicket(ticketID: str):
    db = ObterDatabase()
    try:
        return db[ticketID]
    except:
        return None

def ObterCategoria(ticketID: str, categoriaID: str):
    ticket = ObterTicket(ticketID)
    if not ticket: return None

    try:
        return ticket["categorias"][categoriaID]
    except: return None

def GerarMensagemTicket(inter: disnake.MessageInteraction, ticketID: str):
    ticket = ObterTicket(ticketID)
    
    if not ticket:
        raise ValueError(f"O ticket com ID {ticketID} não foi encontrado.")

    nome = ticket.get("nome", "Sem Nome")
    descricao = ticket.get("description", None)
    embed_data = ticket.get("embed", {})
    categorias = ticket.get("categorias", {})

    if not isinstance(embed_data, dict):
        embed_data = {}
    if not isinstance(categorias, dict):
        categorias = {}

    hex_color = embed_data.get("hex", "#FFFFFF")
    banner = embed_data.get("banner", None)
    icon = embed_data.get("icon", None)

    try:
        if hex_color:
            cor = int(hex_color.lstrip("#"), 16)
        else: cor = 0xFFFFFF
    except:
        cor = 0xFFFFFF

    embed = disnake.Embed(
        title=nome,
        description=descricao if descricao else None,
        color=disnake.Color(cor),
        timestamp=datetime.now()
    )

    if inter.guild:
        embed.set_footer(
            text=inter.guild.name,
            icon_url=inter.guild.icon.url if inter.guild.icon else None
        )

    if banner:
        embed.set_image(url=banner)
    if icon:
        embed.set_thumbnail(url=icon)

    if len(categorias) == 1:
        dropdown = None
        for categoriaID, categoria in categorias.items():
            if isinstance(categoria, dict):
                emoji_ref = categoria.get("emoji") or diretorio
                dropdown = create_button(
                    style=disnake.ButtonStyle.blurple,
                    label=categoria.get("nome", "Abrir Ticket"),
                    emoji_ref=emoji_ref,
                    custom_id=f"AbrirTicketCategoria_{ticketID}_{categoriaID}"
                )
                break

        if dropdown is None:
            dropdown = create_button(
                style=disnake.ButtonStyle.grey,
                label="Nenhuma categoria disponível",
                emoji_ref=negativo,
                custom_id=f"AbrirTicketCategoria_{ticketID}_placeholder",
                disabled=True
            )

        return embed, [dropdown]

    options = []
    for categoriaID, categoria in categorias.items():
        if isinstance(categoria, dict):
            options.append(
                create_select_option(
                    label=categoria.get("nome", "Sem Nome"),
                    value=categoriaID,
                    emoji_ref=categoria.get("emoji") or diretorio,
                    description=categoria.get("pre_descricao", None)
                )
            )

    if not options:
        options = [
            create_select_option(
                label="Nenhuma categoria disponível",
                value="placeholder",
                emoji_ref=negativo
            )
        ]

    dropdown = ui.StringSelect(
        placeholder="Selecione uma categoria para abrir",
        custom_id=f"AbrirCategoriaDropdown_{ticketID}",
        options=options,
        disabled=len(categorias) == 0,
    )

    return embed, [dropdown]

async def SincronizarTicket(inter: disnake.MessageInteraction, ticketID: str):
    try:
        with open("config.json", "r", encoding="utf-8-sig") as f:
            raw = f.read()
            config = json.loads(raw) if raw else {}
            server = config.get("server")
        if not server:
            return await _edit_inter_message(inter, content=f"{negativo} Servidor não configurado no config.json")
        
        server = int(server)
        server = inter.bot.get_guild(server)
        
        if not server:
            return await _edit_inter_message(inter, content="Servidor não encontrado.")
        
        db = ObterDatabase()
        
        if ticketID not in db:
            return await _edit_inter_message(inter, content="Ticket não encontrado.")

        ticket = ObterTicket(ticketID)
        embed, components = GerarMensagemTicket(inter, ticketID)

        # Agrupa por canal para não enviar múltiplos painéis no mesmo local
        ids_por_canal = {}
        for raw_id in ticket.get("ids", []) or []:
            try:
                channelID, messageID = str(raw_id).split("_")
                ids_por_canal.setdefault(channelID, set()).add(messageID)
            except Exception:
                continue

        novos_ids = []
        for channelID, message_ids in ids_por_canal.items():
            channel = None
            try:
                channel = inter.bot.get_channel(int(channelID))
            except Exception:
                channel = None
            if not channel:
                try:
                    channel = await inter.bot.fetch_channel(int(channelID))
                except Exception:
                    continue

            # Apaga todas as mensagens antigas registradas para esse canal
            for messageID in list(message_ids):
                try:
                    oldmsg = await channel.fetch_message(int(messageID))
                    if oldmsg:
                        await oldmsg.delete()
                except Exception:
                    pass

            # Envia apenas um painel por canal
            newmsg = await channel.send(embed=embed, components=components)
            novos_ids.append(f"{newmsg.channel.id}_{newmsg.id}")
        
        db[ticketID]["ids"] = novos_ids
        with open("Database/Tickets/ticket.json", "w", encoding="utf-8-sig") as f:
            json.dump(db, f, indent=4)
        
        await _edit_inter_message(inter, content=f"{positivo} Mensagens sincronizadas para todos os canais.")
        
    except Exception as e:
        return await _edit_inter_message(inter, content=f"{negativo} Ocorreu um erro ao sincronizar os canais: {str(e)}")