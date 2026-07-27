# Nome do Arquivo: Definicoes.py
import disnake
from disnake.ext import commands
from datetime import *
import json
import re
import uuid
import requests
import os
import asyncio
from functools import partial

from Functions.CarregarEmojis import *
from Functions.CarregarEmojis import safe_emoji
from Functions.VerificarPerms import *
from Functions.GerenciarCargosCanais import *
from Functions.Config.FormasPagamentos import *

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
        if hasattr(inter, "edit_original_response"):
            return await inter.edit_original_response(**kwargs)
    except Exception:
        pass
    try:
        if hasattr(inter, "edit_original_message"):
            return await inter.edit_original_message(**kwargs)
    except Exception:
        return None

API_URL = "https://apiecloudpussyx.squareweb.app/"

def ObterAuthLocalECloud():
    """Carrega a configuração de autorização do eCloud de um arquivo JSON local."""
    caminho = "Database/eCloud/auth_config.json"
    if not os.path.exists(caminho):
        return {}
    try:
        with open(caminho, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return {}

async def notificar_api_canal_verificados(bot: commands.Bot, channel_id: str | None, guild_id: str, webhook_url: str | None = None):
    """Notifica a API sobre a alteração do canal de verificados e webhook de forma assíncrona."""
    auth_local = ObterAuthLocalECloud()
    authorization = auth_local.get("authorization")
    if not authorization:
        print("[Definicoes] Falha ao notificar API: Authorization token do eCloud não encontrado.")
        return False, "O token de autorização da API do eCloud não foi encontrado."

    headers = {"authorization": authorization, "Content-Type": "application/json"}
    payload = {
        "guild_id": str(guild_id), 
        "log_channel_verified": channel_id,
        "webhook_url": webhook_url
    }

    try:
        func = partial(requests.post, url=f"{API_URL}config/guild-update", headers=headers, json=payload, timeout=10)
        response = await bot.loop.run_in_executor(None, func)

        if response.status_code == 200:
            print(f"[Definicoes] API notificada com sucesso sobre a atualização do canal de verificados para: {channel_id}")
            return True, "API atualizada com sucesso."
        else:
            msg = response.json().get('message', response.text)
            print(f"[Definicoes] Falha ao notificar API: {response.status_code} - {msg}")
            return False, f"Falha ao notificar a API: {msg}"
    except requests.exceptions.RequestException as e:
        print(f"[Definicoes] Erro de conexão ao notificar API: {e}")
        return False, "Não foi possível conectar à API para atualizar a configuração do canal."

async def gerenciar_webhook_canal_verificados(bot: commands.Bot, canal_id: str | None, guild_id: str):
    """Gerencia webhook para o canal de verificados"""
    try:
        logs_verificacao_cog = bot.get_cog("LogsVerificacao")
        if not logs_verificacao_cog:
            return False, "Sistema de logs não encontrado"
        
        # Se canal_id é None, remove webhook
        if canal_id is None:
            await logs_verificacao_cog.remover_webhook(None)  # Remove todas as webhooks
            return True, "Webhook removida com sucesso"
        
        # Cria nova webhook para o canal
        webhook_url = await logs_verificacao_cog.criar_webhook_para_canal(canal_id)
        if webhook_url:
            return True, "Webhook criada com sucesso"
        else:
            return False, "Erro ao criar webhook"
            
    except Exception as e:
        return False, f"Erro ao gerenciar webhook: {str(e)}"

def ObterComponentsPainelInicial():
    components = [
        [
            disnake.ui.Button(label="Canais", emoji=canal, custom_id="PainelConfigurar_Canais"),
            disnake.ui.Button(label="Cargos", emoji=cargo, custom_id="PainelConfigurar_Cargos"),
        ],
        [
            disnake.ui.Button(label="Anti Fake", emoji=users, custom_id="PainelConfigurar_AntiFake"),
            disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Formas de Pagamento", emoji=dollar, custom_id="PainelConfigurar_FormasPagamento"),
        ],
            disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="PainelInicial"),
    ]
    return components

class AlterarAntiFakeModal(disnake.ui.Modal):
    def __init__(self):
        try:
            with open("Database/Server/antifake.json") as f:
                antifake = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            antifake = {"quantidadeMinima": "", "nomesBloqueados": []}

        components = [
            disnake.ui.TextInput(
                label="Quantidade mínima de dias para entrar",
                placeholder="Deixe em branco para desativar.",
                custom_id="quantidademinima",
                style=disnake.TextInputStyle.short,
                required=False,
                value=str(antifake.get("quantidadeMinima", ""))
            ),
            disnake.ui.TextInput(
                label="Lista de nomes que deseja bloquear",
                placeholder="Separe por linhas cada nome",
                custom_id="nomesbloqueados",
                style=disnake.TextInputStyle.paragraph,
                required=False,
                value="\n".join(antifake.get("nomesBloqueados", []))
            ),
        ]
        super().__init__(title="Configurar Anti Fake", components=components)

    async def callback(self, inter: disnake.ModalInteraction):
        quantidademinima_str = inter.text_values["quantidademinima"]
        nomesbloqueados = inter.text_values["nomesbloqueados"].splitlines()
        quantidademinima = None
        if quantidademinima_str.strip():
            try:
                quantidademinima = int(quantidademinima_str)
            except ValueError:
                return await inter.response.send_message(f"{negativo} Você informou um número inválido para os dias. Tente novamente!", ephemeral=True)
        
        antifake = {"quantidadeMinima": quantidademinima, "nomesBloqueados": [nome for nome in nomesbloqueados if nome.strip()]}
        
        with open("Database/Server/antifake.json", "w", encoding="utf-8") as f:
            json.dump(antifake, f, indent=4, ensure_ascii=False)
        await inter.response.send_message(f"{positivo} As configurações foram salvas com sucesso.", ephemeral=True, delete_after=3)

class Canais():
    def ObterMensagemCanais(inter: disnake.MessageInteraction):
        canais = ObterCanais()
        canais_formatados = {key: f"<#{valor}>" if valor else f"{negativo} `Não definido`" for key, valor in canais.items()}
        
        embed = disnake.Embed(title="Configurar Canais", description=f"""
**Canal de logs gerais**: {canais_formatados.get("logs", f"{negativo} `Não definido`")}
**Canal de vendas**: {canais_formatados.get("vendas", f"{negativo} `Não definido`")}
**Canal de boas-vindas**: {canais_formatados.get("boasvindas", f"{negativo} `Não definido`")}
**Canal de logs do sistema**: {canais_formatados.get("sistema", f"{negativo} `Não definido`")}
**Canal de registro de auditoria**: {canais_formatados.get("registroauditoria", f"{negativo} `Não definido`")}
**Canal de logs do Anti Fake**: {canais_formatados.get("antifake", f"{negativo} `Não definido`")}
**Canal de logs de tickets**: {canais_formatados.get("tickets", f"{negativo} `Não definido`")}
**Canal de logs de formulários**: {canais_formatados.get("logsformulario", f"{negativo} `Não definido`")}
**Canal de feedbacks**: {canais_formatados.get("feedbacks", f"{negativo} `Não definido`")}
**Canal de verificados (eCloud)**: {canais_formatados.get("verificados", f"{negativo} `Não definido`")}
**Canal de logs de entrada**: {canais_formatados.get("logsentrada", f"{negativo} `Não definido`")}
**Canal de logs de saída**: {canais_formatados.get("logssaida", f"{negativo} `Não definido`")}
**Canal de logs de mensagens deletadas**: {canais_formatados.get("logsdeletados", f"{negativo} `Não definido`")}
        """, timestamp=datetime.now(), color=disnake.Color(0x00FFFF))
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon)

        options = [
            disnake.SelectOption(label="Canal de logs gerais", value="logs", emoji=editar),
            disnake.SelectOption(label="Canal de vendas", value="vendas", emoji=editar),
            disnake.SelectOption(label="Canal de boas-vindas", value="boasvindas", emoji=editar),
            disnake.SelectOption(label="Canal de logs do sistema", value="sistema", emoji=editar),
            disnake.SelectOption(label="Canal de registro de auditoria", value="registroauditoria", emoji=editar),
            disnake.SelectOption(label="Canal de logs do Anti Fake", value="antifake", emoji=editar),
            disnake.SelectOption(label="Canal de logs de tickets", value="tickets", emoji=editar),
            disnake.SelectOption(label="Canal de logs de formulários", value="logsformulario", emoji=editar),
            disnake.SelectOption(label="Canal de feedbacks", value="feedbacks", emoji=editar),
            disnake.SelectOption(label="Canal de verificados (eCloud)", value="verificados", emoji=cloud),
            disnake.SelectOption(label="Canal de logs de entrada", value="logsentrada", emoji=editar),
            disnake.SelectOption(label="Canal de logs de saída", value="logssaida", emoji=editar),
            disnake.SelectOption(label="Canal de logs de mensagens deletadas", value="logsdeletados", emoji=editar)
        ]

        select = disnake.ui.StringSelect(placeholder="Selecione um canal para configurar", custom_id="ConfigurarDropdown_Canais", options=options)
        components = [select, disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="GerenciarPainelConfigurar")]
        return embed, components

    async def GerenciarCanal(inter: disnake.MessageInteraction, canal_selecionado: str):
        canais = ObterCanais()
        canal_atual_id = canais.get(canal_selecionado.lower(), None)
        botao_remover = disnake.ui.Button(label="Remover", style=disnake.ButtonStyle.danger, emoji=apagar, custom_id=f"RemoverCanal_{canal_selecionado}", disabled=not canal_atual_id)
        botao_criar = disnake.ui.Button(label="Crie pra mim", emoji=wand, style=disnake.ButtonStyle.primary, custom_id=f"CriarCanal_{canal_selecionado}")
        botao_voltar = disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.secondary, custom_id="PainelConfigurar_Canais")
        dropdown_canais = disnake.ui.ChannelSelect(placeholder="Selecione o novo canal desejado", custom_id=f"AlterarCanal_{canal_selecionado}", channel_types=[disnake.ChannelType.text])
        components = [dropdown_canais, disnake.ui.ActionRow(botao_remover, botao_criar, botao_voltar)]
        await inter.response.edit_message(content=f"Gerenciando o canal de **{canal_selecionado.capitalize()}**...", embed=None, components=components)
      

class Cargos():
    def ObterMensagemCargos(inter: disnake.MessageInteraction):
        cargos = ObterCargos()
        chaves_esperadas = ["administrador", "suporte", "cliente", "membro", "verificado"]
        
        def formatar_cargo(key):
            cargo_id = cargos.get(key)
            if not cargo_id:
                return f"{negativo} `Não definido`"
            # Verifica se o cargo_id é um valor válido (não placeholder)
            try:
                cargo_id_int = int(cargo_id)
            except (ValueError, TypeError):
                return f"{negativo} `Não definido`"
            # Verifica se o cargo existe no servidor
            cargo = inter.guild.get_role(cargo_id_int)
            if cargo:
                return cargo.mention
            return f"{negativo} `Não definido`"
        
        cargos_formatados = {key: formatar_cargo(key) for key in chaves_esperadas}
        
        embed = disnake.Embed(title="Configurar Cargos", description=f"""
        **Cargo de administrador**: {cargos_formatados.get("administrador")}
        **Cargo de suporte**: {cargos_formatados.get("suporte")}
        **Cargo de cliente**: {cargos_formatados.get("cliente")}
        **Cargo de membro**: {cargos_formatados.get("membro")}
        **Cargo verificado**: {cargos_formatados.get("verificado")}
        """, timestamp=datetime.now(), color=disnake.Color(0x00FFFF))
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon)
        options = [
            disnake.SelectOption(label="Cargo de administrador", value="administrador", emoji=editar),
            disnake.SelectOption(label="Cargo de suporte", value="suporte", emoji=editar),
            disnake.SelectOption(label="Cargo de cliente", value="cliente", emoji=editar),
            disnake.SelectOption(label="Cargo de membro", value="membro", emoji=editar),
            disnake.SelectOption(label="Cargo de verificado", value="verificado", emoji=editar)
        ]
        select = disnake.ui.StringSelect(placeholder="Selecione um cargo para configurar", custom_id="ConfigurarDropdown_Cargos", options=options)
        components = [select, disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="GerenciarPainelConfigurar")]
        return embed, components

    async def GerenciarCargo(inter: disnake.MessageInteraction, cargo_selecionado: str):
        cargos = ObterCargos()
        cargo_atual_id = cargos.get(cargo_selecionado.lower(), None)
        botao_remover = disnake.ui.Button(label="Remover", style=disnake.ButtonStyle.danger, emoji=apagar, custom_id=f"RemoverCargo_{cargo_selecionado}", disabled=not cargo_atual_id)
        botao_criar = disnake.ui.Button(label="Crie pra mim", emoji=wand, style=disnake.ButtonStyle.primary, custom_id=f"CriarCargo_{cargo_selecionado}")
        botao_voltar = disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.secondary, custom_id="PainelConfigurar_Cargos")
        dropdown_cargos = disnake.ui.RoleSelect(placeholder="Selecione o novo cargo desejado", custom_id=f"AlterarCargo_{cargo_selecionado}")
        components = [dropdown_cargos, disnake.ui.ActionRow(botao_remover, botao_criar, botao_voltar)]
        await inter.response.edit_message(content=f"Gerenciando o **cargo de {cargo_selecionado}**...", embed=None, components=components)

class Pagamentos():
    def ObterPainelFormasPagamento(inter: disnake.MessageInteraction):
        FormasPagamento = ObterFormasPagamento()
        MercadoPago = FormasPagamento.get("mercadopago", {})
        Efi = FormasPagamento.get("efi", {})
        SemiAuto = FormasPagamento.get("semiauto", {})
        Nubank = FormasPagamento.get("nubank_imap", {"habilitado": False, "configurado": False})
        embed = disnake.Embed(title="Configurar Formas de Pagamento", description="Configure, habilite e desabilite as formas de pagamento disponíveis por aqui.", timestamp=datetime.now(), color=disnake.Color(0x00FFFF))
        def formatar_forma_pagamento(habilitado, configurado):
            status_habilitado = f"{positivo} ``Habilitado``" if habilitado else f"{negativo} ``Desabilitado``"
            status_configurado = f"{positivo} ``Configurado``" if configurado else f"{negativo} ``Não configurado``"
            return f"{status_habilitado}\n{status_configurado}"
        embed.add_field(name="Mercado Pago", value=formatar_forma_pagamento(MercadoPago.get("habilitado"), MercadoPago.get("configurado")), inline=True)
        embed.add_field(name="Efí Bank", value=formatar_forma_pagamento(Efi.get("habilitado"), Efi.get("configurado")), inline=True)
        embed.add_field(name="Nubank (IMAP)", value=formatar_forma_pagamento(Nubank.get("habilitado"), Nubank.get("configurado")), inline=True)
        embed.add_field(name="Semi Automático", value=formatar_forma_pagamento(SemiAuto.get("habilitado"), SemiAuto.get("configurado")), inline=True)
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon)
        components = [
            [
                disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Mercado Pago", custom_id="GerenciarDefinicoesFormasPagamento_MercadoPago", emoji=mercadopagoE),
                disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Efí Bank", custom_id="GerenciarDefinicoesFormasPagamento_Efi", emoji=efibankE),
                disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Semi Automático", custom_id="GerenciarDefinicoesFormasPagamento_SemiAuto", emoji=recibo),
                disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Nubank (IMAP)", custom_id="GerenciarDefinicoesFormasPagamento_NubankIMAP", emoji=nubank)
            ],
            [
                disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Bloquear Bancos", custom_id="GerenciarPainelBancosBloqueados", emoji=banco),
                disnake.ui.Button(label="Documentação", custom_id="VerDocumentacaoFormasPagamento", emoji=fields),
                disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="GerenciarPainelConfigurar"),
            ]
        ]
        return embed, components

class BloquearBancos():
    def ObterPainelBloquearBancos(inter: disnake.MessageInteraction):
        try:
            with open("Database/Vendas/bancosbloqueados.json", "r", encoding="utf-8-sig") as f:
                raw = f.read().strip()
                vendasdb = json.loads(raw) if raw else {}
        except (FileNotFoundError, json.JSONDecodeError):
            vendasdb = {}
        bancos, bancos_bloqueados = vendasdb.get("bancosdisponiveis", []), vendasdb.get("bancosbloqueados", [])
        desc = "\n".join(f"- {banco}" for banco in bancos_bloqueados) if bancos_bloqueados else "Nenhum banco bloqueado."
        embed = disnake.Embed(title="Bloquear Bancos", description=f"Selecione os bancos dos quais você **não** deseja receber pagamentos.\n\n**Bancos Bloqueados Atualmente:**\n{desc}", timestamp=datetime.now(), color=disnake.Color(0x00FFFF))
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon)
        if not bancos:
            options = [disnake.SelectOption(label="Nenhum banco disponível para bloquear.", value="disabled")]
            select_disabled = True
        else:
            options = [disnake.SelectOption(label=banco, value=banco, default=banco in bancos_bloqueados) for banco in bancos]
            select_disabled = False
        select = disnake.ui.StringSelect(custom_id="select_bancos_bloqueados", placeholder="🔒 Selecione os bancos para bloquear", options=options, disabled=select_disabled, max_values=len(options) if options else 1, min_values=0)
        components = [select, disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="PainelConfigurar_FormasPagamento")]
        return embed, components
    def registrar_remover_bancos(inter):
        try:
            with open("Database/Vendas/bancosbloqueados.json", "r", encoding="utf-8-sig") as f:
                raw = f.read().strip()
                vendasdb = json.loads(raw) if raw else {}
        except (FileNotFoundError, json.JSONDecodeError):
            vendasdb = {}

        vendasdb["bancosbloqueados"] = inter.values if inter.values else []

        with open("Database/Vendas/bancosbloqueados.json", "w", encoding="utf-8-sig") as f:
            json.dump(vendasdb, f, indent=4, ensure_ascii=False)

class DefiniçõesCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
    
    @commands.Cog.listener("on_button_click")
    async def ConfigurarButtonListener(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id
        
        # Lógica para voltar ao painel de configurações
        if custom_id == "GerenciarPainelConfigurar":
            components = ObterComponentsPainelInicial()
            await inter.response.edit_message(content="O que precisa configurar?", embed=None, components=components)
        
        # Lógica para entrar nos sub-painéis de configuração
        elif custom_id.startswith("PainelConfigurar_"):
            tipo = custom_id.replace("PainelConfigurar_", "")
            if tipo == "AntiFake":
                return await inter.response.send_modal(AlterarAntiFakeModal())

            await inter.response.defer() # Responde que está "pensando..." para não dar timeout
            
            embed, components = None, []
            if tipo == "Canais":
                embed, components = Canais.ObterMensagemCanais(inter)
            elif tipo == "Cargos":
                embed, components = Cargos.ObterMensagemCargos(inter)
            elif tipo == "FormasPagamento":
                embed, components = Pagamentos.ObterPainelFormasPagamento(inter)
            
            # Edita a resposta "pensando" com o conteúdo final
            await _edit_inter_message(inter, content=None, embed=embed, components=components)

        # Lógica para remover um canal
        elif custom_id.startswith("RemoverCanal_"):
            canal = custom_id.replace("RemoverCanal_", "")
            
            await removerCanal(canal)
            embed, components = Canais.ObterMensagemCanais(inter)
            await inter.response.edit_message(content=None, embed=embed, components=components)
            
            if canal == "verificados":
                # Gerencia webhook
                success_webhook, message_webhook = await gerenciar_webhook_canal_verificados(self.bot, None, inter.guild.id)
                
                # Notifica API
                success_api, message_api = await notificar_api_canal_verificados(self.bot, None, inter.guild.id, None)
                
                if not success_api:
                    await inter.followup.send(f"{negativo} Canal removido, mas API não atualizada: `{message_api}`", ephemeral=True)
                else:
                    await inter.followup.send(f"{positivo} Canal removido, webhook e API sincronizadas.", ephemeral=True, delete_after=5)
        
        # Lógica para criar um canal
        elif custom_id.startswith("CriarCanal_"):
            canal_type = custom_id.replace("CriarCanal_", "")
            novo_canal = await inter.guild.create_text_channel(name=canal_type.lower(), overwrites={inter.guild.default_role: disnake.PermissionOverwrite(view_channel=False)})
            await novo_canal.send(f"||{inter.user.mention}|| `First! ;)`")
            
            canais = ObterCanais()
            canais[canal_type] = novo_canal.id
            salvarCanaisDatabase(canais)
            
            embed, components = Canais.ObterMensagemCanais(inter)
            await inter.response.edit_message(content=None, embed=embed, components=components)

            if canal_type == "verificados":
                # Gerencia webhook
                success_webhook, message_webhook = await gerenciar_webhook_canal_verificados(self.bot, str(novo_canal.id), inter.guild.id)
                
                # Obtém URL da webhook criada
                logs_cog = self.bot.get_cog("LogsVerificacao")
                webhook_url = await logs_cog.obter_webhook_url(novo_canal.id) if logs_cog else None
                
                # Notifica API
                success_api, message_api = await notificar_api_canal_verificados(self.bot, str(novo_canal.id), inter.guild.id, webhook_url)
                
                if not success_api:
                    await inter.followup.send(f"{negativo} Canal criado, mas API não atualizada: `{message_api}`", ephemeral=True)
                else:
                    await inter.followup.send(f"{positivo} Canal criado, webhook e API sincronizadas.", ephemeral=True, delete_after=5)
        
        # Lógica para remover cargo
        elif custom_id.startswith("RemoverCargo_"):
            cargo = custom_id.replace("RemoverCargo_", "")
            await removerCargo(cargo)
            embed, components = Cargos.ObterMensagemCargos(inter)
            await inter.response.edit_message(content=None, embed=embed, components=components)

        # Lógica para criar cargo
        elif custom_id.startswith("CriarCargo_"):
            cargo_type = custom_id.replace("CriarCargo_", "")
            cargo_map = {"administrador": ("Administrador", 0x010101), "suporte": ("Suporte", 0x00FFFF), "cliente": ("Cliente", 0xFFFF00), "membro": ("Membro", 0x00FF00), "verificado": ("Verificado", 0x006400)}
            if cargo_type in cargo_map:
                nome, cor = cargo_map[cargo_type]
                novo_cargo = await inter.guild.create_role(reason=f"Configuração automática de cargo: {nome}", name=nome, hoist=True, colour=disnake.Colour(cor))
                cargos = ObterCargos()
                cargos[cargo_type] = novo_cargo.id
                salvarCargosDatabase(cargos)
            embed, components = Cargos.ObterMensagemCargos(inter)
            await inter.response.edit_message(content=None, embed=embed, components=components)

        # Outras lógicas de botões
        elif custom_id == "VerDocumentacaoFormasPagamento":
            await inter.response.defer(ephemeral=True, with_message=True)
            mensagem = """
# Documentação | Formas de Pagamento
Esta documentação fornece uma visão geral das formas de pagamento que o bot pode utilizar. Cada forma de pagamento possui uma configuração independente, e a ordem de prioridade será seguida da seguinte maneira:
## Ordem de Prioridade:
1. **Mercado Pago**
2. **Efi**
3. **Nubank (IMAP)**
4. **Semi Auto**
            """
            await inter.followup.send(content=mensagem)

        elif custom_id == "GerenciarPainelBancosBloqueados":
            await inter.response.defer()
            embed, components = BloquearBancos.ObterPainelBloquearBancos(inter)
            await _edit_inter_message(inter, content="", embed=embed, components=components)

    @commands.Cog.listener("on_dropdown")
    async def ConfigurarDropdownListener(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id
        
        # Lógica para menus dropdown de canais
        if custom_id == "ConfigurarDropdown_Canais":
            await Canais.GerenciarCanal(inter, inter.values[0])
            
        elif custom_id.startswith("AlterarCanal_"):
            canal_selecionado = custom_id.replace("AlterarCanal_", "")
            novo_canal_id = inter.values[0]
            
            canais = ObterCanais()
            canais[canal_selecionado] = novo_canal_id
            salvarCanaisDatabase(canais)
            
            embed, components = Canais.ObterMensagemCanais(inter)
            await inter.response.edit_message(content=None, embed=embed, components=components)
            
            if canal_selecionado == "verificados":
                # Gerencia webhook
                success_webhook, message_webhook = await gerenciar_webhook_canal_verificados(self.bot, novo_canal_id, inter.guild.id)
                
                # Obtém URL da webhook criada
                logs_cog = self.bot.get_cog("LogsVerificacao")
                webhook_url = await logs_cog.obter_webhook_url(novo_canal_id) if logs_cog else None
                
                # Notifica API
                success_api, message_api = await notificar_api_canal_verificados(self.bot, novo_canal_id, inter.guild.id, webhook_url)
                
                if not success_api:
                    await inter.followup.send(f"{negativo} Canal salvo, mas API não atualizada: `{message_api}`", ephemeral=True)
                else:
                    await inter.followup.send(f"{positivo} Canal salvo, webhook e API sincronizadas.", ephemeral=True, delete_after=5)
        
        # Lógica para menus dropdown de cargos
        elif custom_id == "ConfigurarDropdown_Cargos":
            await Cargos.GerenciarCargo(inter, inter.values[0])
            
        elif custom_id.startswith("AlterarCargo_"):
            cargo_selecionado = custom_id.replace("AlterarCargo_", "")
            cargos = ObterCargos()
            cargos[cargo_selecionado] = inter.values[0]
            salvarCargosDatabase(cargos)
            embed, components = Cargos.ObterMensagemCargos(inter)
            await inter.response.edit_message(content=None, embed=embed, components=components)
            
        # Lógica para o menu de bancos bloqueados
        elif custom_id == "select_bancos_bloqueados":
            await inter.response.defer()
            BloquearBancos.registrar_remover_bancos(inter)
            embed, components = BloquearBancos.ObterPainelBloquearBancos(inter)
            await _edit_inter_message(inter, content="", embed=embed, components=components)

def setup(bot: commands.Bot):
    bot.add_cog(DefiniçõesCommand(bot))