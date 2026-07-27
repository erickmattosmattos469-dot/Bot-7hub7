import disnake
import json
import random
import asyncio
from disnake.ext import commands, tasks
from datetime import datetime

class RandomGifsSystem(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.is_running = False
        self.send_interval = 3.5  # segundos
        self.start_system()

    def start_system(self):
        if not self.is_running:
            self.is_running = True
            self.send_random_content.start()

    def stop_system(self):
        if self.is_running:
            self.is_running = False
            self.send_random_content.cancel()

    def load_config(self):
        try:
            with open('Database/Server/acoesauto.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return None

    def get_valid_channels(self, guild):
        config = self.load_config()
        if not config or not config.get("random_gifs", {}).get("sistema", False):
            return None

        random_gifs = config["random_gifs"]
        channels = {
            "icones": guild.get_channel(random_gifs.get("canal_icones", 0)),
            "gifs": guild.get_channel(random_gifs.get("canal_gifs", 0)),
            "banners": guild.get_channel(random_gifs.get("canal_banners", 0))
        }

        return {k: v for k, v in channels.items() if v is not None}

    def get_random_members(self, guild, count=5):
        """Pega membros aleatórios de TODOS os membros do servidor, permitindo repetição"""
        all_members = [m for m in guild.members if not m.bot]
        if not all_members:
            return []
        # Seleciona aleatoriamente com reposição (pode repetir)
        return random.choices(all_members, k=count)

    def create_embeds_icones(self, members, tema):
        """Cria embeds para ícones"""
        if not tema:
            tema = "3498db"
        hex_color = tema.lstrip("0x").lstrip("#") if isinstance(tema, str) else "3498db"
        if not hex_color:
            hex_color = "3498db"
        
        try:
            color = int(hex_color, 16)
        except ValueError:
            color = int("3498db", 16)
            
        embeds = []

        for member in members:
            try:
                if member.display_avatar:
                    embed = disnake.Embed(color=color)
                    embed.set_author(name=f"Ícone de {member.display_name}", icon_url=member.display_avatar)
                    embed.set_image(url=member.display_avatar.with_size(256))
                    embeds.append(embed)
            except Exception:
                continue
        
        return embeds

    def create_embeds_gifs(self, members, tema):
        """Cria embeds para GIFs animados"""
        if not tema:
            tema = "3498db"
        hex_color = tema.lstrip("0x").lstrip("#") if isinstance(tema, str) else "3498db"
        if not hex_color:
            hex_color = "3498db"
        
        try:
            color = int(hex_color, 16)
        except ValueError:
            color = int("3498db", 16)
            
        embeds = []

        for member in members:
            try:
                if member.display_avatar and member.display_avatar.is_animated():
                    embed = disnake.Embed(color=color)
                    embed.set_author(name=f"GIF de {member.display_name}", icon_url=member.display_avatar)
                    embed.set_image(url=member.display_avatar.with_format("gif").with_size(256))
                    embeds.append(embed)
            except Exception:
                continue
        
        return embeds

    async def create_embeds_banners(self, guild, member_ids, tema):
        """Cria embeds para banners - precisa fetch_member para ter acesso ao banner"""
        if not tema:
            tema = "3498db"
        hex_color = tema.lstrip("0x").lstrip("#") if isinstance(tema, str) else "3498db"
        if not hex_color:
            hex_color = "3498db"
        
        try:
            color = int(hex_color, 16)
        except ValueError:
            color = int("3498db", 16)
            
        embeds = []

        for member_id in member_ids:
            try:
                # Fetch member para obter banner (não está disponível no cache)
                member = await guild.fetch_member(member_id)
                if member and member.banner:
                    embed = disnake.Embed(color=color)
                    embed.set_author(name=f"Banner de {member.display_name}", icon_url=member.display_avatar)
                    embed.set_image(url=member.banner.with_size(600))
                    embeds.append(embed)
            except Exception:
                continue
        
        return embeds

    @tasks.loop(seconds=3.5)
    async def send_random_content(self):
        try:
            config = self.load_config()
            if not config or not config.get("random_gifs", {}).get("sistema", False):
                return

            random_gifs = config["random_gifs"]
            tema = random_gifs.get("tema", "0x3498db")

            for guild in self.bot.guilds:
                channels = self.get_valid_channels(guild)
                if not channels:
                    continue

                members = self.get_random_members(guild, 10)  # Mais membros para ter mais opções
                if not members:
                    continue

                # Envia ícones
                if channels.get("icones"):
                    try:
                        embeds = self.create_embeds_icones(members, tema)
                        if embeds:
                            await channels["icones"].send(embeds=embeds[:5])
                    except Exception as e:
                        print(f"[RandomGifs] Erro ao enviar ícones: {e}")

                # Envia GIFs
                if channels.get("gifs"):
                    try:
                        embeds = self.create_embeds_gifs(members, tema)
                        if embeds:
                            await channels["gifs"].send(embeds=embeds[:5])
                    except Exception as e:
                        print(f"[RandomGifs] Erro ao enviar GIFs: {e}")

                # Envia banners
                if channels.get("banners"):
                    try:
                        # Busca membros com banner via fetch
                        member_ids = [m.id for m in members]
                        embeds = await self.create_embeds_banners(guild, member_ids, tema)
                        if embeds:
                            await channels["banners"].send(embeds=embeds[:5])
                    except Exception as e:
                        print(f"[RandomGifs] Erro ao enviar banners: {e}")
        except Exception as e:
            print(f"[RandomGifs] Erro no loop principal: {e}")

    @send_random_content.before_loop
    async def before_send_random_content(self):
        await self.bot.wait_until_ready()

def setup(bot: commands.Bot):
    bot.add_cog(RandomGifsSystem(bot))