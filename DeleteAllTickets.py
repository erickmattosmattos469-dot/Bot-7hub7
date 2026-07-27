import disnake
from disnake.ext import commands
from disnake import ui

from Functions.CarregarEmojis import *
from Functions.VerificarPerms import verificar_owner
from Commands.Admin.Plugins.Ticket import EnviarLogTicket, ObterTicketsAbertos
from datetime import datetime


class DeleteAllTicketsCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.slash_command(name="deltickets")
    async def deltickets(self, inter: disnake.ApplicationCommandInteraction):
        if not getattr(self.bot, 'emojis_ready', False):
            return await inter.response.send_message(
                f"{carregarAnimado} O bot ainda está sendo configurado. Por favor, aguarde um momento.",
                ephemeral=True
            )

        await inter.response.defer(ephemeral=True)

        if not verificar_owner(inter.author.id):
            try:
                embed_negado = disnake.Embed(
                    title=f"{negativo} Acesso negado",
                    description=f"{warn} Apenas o **owner** pode usar este comando.",
                    color=disnake.Color.red(),
                    timestamp=datetime.now()
                )
                await inter.followup.send(embed=embed_negado, ephemeral=True)
            finally:
                embed_log = disnake.Embed(
                    title="Tentativa negada — Deletar todos os tickets",
                    color=disnake.Color.red(),
                    timestamp=datetime.now()
                )
                embed_log.add_field(name=f"{user} Usuário", value=f"{inter.author.mention} (`{inter.author.id}`)", inline=True)
                embed_log.add_field(name=f"{canalText} Canal", value=f"{inter.channel.mention if inter.channel else '`N/A`'}", inline=True)
                await EnviarLogTicket(inter.guild, embed_log)
            return

        tickets_db = ObterTicketsAbertos()
        if not tickets_db or len(tickets_db) == 0:
            embed_vazio = disnake.Embed(
                title=f"{negativo} Nenhum ticket encontrado",
                description=f"{ticket} No momento, **não há nenhum ticket aberto** para deletar.",
                color=disnake.Color.blurple(),
                timestamp=datetime.now()
            )
            embed_vazio.set_footer(text=f"{inter.guild.name}", icon_url=inter.guild.icon.url if inter.guild.icon else None)
            await inter.followup.send(embed=embed_vazio, ephemeral=True)

            embed_log = disnake.Embed(
                title="Limpeza geral de tickets — Sem tickets",
                color=disnake.Color.greyple(),
                timestamp=datetime.now()
            )
            embed_log.add_field(name=f"{user} Owner", value=f"{inter.author.mention} (`{inter.author.id}`)", inline=True)
            await EnviarLogTicket(inter.guild, embed_log)
            return

        embed_confirmacao = disnake.Embed(
            title=f"{apagar} Limpeza Geral de Tickets",
            description=(
                f"{warn} Você está prestes a **deletar todos os tickets abertos** (threads) deste servidor.\n\n"
                f"-# Esta ação é **irreversível**.\n"
                f"-# Um log será enviado automaticamente."
            ),
            color=disnake.Color.orange(),
            timestamp=datetime.now()
        )
        embed_confirmacao.set_footer(text=f"{inter.guild.name}", icon_url=inter.guild.icon.url if inter.guild.icon else None)

        components = [
            disnake.ui.Button(
                label="Sim, deletar tudo",
                emoji=apagar,
                style=disnake.ButtonStyle.red,
                custom_id=f"ConfirmDeleteAllTickets_{inter.author.id}"
            ),
            disnake.ui.Button(
                label="Cancelar",
                emoji=voltar,
                style=disnake.ButtonStyle.gray,
                custom_id=f"CancelDeleteAllTickets_{inter.author.id}"
            ),
        ]

        await inter.followup.send(embed=embed_confirmacao, components=components, ephemeral=True)


def setup(bot: commands.Bot):
    bot.add_cog(DeleteAllTicketsCommand(bot))
