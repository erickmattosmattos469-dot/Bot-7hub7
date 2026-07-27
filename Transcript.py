import chat_exporter
import disnake
import json
from chat_exporter.construct.attachment_handler import AttachmentToDiscordChannelHandler

async def generate_transcript(channel: disnake.Thread, bot: disnake.Client):
    # Carregar canal de logs para anexos
    with open("Database/Server/canais.json", "r", encoding="utf-8-sig") as f:
        canais = json.load(f)
    
    logs_id = canais.get("tickets") or canais.get("logs")
    attachment_handler = None
    
    if logs_id:
        log_channel = bot.get_channel(int(logs_id))
        if log_channel:
            attachment_handler = AttachmentToDiscordChannelHandler(log_channel)

    # Inicializa o exportador de chat com o handler de anexos
    transcript = await chat_exporter.export(
        channel, 
        bot=bot, 
        attachment_handler=attachment_handler
    )
    
    if transcript is None:
        return None
    
    return transcript
