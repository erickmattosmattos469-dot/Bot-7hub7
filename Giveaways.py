import disnake
from disnake.ext import commands
import json
import random
import time
import re
import os
from datetime import datetime
from typing import Dict, List, Optional
from Functions.CarregarEmojis import *
from Functions.CarregarEmojis import safe_emoji
# from disnake import ChannelSelect, ChannelType  # certifique-se de que está importado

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

class GiveawaySystem:
    MAX_GIVEAWAYS = 25

    def __init__(self, bot):
        self.bot = bot
        self.giveaways: Dict[str, dict] = {}
        self.load_giveaways()

    def load_giveaways(self):
        """Carrega sorteios do arquivo JSON"""
        if os.path.exists("sorteios.json"):
            try:
                with open("sorteios.json", "r", encoding="utf-8-sig") as f:
                    data = json.load(f)
                    self.giveaways = data if isinstance(data, dict) else {}
            except (json.JSONDecodeError, FileNotFoundError):
                self.giveaways = {}

    def save_giveaways(self):
        """Salva sorteios no arquivo JSON"""
        with open("sorteios.json", "w", encoding='utf-8') as f:
            json.dump(self.giveaways, f, indent=4, ensure_ascii=False)

    def generate_id(self) -> str:
        """Gera ID sequencial para sorteio começando do #1"""
        if not self.giveaways:
            return "1"
        # Encontra o maior ID numérico atual
        max_id = 0
        for gid in self.giveaways.keys():
            try:
                num = int(gid)
                if num > max_id:
                    max_id = num
            except ValueError:
                continue
        return str(max_id + 1)

    def get_giveaways_by_type(self, is_fake: bool = False) -> Dict[str, dict]:
        """Retorna sorteios filtrados por tipo"""
        return {k: v for k, v in self.giveaways.items() if v.get('is_fake') == is_fake}

    def validate_duration(self, duration_text: str) -> bool:
        """Valida formato de duração"""
        pattern = r'^(\d+[smhd])+$'
        return bool(re.match(pattern, duration_text.lower()))

    def parse_duration(self, duration_text: str) -> int:
        """Converte texto de duração para segundos"""
        pattern = r'(\d+)([smhd])'
        matches = re.findall(pattern, duration_text.lower())
        
        total_seconds = 0
        multipliers = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}
        
        for amount, unit in matches:
            total_seconds += int(amount) * multipliers[unit]
        
        return total_seconds

    async def show_main_panel(self, inter: disnake.MessageInteraction):
        """Mostra painel principal de gerenciamento"""
        embed = disnake.Embed(
            title="Sistema de Sorteios",
            description=(
        "## Sorteios SYSTEM\n"
        "- Utilize os botões abaixo para criar um sorteio **real** ou um sorteio **fake** para seu servidor.\n"
        "-# Os membros **não conseguem saber** se o sorteio é fake ou real!"
    ),
    color=0x2b2d31
        )

        # Select menu para sorteios reais
        real_giveaways = self.get_giveaways_by_type(False)
        real_select = disnake.ui.Select(
            placeholder="Gerenciar Sorteios Reais",
            custom_id="select_real_giveaways",
            disabled=len(real_giveaways) == 0,
            options=[
                disnake.SelectOption(
                    label=f"#{gid} | {data.get('title', 'Sem título')[:50]} | Real",
                    value=gid,
                    description=f"Participantes: {len(data.get('participants', []))}"
                )
                for gid, data in list(real_giveaways.items())[:25]
            ] if real_giveaways else [disnake.SelectOption(label="Nenhum sorteio", value="none")]
        )

        # Select menu para sorteios fake
        fake_giveaways = self.get_giveaways_by_type(True)
        fake_select = disnake.ui.Select(
            placeholder="Gerenciar Sorteios Fake",
            custom_id="select_fake_giveaways",
            disabled=len(fake_giveaways) == 0,
            options=[
                disnake.SelectOption(
                    label=f"#{gid} | {data.get('title', 'Sem título')[:50]} | Fake",
                    value=gid,
                    description=f"Participantes: {len(data.get('participants', []))}"
                )
                for gid, data in list(fake_giveaways.items())[:25]
            ] if fake_giveaways else [disnake.SelectOption(label="Nenhum sorteio", value="none")]
        )

        # Botões de criação
        can_create = len(self.giveaways) < self.MAX_GIVEAWAYS
        create_real_btn = disnake.ui.Button(
            style=disnake.ButtonStyle.green,
            label="Criar Sorteio Real",
            custom_id="create_real_giveaway",
            emoji=mais2,
            disabled=not can_create
        )
        
        create_fake_btn = disnake.ui.Button(
            style=disnake.ButtonStyle.grey,
            label="Criar Sorteio Fake",
            custom_id="create_fake_giveaway",
            emoji=mais2,
            disabled=not can_create
        )
        voltarpanel = disnake.ui.Button(
            style=disnake.ButtonStyle.primary,
            label="Voltar",
            custom_id="PainelInicial",
            emoji=voltar
        )

        # Adiciona informações no embed
        embed.add_field(
            name=f"{rendimentos} Estatísticas",
            value=f"**Sorteios Reais:** {len(real_giveaways)}\n"
                  f"**Sorteios Fake:** {len(fake_giveaways)}\n"
                  f"**Total:** {len(self.giveaways)}/{self.MAX_GIVEAWAYS}",
            inline=True
        )

        if not can_create:
            embed.add_field(
                name=f"{warn} Limite Atingido",
                value=f"Máximo de {self.MAX_GIVEAWAYS} sorteios permitidos",
                inline=True
            )

        components = [
            disnake.ui.ActionRow(real_select),
            disnake.ui.ActionRow(fake_select),
            disnake.ui.ActionRow(create_real_btn, create_fake_btn),
            disnake.ui.ActionRow(voltarpanel)
        ]

        try:
            if isinstance(inter, disnake.ApplicationCommandInteraction):
                if inter.response.is_done():
                    await _edit_inter_message(inter, content=None, embed=embed, components=components)
                else:
                    await inter.response.send_message(embed=embed, components=components, ephemeral=True)
            else:
                if inter.response.is_done():
                    await _edit_inter_message(inter, content=None, embed=embed, components=components)
                else:
                    await inter.response.edit_message(content=None, embed=embed, components=components)
        except Exception as e:
            print(f"Erro ao mostrar painel: {e}")
            msg_erro = "Não tem nenhum comando carregado!"
            if not inter.response.is_done():
                await inter.response.send_message(f"{negativo} {msg_erro}", ephemeral=True)
            else:
                try: await inter.followup.send(f"{negativo} {msg_erro}", ephemeral=True)
                except: pass

    async def create_giveaway(self, inter: disnake.MessageInteraction, is_fake: bool = False):
        """Cria novo sorteio"""
        if len(self.giveaways) >= self.MAX_GIVEAWAYS:
            await inter.response.send_message(
                f"{negativo} Limite de {self.MAX_GIVEAWAYS} sorteios atingido!",
                ephemeral=True
            )
            return

        giveaway_id = self.generate_id()
        is_fake_str = "Fake" if is_fake else "Real"
        self.giveaways[giveaway_id] = {
            "id": giveaway_id,
            "is_fake": is_fake,
            "title": f"#{giveaway_id} | Sorteio | {is_fake_str}",
            "description": "Descrição do sorteio",
            "color": "#2b2d31",
            "banner_url": "",
            "thumbnail_url": "",
            "required_roles": [],
            "banned_roles": [],
            "extra_entries": {},  # {role_id: entries_count}
            "duration": "",
            "channel_id": None,
            "message_id": None,
            "winner_id": None,
            "participants": [],
            "created_at": int(time.time()),
            "creator_id": str(inter.author.id),
            "ended": False
        }

        if is_fake:
            self.giveaways[giveaway_id]["winner_id"] = ""

        self.save_giveaways()
        await self.show_giveaway_config(inter, giveaway_id)

    async def show_giveaway_config(self, inter: disnake.MessageInteraction, giveaway_id: str):
        """Mostra configurações de um sorteio específico"""
        giveaway = self.giveaways.get(giveaway_id)
        if not giveaway:
            await inter.response.send_message(f"{negativo} Sorteio não encontrado!", ephemeral=True)
            return

        is_fake = giveaway.get("is_fake", False)
        is_fake_str = "Fake" if is_fake else "Real"
        
        embed = disnake.Embed(
            title=f"Configurando Sorteio #{giveaway_id} | {giveaway.get('title', 'Sem título')} | {is_fake_str}",
            description=f"**Tipo:** {is_fake_str}",
            color=int(giveaway.get("color", "#2b2d31").replace("#", "0x"), 16)
        )

        # Informações do sorteio
        embed.add_field(
            name="Título",
            value=giveaway.get("title", "Não definido"),
            inline=False
        )
        
        embed.add_field(
            name="Descrição",
            value=giveaway.get("description", "Não definida")[:100] + ("..." if len(giveaway.get("description", "")) > 100 else ""),
            inline=False
        )

        embed.add_field(
            name="Duração",
            value=giveaway.get("duration", "Não definida") or "Não definida",
            inline=True
        )

        embed.add_field(
            name="Participantes",
            value=str(len(giveaway.get("participants", []))),
            inline=True
        )

        embed.add_field(
            name="Status",
            value="Ativo" if giveaway.get("message_id") else "Configurando",
            inline=True
        )

        # Botões de configuração
        config_embed_btn = disnake.ui.Button(
            style=disnake.ButtonStyle.primary,
            label="Configurar Embed",
            custom_id=f"config_embed_{giveaway_id}",
            emoji=embedE
        )

        config_roles_btn = disnake.ui.Button(
            style=disnake.ButtonStyle.primary,
            label="Configurar Cargos",
            custom_id=f"config_roles_{giveaway_id}",
            emoji=cargo
        )

        extra_entries_btn = disnake.ui.Button(
            style=disnake.ButtonStyle.primary,
            label="Entradas Extras",
            custom_id=f"config_extra_{giveaway_id}",
            emoji=reload
        )

        start_btn = disnake.ui.Button(
            style=disnake.ButtonStyle.success,
            label="Iniciar Sorteio",
            custom_id=f"start_giveaway_{giveaway_id}",
            emoji=arrow
        )

        delete_btn = disnake.ui.Button(
            style=disnake.ButtonStyle.danger,
            label="Deletar",
            custom_id=f"delete_giveaway_{giveaway_id}",
            emoji=apagar
        )
        voltarpanel = disnake.ui.Button(
            style=disnake.ButtonStyle.primary,
            label="Voltar",
            custom_id="GerenciarPainelGiveaways",
            emoji=voltar
        )
        # Botão extra para sorteios fake
        components = [
            disnake.ui.ActionRow(config_embed_btn, config_roles_btn, extra_entries_btn),
            disnake.ui.ActionRow(start_btn, delete_btn),
            disnake.ui.ActionRow(voltarpanel)
        ]

        if is_fake:
            set_winner_btn = disnake.ui.Button(
                style=disnake.ButtonStyle.secondary,
                label="Definir Vencedor",
                custom_id=f"set_winner_{giveaway_id}",
                emoji=dev
            )
            components[1] = disnake.ui.ActionRow(start_btn, set_winner_btn, delete_btn)

        try:
            if inter.response.is_done():
                await _edit_inter_message(inter, embed=embed, components=components)
            else:
                await inter.response.edit_message(embed=embed, components=components)
        except Exception as e:
            print(f"Erro ao mostrar config: {e}")
            if not inter.response.is_done():
                await inter.response.send_message(f"{negativo} Erro ao carregar configurações!", ephemeral=True)

    async def delete_giveaway(self, inter: disnake.MessageInteraction, giveaway_id: str):
        """Deleta um sorteio"""
        if giveaway_id in self.giveaways:
            del self.giveaways[giveaway_id]
            self.save_giveaways()
            
            if not inter.response.is_done():
                await inter.response.send_message(f"{positivo} Sorteio #{giveaway_id} deletado!", ephemeral=True)
            else:
                await inter.followup.send(f"{positivo} Sorteio #{giveaway_id} deletado!", ephemeral=True)
            
            await self.show_main_panel(inter)
        else:
            await inter.response.send_message(f"{negativo} Sorteio não encontrado!", ephemeral=True)


class GiveawayCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.giveaway_system = GiveawaySystem(bot)

    @commands.Cog.listener()
    async def on_button_click(self, inter: disnake.MessageInteraction):
        """Gerencia cliques em botões"""
        if not inter.component.custom_id:
            return

        custom_id = inter.component.custom_id

        try:
            # Botão principal do painel
            if custom_id == "GerenciarPainelGiveaways":
                await self.giveaway_system.show_main_panel(inter)

            # Criar sorteios
            elif custom_id == "create_real_giveaway":
                if not inter.response.is_done():
                    await inter.response.defer()
                await self.giveaway_system.create_giveaway(inter, False)

            elif custom_id == "create_fake_giveaway":
                if not inter.response.is_done():
                    await inter.response.defer()
                await self.giveaway_system.create_giveaway(inter, True)

            # Configurações de sorteio
            elif custom_id.startswith("config_embed_"):
                giveaway_id = custom_id.split("_")[-1]
                await self.show_embed_modal(inter, giveaway_id)

            elif custom_id.startswith("config_roles_"):
                giveaway_id = custom_id.split("_")[-1]
                await self.show_roles_config(inter, giveaway_id)

            elif custom_id.startswith("config_extra_"):
                giveaway_id = custom_id.split("_")[-1]
                await self.show_extra_entries_menu(inter, giveaway_id)

            elif custom_id.startswith("start_giveaway_"):
                giveaway_id = custom_id.split("_")[-1]
                await self.start_giveaway_setup(inter, giveaway_id)

            elif custom_id.startswith("set_winner_"):
                giveaway_id = custom_id.split("_")[-1]
                await self.show_winner_modal(inter, giveaway_id)

            elif custom_id.startswith("delete_giveaway_"):
                giveaway_id = custom_id.split("_")[-1]
                if not inter.response.is_done():
                    await inter.response.defer()
                await self.giveaway_system.delete_giveaway(inter, giveaway_id)

            # Outros botões para entradas extras
            elif custom_id.startswith("other_extra_"):
                parts = custom_id.split("_")
                giveaway_id, role_id = parts[2], parts[3]
                await self.show_other_extra_modal(inter, giveaway_id, role_id)

            # Participar no sorteio
            elif custom_id.startswith("participate_"):
                giveaway_id = custom_id.split("_")[-1]
                await self.handle_participation(inter, giveaway_id)

            # Info do sorteio
            elif custom_id.startswith("info_"):
                giveaway_id = custom_id.split("_")[-1]
                await self.show_giveaway_info(inter, giveaway_id)

            # Reroll do sorteio
            elif custom_id.startswith("reroll_"):
                giveaway_id = custom_id.split("_")[-1]
                await self.handle_reroll(inter, giveaway_id)

            # Gerar lista de participantes
            elif custom_id.startswith("list_"):
                giveaway_id = custom_id.split("_")[-1]
                await self.generate_participant_list(inter, giveaway_id)

        except Exception as e:
            print(f"Erro no button_click: {e}")
            if not inter.response.is_done():
                await inter.response.send_message(f"{negativo} Erro ao processar ação!", ephemeral=True)

    @commands.Cog.listener()
    async def on_dropdown(self, inter: disnake.MessageInteraction):
        """Gerencia seleções em dropdowns"""
        if not inter.component.custom_id:
            return

        custom_id = inter.component.custom_id

        try:
            # Seleção de sorteios
            if custom_id in ["select_real_giveaways", "select_fake_giveaways"]:
                if inter.values[0] == "none":
                    await inter.response.send_message(f"{negativo} Nenhum sorteio disponível!", ephemeral=True)
                    return
                
                giveaway_id = inter.values[0]
                if not inter.response.is_done():
                    await inter.response.defer()
                await self.giveaway_system.show_giveaway_config(inter, giveaway_id)

            # Configuração de cargos
            elif custom_id.startswith("required_roles_"):
                giveaway_id = custom_id.split("_")[-1]
                self.giveaway_system.giveaways[giveaway_id]["required_roles"] = inter.values
                self.giveaway_system.save_giveaways()
                await inter.response.send_message(f"{positivo} Cargos obrigatórios salvos!", ephemeral=True)

            elif custom_id.startswith("banned_roles_"):
                giveaway_id = custom_id.split("_")[-1]
                self.giveaway_system.giveaways[giveaway_id]["banned_roles"] = inter.values
                self.giveaway_system.save_giveaways()
                await inter.response.send_message(f"{positivo} Cargos proibidos salvos!", ephemeral=True)

            # Entradas extras
            elif custom_id.startswith("select_role_extra_"):
                giveaway_id = custom_id.split("_")[-1]
                role_id = inter.values[0]
                await self.show_extra_amount_menu(inter, giveaway_id, role_id)

            elif custom_id.startswith("select_extra_amount_"):
                parts = custom_id.split("_")
                giveaway_id, role_id = parts[3], parts[4]
                amount = int(inter.values[0])
                
                self.giveaway_system.giveaways[giveaway_id]["extra_entries"][role_id] = amount
                self.giveaway_system.save_giveaways()
                
                role_mention = f"<@&{role_id}>"
                await inter.response.send_message(
                    f"{positivo} {role_mention} agora tem {amount} entradas extras!",
                    ephemeral=True
                )

            # Seleção de canal
            elif custom_id.startswith("select_channel_"):
                giveaway_id = custom_id.split("_")[-1]
                channel_id = inter.values[0]
                await self.send_giveaway_message(inter, giveaway_id, channel_id)

        except Exception as e:
            print(f"Erro no dropdown: {e}")
            if not inter.response.is_done():
                await inter.response.send_message(f"{negativo} Erro ao processar seleção!", ephemeral=True)

    @commands.Cog.listener()
    async def on_modal_submit(self, inter: disnake.ModalInteraction):
        """Gerencia submissões de modais"""
        custom_id = inter.custom_id

        try:
            # Modal de configuração de embed
            if custom_id.startswith("embed_modal_"):
                giveaway_id = custom_id.split("_")[-1]
                giveaway = self.giveaway_system.giveaways.get(giveaway_id)
                if not giveaway:
                    await inter.response.send_message(f"{negativo} Sorteio não encontrado!", ephemeral=True)
                    return

                # Atualiza dados
                giveaway["title"] = inter.text_values["title"]
                giveaway["description"] = inter.text_values["description"]
                giveaway["banner_url"] = inter.text_values.get("banner_url", "")
                giveaway["thumbnail_url"] = inter.text_values.get("thumbnail_url", "")
                giveaway["color"] = inter.text_values.get("color", "#2b2d31")

                self.giveaway_system.save_giveaways()
                await inter.response.send_message(f"{positivo} Embed configurada com sucesso!", ephemeral=True)
                await self.giveaway_system.show_giveaway_config(inter, giveaway_id)

            # Modal de definir vencedor
            elif custom_id.startswith("winner_modal_"):
                giveaway_id = custom_id.split("_")[-1]
                giveaway = self.giveaway_system.giveaways.get(giveaway_id)
                if not giveaway:
                    await inter.response.send_message(f"{negativo} Sorteio não encontrado!", ephemeral=True)
                    return

                winner_id = inter.text_values["winner_id"]
                
                # Validação básica do ID
                if not winner_id.isdigit() or len(winner_id) < 17:
                    await inter.response.send_message(f"{negativo} ID de usuário inválido!", ephemeral=True)
                    return

                giveaway["winner_id"] = winner_id
                self.giveaway_system.save_giveaways()
                await inter.response.send_message(f"{positivo} Vencedor definido: <@{winner_id}>!", ephemeral=True)
                await self.giveaway_system.show_giveaway_config(inter, giveaway_id)

            # Modal de entradas extras personalizadas
            elif custom_id.startswith("extra_modal_"):
                parts = custom_id.split("_")
                giveaway_id, role_id = parts[2], parts[3]
                
                try:
                    amount = int(inter.text_values["amount"])
                    if amount <= 0:
                        raise ValueError("Quantidade deve ser maior que 0")
                        
                    self.giveaway_system.giveaways[giveaway_id]["extra_entries"][role_id] = amount
                    self.giveaway_system.save_giveaways()
                    
                    await inter.response.send_message(
                        f"{positivo} <@&{role_id}> agora tem {amount} entradas extras!",
                        ephemeral=True
                    )
                except ValueError:
                    await inter.response.send_message(f"{negativo} Digite um número válido maior que 0!", ephemeral=True)

        except Exception as e:
            print(f"Erro no modal_submit: {e}")
            await inter.response.send_message(f"{negativo} Erro ao processar formulário!", ephemeral=True)

    async def send_giveaway_message(self, inter: disnake.MessageInteraction, giveaway_id: str, channel_id: str):
        """Envia a mensagem do sorteio para o canal selecionado"""
        giveaway = self.giveaway_system.giveaways.get(giveaway_id)
        if not giveaway:
            await inter.response.send_message(f"{negativo} Sorteio não encontrado!", ephemeral=True)
            return

        # Busca o canal
        channel = inter.guild.get_channel(int(channel_id))
        if not channel:
            await inter.response.send_message(f"{negativo} Canal não encontrado!", ephemeral=True)
            return

        # Verifica permissões
        if not channel.permissions_for(inter.guild.me).send_messages:
            await inter.response.send_message(
                f"{negativo} Não tenho permissão para enviar mensagens em {channel.mention}!",
                ephemeral=True
            )
            return

        try:
            # Cria o embed do sorteio com formatação bonita
            color = giveaway.get("color", "#2b2d31")
            try:
                embed_color = int(color.replace("#", ""), 16)
            except ValueError:
                embed_color = 0x2b2d31

            title = giveaway.get("title", f"Sorteio #{giveaway_id}")
            description = giveaway.get("description", "Participe do sorteio!")
            
            embed = disnake.Embed(
                title=f"{presente} {title}",
                description=f"{description}",
                color=embed_color
            )

            # Adiciona thumbnail se configurado
            thumbnail_url = giveaway.get("thumbnail_url", "")
            if thumbnail_url:
                embed.set_thumbnail(url=thumbnail_url)

            # Adiciona informações em campos formatados
            participants = giveaway.get("participants", [])
            unique_count = len(set(participants))
            total_entries = len(participants)
            
            end_time = giveaway.get("end_time", 0)
            if end_time:
                embed.add_field(
                    name=f"{clock} Termina em",
                    value=f"<t:{end_time}:R>",
                    inline=True
                )
            
            embed.add_field(
                name=f"{trofeu} Prêmio",
                value=f"`{unique_count}` participantes",
                inline=True
            )

            # Verifica requisitos de cargos
            required_roles = giveaway.get("required_roles", [])
            banned_roles = giveaway.get("banned_roles", [])
            extra_entries = giveaway.get("extra_entries", {})
            
            requirements_text = ""
            if required_roles:
                requirements_text += f"\n{check} **Cargos obrigatórios:** " + ", ".join([f"<@&{r}>" for r in required_roles])
            if banned_roles:
                requirements_text += f"\n{negativo} **Cargos proibidos:** " + ", ".join([f"<@&{r}>" for r in banned_roles])
            if extra_entries:
                requirements_text += f"\n{mais2} **Entradas extras:** " + ", ".join([f"<@&{r}>: +{c}" for r, c in extra_entries.items()])
            
            if requirements_text:
                embed.add_field(
                    name=f"{config2} Requisitos",
                    value=requirements_text,
                    inline=False
                )

            # Adiciona banner no rodapé se configurado
            banner_url = giveaway.get("banner_url", "")
            if banner_url:
                embed.set_image(url=banner_url)

            embed.set_footer(
                text=f"ID: {giveaway_id} | Criado por <@{giveaway.get('creator_id', '0')}>",
                icon_url="https://cdn.discordapp.com/emojis/1328882417985130506.png"
            )

            # Cria os botões - Participar com contador e Info
            join_btn = disnake.ui.Button(
                style=disnake.ButtonStyle.success,
                label=f"Participar ({unique_count})",
                custom_id=f"participate_{giveaway_id}",
                emoji=mais2
            )
            
            info_btn = disnake.ui.Button(
                style=disnake.ButtonStyle.secondary,
                label="Info",
                custom_id=f"info_{giveaway_id}",
                emoji=link
            )

            components = [
                disnake.ui.ActionRow(join_btn, info_btn)
            ]

            # Envia a mensagem
            giveaway_message = await channel.send(embed=embed, components=components)

            # Atualiza os dados do sorteio
            giveaway["message_id"] = str(giveaway_message.id)
            giveaway["channel_id"] = str(channel_id)
            self.giveaway_system.save_giveaways()

            await inter.response.send_message(
                f"{positivo} Sorteio enviado com sucesso em {channel.mention}!",
                ephemeral=True
            )

        except Exception as e:
            print(f"Erro ao enviar sorteio: {e}")
            await inter.response.send_message(
                f"{negativo} Erro ao enviar o sorteio: {str(e)[:100]}",
                ephemeral=True
            )

    async def show_embed_modal(self, inter: disnake.MessageInteraction, giveaway_id: str):
        """Mostra modal para configurar embed"""
        giveaway = self.giveaway_system.giveaways.get(giveaway_id)
        if not giveaway:
            await inter.response.send_message(f"{negativo} Sorteio não encontrado!", ephemeral=True)
            return

        modal = disnake.ui.Modal(
            title=f"Configurar Embed #{giveaway_id}",
            custom_id=f"embed_modal_{giveaway_id}",
            components=[
                disnake.ui.TextInput(
                    label="Título do Sorteio",
                    custom_id="title",
                    style=disnake.TextInputStyle.short,
                    value=giveaway.get("title", ""),
                    max_length=256,
                    required=True
                ),
                disnake.ui.TextInput(
                    label="Descrição",
                    custom_id="description",
                    style=disnake.TextInputStyle.paragraph,
                    value=giveaway.get("description", ""),
                    max_length=2000,
                    required=True
                ),
                disnake.ui.TextInput(
                    label="URL do Banner (opcional)",
                    custom_id="banner_url",
                    style=disnake.TextInputStyle.short,
                    value=giveaway.get("banner_url", ""),
                    required=False
                ),
                disnake.ui.TextInput(
                    label="URL da Thumbnail (opcional)",
                    custom_id="thumbnail_url",
                    style=disnake.TextInputStyle.short,
                    value=giveaway.get("thumbnail_url", ""),
                    required=False
                ),
                disnake.ui.TextInput(
                    label="Cor (hex, ex: #ff0000)",
                    custom_id="color",
                    style=disnake.TextInputStyle.short,
                    value=giveaway.get("color", "#2b2d31"),
                    required=False
                )
            ]
        )

        await inter.response.send_modal(modal)

    async def show_roles_config(self, inter: disnake.MessageInteraction, giveaway_id: str):
        """Mostra configuração de cargos"""
        giveaway = self.giveaway_system.giveaways.get(giveaway_id)
        if not giveaway:
            await inter.response.send_message(f"{negativo} Sorteio não encontrado!", ephemeral=True)
            return

        roles = [role for role in inter.guild.roles if role.name != "@everyone"][:25]
        
        if not roles:
            await inter.response.send_message(f"{negativo} Nenhum cargo encontrado no servidor!", ephemeral=True)
            return

        # Select para cargos obrigatórios
        required_select = disnake.ui.Select(
            placeholder="Selecione cargos obrigatórios (opcional)",
            custom_id=f"required_roles_{giveaway_id}",
            min_values=0,
            max_values=len(roles),
            options=[
                disnake.SelectOption(
                    label=role.name,
                    value=str(role.id),
                    default=str(role.id) in giveaway.get("required_roles", [])
                )
                for role in sorted(roles, key=lambda r: r.position, reverse=True)
            ]
        )

        # Select para cargos proibidos
        banned_select = disnake.ui.Select(
            placeholder="Selecione cargos proibidos (opcional)",
            custom_id=f"banned_roles_{giveaway_id}",
            min_values=0,
            max_values=len(roles),
            options=[
                disnake.SelectOption(
                    label=role.name,
                    value=str(role.id),
                    default=str(role.id) in giveaway.get("banned_roles", [])
                )
                for role in sorted(roles, key=lambda r: r.position, reverse=True)
            ]
        )

        await inter.response.send_message(
            "# **Configuração de Cargos**\n\n"
            "**Cargos Obrigatórios:** Usuários devem ter pelo menos um destes cargos\n"
            "**Cargos Proibidos:** Usuários com estes cargos não podem participar",
            components=[
                disnake.ui.ActionRow(required_select),
                disnake.ui.ActionRow(banned_select)
            ],
            ephemeral=True
        )

    async def show_extra_entries_menu(self, inter: disnake.MessageInteraction, giveaway_id: str):
        """Mostra menu para configurar entradas extras"""
        roles = [role for role in inter.guild.roles if role.name != "@everyone"][:25]
        
        if not roles:
            await inter.response.send_message(f"{negativo} Nenhum cargo encontrado!", ephemeral=True)
            return

        role_select = disnake.ui.Select(
            placeholder="Selecione um cargo para configurar entradas extras",
            custom_id=f"select_role_extra_{giveaway_id}",
            options=[
                disnake.SelectOption(
                    label=role.name,
                    value=str(role.id),
                    description=f"Posição: {role.position}"
                )
                for role in sorted(roles, key=lambda r: r.position, reverse=True)
            ]
        )

        await inter.response.send_message(
            "# **Entradas Extras**\n"
            "Selecione um cargo para configurar quantas entradas extras ele terá:",
            components=[disnake.ui.ActionRow(role_select)],
            ephemeral=True
        )

    async def show_extra_amount_menu(self, inter: disnake.MessageInteraction, giveaway_id: str, role_id: str):
        """Mostra menu de quantidade de entradas extras"""
        amount_select = disnake.ui.Select(
            placeholder="Selecione a quantidade de entradas extras",
            custom_id=f"select_extra_amount_{giveaway_id}_{role_id}",
            options=[
                disnake.SelectOption(label=f"{i} entradas", value=str(i))
                for i in range(1, 26)
            ]
        )

        other_btn = disnake.ui.Button(
            style=disnake.ButtonStyle.secondary,
            label="Outro valor",
            custom_id=f"other_extra_{giveaway_id}_{role_id}",
            emoji=mais2
        )

        await inter.response.send_message(
            f"Quantas entradas extras para <@&{role_id}>?",
            components=[
                disnake.ui.ActionRow(amount_select),
                disnake.ui.ActionRow(other_btn)
            ],
            ephemeral=True
        )

    async def handle_participation(self, inter: disnake.MessageInteraction, giveaway_id: str):
        """Handle user participation in giveaway"""
        giveaway = self.giveaway_system.giveaways.get(giveaway_id)
        if not giveaway:
            await inter.response.send_message(f"{negativo} Sorteio não encontrado!", ephemeral=True)
            return
        
        if giveaway.get("ended", False):
            await inter.response.send_message(f"{negativo} Este sorteio já foi finalizado!", ephemeral=True)
            return
        
        user_id = str(inter.user.id)
        participants = giveaway.get("participants", [])
        
        # Check if user already participated
        if user_id in participants:
            await inter.response.send_message(f"{negativo} Você já está participando deste sorteio!", ephemeral=True)
            return
        
        # Check required roles
        required_roles = giveaway.get("required_roles", [])
        if required_roles:
            has_required = any(str(r.id) in required_roles for r in inter.user.roles)
            if not has_required:
                await inter.response.send_message(
                    f"{negativo} Você não tem os cargos obrigatórios para participar!",
                    ephemeral=True
                )
                return
        
        # Check banned roles
        banned_roles = giveaway.get("banned_roles", [])
        if banned_roles:
            has_banned = any(str(r.id) in banned_roles for r in inter.user.roles)
            if has_banned:
                await inter.response.send_message(
                    f"{negativo} Você tem um cargo proibido e não pode participar!",
                    ephemeral=True
                )
                return
        
        # Calculate entries (base 1 + extra entries)
        entries = 1
        extra_entries_config = giveaway.get("extra_entries", {})
        for role in inter.user.roles:
            if str(role.id) in extra_entries_config:
                entries += extra_entries_config[str(role.id)]
        
        # Add user to participants (multiple times for extra entries)
        for _ in range(entries):
            participants.append(user_id)
        
        giveaway["participants"] = participants
        self.giveaway_system.save_giveaways()
        
        await inter.response.send_message(
            f"{positivo} Você entrou no sorteio com `{entries}` {'entrada' if entries == 1 else 'entradas'}!",
            ephemeral=True
        )
        
        # Update the message with new participant count
        await self.update_giveaway_message(inter, giveaway_id)
    
    async def show_giveaway_info(self, inter: disnake.MessageInteraction, giveaway_id: str):
        """Show detailed giveaway info"""
        giveaway = self.giveaway_system.giveaways.get(giveaway_id)
        if not giveaway:
            await inter.response.send_message(f"{negativo} Sorteio não encontrado!", ephemeral=True)
            return
        
        participants = giveaway.get("participants", [])
        unique_count = len(set(participants))
        total_entries = len(participants)
        
        # Build info embed
        color = giveaway.get("color", "#2b2d31")
        try:
            embed_color = int(color.replace("#", ""), 16)
        except ValueError:
            embed_color = 0x2b2d31
        
        embed = disnake.Embed(
            title=f"{config2} Informações do Sorteio",
            description=f"**{giveaway.get('title', f'Sorteio #{giveaway_id}')}**",
            color=embed_color
        )
        
        # Add details
        embed.add_field(
            name=f"{users} Participantes",
            value=f"`{unique_count}` únicos | `{total_entries}` total",
            inline=True
        )
        
        end_time = giveaway.get("end_time", 0)
        if end_time and not giveaway.get("ended", False):
            embed.add_field(
                name=f"{clock} Termina em",
                value=f"<t:{end_time}:R>",
                inline=True
            )
        elif giveaway.get("ended", False):
            embed.add_field(
                name=f"{negativo} Status",
                value="Finalizado",
                inline=True
            )
        
        # Winner info
        winner_id = giveaway.get("winner_id")
        if winner_id:
            embed.add_field(
                name=f"{trofeu} Vencedor",
                value=f"<@{winner_id}>",
                inline=False
            )
        
        # Requirements
        required_roles = giveaway.get("required_roles", [])
        banned_roles = giveaway.get("banned_roles", [])
        extra_entries = giveaway.get("extra_entries", {})
        
        req_text = ""
        if required_roles:
            req_text += f"\n{check} **Obrigatórios:** " + ", ".join([f"<@&{r}>" for r in required_roles])
        if banned_roles:
            req_text += f"\n{negativo} **Proibidos:** " + ", ".join([f"<@&{r}>" for r in banned_roles])
        if extra_entries:
            req_text += f"\n{mais2} **Extras:** " + ", ".join([f"<@&{r}>: +{c}" for r, c in extra_entries.items()])
        
        if req_text:
            embed.add_field(
                name=f"{config2} Requisitos",
                value=req_text,
                inline=False
            )
        
        await inter.response.send_message(embed=embed, ephemeral=True)
    
    async def handle_reroll(self, inter: disnake.MessageInteraction, giveaway_id: str):
        """Reroll a new winner for the giveaway"""
        # Check if user is administrator
        if not inter.user.guild_permissions.administrator:
            await inter.response.send_message(f"{negativo} Apenas administradores podem fazer reroll!", ephemeral=True)
            return
        
        giveaway = self.giveaway_system.giveaways.get(giveaway_id)
        if not giveaway:
            await inter.response.send_message(f"{negativo} Sorteio não encontrado!", ephemeral=True)
            return
        
        participants = giveaway.get("participants", [])
        if not participants:
            await inter.response.send_message(f"{negativo} Não há participantes para fazer reroll!", ephemeral=True)
            return
        
        import random
        winner_id = random.choice(participants)
        giveaway["winner_id"] = winner_id
        self.giveaway_system.save_giveaways()
        
        await inter.response.send_message(
            f"{positivo} Novo vencedor sorteado: <@{winner_id}>!",
            ephemeral=True
        )
        
        # Update the message
        await self.update_giveaway_message(inter, giveaway_id, ended=True)
    
    async def update_giveaway_message(self, inter: disnake.MessageInteraction, giveaway_id: str, ended: bool = False):
        """Update the giveaway message with current stats"""
        giveaway = self.giveaway_system.giveaways.get(giveaway_id)
        if not giveaway:
            return
        
        channel_id = giveaway.get("channel_id")
        message_id = giveaway.get("message_id")
        
        if not channel_id or not message_id:
            return
        
        channel = self.bot.get_channel(int(channel_id))
        if not channel:
            return
        
        try:
            message = await channel.fetch_message(int(message_id))
            if not message:
                return
            
            participants = giveaway.get("participants", [])
            unique_count = len(set(participants))
            
            if ended:
                # Update to ended state with reroll button and participant list button
                ended_btn = disnake.ui.Button(
                    style=disnake.ButtonStyle.secondary,
                    label=f"Finalizado ({unique_count})",
                    custom_id=f"ended_{giveaway_id}",
                    emoji=negativo,
                    disabled=True
                )
                
                reroll_btn = disnake.ui.Button(
                    style=disnake.ButtonStyle.primary,
                    label="Reroll",
                    custom_id=f"reroll_{giveaway_id}",
                    emoji=reload
                )
                
                list_btn = disnake.ui.Button(
                    style=disnake.ButtonStyle.secondary,
                    label="Gerar Lista",
                    custom_id=f"list_{giveaway_id}",
                    emoji=fields
                )
                
                components = [
                    disnake.ui.ActionRow(ended_btn, reroll_btn),
                    disnake.ui.ActionRow(list_btn)
                ]
            else:
                # Update participant count
                join_btn = disnake.ui.Button(
                    style=disnake.ButtonStyle.success,
                    label=f"Participar ({unique_count})",
                    custom_id=f"participate_{giveaway_id}",
                    emoji=mais2
                )
                
                info_btn = disnake.ui.Button(
                    style=disnake.ButtonStyle.secondary,
                    label="Info",
                    custom_id=f"info_{giveaway_id}",
                    emoji=link
                )
                
                components = [
                    disnake.ui.ActionRow(join_btn, info_btn)
                ]
            
            await message.edit(components=components)
        except Exception as e:
            print(f"Erro ao atualizar mensagem do sorteio: {e}")

    async def generate_participant_list(self, inter: disnake.MessageInteraction, giveaway_id: str):
        """Gera arquivo .txt com lista de participantes"""
        # Check if user is administrator
        if not inter.user.guild_permissions.administrator:
            await inter.response.send_message(f"{negativo} Apenas administradores podem gerar a lista!", ephemeral=True)
            return
        
        giveaway = self.giveaway_system.giveaways.get(giveaway_id)
        if not giveaway:
            await inter.response.send_message(f"{negativo} Sorteio não encontrado!", ephemeral=True)
            return
        
        participants = giveaway.get("participants", [])
        if not participants:
            await inter.response.send_message(f"{negativo} Não há participantes!", ephemeral=True)
            return
        
        try:
            # Count entries per user
            from collections import Counter
            entry_counts = Counter(participants)
            
            # Build the list content
            lines = []
            for user_id, count in entry_counts.items():
                # Try to get user info
                try:
                    user = await self.bot.fetch_user(int(user_id))
                    username = user.name if user else "Unknown"
                except:
                    username = "Unknown"
                
                # Format: username - (ID) - <@ID> (Xx entradas) if more than 1
                if count > 1:
                    line = f"{username} - ({user_id}) - <@{user_id}> ({count}x entradas)"
                else:
                    line = f"{username} - ({user_id}) - <@{user_id}>"
                lines.append(line)
            
            # Add header
            title = giveaway.get("title", f"Sorteio #{giveaway_id}")
            content = f"Lista de Participantes - {title}\n"
            content += f"Total: {len(entry_counts)} participantes únicos | {len(participants)} entradas totais\n"
            content += "=" * 50 + "\n\n"
            content += "\n".join(lines)
            
            # Create file
            filename = f"participantes_{giveaway_id}.txt"
            with open(filename, "w", encoding="utf-8") as f:
                f.write(content)
            
            # Send file
            file = disnake.File(filename, filename=filename)
            await inter.response.send_message(
                f"{positivo} Lista de participantes gerada!",
                file=file,
                ephemeral=True
            )
            
            # Clean up
            import os
            os.remove(filename)
            
        except Exception as e:
            print(f"Erro ao gerar lista: {e}")
            await inter.response.send_message(
                f"{negativo} Erro ao gerar lista: {str(e)[:100]}",
                ephemeral=True
            )

    async def show_winner_modal(self, inter: disnake.MessageInteraction, giveaway_id: str):
        """Mostra modal para definir vencedor (sorteio fake)"""
        modal = disnake.ui.Modal(
            title="Definir Vencedor",
            custom_id=f"winner_modal_{giveaway_id}",
            components=[
                disnake.ui.TextInput(
                    label="ID do Usuário Vencedor",
                    custom_id="winner_id",
                    style=disnake.TextInputStyle.short,
                    placeholder="Ex: 123456789012345678",
                    required=True
                )
            ]
        )

        await inter.response.send_modal(modal)

    async def start_giveaway_setup(self, inter: disnake.MessageInteraction, giveaway_id: str):
        """Inicia configuração para enviar o sorteio"""
        giveaway = self.giveaway_system.giveaways.get(giveaway_id)
        if not giveaway:
            await inter.response.send_message(f"{negativo}Sorteio não encontrado!", ephemeral=True)
            return

        # Verifica se o sorteio já está ativo
        if giveaway.get("message_id"):
            await inter.response.send_message(f"{negativo} Este sorteio já está ativo!", ephemeral=True)
            return

        # Verifica se é fake e tem vencedor definido
        if giveaway.get("is_fake") and not giveaway.get("winner_id"):
            await inter.response.send_message(f"{negativo} Defina o vencedor antes de iniciar o sorteio fake!", ephemeral=True)
            return

        # Pede para o usuário digitar o tempo
        await inter.response.send_message(
            "# **Digite o tempo do sorteio**\n\n"
            "Exemplos: `2h`, `30m`, `1d`, `2h30m`\n"
            "Digite o tempo na próxima mensagem:",
            ephemeral=True
        )

        # Aguarda próxima mensagem do usuário
        def check(message):
            return message.author.id == inter.author.id and message.channel.id == inter.channel.id

        try:
            message = await self.bot.wait_for('message', check=check, timeout=60.0)
            duration_text = message.content.strip()
            
            # Valida formato de tempo
            if not self.giveaway_system.validate_duration(duration_text):
                await message.delete()
                await inter.followup.send(f"{negativo} Formato de tempo inválido! Use: `2h`, `30m`, `1d`, etc.", ephemeral=True)
                return

            # Se passou da validação, converte para segundos
            duration_seconds = self.giveaway_system.parse_duration(duration_text)
            giveaway["duration"] = duration_text
            giveaway["end_time"] = int(time.time()) + duration_seconds  # Calcula o timestamp de término
            self.giveaway_system.save_giveaways()
            await message.delete()

            # Mostra seleção de canal
            await self.show_channel_selection(inter, giveaway_id)

        except Exception as e:
            print(f"Erro ao aguardar tempo: {e}")
            await inter.followup.send(f"{negativo} Tempo esgotado ou erro ao processar!", ephemeral=True)
 
    async def show_channel_selection(self, inter: disnake.MessageInteraction, giveaway_id: str):
        """Mostra seleção de canal com busca"""
        # Pega canais de texto do servidor
        text_channels = [ch for ch in inter.guild.text_channels if ch.permissions_for(inter.guild.me).send_messages]
        
        if not text_channels:
            await inter.followup.send(f"{negativo} Nenhum canal disponível!", ephemeral=True)
            return

        # Ordena canais por categoria e nome
        text_channels.sort(key=lambda ch: (ch.category.name if ch.category else "Sem categoria", ch.name))

        channel_select = disnake.ui.ChannelSelect(
            placeholder="🔍 Buscar canal para enviar o sorteio",
            custom_id=f"select_channel_{giveaway_id}",
            channel_types=[disnake.ChannelType.text],
            max_values=1,
        )

        components = [
            disnake.ui.ActionRow(channel_select),
            disnake.ui.ActionRow(
                disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="GerenciarPainelGiveaways")
            ),
        ]

        await _edit_inter_message(
            inter,
            content="# **Selecione o Canal**\n"
                    "🔍 **Busque e selecione** onde o sorteio será enviado:\n"
                    "-# Use a busca para encontrar o canal desejado facilmente",
            embed=None,
            components=components,
        )

    @commands.slash_command(name="sorteio", description="Gerenciar sistema de sorteios")
    @commands.has_permissions(administrator=True)
    async def giveaway_panel(self, inter: disnake.ApplicationCommandInteraction):
        """Comando principal do sistema de sorteios"""
        await self.giveaway_system.show_main_panel(inter)


def setup(bot):
    bot.add_cog(GiveawayCommands(bot))