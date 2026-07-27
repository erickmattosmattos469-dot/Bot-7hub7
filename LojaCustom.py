import disnake
from disnake.ext import commands
import json
import os
from datetime import datetime
import asyncio
from Functions.CarregarEmojis import * # Importação dos seus emojis personalizados
from Functions.CarregarEmojis import safe_emoji
from Functions.VerificarPerms import *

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

class TempoFechamentoModal(disnake.ui.Modal):
    """Modal para configurar o tempo de fechamento automático do carrinho."""
    def __init__(self, cog_instance):
        self.cog = cog_instance
        current_config = self.cog.get_config()
        current_time = str(current_config.get("tempo_fechamento", 10))

        components = [
            disnake.ui.TextInput(
                label="Tempo de Fechamento do Carrinho (minutos)",
                placeholder="Digite 0 para que o carrinho nunca feche automatically.",
                custom_id="tempo_fechamento",
                value=current_time,
                min_length=1,
                max_length=4,
            )
        ]
        super().__init__(title="Configurar Tempo de Fechamento", components=components, custom_id="tempo_fechamento_modal")

    async def callback(self, inter: disnake.ModalInteraction):
        try:
            novo_tempo = int(inter.text_values["tempo_fechamento"])
            if novo_tempo < 0:
                await inter.response.send_message("O tempo não pode ser um número negativo.", ephemeral=True)
                return
        except ValueError:
            await inter.response.send_message("Por favor, insira um número inteiro válido.", ephemeral=True)
            return

        config = self.cog.get_config()
        config["tempo_fechamento"] = novo_tempo
        self.cog.save_config(config)
        
        embed, components = self.cog.create_main_panel(inter)
        await inter.message.edit(embed=embed, components=components)

        confirmation_text = f"Tempo de fechamento do carrinho atualizado para `{novo_tempo} minutos`." if novo_tempo > 0 else "Carrinhos agora não fecharão automaticamente."
        await inter.response.send_message(confirmation_text, ephemeral=True)


class LojaCustom(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        
        # Cores disponíveis para personalização, usando os emojis importados
        self.cores = {
            "Preto": {"hex": "0x000001", "emoji": raiopreto, "emojis": f"{raiopreto}{enpreto}{trepreto}{gapreto}{autpreto}{omapreto}{ticpreto}{apreto}"},
            "Azul": {"hex": "0x0080FF", "emoji": raioazul, "emojis": f"{raioazul}{enazul}{treazul}{gaazul}{autazul}{omaazul}{ticazul}{aazul}"},
            "Vermelho": {"hex": "0xFF0000", "emoji": raiovermelho, "emojis": f"{raiovermelho}{envermelho}{trevermelho}{gavermelho}{autvermelho}{omavermelho}{ticvermelho}{avermelho}"},
            "Verde": {"hex": "0x00FF00", "emoji": raioverde, "emojis": f"{raioverde}{enverde}{treverde}{gaverde}{autverde}{omaverde}{ticverde}{averde}"},
            "Amarelo": {"hex": "0xFFFF00", "emoji": raioamarelo, "emojis": f"{raioamarelo}{enamarelo}{treamarelo}{gaamarelo}{autamarelo}{omaamarelo}{ticamarelo}{aamarelo}"},
            "Roxo": {"hex": "0x8000FF", "emoji": raioroxo, "emojis": f"{raioroxo}{enroxo}{treroxo}{garoxo}{autroxo}{omaroxo}{ticroxo}{aroxo}"},
            "Laranja": {"hex": "0xFF8000", "emoji": raiolaranja, "emojis": f"{raiolaranja}{enlaranja}{trelaranja}{galaranja}{autlaranja}{omalaranja}{ticlaranja}{alaranja}"},
            "Branco": {"hex": "0xFFFFFF", "emoji": raiobranco, "emojis": f"{raiobranco}{enbranco}{trebranco}{gabranco}{autbranco}{omabranco}{ticbranco}{abranco}"}
        }

        self.cart_stages = {
            "revisao_pedido": "Revisão do Pedido",
            "tela_pagamento": "Tela de Pagamento",
            "entrega_produto": "Entrega do Produto",
            "produto_sem_estoque": "Produto Sem Estoque",
            "pagamento_bloqueado": "Pagamento Bloqueado"
        }
        self.cart_styles = {
            "Padrão": "Um layout clássico e informativo, com campos.",
            "Moderno": "Layout focado na descrição, mais limpo e direto.",
            "Detalhado": "Layout com informações extras, ícones e instruções."
        }

    def get_config(self):
        """Carrega a configuração do bot a partir de um arquivo JSON."""
        try:
            with open("Database/Vendas/configuracao.json", "r", encoding="utf-8-sig") as f:
                config = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            config = {}

        # Define valores padrão se não existirem
        config.setdefault("tema", "Azul")
        config.setdefault("estilo_entrega", "Arquivo")
        config.setdefault("tempo_fechamento", 10)
        config.setdefault("estilos_carrinho", {})
        
        for stage_key in self.cart_stages.keys():
            config["estilos_carrinho"].setdefault(stage_key, "Padrão")
        
        return config

    def save_config(self, config):
        """Salva a configuração do bot em um arquivo JSON."""
        os.makedirs("Database/Vendas", exist_ok=True)
        with open("Database/Vendas/configuracao.json", "w") as f:
            json.dump(config, f, indent=4)

    def get_theme_data(self, theme_name=None):
        """Obtém os dados do tema (cor e emojis) com base no nome."""
        config = self.get_config()
        if not theme_name:
            theme_name = config.get("tema", "Azul")
        
        theme_data = self.cores.get(theme_name, self.cores["Azul"]).copy()
        theme_data['color'] = int(theme_data['hex'], 16)
        return theme_data

    def create_main_panel(self, inter: disnake.Interaction):
        """Cria a embed e os componentes do painel de personalização principal."""
        config = self.get_config()
        theme_data = self.get_theme_data(config.get("tema"))

        embed = disnake.Embed(
            title=f"{theme_data['emoji']} Painel de Personalização da Loja",
            description="Selecione uma opção abaixo para customizar a aparência e o comportamento do seu bot de vendas.",
            color=theme_data['color'],
            timestamp=datetime.now()
        )
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon)
        
        tempo_fechamento = config.get('tempo_fechamento', 10)
        tempo_str = f"`{tempo_fechamento} minutos`" if tempo_fechamento > 0 else "`Nunca`"

        embed.add_field(name="Tema Visual", value=f"`{config.get('tema')}`\n{theme_data['emojis']}", inline=True)
        embed.add_field(name="Estilo de Entrega", value=f"`{config.get('estilo_entrega')}`", inline=True)
        embed.add_field(name="Fechamento Automático", value=tempo_str, inline=True)
        embed.add_field(name="Estilos do Carrinho", value="`Configurados individualmente`", inline=False)

        components = [
            disnake.ui.Button(label="Alterar Tema", emoji=personalizarE, style=disnake.ButtonStyle.primary, custom_id="custom_loja_tema"),
            disnake.ui.Button(label="Estilo de Entrega", emoji=caixa, style=disnake.ButtonStyle.secondary, custom_id="custom_loja_entrega"),
            disnake.ui.Button(label="Tempo de Fechamento", emoji=clock, style=disnake.ButtonStyle.secondary, custom_id="custom_loja_tempo"),
            disnake.ui.Button(label="Estilos do Carrinho", emoji=carrinho, style=disnake.ButtonStyle.secondary, custom_id="custom_loja_carrinho"),
            disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.secondary, custom_id="PainelInicial")
        ]
        return embed, components

    def create_preview_embed(self, theme_data, title, description):
        """Cria uma embed de pré-visualização padrão."""
        return disnake.Embed(
            title=title,
            description=description,
            color=theme_data['color']
        ).set_footer(text="Esta é apenas uma pré-visualização.")

    async def send_style_preview(self, inter: disnake.MessageInteraction, stage: str, style: str):
        """Envia uma pré-visualização de um estilo de carrinho."""
        theme_data = self.get_theme_data()
        # Usa emojis estáticos para a pré-visualização, pois a nova estrutura não os detalha.
        emojis = {"cart": "🛒", "wallet": "💰", "info": "ℹ️", "coupon": "🎟️"}
        
        mock_data = {
            'user_mention': inter.author.mention,
            'produto_nome': 'Produto Exemplo',
            'campo_nome': 'Campo Exemplo',
            'quantidade': 2,
            'valor': '20.00',
            'estoque': 5,
        }

        embed = None
        if stage == "revisao_pedido":
            if style == "Padrão":
                embed = self.create_preview_embed(theme_data, f"{emojis['cart']} Revisão do Pedido", "Confira os detalhes da sua compra.")
                embed.add_field(name="Produto", value=f"`{mock_data['quantidade']}x {mock_data['produto_nome']} - {mock_data['campo_nome']}`", inline=False)
                embed.add_field(name="Valor", value=f"`R$ {mock_data['valor']}`", inline=True)
                embed.add_field(name="Estoque", value=f"`{mock_data['estoque']}`", inline=True)
            elif style == "Moderno":
                desc = (f"### {emojis['cart']} Seu Carrinho\n"
                        f"**Item:** `{mock_data['produto_nome']} - {mock_data['campo_nome']}`\n"
                        f"**Quantidade:** `{mock_data['quantidade']}`\n"
                        f"**Valor a pagar:** `R$ {mock_data['valor']}`")
                embed = self.create_preview_embed(theme_data, "Estilo Moderno", desc)
            elif style == "Detalhado":
                embed = self.create_preview_embed(theme_data, f"{emojis['cart']} Detalhes da sua Compra", f"Olá {mock_data['user_mention']}, está quase lá!")
                embed.add_field(name=f"{emojis['info']} Informações", value=f"`{mock_data['quantidade']}x {mock_data['produto_nome']} - {mock_data['campo_nome']}`", inline=False)
                embed.add_field(name=f"{emojis['wallet']} Valor", value=f"`R$ {mock_data['valor']}`", inline=True)
                embed.add_field(name=f"{emojis['coupon']} Cupom Aplicado", value=f"`Nenhum`", inline=True)

        if embed:
            await inter.followup.send(embed=embed, ephemeral=True)
        else:
            await inter.followup.send(f"Preview para `{self.cart_stages[stage]}` - Estilo `{style}` ainda não implementado.", ephemeral=True)

    @commands.Cog.listener()
    async def on_button_click(self, inter: disnake.MessageInteraction):
        """Listener para todos os botões da personalização."""
        cid = inter.component.custom_id

        # --- INÍCIO DA CORREÇÃO ---
        # Bloco restaurado para ouvir o botão inicial que abre o painel
        if cid == "GerenciarPersonalizarLoja":
            if not inter.author.guild_permissions.administrator:
                await inter.response.send_message("Você precisa de permissão de administrador para usar isto.", ephemeral=True)
                return
            
            # Defer a resposta para evitar que a interação expire
            await inter.response.defer() 
            
            embed, components = self.create_main_panel(inter)
            await _edit_inter_message(inter, embed=embed, components=components)
            return
        # --- FIM DA CORREÇÃO ---

        # Se o ID não pertence a este painel, ignora a interação
        if not cid.startswith("custom_loja_"):
            return

        if not inter.author.guild_permissions.administrator:
            await inter.response.send_message("Você precisa de permissão de administrador para usar isto.", ephemeral=True)
            return

        if cid == "custom_loja_tempo":
            await inter.response.send_modal(TempoFechamentoModal(self))
            return

        if not cid.startswith("custom_loja_"):
            return

        await inter.response.defer()

        if cid == "custom_loja_tema":
            theme_data = self.get_theme_data()
            embed = disnake.Embed(title="Selecione um Tema", description="O tema altera as cores e ícones principais de todas as mensagens do carrinho.", color=theme_data['color'])
            options = [disnake.SelectOption(label=name, value=name, emoji=data['emoji']) for name, data in self.cores.items()]
            select = disnake.ui.StringSelect(custom_id="custom_loja_select_tema", placeholder="Escolha um tema", options=options)
            back_button = disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="custom_loja_main")
            await _edit_inter_message(inter, embed=embed, components=[select, back_button])

        elif cid == "custom_loja_entrega":
            theme_data = self.get_theme_data()
            embed = disnake.Embed(title="Selecione o Estilo de Entrega", description="Escolha como os produtos serão enviados aos clientes.", color=theme_data['color'])
            options = [
                disnake.SelectOption(label="Arquivo", value="Arquivo", description="Envia um arquivo .txt com o conteúdo.", emoji=termos),
                disnake.SelectOption(label="Embed", value="Embed", description="Envia o conteúdo dentro de uma mensagem.", emoji=embedE)
            ]
            select = disnake.ui.StringSelect(custom_id="custom_loja_select_entrega", placeholder="Escolha um estilo...", options=options)
            back_button = disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="custom_loja_main")
            await _edit_inter_message(inter, embed=embed, components=[select, back_button])

        elif cid == "custom_loja_carrinho":
            theme_data = self.get_theme_data()
            embed = disnake.Embed(title="Configurar Estilos do Carrinho", description="Selecione qual etapa do carrinho você deseja personalizar o visual.", color=theme_data['color'])
            options = [disnake.SelectOption(label=name, value=key) for key, name in self.cart_stages.items()]
            select = disnake.ui.StringSelect(custom_id="custom_loja_select_etapa", placeholder="Escolha uma etapa...", options=options)
            back_button = disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="custom_loja_main")
            await _edit_inter_message(inter, embed=embed, components=[select, back_button])

        elif cid == "custom_loja_main":
            embed, components = self.create_main_panel(inter)
            await _edit_inter_message(inter, embed=embed, components=components)

        elif cid.startswith("custom_loja_set_style_"):
            parts = cid.split("_")
            style = parts[-1]
            stage = "_".join(parts[4:-1])
            
            config = self.get_config()
            config["estilos_carrinho"][stage] = style
            self.save_config(config)
            
            await _edit_inter_message(inter, content=f"Estilo da etapa `{self.cart_stages[stage]}` definido para `{style}` com sucesso!")
            await self.send_style_preview(inter, stage, style)
            await asyncio.sleep(3)
            
            theme_data = self.get_theme_data()
            embed = disnake.Embed(title=f"Editando: {self.cart_stages[stage]}", description="Selecione o estilo visual para esta etapa.", color=theme_data['color'])
            buttons = []
            for s, d in self.cart_styles.items():
                is_current = config["estilos_carrinho"].get(stage) == s
                buttons.append(disnake.ui.Button(label=s, custom_id=f"custom_loja_set_style_{stage}_{s}", style=disnake.ButtonStyle.success if is_current else disnake.ButtonStyle.secondary, disabled=is_current))
            back_button = disnake.ui.Button(label="Voltar",emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="custom_loja_carrinho")
            await _edit_inter_message(inter, content=None, embed=embed, components=[*buttons, back_button])

    @commands.Cog.listener()
    async def on_dropdown(self, inter: disnake.MessageInteraction):
        """Listener para os menus de seleção (dropdowns)."""
        cid = inter.component.custom_id
        if not cid.startswith("custom_loja_select_"):
            return

        if not inter.author.guild_permissions.administrator:
            await inter.response.send_message("Você precisa de permissão de administrador para usar isto.", ephemeral=True)
            return

        await inter.response.defer()
        config = self.get_config()
        
        if cid == "custom_loja_select_tema":
            config["tema"] = inter.values[0]
            self.save_config(config)

        elif cid == "custom_loja_select_entrega":
            config["estilo_entrega"] = inter.values[0]
            self.save_config(config)
        
        elif cid == "custom_loja_select_etapa":
            stage = inter.values[0]
            theme_data = self.get_theme_data()
            embed = disnake.Embed(title=f"Editando: {self.cart_stages[stage]}", description="Selecione o estilo visual para esta etapa. Clique para definir e ver uma prévia.", color=theme_data['color'])
            buttons = []
            for style, desc in self.cart_styles.items():
                is_current = self.get_config()["estilos_carrinho"].get(stage) == style
                buttons.append(disnake.ui.Button(label=style, custom_id=f"custom_loja_set_style_{stage}_{style}", style=disnake.ButtonStyle.success if is_current else disnake.ButtonStyle.secondary, disabled=is_current))
            back_button = disnake.ui.Button(label="Voltar",emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="custom_loja_carrinho")
            await _edit_inter_message(inter, embed=embed, components=[*buttons, back_button])
            return

        embed, components = self.create_main_panel(inter)
        await _edit_inter_message(inter, embed=embed, components=components)
        
    @commands.slash_command(name="loja")
    async def loja(self, inter: disnake.ApplicationCommandInteraction):
        """Comando base para subcomandos da loja."""
        pass
        
    @loja.sub_command(name="personalizar")
    async def personalizar(self, inter: disnake.ApplicationCommandInteraction):
        """Abre o painel de personalização da loja."""
        if not inter.guild:
            await inter.response.send_message(f"{negativo} Este comando só pode ser usado em servidores.", ephemeral=True)
            return

        if not inter.author.guild_permissions.administrator:
            await inter.response.send_message(f"{negativo} Você precisa de permissão de administrador para usar isto.", ephemeral=True)
            return
        embed, components = self.create_main_panel(inter)
        await inter.response.send_message(embed=embed, components=components, ephemeral=True)

def setup(bot):
    """Adiciona o Cog ao bot."""
    bot.add_cog(LojaCustom(bot))