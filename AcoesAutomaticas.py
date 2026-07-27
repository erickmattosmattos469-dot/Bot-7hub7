import disnake
import json
from disnake.ext import commands
from disnake import *
from Functions.CarregarEmojis import *
from Functions.CarregarEmojis import safe_emoji
from datetime import datetime

class Modals():
    class AlterarLimpezaModal(disnake.ui.Modal):
        def __init__(self):
            db = ObterDatabase()
            limpeza = db["limpeza"]

            components = [
                disnake.ui.TextInput(
                    label="IDs dos canais para limpar (linha)",
                    placeholder="Deixe em branco para desativar. Coloque um ID por linha.",
                    custom_id="idscanais",
                    style=TextInputStyle.long,
                    required=False,
                    value="\n".join(str(c) for c in limpeza.get("canal", []))
                ),
                disnake.ui.TextInput(
                    label="Delay da limpeza",
                    placeholder="Calculado em minutos",
                    custom_id="delay",
                    style=TextInputStyle.short,
                    required=False,
                    value=str(limpeza.get("delay", ""))
                ),
            ]
            super().__init__(title="Configurar Limpeza", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, view=None)
            canais = inter.text_values["idscanais"]
            delay = inter.text_values["delay"]

            try:
                delay = int(delay) if delay else None
            except ValueError:
                embed, view = PanelsAcoesAuto.ObterPainelLimpeza(inter)
                try:
                    if not inter.response.is_done():
                        await inter.response.edit_message(content=None, embed=embed, view=view)
                    else:
                        await inter.message.edit(content=None, embed=embed, view=view)
                except Exception:
                    pass
                await inter.followup.send(f"{negativo} Não foi possível transformar o delay em minutos.", ephemeral=True, delete_after=3)
                return
            
            canais_parsed = []
            if canais:
                for canal_str in canais.split("\n"):
                    if canal_str.strip():
                        try:
                            canal_obj = inter.guild.get_channel(int(canal_str.strip()))
                            if canal_obj:
                                canais_parsed.append(canal_obj.id)
                            else:
                                await inter.followup.send(f"{negativo} ID de canal '{canal_str.strip()}' não encontrado no servidor, ignorado.", ephemeral=True, delete_after=3)
                        except ValueError:
                            await inter.followup.send(f"{negativo} ID de canal inválido ignorado: '{canal_str.strip()}'", ephemeral=True, delete_after=3)

            db = ObterDatabase()
            db["limpeza"]["canal"] = canais_parsed
            db["limpeza"]["delay"] = delay

            with open("Database/Server/acoesauto.json", "w") as f:
                json.dump(db, f, indent=4)

            embed, view = PanelsAcoesAuto.ObterPainelLimpeza(inter)
            try:
                if not inter.response.is_done():
                    await inter.response.edit_message(content=None, embed=embed, view=view)
                else:
                    await inter.message.edit(content=None, embed=embed, view=view)
            except Exception:
                pass
            await inter.followup.send(f"{positivo} Configurações de limpeza salvas!", ephemeral=True, delete_after=3)

    class AlterarReacaoModal(disnake.ui.Modal):
        def __init__(self):
            db = ObterDatabase()
            reacoes = db["reacoes"]

            components = [
                disnake.ui.TextInput(
                    label="IDs dos canais para reações (linha)",
                    placeholder="Deixe em branco para desativar. Coloque um ID por linha.",
                    custom_id="idscanais",
                    style=TextInputStyle.long,
                    required=False,
                    value="\n".join(str(c) for c in reacoes.get("canal", []))
                ),
                disnake.ui.TextInput(
                    label="Emoji da reação",
                    placeholder="<:emoji:123456789101112>",
                    custom_id="emoji",
                    style=TextInputStyle.short,
                    required=False,
                    value=reacoes.get("emoji", "")
                ),
            ]
            super().__init__(title="Configurar Reações Automáticas", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, view=None)
            
            canais_input = inter.text_values["idscanais"]
            emoji = inter.text_values["emoji"]

            canais_parsed = []
            if canais_input:
                for canal_str in canais_input.split("\n"):
                    if canal_str.strip():
                        try:
                            channel_id = int(canal_str.strip())
                            if inter.guild.get_channel(channel_id):
                                canais_parsed.append(channel_id)
                            else:
                                await inter.followup.send(f"{negativo} Canal ID '{canal_str.strip()}' não encontrado, ignorado.", ephemeral=True, delete_after=3)
                        except ValueError:
                            await inter.followup.send(f"{negativo} ID de canal inválido ignorado: '{canal_str.strip()}'", ephemeral=True, delete_after=3)

            db = ObterDatabase()
            db["reacoes"]["canal"] = canais_parsed
            db["reacoes"]["emoji"] = emoji

            with open("Database/Server/acoesauto.json", "w") as f:
                json.dump(db, f, indent=4)

            embed, view = PanelsAcoesAuto.ObterPainelReacoes(inter)
            try:
                if not inter.response.is_done():
                    await inter.response.edit_message(content=None, embed=embed, view=view)
                else:
                    await inter.message.edit(content=None, embed=embed, view=view)
            except Exception:
                pass
            await inter.followup.send(f"{positivo} Configurações de reações salvas!", ephemeral=True, delete_after=3)



    class AlterarLockUnlockCanalModal(disnake.ui.Modal):
        def __init__(self):
            db = ObterDatabase()
            lock_unlock = db.get("lock_unlock", {})
            components = [
                disnake.ui.TextInput(
                    label="IDs dos canais (separados por linha)",
                    placeholder="Deixe em branco para desativar. Coloque um ID por linha.",
                    custom_id="idscanais",
                    style=TextInputStyle.long,
                    required=False,
                    value="\n".join(str(c) for c in lock_unlock.get("canal", []))
                ),
            ]
            super().__init__(title="Configurar Canais Lock/Unlock", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            await inter.response.edit_message(f"{carregarAnimado} Salvando...", embed=None, view=None)
            canais_input = inter.text_values["idscanais"]
            canais_parsed = []
            if canais_input:
                for canal_str in canais_input.split("\n"):
                    if canal_str.strip():
                        try:
                            channel_id = int(canal_str.strip())
                            if inter.guild.get_channel(channel_id):
                                canais_parsed.append(channel_id)
                            else:
                                await inter.followup.send(f"{negativo} Canal ID '{canal_str.strip()}' não encontrado.", ephemeral=True, delete_after=3)
                        except ValueError:
                            await inter.followup.send(f"{negativo} ID de canal inválido: '{canal_str.strip()}'", ephemeral=True, delete_after=3)
            
            db = ObterDatabase()
            db["lock_unlock"]["canal"] = canais_parsed
            with open("Database/Server/acoesauto.json", "w") as f:
                json.dump(db, f, indent=4)
            
            embed, view = PanelsAcoesAuto.ObterPainelLockUnlock(inter)
            try:
                if not inter.response.is_done():
                    await inter.response.edit_message(embed=embed, view=view)
                else:
                    await inter.message.edit(embed=embed, view=view)
            except Exception:
                pass
            await inter.followup.send(f"{positivo} Canais de Lock/Unlock salvos!", ephemeral=True, delete_after=3)

    class AlterarLockUnlockHorariosModal(disnake.ui.Modal):
        def __init__(self):
            db = ObterDatabase()
            lock_unlock = db.get("lock_unlock", {})
            hora_trancar = lock_unlock.get("hora_trancar", "")
            hora_destrancar = lock_unlock.get("hora_destrancar", "")

            components = [
                disnake.ui.TextInput(
                    label="Hora de Trancar (HH:MM)",
                    placeholder="Ex: 22:00",
                    custom_id="hora_trancar",
                    style=TextInputStyle.short,
                    required=False,
                    value=hora_trancar
                ),
                disnake.ui.TextInput(
                    label="Hora de Destrancar (HH:MM)",
                    placeholder="Ex: 08:00",
                    custom_id="hora_destrancar",
                    style=TextInputStyle.short,
                    required=False,
                    value=hora_destrancar
                ),
            ]
            super().__init__(title="Configurar Horários de Lock/Unlock", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            await inter.response.edit_message(f"{carregarAnimado} Salvando...", embed=None, view=None)
            hora_trancar = inter.text_values["hora_trancar"].strip()
            hora_destrancar = inter.text_values["hora_destrancar"].strip()

            valid = True
            if hora_trancar:
                try:
                    datetime.strptime(hora_trancar, "%H:%M")
                except ValueError:
                    valid = False
                    await inter.followup.send(f"{negativo} Formato inválido para Hora de Trancar. Use HH:MM.", ephemeral=True, delete_after=5)
            
            if hora_destrancar:
                try:
                    datetime.strptime(hora_destrancar, "%H:%M")
                except ValueError:
                    valid = False
                    await inter.followup.send(f"{negativo} Formato inválido para Hora de Destrancar. Use HH:MM.", ephemeral=True, delete_after=5)

            if not valid:
                embed, view = PanelsAcoesAuto.ObterPainelLockUnlock(inter)
                try:
                    if not inter.response.is_done():
                        await inter.response.edit_message(embed=embed, view=view)
                    else:
                        await inter.message.edit(embed=embed, view=view)
                except Exception:
                    pass
                return

            db = ObterDatabase()
            db["lock_unlock"]["hora_trancar"] = hora_trancar
            db["lock_unlock"]["hora_destrancar"] = hora_destrancar

            with open("Database/Server/acoesauto.json", "w") as f:
                json.dump(db, f, indent=4)
            
            embed, view = PanelsAcoesAuto.ObterPainelLockUnlock(inter)
            try:
                if not inter.response.is_done():
                    await inter.response.edit_message(embed=embed, view=view)
                else:
                    await inter.message.edit(embed=embed, view=view)
            except Exception:
                pass
            await inter.followup.send(f"{positivo} Horários de Lock/Unlock salvos!", ephemeral=True, delete_after=3)

    class AlterarRandomGifsCanalModal(disnake.ui.Modal):
        def __init__(self, tipo_canal: str):
            self.tipo_canal = tipo_canal
            db = ObterDatabase()
            random_gifs = db.get("random_gifs", {})
            
            components = [
                disnake.ui.TextInput(
                    label=f"ID do canal de {tipo_canal}",
                    placeholder="Deixe em branco para desativar",
                    custom_id="idcanal",
                    style=TextInputStyle.short,
                    required=False,
                    value=str(random_gifs.get(f"canal_{tipo_canal}", "") or "")
                )
            ]
            super().__init__(title=f"Configurar Canal de {tipo_canal.capitalize()}", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            await inter.response.edit_message(f"{carregarAnimado} Salvando...", embed=None, view=None)
            canal_id_str = inter.text_values["idcanal"].strip()
            canal_id = None

            if canal_id_str:
                try:
                    canal_obj = inter.guild.get_channel(int(canal_id_str))
                    if canal_obj:
                        canal_id = canal_obj.id
                    else:
                        await inter.followup.send(f"{negativo} ID de canal '{canal_id_str}' não encontrado.", ephemeral=True, delete_after=3)
                except ValueError:
                    await inter.followup.send(f"{negativo} ID de canal inválido: '{canal_id_str}'", ephemeral=True, delete_after=3)
            
            db = ObterDatabase()
            if "random_gifs" not in db:
                db["random_gifs"] = {}
            db["random_gifs"][f"canal_{self.tipo_canal}"] = canal_id
            
            with open("Database/Server/acoesauto.json", "w") as f:
                json.dump(db, f, indent=4)
            
            embed, view = PanelsAcoesAuto.ObterPainelRandomGifs(inter)
            try:
                if not inter.response.is_done():
                    await inter.response.edit_message(embed=embed, view=view)
                else:
                    await inter.message.edit(embed=embed, view=view)
            except Exception:
                pass
            await inter.followup.send(f"{positivo} Canal de {self.tipo_canal} configurado!", ephemeral=True, delete_after=3)

def ObterDatabase():
    default_db = {
        "repostagem": {"sistema": False},
        "limpeza": {"sistema": False, "canal": [], "delay": 0},
        "reacoes": {"sistema": False, "canal": [], "emoji": ""},
        "lock_unlock": {"sistema": False, "canal": [], "hora_trancar": "", "hora_destrancar": ""},
        "mensagens_content": [],
        "mensagens_embed": [],
        "random_gifs": {
            "sistema": False,
            "canal_icones": None,
            "canal_gifs": None,
            "canal_banners": None,
            "tema": "0x3498db"
        }
    }
    
    try:
        with open("Database/Server/acoesauto.json", "r", encoding="utf-8-sig") as f:
            db = json.load(f)
        
        keys_updated = False
        for key, value in default_db.items():
            if key not in db:
                db[key] = value
                keys_updated = True
            elif isinstance(value, dict):
                 for sub_key in value:
                     if sub_key not in db.get(key, {}):
                         db[key][sub_key] = value[sub_key]
                         keys_updated = True

        if keys_updated:
            with open("Database/Server/acoesauto.json", "w") as f:
                json.dump(db, f, indent=4)
        
        return db

    except (FileNotFoundError, json.JSONDecodeError):
        with open("Database/Server/acoesauto.json", "w") as f:
            json.dump(default_db, f, indent=4)
        return default_db

class PanelsAcoesAuto():
    @staticmethod
    def ObterPainelRepostagem(inter: disnake.MessageInteraction):
        db = ObterDatabase()
        repostagem = db.get("repostagem", {})
        sistema = repostagem.get("sistema", False)
        
        sistemaText = f"{positivo} ``Habilitado``" if sistema else f"{negativo} ``Desabilitado``"
        Button = {"Label": "Desabilitar" if sistema else "Habilitar", "Style": disnake.ButtonStyle.red if sistema else disnake.ButtonStyle.green}
        
        embed = disnake.Embed(
            title="Repostagem | Ações Automáticas",
            description="Seu Bot Ant Ethical vai repostar seus produtos periodicamente (a cada 3 horas), apagando a mensagem antiga e enviando-a novamente.",
            timestamp=datetime.now(),
            color=disnake.Color.blue()
        ).set_footer(text=inter.guild.name, icon_url=inter.guild.icon.url if inter.guild.icon else None)
        embed.add_field(name="Sistema", value=sistemaText)
        
        view = disnake.ui.View()
        view.add_item(disnake.ui.Button(label=Button["Label"], style=Button["Style"], emoji=reload, custom_id="AtivarDesativarSistemaAcoesAuto_repostagem"))
        view.add_item(disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="GerenciarAcoesAutomaticas"))
        return embed, view

    @staticmethod
    def ObterPainelLimpeza(inter: disnake.MessageInteraction):
        db = ObterDatabase()
        limpeza = db.get("limpeza", {})
        sistema = limpeza.get("sistema", False)
        canal = limpeza.get("canal", [])
        delay = limpeza.get("delay", 0)
        
        canais_formatados = "\n".join(f"<#{c}>" for c in canal) if canal else f"{negativo} ``Não definido``"
        delay_formatted = f"{positivo} ``{delay} minutos``" if delay else f"{negativo} ``Não definido``"
        sistemaText = f"{positivo} ``Habilitado``" if sistema else f"{negativo} ``Desabilitado``"
        Button = {"Label": "Desabilitar" if sistema else "Habilitar", "Style": disnake.ButtonStyle.red if sistema else disnake.ButtonStyle.green}
        
        embed = disnake.Embed(
            title="Limpeza | Ações Automáticas",
            description="Seu Bot Ant Ethical realizará a limpeza automática das mensagens nos canais selecionados por você, conforme o horário estabelecido.",
            timestamp=datetime.now(),
            color=disnake.Color.blue()
        ).set_footer(text=inter.guild.name, icon_url=inter.guild.icon.url if inter.guild.icon else None)
        embed.add_field(name="Sistema", value=sistemaText, inline=True)
        embed.add_field(name="Delay", value=delay_formatted, inline=True)
        embed.add_field(name="Canais", value=canais_formatados, inline=False)
        
        view = disnake.ui.View()
        view.add_item(disnake.ui.Button(label=Button["Label"], style=Button["Style"], emoji=reload, custom_id="AtivarDesativarSistemaAcoesAuto_limpeza"))
        view.add_item(disnake.ui.Button(label="Configurar", style=disnake.ButtonStyle.blurple, emoji=editar, custom_id="ConfigurarSistemaLimpeza"))
        view.add_item(disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="GerenciarAcoesAutomaticas"))
        return embed, view

    @staticmethod
    def ObterPainelReacoes(inter: disnake.MessageInteraction):
        db = ObterDatabase()
        reacoes = db.get("reacoes", {})
        sistema = reacoes.get("sistema", False)
        canal = reacoes.get("canal", [])
        emoji = reacoes.get("emoji", "")
        
        sistemaText = f"{positivo} ``Habilitado``" if sistema else f"{negativo} ``Desabilitado``"
        Button = {"Label": "Desabilitar" if sistema else "Habilitar", "Style": disnake.ButtonStyle.red if sistema else disnake.ButtonStyle.green}
        canais_formatados = "\n".join(f"<#{c}>" for c in canal) if canal else f"{negativo} ``Não definido``"
        emoji_display = f"{emoji}" if emoji else f"{negativo} ``Não definido``"
        
        embed = disnake.Embed(
            title="Reações | Ações Automáticas",
            description="Seu Bot Ant Ethical reagirá a todas mensagens enviadas em um canal definido.",
            timestamp=datetime.now(),
            color=disnake.Color.blue()
        ).set_footer(text=inter.guild.name, icon_url=inter.guild.icon.url if inter.guild.icon else None)
        embed.add_field(name="Sistema", value=sistemaText, inline=True)
        embed.add_field(name="Emoji", value=emoji_display, inline=True)
        embed.add_field(name="Canais", value=canais_formatados, inline=False)
        
        view = disnake.ui.View()
        view.add_item(disnake.ui.Button(label=Button["Label"], style=Button["Style"], emoji=reload, custom_id="AtivarDesativarSistemaAcoesAuto_reacoes"))
        view.add_item(disnake.ui.Button(label="Configurar", style=disnake.ButtonStyle.blurple, emoji=editar, custom_id="ConfigurarSistemaReacoes"))
        view.add_item(disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="GerenciarAcoesAutomaticas"))
        return embed, view


    @staticmethod
    def ObterPainelLockUnlock(inter: disnake.MessageInteraction):
        db = ObterDatabase()
        lock_unlock = db.get("lock_unlock", {})
        sistema = lock_unlock.get("sistema", False)
        canais = lock_unlock.get("canal", [])
        hora_trancar = lock_unlock.get("hora_trancar", "")
        hora_destrancar = lock_unlock.get("hora_destrancar", "")

        sistema_text = f"{positivo} ``Habilitado``" if sistema else f"{negativo} ``Desabilitado``"
        button_toggle = {"Label": "Desabilitar" if sistema else "Habilitar", "Style": disnake.ButtonStyle.red if sistema else disnake.ButtonStyle.green}
        canais_text = "\n".join(f"<#{c}>" for c in canais) if canais else f"{negativo} ``Não definido``"
        trancar_text = f"{positivo} ``{hora_trancar}``" if hora_trancar else f"{negativo} ``Não definido``"
        destrancar_text = f"{positivo} ``{hora_destrancar}``" if hora_destrancar else f"{negativo} ``Não definido``"

        embed = disnake.Embed(
            title="Lock/Unlock | Ações Automáticas",
            description="Seu Bot Ant Ethical vai trancar e destrancar automaticamente os canais em horários específicos.",
            timestamp=datetime.now(),
            color=disnake.Color.blue()
        ).set_footer(text=inter.guild.name, icon_url=inter.guild.icon.url if inter.guild.icon else None)
        embed.add_field(name="Sistema", value=sistema_text, inline=False)
        embed.add_field(name="Hora de Trancar", value=trancar_text, inline=True)
        embed.add_field(name="Hora de Destrancar", value=destrancar_text, inline=True)
        embed.add_field(name="Canais", value=canais_text, inline=False)
        
        view = disnake.ui.View()
        view.add_item(disnake.ui.Button(label=button_toggle["Label"], style=button_toggle["Style"], emoji=reload, custom_id="AtivarDesativarSistemaAcoesAuto_lock_unlock"))
        view.add_item(disnake.ui.Button(label="Configurar Canais", style=disnake.ButtonStyle.blurple, emoji=editar, custom_id="ConfigurarSistemaLockUnlock_Canal"))
        view.add_item(disnake.ui.Button(label="Configurar Horários", emoji=clock, style=disnake.ButtonStyle.blurple, custom_id="ConfigurarSistemaLockUnlock_Horarios"))
        view.add_item(disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="GerenciarAcoesAutomaticas"))
        return embed, view

    @staticmethod
    def ObterPainelRandomGifs(inter: disnake.MessageInteraction):
        db = ObterDatabase()
        random_gifs = db.get("random_gifs", {})
        sistema = random_gifs.get("sistema", False)
        canal_icones = random_gifs.get("canal_icones")
        canal_gifs = random_gifs.get("canal_gifs")
        canal_banners = random_gifs.get("canal_banners")
        tema = random_gifs.get("tema", "0x3498db")

        sistema_text = f"{ligado} ``Habilitado``" if sistema else f"{desligado} ``Desabilitado``"
        button_toggle = {"Label": "Desabilitar" if sistema else "Habilitar", "Style": disnake.ButtonStyle.red if sistema else disnake.ButtonStyle.green}
        icones_text = f"<#{canal_icones}>" if canal_icones else f"{negativo} ``Não definido``"
        gifs_text = f"<#{canal_gifs}>" if canal_gifs else f"{negativo} ``Não definido``"
        banners_text = f"<#{canal_banners}>" if canal_banners else f"{negativo} ``Não definido``"
        tema_text = f"``{tema}``"

        embed = disnake.Embed(
            title="Random Gifs | Ações Automáticas",
            description="Configure o sistema de Random Gifs do seu bot Ant Ethical. O bot enviará periodicamente gifs, ícones e banners aleatórios nos canais configurados.",
            timestamp=datetime.now(),
            color=disnake.Color.blue()
        ).set_footer(text=inter.guild.name, icon_url=inter.guild.icon.url if inter.guild.icon else None)
        
        embed.add_field(name="Sistema", value=sistema_text, inline=False)
        embed.add_field(name="Canal de Ícones", value=icones_text, inline=True)
        embed.add_field(name="Canal de Gifs", value=gifs_text, inline=True)
        embed.add_field(name="Canal de Banners", value=banners_text, inline=True)
        embed.add_field(name="Tema", value=tema_text, inline=False)

        view = disnake.ui.View()
        view.add_item(disnake.ui.Button(label=button_toggle["Label"], style=button_toggle["Style"], emoji=reload, custom_id="AtivarDesativarRandomGifs", row=0))
        view.add_item(disnake.ui.Button(label="Canal de Ícones", style=disnake.ButtonStyle.blurple, emoji=editar, custom_id="ConfigurarCanalRandomGifs_icones", row=1))
        view.add_item(disnake.ui.Button(label="Canal de Gifs", style=disnake.ButtonStyle.blurple, emoji=editar, custom_id="ConfigurarCanalRandomGifs_gifs", row=1))
        view.add_item(disnake.ui.Button(label="Canal de Banners", style=disnake.ButtonStyle.blurple, emoji=editar, custom_id="ConfigurarCanalRandomGifs_banners", row=1))
        view.add_item(disnake.ui.Button(label="Configurar Tema", style=disnake.ButtonStyle.blurple, custom_id="ConfigurarTemaRandomGifs", row=2))
        view.add_item(disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="GerenciarAcoesAutomaticas", row=2))
        
        return embed, view

    @staticmethod
    def ObterPainelTemaRandomGifs(inter: disnake.MessageInteraction):
        embed = disnake.Embed(
            title="Selecione um Tema para Random Gifs",
            description="Escolha a cor que será usada nos embeds do sistema de Random Gifs.",
            color=disnake.Color.blue()
        )
        
        options = [
            disnake.SelectOption(label="Preto", value="0x000000"),
            disnake.SelectOption(label="Azul (Padrão)", value="0x3498db"),
            disnake.SelectOption(label="Vermelho", value="0xe74c3c"),
            disnake.SelectOption(label="Verde", value="0x2ecc71"),
            disnake.SelectOption(label="Amarelo", value="0xf1c40f"),
            disnake.SelectOption(label="Roxo", value="0x9b59b6"),
            disnake.SelectOption(label="Laranja", value="0xe67e22"),
            disnake.SelectOption(label="Branco", value="0xffffff"),
        ]
        
        select = disnake.ui.Select(placeholder="Escolha o tema...", options=options, custom_id="SelecionarTemaRandomGifs")
        back_button = disnake.ui.Button(label="Voltar", custom_id="AcessarRandomGifsAcoesAuto", emoji=voltar)
        
        view = disnake.ui.View()
        view.add_item(select)
        view.add_item(back_button)
        
        return embed, view

class AcoesAutoCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _edit_inter_message(self, inter, **kwargs):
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

    @commands.Cog.listener("on_message_interaction")
    async def AcoesAutoInteractionListener(self, inter: disnake.MessageInteraction):
        if not inter.data or not hasattr(inter.data, "custom_id"):
            return
            
        custom_id = inter.data.custom_id
        
        if custom_id == "GerenciarAcoesAutomaticas":
            await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, view=None)
            msg = "Escolha uma ação para configurar"
            
            view = disnake.ui.View()
            view.add_item(disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Repostagem", emoji=reload, custom_id="AcessarRepostagemAcoesAuto", row=0))
            view.add_item(disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Limpeza", emoji=apagar, custom_id="AcessarLimpezaAcoesAuto", row=0))
            view.add_item(disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Reações", emoji=cloud, custom_id="AcessarReacoesAcoesAuto", row=0))
            view.add_item(disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Lock/Unlock", emoji=cadeado, custom_id="AcessarLockUnlockAcoesAuto", row=1))
            view.add_item(disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Mensagens", emoji=mensagem, custom_id="AcessarMensagensAcoesAuto", row=1))
            view.add_item(disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Random Gifs", emoji=foto, custom_id="AcessarRandomGifsAcoesAuto", row=2))
            view.add_item(disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="PainelInicial", row=2))

            await self._edit_inter_message(inter, content=msg, view=view, embed=None)
        
        elif custom_id == "AcessarRepostagemAcoesAuto":
            await inter.response.edit_message(f"{carregarAnimado} Carregando...", embed=None, view=None)
            embed, view = PanelsAcoesAuto.ObterPainelRepostagem(inter)
            await self._edit_inter_message(inter, content=None, embed=embed, view=view)

        elif custom_id == "AcessarLimpezaAcoesAuto":
            await inter.response.edit_message(f"{carregarAnimado} Carregando...", embed=None, view=None)
            embed, view = PanelsAcoesAuto.ObterPainelLimpeza(inter)
            await self._edit_inter_message(inter, content=None, embed=embed, view=view)

        elif custom_id == "AcessarReacoesAcoesAuto":
            await inter.response.edit_message(f"{carregarAnimado} Carregando...", embed=None, view=None)
            embed, view = PanelsAcoesAuto.ObterPainelReacoes(inter)
            await self._edit_inter_message(inter, content=None, embed=embed, view=view)
        

        elif custom_id == "AcessarLockUnlockAcoesAuto":
            await inter.response.edit_message(f"{carregarAnimado} Carregando...", embed=None, view=None)
            embed, view = PanelsAcoesAuto.ObterPainelLockUnlock(inter)
            await self._edit_inter_message(inter, content=None, embed=embed, view=view)

        elif custom_id == "AcessarRandomGifsAcoesAuto":
            await inter.response.edit_message(f"{carregarAnimado} Carregando...", embed=None, view=None)
            embed, view = PanelsAcoesAuto.ObterPainelRandomGifs(inter)
            await self._edit_inter_message(inter, content=None, embed=embed, view=view)

        elif custom_id.startswith("AtivarDesativarSistemaAcoesAuto_"):
            await inter.response.edit_message(f"{carregarAnimado} Atualizando...", embed=None, view=None)
            sistema_tipo = custom_id.replace("AtivarDesativarSistemaAcoesAuto_", "")
            
            db = ObterDatabase()
            if sistema_tipo in db:
                db[sistema_tipo]["sistema"] = not db[sistema_tipo].get("sistema", False)
                with open("Database/Server/acoesauto.json", "w") as f:
                    json.dump(db, f, indent=4)
            
            if sistema_tipo == "repostagem":
                embed, view = PanelsAcoesAuto.ObterPainelRepostagem(inter)
            elif sistema_tipo == "limpeza":
                embed, view = PanelsAcoesAuto.ObterPainelLimpeza(inter)
            elif sistema_tipo == "reacoes":
                embed, view = PanelsAcoesAuto.ObterPainelReacoes(inter)
            elif sistema_tipo == "lock_unlock":
                embed, view = PanelsAcoesAuto.ObterPainelLockUnlock(inter)
            
            await self._edit_inter_message(inter, content=None, embed=embed, view=view)

        elif custom_id == "AtivarDesativarRandomGifs":
            await inter.response.edit_message(f"{carregarAnimado} Atualizando...", embed=None, view=None)
            db = ObterDatabase()
            db["random_gifs"]["sistema"] = not db["random_gifs"].get("sistema", False)
            
            with open("Database/Server/acoesauto.json", "w") as f:
                json.dump(db, f, indent=4)
            
            embed, view = PanelsAcoesAuto.ObterPainelRandomGifs(inter)
            await self._edit_inter_message(inter, content=None, embed=embed, view=view)

        elif custom_id == "ConfigurarSistemaLimpeza": 
            await inter.response.send_modal(Modals.AlterarLimpezaModal())
        elif custom_id == "ConfigurarSistemaReacoes": 
            await inter.response.send_modal(Modals.AlterarReacaoModal())


        elif custom_id == "ConfigurarSistemaLockUnlock_Canal":
            await inter.response.send_modal(Modals.AlterarLockUnlockCanalModal())
        elif custom_id == "ConfigurarSistemaLockUnlock_Horarios":
            await inter.response.send_modal(Modals.AlterarLockUnlockHorariosModal())

        elif custom_id.startswith("ConfigurarCanalRandomGifs_"):
            tipo_canal = custom_id.replace("ConfigurarCanalRandomGifs_", "")
            await inter.response.send_modal(Modals.AlterarRandomGifsCanalModal(tipo_canal))
            
        elif custom_id == "ConfigurarTemaRandomGifs":
            await inter.response.edit_message(f"{carregarAnimado} Carregando...", embed=None, view=None)
            embed, view = PanelsAcoesAuto.ObterPainelTemaRandomGifs(inter)
            await self._edit_inter_message(inter, content=None, embed=embed, view=view)
            
        elif custom_id == "SelecionarTemaRandomGifs":
            tema_selecionado = inter.values[0]
            db = ObterDatabase()
            db["random_gifs"]["tema"] = tema_selecionado
            
            with open("Database/Server/acoesauto.json", "w") as f:
                json.dump(db, f, indent=4)
            
            await inter.response.edit_message(f"{carregarAnimado} Atualizando...", embed=None, view=None)
            embed, view = PanelsAcoesAuto.ObterPainelRandomGifs(inter)
            await self._edit_inter_message(inter, embed=embed, view=view)
            await inter.followup.send(f"{positivo} Tema do Random Gifs alterado!", ephemeral=True, delete_after=3)

def setup(bot: commands.Bot):
    bot.add_cog(AcoesAutoCommand(bot))