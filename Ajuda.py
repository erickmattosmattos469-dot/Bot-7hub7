import disnake
from disnake.ext import commands
import json
import asyncio
import os

from Functions.CarregarEmojis import * # Assuming this loads positive, negativo, reload, editar, preview, voltar, carregarAnimado, mensagem, apagar, embedE, foto, clock, config3, mais2
from Functions.CarregarEmojis import safe_emoji
from datetime import *

# Mensagens prontas para cada módulo - Estética Premium
MODULOS_MENSAGENS = {
    "GerenciarPainelVendas": {
        "titulo": "Sua Loja",
        "emoji": f"{casa}",
        "descricao": f"""
> Gerencie sua loja completa diretamente no Discord de forma profissional.

{arrow} **Gerenciamento:** Cadastre planos, acessos e serviços.
{arrow} **Logística:** Controle total de preços e estoque.
{arrow} **Financeiro:** Acompanhe vendas e lucros em tempo real.
"""
    },
    "GerenciarPainelTicket": {
        "titulo": "Central de Atendimento",
        "emoji": f"{ticket}",
        "descricao": f"""
> Sistema de suporte privado para um atendimento de excelência.

{arrow} **Organização:** Categorias personalizadas por demanda.
{arrow} **Eficiência:** Suporte híbrido entre humanos e IA.
{arrow} **Controle:** Registros completos (logs) de cada sessão.
"""
    },
    "GerenciarPainelBoasVindas": {
        "titulo": "Sistema de Entrada",
        "emoji": f"{sino}",
        "descricao": f"""
> Cause a melhor primeira impressão nos seus novos membros.

{arrow} **Design:** Mensagens em formato Embed ultra-personalizáveis.
{arrow} **Automação:** Atribuição imediata de cargos ao entrar.
{arrow} **Recepção:** Escolha canais estratégicos para boas-vindas.
"""
    },
    "GerenciarAcoesAutomaticas": {
        "titulo": "Automações Inteligentes",
        "emoji": f"{reload}",
        "descricao": f"""
> Automatize processos mecânicos e ganhe tempo para crescer.

{arrow} **Marketing:** Respostagem estratégica dos seus produtos.
{arrow} **Engajamento:** Reações e mensagens temporizadas (Timer).
{arrow} **Interação:** Sistema de sugestões e respostas rápidas.
"""
    },
    "GerenciarPainelPersonalizar": {
        "titulo": "Identidade Visual",
        "emoji": f"{wand}",
        "descricao": f"""
> Personalize a presença do seu bot conforme sua marca.

{arrow} **Estética:** Altere avatar, nome e presença em segundos.
{arrow} **Branding:** Ajuste o bot para se integrar ao seu design.
{arrow} **Presença:** Defina o status de atividade (Jogando, Ouvindo).
"""
    },
    "GerenciarPainelECloud": {
        "titulo": "Segurança eCloud",
        "emoji": f"{cloud}",
        "descricao": f"""
> A blindagem definitiva para o seu servidor e base de dados.

{arrow} **Verificação:** Sistema OAuth2 contra fakes e raids.
{arrow} **Infraestrutura:** Backups preventivos de canais e cargos.
{arrow} **Agilidade:** Restauração total em situações críticas.
"""
    },
    "GerenciarPainelRendimento": {
        "titulo": "Dashboard Financeiro",
        "emoji": f"{carteira}",
        "descricao": f"""
> Analise seu faturamento com métricas detalhadas.

{arrow} **Performance:** Gráficos diários, semanais e mensais.
{arrow} **Popularidade:** Identifique os produtos campeões de vendas.
{arrow} **Insights:** Tome decisões estratégicas baseadas em dados.
"""
    },
    "GerenciarPainelConfigurar": {
        "titulo": "Definições Gerais",
        "emoji": f"{config2}",
        "descricao": f"""
> Controle total sobre as engrenagens do seu sistema.

{arrow} **Financeiro:** Configure Mercado Pago e chaves PIX.
{arrow} **Permissões:** Gerencie cargos de Staff e Administradores.
{arrow} **Monitoramento:** Ajuste os canais de registros e logs.
"""
    },
    "GerenciarPainelGiveaways": {
        "titulo": "Central de Sorteios",
        "emoji": f"{ethical}",
        "descricao": f"""
> Crie sorteios profissionais para fidelizar sua comunidade.

{arrow} **Critérios:** Exija cargos específicos para a participação.
{arrow} **Dinâmica:** Defina prêmios, tempo e número de vencedores.
{arrow} **Gestão:** Sorteios e anúncios 100% automatizados.
"""
    },
    "GerenciarProtecaoServidor": {
        "titulo": "Módulo de Proteção",
        "emoji": f"{safety}",
        "descricao": f"""
> Ferramentas avançadas de moderação e segurança.

{arrow} **Anti-Threat:** Detecção de raids e filtros de spam.
{arrow} **Prevenção:** Bloqueio automático de links e convites.
{arrow} **Auditoria:** Logs detalhados de atividades suspeitas.
"""
    }
}

# Saudação padrão do assistente
SAUDACAO_PADRAO = f"Olá! {bot} Eu sou o assistente virtual e estou aqui para te ajudar com o painel de controle! Selecione uma das opções abaixo e eu fornecerei todas as informações necessárias! {config3}"

def obter_painel_ajuda():
    """Gera o painel de ajuda com os botões dos módulos"""
    content = f"# Centro de Ajuda\n\n{SAUDACAO_PADRAO}\n\nSelecione um módulo abaixo para obter ajuda detalhada:"
    
    components = [
        [
            disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Sua Loja", emoji=casa, custom_id="ajuda_GerenciarPainelVendas"),
            disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Ticket", emoji=ticket, custom_id="ajuda_GerenciarPainelTicket"),
            disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Boas Vindas", emoji=sino, custom_id="ajuda_GerenciarPainelBoasVindas"),
            disnake.ui.Button(style=disnake.ButtonStyle.grey, label="Ações Automáticas", emoji=reload, custom_id="ajuda_GerenciarAcoesAutomaticas"),
        ],
        [
            disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Personalização", emoji=wand, custom_id="ajuda_GerenciarPainelPersonalizar"),
            disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Meu eCloud", emoji=cloud, custom_id="ajuda_GerenciarPainelECloud"),
            disnake.ui.Button(style=disnake.ButtonStyle.green, label="Rendimento", emoji=carteira, custom_id="ajuda_GerenciarPainelRendimento"),
            disnake.ui.Button(style=disnake.ButtonStyle.grey, label="Definições", emoji=config2, custom_id="ajuda_GerenciarPainelConfigurar"),
        ],
        [
            disnake.ui.Button(style=disnake.ButtonStyle.green, label="Sistema de Giveaways", emoji=ethical, custom_id="ajuda_GerenciarPainelGiveaways"),
            disnake.ui.Button(label="Proteção", emoji=safety, custom_id="ajuda_GerenciarProtecaoServidor"),
        ],
        [
            disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="PainelInicial"),
        ]
    ]
    
    return content, components

class AjudaCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener("on_button_click")
    async def AjudaButtonListener(self, inter: disnake.MessageInteraction):
        # Botão principal de ajuda
        if inter.component.custom_id == "GerenciarPainelAjuda":
            await inter.response.edit_message(f"{carregarAnimado} Carregando centro de ajuda...", embed=None, components=None)
            content, components = obter_painel_ajuda()
            await inter.edit_original_message(content=content, components=components)
        
        # Botões específicos de cada módulo
        elif inter.component.custom_id.startswith("ajuda_"):
            modulo_id = inter.component.custom_id.replace("ajuda_", "")
            
            if modulo_id in MODULOS_MENSAGENS:
                modulo = MODULOS_MENSAGENS[modulo_id]
                
                embed = disnake.Embed(
                    title=f"{modulo['emoji']} Ajuda: {modulo['titulo']}",
                    description=modulo['descricao'],
                    color=0x2b2d31
                )
                embed.set_footer(text=f"Solicitado por {inter.user.display_name}", icon_url=inter.user.avatar.url if inter.user.avatar else None)
                
                await inter.response.send_message(embed=embed, ephemeral=True)
        
        # Botão para voltar ao centro de ajuda
        elif inter.component.custom_id == "voltar_ajuda":
            await inter.response.edit_message(f"{carregarAnimado} Voltando ao centro de ajuda...", embed=None, components=None)
            content, components = obter_painel_ajuda()
            await inter.edit_original_message(content=content, embed=None, components=components)

def setup(bot: commands.Bot):
    bot.add_cog(AjudaCommand(bot))