import json
import disnake
from disnake.ext import commands
from datetime import datetime, timedelta

from Functions.CarregarEmojis import *
from Functions.VerificarPerms import *
from Functions.CarregarCores import *

def ObterDatabase():
    try:
        with open("Database/Vendas/historicos.json", "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def gerar_embed_rendimentos(periodo, resultados):
    periodo_titulos = {
        "hoje": "Painel de Rendimento Geral - **Hoje**",
        "ultimos_7_dias": "Painel de Rendimento Geral - **Últimos 7 Dias**",
        "ultimo_mes": "Painel de Rendimento Geral - **Último Mês**",
        "total": "Painel de Rendimento Geral - **Total**"
    }
    embed = disnake.Embed(description=f"{periodo_titulos.get(periodo)}", color=disnake.Color(cyan()), timestamp=datetime.now())
    embed.add_field(name="Total de Vendas", value=f"`{resultados['total_vendas']}`", inline=True)
    embed.add_field(name="Valor Total Ganho", value=f"`R${resultados['total_ganho']:.2f}`", inline=True)
    embed.add_field(name="Total de Produtos Entregues", value=f"`{resultados['total_produtos_entregues']}`", inline=False)
    embed.set_footer(text="Configuração do BOT")
    return embed

def gerar_componentes_rendimentos():
    return [
        disnake.ui.Button(label="Hoje", custom_id="VisualizarRendimentoHoje"),
        disnake.ui.Button(label="Últimos 7 Dias", custom_id="VisualizarRendimentoUltimos7Dias"),
        disnake.ui.Button(label="Último Mês", custom_id="VisualizarRendimentoUltimoMes"),
        disnake.ui.Button(style=disnake.ButtonStyle.green, label="Total", custom_id="VisualizarRendimentoTotal")
    ]

def calcular_rendimentos(periodo="total"):
    vendasdb = ObterDatabase()
    total_vendas, total_ganho, total_produtos_entregues = 0, 0.0, 0
    hoje = datetime.now()
    if periodo == "hoje": data_inicial = hoje.replace(hour=0, minute=0, second=0, microsecond=0)
    elif periodo == "ultimos_7_dias": data_inicial = hoje - timedelta(days=7)
    elif periodo == "ultimo_mes":
        primeiro_dia_mes_atual = hoje.replace(day=1)
        ultimo_dia_mes_anterior = primeiro_dia_mes_atual - timedelta(days=1)
        data_inicial = ultimo_dia_mes_anterior.replace(day=1)
    else: data_inicial = None
    for venda_id, dados_venda in vendasdb.items():
        if not isinstance(dados_venda, dict): continue
        try:
            info = dados_venda.get("info", {})
            timestamp_str = info.get("timestamp")
            if not timestamp_str: continue

            horario_venda = datetime.strptime(timestamp_str, "%d/%m/%Y %H:%M")
            if data_inicial and horario_venda < data_inicial: continue

            # Valor Final já é o valor total pago pelo carrinho (com descontos e quantidade inclusos)
            valor_final = float(info.get("valorFinal", 0.0))
            
            # Contagem de produtos entregues baseada nos itens do carrinho
            qtd_itens = 0
            for item in dados_venda.get("itens", []):
                qtd_itens += int(item.get("quantidade", 1))

            total_vendas += 1
            total_ganho += valor_final
            total_produtos_entregues += qtd_itens
        except (KeyError, ValueError, TypeError): continue
    return {"total_vendas": total_vendas, "total_ganho": total_ganho, "total_produtos_entregues": total_produtos_entregues}

class RendimentosCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.slash_command()
    async def rendimentos(self, inter: disnake.MessageCommandInteraction):
        if not getattr(self.bot, 'emojis_ready', False):
            return await inter.response.send_message(f"{carregarAnimado} O bot ainda está sendo configurado. Por favor, aguarde um momento.", ephemeral=True)
        if not VerificarDM(inter):
            return await inter.response.send_message(f"{negativo} Use este comando apenas em servidores", ephemeral=True)
        if not verificar_permissao(inter.author.id):
            return await inter.response.send_message(f"{negativo} Faltam permissões para executar essa ação.", ephemeral=True)
        
        components = gerar_componentes_rendimentos()
        await inter.response.send_message(f"Senhor(a) **{inter.author.name}**, selecione algum filtro abaixo.", components=components, ephemeral=True)

    @commands.Cog.listener("on_button_click")
    async def RendimentosListener(self, inter: disnake.MessageInteraction):
        if not inter.component.custom_id.startswith("VisualizarRendimento") and inter.component.custom_id != "GerenciarPainelRendimento": return

        if not getattr(self.bot, 'emojis_ready', False):
            return await inter.response.send_message(f"{carregarAnimado} O bot ainda está sendo configurado. Por favor, aguarde um momento.", ephemeral=True)

        if not verificar_permissao(inter.author.id):
            return await inter.response.send_message(f"{negativo} Faltam permissões para executar essa ação.", ephemeral=True)
        
        if inter.component.custom_id == "GerenciarPainelRendimento":
            components = gerar_componentes_rendimentos()
            await inter.response.send_message(f"Senhor(a) **{inter.author.name}**, selecione algum filtro abaixo.", components=components, ephemeral=True)
        elif inter.component.custom_id.startswith("VisualizarRendimento"):
            periodo_map = { "VisualizarRendimentoHoje": "hoje", "VisualizarRendimentoUltimos7Dias": "ultimos_7_dias", "VisualizarRendimentoUltimoMes": "ultimo_mes", "VisualizarRendimentoTotal": "total" }
            periodo = periodo_map.get(inter.component.custom_id, "total")
            resultados = calcular_rendimentos(periodo=periodo)
            embed = gerar_embed_rendimentos(periodo, resultados)
            components = gerar_componentes_rendimentos()
            await inter.response.edit_message("", embed=embed, components=components)

def setup(bot: commands.Bot):
    bot.add_cog(RendimentosCommand(bot))