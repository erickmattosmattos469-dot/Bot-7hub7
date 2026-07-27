import disnake
from disnake.ext import commands
from disnake import *
import asyncio
import json
from datetime import datetime, timedelta, timezone
from Functions.Config.Repostagem.Vendas import *

def ObterDatabase():
    filepath = "Database/Server/acoesauto.json"
    db = {}
    try:
        with open(filepath, "r", encoding='utf-8') as f:
            db = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    
    # Garante que as chaves principais existam e os tipos corretos
    if "mensagens_automaticas" not in db:
        db["mensagens_automaticas"] = []
    if "repostagem" not in db:
        db["repostagem"] = {"sistema": False}
    if "limpeza" not in db:
        db["limpeza"] = {"sistema": False, "canal": [], "delay": 0}
    if "lock_unlock" not in db:
        db["lock_unlock"] = {"sistema": False, "canal": [], "hora_trancar": "", "hora_destrancar": "", "canais_travados": []}
    
    # Garante que delay seja inteiro
    if "limpeza" in db and "delay" in db["limpeza"]:
        try:
            db["limpeza"]["delay"] = int(db["limpeza"]["delay"])
        except (ValueError, TypeError):
            db["limpeza"]["delay"] = 0
    
    return db

def SalvarDatabase(db):
    with open("Database/Server/acoesauto.json", "w", encoding='utf-8') as f:
        json.dump(db, f, indent=4, ensure_ascii=False)

async def acao_repostagem(bot):
    await bot.wait_until_ready()
    while not bot.is_closed():
        try:
            db = ObterDatabase()
            repostagem = db.get("repostagem", {})
            if repostagem.get("sistema", False):
                await RepostagemTodasMensagensVendas(bot)
        except Exception as e:
            print(f"Erro na acao_repostagem: {e}")
        await asyncio.sleep(5 * 60 * 60)

async def acao_limpeza(bot: commands.Bot):
    await bot.wait_until_ready()
    while not bot.is_closed():
        db = ObterDatabase()
        limpeza_config = db.get("limpeza", {})
        if limpeza_config.get("sistema", False):
            canais = [int(c) for c in limpeza_config.get("canal", []) if str(c).isdigit()]
            delay = int(limpeza_config.get("delay", 0))
            
            if delay > 0:
                await asyncio.sleep(delay * 60)
                for canal_id in canais:
                    channel = bot.get_channel(canal_id)
                    if channel:
                        try:
                            await channel.purge(limit=None)
                            print(f"Canal {channel.id} limpo com sucesso")
                        except disnake.Forbidden:
                            print(f"Sem permissão para limpar canal {channel.id}")
                        except Exception as e:
                            print(f"Erro ao limpar canal {channel.id}: {e}")
            else:
                await asyncio.sleep(60)
        else:
            await asyncio.sleep(60)

async def acao_mensagens(bot: commands.Bot):
    await bot.wait_until_ready()
    while not bot.is_closed():
        db = ObterDatabase()
        now = datetime.now(timezone.utc)
        modified = False
        
        for msg_config in db.get("mensagens_automaticas", []):
            if not msg_config.get("sistema_ativo") or not msg_config.get("delay"):
                continue

            try:
                delay_minutes = int(msg_config.get("delay", 0))
                last_sent_str = msg_config.get("last_sent")
                
                should_send = False
                if not last_sent_str:
                    should_send = True
                else:
                    try:
                        last_sent_dt = datetime.fromisoformat(last_sent_str)
                        if now >= last_sent_dt + timedelta(minutes=delay_minutes):
                            should_send = True
                    except ValueError:
                        should_send = True
                
                if should_send:
                    content = msg_config.get("content")
                    embed_data = msg_config.get("embed", {})
                    embed_to_send = disnake.Embed.from_dict(embed_data) if embed_data and any(embed_data.values()) else None

                    # Construir componentes
                    components_to_send = []
                    buttons_by_row = {}
                    for btn_config in msg_config.get("buttons", []):
                        row = int(btn_config.get("row", 0))
                        if row not in buttons_by_row:
                            buttons_by_row[row] = []
                        buttons_by_row[row].append(btn_config)

                    for row_num in sorted(buttons_by_row.keys()):
                        action_row = disnake.ui.ActionRow()
                        for btn in buttons_by_row[row_num]:
                            style_map = {
                                "primary": ButtonStyle.primary,
                                "secondary": ButtonStyle.secondary,
                                "success": ButtonStyle.success,
                                "danger": ButtonStyle.danger,
                                "link": ButtonStyle.link
                            }
                            btn_style = style_map.get(btn.get("style", "secondary"), ButtonStyle.secondary)
                            
                            if btn_style == ButtonStyle.link:
                                action_row.add_button(
                                    style=btn_style,
                                    label=btn.get("label"),
                                    emoji=btn.get("emoji"),
                                    url=btn.get("action", {}).get("url")
                                )
                            else:
                                action_row.add_button(
                                    style=btn_style,
                                    label=btn.get("label"),
                                    emoji=btn.get("emoji"),
                                    custom_id=f"ama_btn:{msg_config['id']}:{btn['id']}"
                                )
                        components_to_send.append(action_row)

                    # Estratégia "Edit-First" para reduzir Rate Limits e manter histórico
                    last_message_ids = msg_config.setdefault("last_message_ids", {})
                    new_last_message_ids = {}

                    for channel_id in msg_config.get("canais", []):
                        try:
                            channel_id = int(channel_id)
                            channel = bot.get_channel(channel_id)
                            if not channel:
                                continue
                            
                            if not content and not embed_to_send:
                                print(f"Pulando canal {channel_id} para mensagem automática: conteúdo e embed vazios")
                                continue
                            
                            message_sent = False
                            # Tentar editar mensagem existente se houver ID
                            if str(channel_id) in last_message_ids:
                                try:
                                    message_id = int(last_message_ids[str(channel_id)])
                                    old_msg = await channel.fetch_message(message_id)
                                    await old_msg.edit(
                                        content=content,
                                        embed=embed_to_send,
                                        components=components_to_send
                                    )
                                    new_last_message_ids[str(channel_id)] = str(old_msg.id)
                                    message_sent = True
                                    print(f"Mensagem {message_id} editada com sucesso no canal {channel_id}")
                                except (disnake.NotFound, disnake.Forbidden, disnake.HTTPException):
                                    # Se não achou ou falhou, tenta enviar uma nova abaixo
                                    pass

                            # Se não editou, envia uma nova
                            if not message_sent:
                                new_msg = await channel.send(
                                    content=content,
                                    embed=embed_to_send,
                                    components=components_to_send
                                )
                                new_last_message_ids[str(channel_id)] = str(new_msg.id)
                                print(f"Nova mensagem enviada no canal {channel_id}")

                        except Exception as e:
                            print(f"Erro ao processar canal {channel_id} para mensagem automática: {e}")

                    msg_config["last_sent"] = now.isoformat()
                    msg_config["last_message_ids"] = new_last_message_ids
                    modified = True

            except Exception as e:
                print(f"Erro ao processar mensagem automática {msg_config.get('name')}: {e}")
        
        if modified:
            SalvarDatabase(db)
        
        await asyncio.sleep(60)

async def acao_lock_unlock(bot: commands.Bot):
    await bot.wait_until_ready()
    while not bot.is_closed():
        try:
            db = ObterDatabase()
            config = db.get("lock_unlock", {})

            if not config.get("sistema", False):
                await asyncio.sleep(60)
                continue

            hora_trancar = config.get("hora_trancar")
            hora_destrancar = config.get("hora_destrancar")
            canais_configurados = [int(c) for c in config.get("canal", []) if str(c).isdigit()]
            canais_travados = [int(c) for c in config.get("canais_travados", []) if str(c).isdigit()]
            
            agora_utc = datetime.now(timezone.utc).strftime("%H:%M")
            db_modificada = False

            # Lógica para Trancar
            if agora_utc == hora_trancar:
                for canal_id in canais_configurados:
                    if canal_id in canais_travados:
                        continue
                    
                    channel = bot.get_channel(canal_id)
                    if not channel or not isinstance(channel, (disnake.TextChannel, disnake.VoiceChannel, disnake.CategoryChannel)):
                        continue
                    
                    try:
                        everyone_role = channel.guild.default_role
                        overwrites = channel.overwrites_for(everyone_role)
                        overwrites.send_messages = False
                        await channel.set_permissions(everyone_role, overwrite=overwrites, reason="Travamento automático")
                        
                        if canal_id not in canais_travados:
                            canais_travados.append(canal_id)
                            db_modificada = True
                    except Exception as e:
                        print(f"Erro ao travar canal {canal_id}: {e}")

            # Lógica para Destrancar
            if agora_utc == hora_destrancar:
                for canal_id in canais_configurados:
                    if canal_id not in canais_travados:
                        continue
                    
                    channel = bot.get_channel(canal_id)
                    if not channel or not isinstance(channel, (disnake.TextChannel, disnake.VoiceChannel, disnake.CategoryChannel)):
                        continue

                    try:
                        everyone_role = channel.guild.default_role
                        overwrites = channel.overwrites_for(everyone_role)
                        overwrites.send_messages = None  # Remove a restrição
                        await channel.set_permissions(everyone_role, overwrite=overwrites, reason="Destravamento automático")
                        
                        if canal_id in canais_travados:
                            canais_travados.remove(canal_id)
                            db_modificada = True
                    except Exception as e:
                        print(f"Erro ao destravar canal {canal_id}: {e}")
            
            if db_modificada:
                db["lock_unlock"]["canais_travados"] = canais_travados
                SalvarDatabase(db)

        except Exception as e:
            print(f"Erro no loop de acao_lock_unlock: {e}")
        
        await asyncio.sleep(60)

async def executar_acoes(bot):
    await asyncio.gather(
        acao_repostagem(bot),
        acao_limpeza(bot),
        acao_mensagens(bot),
        acao_lock_unlock(bot)
    )