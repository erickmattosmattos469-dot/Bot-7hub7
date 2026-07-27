import disnake
import requests
from Functions.CarregarEmojis import *
from datetime import datetime
import asyncio
import json
import os

def _load_json_file(path, default=None):
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        return default

def obter_status():
    config = _load_json_file("config.json", default={}) or {}
    status_cfg = config.get("status") or {}
    name = status_cfg.get("name") or ""
    type = status_cfg.get("type") or "online"

    if type == "online": 
        type = disnake.Status.online
        activity = disnake.Game(
            name=name
        )
    if type == "idle": 
        type = disnake.Status.idle
        activity = disnake.Game(
            name=name
        )
    if type == "dnd": 
        type = disnake.Status.dnd
        activity = disnake.Game(
            name=name
        )
    if type == "streaming": 
        type = disnake.Status.streaming
        activity = disnake.Streaming(
            name=name,
            url="https://twitch.tv/discord"
        )

    return type, activity

def alterar_descricao_bot(bot):
    config = _load_json_file("config.json", default={}) or {}
    token = os.getenv("TOKEN") or config.get("token")

    descricao = (
        f"{parte_1}{parte_2}{parte_3}{parte_4}\n"
        "**Hive Solutions**\n"
        "https://discord.com/users/1247677302863691791"
    )

    url = f"https://discord.com/api/v9/applications/{bot.user.id}"
    headers = {
        "Authorization": f"Bot {token}",
        "Content-Type": "application/json",
    }
    payload = {
        "description": descricao
    }
    response = requests.patch(url, headers=headers, json=payload)
    return response.status_code, response.text

async def startBotlogs(bot):
    try:
        server_db = _load_json_file("Database/Server/canais.json", default={}) or {}
        logs = server_db.get("sistema")
        
        config = _load_json_file("config.json", default={}) or {}
        versao = config.get('versao')
        owner = os.getenv("OWNER") or config.get("owner")

        if not logs:
            return

        canal = None
        try:
            canal = bot.get_channel(int(logs))
        except Exception:
            canal = None

        if not canal:
            try:
                canal = await bot.fetch_channel(int(logs))
            except Exception as e:
                print(f"    ⚠️  Canal de sistema inválido ou inacessível ({logs}): {e}")
                return

        # Primeira embed - Status de inicialização
        embed_init = disnake.Embed(
            title=f"{lupa} — Inicializando sistema",
            description="A aplicação está carregando todos os componentes necessários. Aguarde...",
            timestamp=datetime.now(),
            color = disnake.Color(0xFFFF00)  # Amarelo para indicar carregamento
        )
        embed_init.add_field(name=f"{config3} Versão", value=f"`{versao}`", inline=True)
        embed_init.add_field(name=f"{clock} Iniciado em", value=f"<t:{int(datetime.now().timestamp())}:R>", inline=True)
        embed_init.add_field(name=f"{user} Dono", value=f"<@{owner}>", inline=True)
        embed_init.set_footer(text="ant ethical • Carregando...")

        # Envia a primeira embed
        init_message = await canal.send(embed=embed_init)
        
        # Aguarda o bot ficar completamente pronto com timeout mais longo
        ready_status = await wait_for_bot_ready(bot, timeout=600)  # Aumentado para 10 minutos
        
        if not ready_status:
            # Se deu timeout, envia uma mensagem de erro
            embed_error = disnake.Embed(
                title=f"{negativo} Erro na inicialização",
                description=f"{negativo} Timeout: O bot não ficou pronto no tempo esperado.",
                timestamp=datetime.now(),
                color=disnake.Color(0xFF0000)
            )
            embed_error.set_footer(text="ant ethical • Erro no sistema")
            
            try:
                await init_message.edit(embed=embed_error)
            except:
                # Se não conseguir editar, envia nova mensagem
                await canal.send(embed=embed_error)
            return
        
        # Segunda embed - Sistema totalmente carregado
        embed_ready = disnake.Embed(
            title=f"{reload} — Sistema totalmente carregado",
            description=f"{positivo} Todos os componentes foram carregados com sucesso!\n{positivo} Emojis verificados e carregados\n{positivo} Sistema pronto para uso",
            timestamp=datetime.now(),
            color = disnake.Color(0x00FF00)  # Verde para sucesso
        )
        embed_ready.add_field(name=f"{config3} Versão", value=f"`{versao}`", inline=True)
        embed_ready.add_field(name=f"{clock} Finalizado em", value=f"<t:{int(datetime.now().timestamp())}:R>", inline=True)
        embed_ready.add_field(name=f"{user} Dono", value=f"<@{owner}>", inline=True)
        embed_ready.set_footer(text="ant ethical • Sistema online")

        components = [
            disnake.ui.Button(label="Suporte", url="https://discord.com/users/1247677302863691791", emoji=link),
            disnake.ui.Button(label="Website", url="https://discord.com/users/1247677302863691791", emoji=web)
        ]
        
        # Tenta editar a mensagem original com tratamento de erro
        try:
            await init_message.edit(embed=embed_ready, components=components)
        except disnake.HTTPException as e:
            # Se não conseguir editar (mensagem muito antiga, erro de interação, etc.)
            print(f"    ⚠️  Não foi possível editar a mensagem de inicialização: {e}")
            # Envia uma nova mensagem
            await canal.send(embed=embed_ready, components=components)
        except Exception as e:
            print(f"    ⚠️  Erro inesperado ao editar mensagem: {e}")
            # Fallback: envia nova mensagem
            await canal.send(embed=embed_ready, components=components)

    except Exception as e:
        print(f"Erro ao executar startBotlogs: {e}")

async def startBotlogs_simple(bot):
    """Versão simplificada para quando não há canal de logs configurado"""
    try:
        # Aguarda o bot ficar completamente pronto
        ready_status = await wait_for_bot_ready(bot, timeout=600)  # Aumentado para 10 minutos
        
        if ready_status:
            print("    📊 Sistema de logs: Canal não configurado")
            print("    ✅ Bot totalmente inicializado e pronto para uso!")
        else:
            print("    ⚠️  TIMEOUT: Bot não ficou pronto no tempo esperado")
        
    except Exception as e:
        print(f"Erro ao executar startBotlogs_simple: {e}")

# Função helper para verificar se o bot está pronto
async def wait_for_bot_ready(bot, timeout=600):  # Aumentado para 10 minutos
    """Aguarda o bot ficar pronto ou timeout"""
    start_time = asyncio.get_event_loop().time()
    
    while not bot.is_ready():  # Mudança: usando is_ready() ao invés de fully_ready
        if asyncio.get_event_loop().time() - start_time > timeout:
            print("    ⚠️  TIMEOUT: Bot não ficou pronto no tempo esperado")
            return False
        await asyncio.sleep(1)
    
    # Aguarda um pouco mais para garantir que todos os componentes estejam carregados
    await asyncio.sleep(5)
    return True

async def mandarLogsServer(inter: disnake.MessageInteraction, embed):
    # Verifica se o bot está pronto antes de enviar logs
    if not inter.bot.is_ready():  # Mudança: usando is_ready() ao invés de fully_ready
        print("    ⚠️  Tentativa de enviar log antes do bot estar pronto")
        return
    
    try:
        server_db = _load_json_file("Database/Server/canais.json", default={}) or {}
        logs = server_db.get("logs")

        if not logs:
            return

        canal = inter.guild.get_channel(int(logs))
        if not canal: 
            return

        await canal.send(embed=embed)
    except Exception as e:
        print(f"Erro ao enviar log para servidor: {e}")

# Função alternativa mais robusta para logs de inicialização
async def startBotlogs_v2(bot):
    """Versão mais robusta que não depende de edição de mensagens"""
    try:
        server_db = _load_json_file("Database/Server/canais.json", default={}) or {}
        logs = server_db.get("sistema")
        
        config = _load_json_file("config.json", default={}) or {}
        versao = config.get('versao')
        owner = os.getenv("OWNER") or config.get("owner")

        if not logs:
            await startBotlogs_simple(bot)
            return

        canal = bot.get_channel(int(logs))
        if not canal:
            await startBotlogs_simple(bot)
            return

        # Envia mensagem de inicialização
        embed_init = disnake.Embed(
            title=f"{lupa} — Inicializando sistema",
            description="A aplicação está carregando todos os componentes necessários. Aguarde...",
            timestamp=datetime.now(),
            color = disnake.Color(0xFFFF00)
        )
        embed_init.add_field(name=f"{config3} Versão", value=f"`{versao}`", inline=True)
        embed_init.add_field(name=f"{clock} Iniciado em", value=f"<t:{int(datetime.now().timestamp())}:R>", inline=True)
        embed_init.add_field(name=f"{user} Dono", value=f"<@{owner}>", inline=True)
        embed_init.set_footer(text="ant ethical • Carregando...")

        await canal.send(embed=embed_init)
        
        # Aguarda o bot ficar pronto
        ready_status = await wait_for_bot_ready(bot, timeout=600)  # Aumentado para 10 minutos
        
        # Envia mensagem de conclusão (nova mensagem ao invés de editar)
        if ready_status:
            embed_ready = disnake.Embed(
                title=f"{reload} — Sistema totalmente carregado",
                description=f"{positivo} Todos os componentes foram carregados com sucesso!\n{positivo} Emojis verificados e carregados\n{positivo} Sistema pronto para uso",
                timestamp=datetime.now(),
                color = disnake.Color(0x00FF00)
            )
            embed_ready.add_field(name=f"{config3} Versão", value=f"`{versao}`", inline=True)
            embed_ready.add_field(name=f"{clock} Finalizado em", value=f"<t:{int(datetime.now().timestamp())}:R>", inline=True)
            embed_ready.add_field(name=f"{user} Dono", value=f"<@{owner}>", inline=True)
            embed_ready.set_footer(text="ant ethical • Sistema online")

            components = [
                disnake.ui.Button(label="Suporte", url="https://discord.gg/4rdN5WXm", emoji=link),
                disnake.ui.Button(label="Website", url="https://antethical.xyz", emoji=web)
            ]
            
            await canal.send(embed=embed_ready, components=components)
        else:
            # Envia mensagem de erro se timeout
            embed_error = disnake.Embed(
                title=f"{negativo} Erro no sistema",
                description=f"{negativo} O bot não conseguiu iniciar corretamente.",
                timestamp=datetime.now(),
                color=disnake.Color(0xFF0000)
            )
            embed_error.set_footer(text="ant ethical • Erro no sistema")
            await canal.send(embed=embed_error)

    except Exception as e:
        print(f"Erro ao executar startBotlogs_v2: {e}")

# Função adicional para verificar se todos os emojis estão carregados
def verificar_emojis():
    """Verifica se todos os emojis necessários estão definidos"""
    emojis_necessarios = ['lupa', 'config3', 'clock', 'user', 'reload', 'positivo']
    emojis_faltando = []
    
    for emoji in emojis_necessarios:
        try:
            globals()[emoji]
        except KeyError:
            emojis_faltando.append(emoji)
    
    if emojis_faltando:
        print(f"    ⚠️  Emojis não carregados: {', '.join(emojis_faltando)}")
        return False
    return True