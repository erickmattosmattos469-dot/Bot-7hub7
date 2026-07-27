import disnake
from disnake.ext import commands
import json
import os
import asyncio
from Functions.CarregarEmojis import *
from Functions.CarregarEmojis import safe_emoji

from . import ExpansionExtension as extensao_tools
from . import SalersMembers as salers_ext

CAMINHO_CONFIG = os.path.join("Database", "Vendas", "configuracao.json")

def obter_config():
    os.makedirs(os.path.dirname(CAMINHO_CONFIG), exist_ok=True)
    config_padrao = {
        "extensoes": {
            "like_ff": {
                "instalado": False,
                "idCargo": None,
                "mensagem_enviada": {
                    "channel_id": None,
                    "message_id": None
                },
                "config_msg": {
                    "content": None,
                    "embed": {
                        "title": "Enviar Likes Free Fire",
                        "description": "Clique no botão abaixo para enviar seus like!",
                        "image_url": None,
                        "thumbnail_url": None
                    },
                    "button": {
                        "label": "Enviar Likes",
                        "emoji": "🔥",
                        "style": "green"
                    }
                }
            },
            "tools": {
                "instalado": False
            },
            "salers_members": {
                "instalado": False
            }
        }
    }
    if not os.path.exists(CAMINHO_CONFIG):
        with open(CAMINHO_CONFIG, "w", encoding="utf-8") as f:
            json.dump(config_padrao, f, indent=4)
        return config_padrao
    else:
        try:
            with open(CAMINHO_CONFIG, "r+", encoding="utf-8-sig") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError):
            with open(CAMINHO_CONFIG, "w", encoding="utf-8") as f:
                json.dump(config_padrao, f, indent=4)
            return config_padrao

        with open(CAMINHO_CONFIG, "r+", encoding="utf-8") as f:
            if "tools" not in data.get("extensoes", {}):
                data.setdefault("extensoes", {})["tools"] = config_padrao["extensoes"]["tools"]
            if "salers_members" not in data.get("extensoes", {}):
                 data.setdefault("extensoes", {})["salers_members"] = config_padrao["extensoes"]["salers_members"]
            f.seek(0)
            json.dump(data, f, indent=4)
            f.truncate()
            return data

def salvar_config(data):
    with open(CAMINHO_CONFIG, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
        
class ModalConfigContent(disnake.ui.Modal):
    def __init__(self, config):
        self.config = config
        content_atual = config['extensoes']['like_ff']['config_msg'].get('content', '')
        components = [
            disnake.ui.TextInput(
                label="Conteúdo da Mensagem",
                custom_id="content",
                style=disnake.TextInputStyle.paragraph,
                placeholder="Digite a mensagem que será enviada acima da embed.",
                value=content_atual or ""
            )
        ]
        super().__init__(title="Configurar Conteúdo de Texto", components=components)

    async def callback(self, inter: disnake.ModalInteraction):
        self.config['extensoes']['like_ff']['config_msg']['content'] = inter.text_values["content"]
        salvar_config(self.config)
        embed, components = obter_painel_configurar_mensagem(inter)
        await inter.response.edit_message(embed=embed, components=components)
        await inter.followup.send(f"{positivo} Conteúdo da mensagem salvo!", ephemeral=True)

class ModalConfigEmbed(disnake.ui.Modal):
    def __init__(self, config):
        self.config = config
        embed_config = config['extensoes']['like_ff']['config_msg']['embed']
        components = [
            disnake.ui.TextInput(label="Título", custom_id="title", value=embed_config.get('title', '')),
            disnake.ui.TextInput(label="Descrição", custom_id="description", value=embed_config.get('description', ''), style=disnake.TextInputStyle.paragraph),
            disnake.ui.TextInput(label="URL da Thumbnail", custom_id="thumb_url", value=embed_config.get('thumbnail_url', ''), required=False),
            disnake.ui.TextInput(label="URL do Banner (Imagem)", custom_id="image_url", value=embed_config.get('image_url', ''), required=False),
        ]
        super().__init__(title="Configurar Embed", components=components)

    async def callback(self, inter: disnake.ModalInteraction):
        embed_config = self.config['extensoes']['like_ff']['config_msg']['embed']
        embed_config['title'] = inter.text_values["title"]
        embed_config['description'] = inter.text_values["description"]
        embed_config['thumbnail_url'] = inter.text_values["thumb_url"]
        embed_config['image_url'] = inter.text_values["image_url"]
        salvar_config(self.config)
        embed, components = obter_painel_configurar_mensagem(inter)
        await inter.response.edit_message(embed=embed, components=components)
        await inter.followup.send(f"{positivo} Configurações da embed salvas!", ephemeral=True)

class ModalConfigBotao(disnake.ui.Modal):
    def __init__(self, config):
        self.config = config
        btn_config = config['extensoes']['like_ff']['config_msg']['button']
        components = [
            disnake.ui.TextInput(label="Texto do Botão (Label)", custom_id="label", value=btn_config.get('label', '')),
            disnake.ui.TextInput(label="Emoji do Botão", custom_id="emoji", value=btn_config.get('emoji', ''), required=False),
        ]
        super().__init__(title="Configurar Botão", components=components)

    async def callback(self, inter: disnake.ModalInteraction):
        btn_config = self.config['extensoes']['like_ff']['config_msg']['button']
        btn_config['label'] = inter.text_values["label"]
        btn_config['emoji'] = inter.text_values["emoji"]
        salvar_config(self.config)
        
        view = disnake.ui.View()
        style_select = disnake.ui.StringSelect(
            custom_id="SelectColorBotao_like_ff",
            placeholder="Escolha a cor do botão",
            options=[
                disnake.SelectOption(label="Verde", value="green"),
                disnake.SelectOption(label="Vermelho", value="red"),
                disnake.SelectOption(label="Azul", value="blurple"),
                disnake.SelectOption(label="Cinza", value="grey"),
            ]
        )
        view.add_item(style_select)
        await inter.response.send_message("Agora, selecione a cor do botão:", view=view, ephemeral=True)
        await inter.followup.send(f"{positivo} Label e emoji salvos!", ephemeral=True)

def gerar_preview(config_extensao):
    msg_config = config_extensao['config_msg']
    content = msg_config.get('content')
    embed_data = msg_config.get('embed')
    button_data = msg_config.get('button')
    
    embed = None
    if embed_data and (embed_data.get('title') or embed_data.get('description')):
        embed = disnake.Embed.from_dict(embed_data)

    components = []
    if button_data and button_data.get('label'):
        style_map = {
            "green": disnake.ButtonStyle.success, "red": disnake.ButtonStyle.danger,
            "blurple": disnake.ButtonStyle.primary, "grey": disnake.ButtonStyle.secondary,
        }
        btn_style = style_map.get(button_data.get('style', 'grey'), disnake.ButtonStyle.secondary)
        button = disnake.ui.Button(label=button_data['label'], emoji=button_data.get('emoji'), style=btn_style, custom_id="likefreefiresend", disabled=True)
        components.append(button)

    return content, embed, components

def obter_painel_principal(inter: disnake.MessageInteraction):
    components = [
        [disnake.ui.Button(label="Acessar Loja",emoji=carrinho, style=disnake.ButtonStyle.green, custom_id="AbrirLojaExtensoes")],
        [disnake.ui.Button(label="Voltar",emoji=voltar, custom_id="GerenciarPainelVendas")] 
    ]
    return None, components

def obter_painel_loja(inter: disnake.MessageInteraction):
    select_menu = disnake.ui.StringSelect(
        custom_id="SelecionarExtensaoLoja",
        placeholder="Clique para escolher uma extensão",
        options=[
            disnake.SelectOption(label="Módulos extra", description="Diversos Módulos para seu servidor.", value="extensao_tools"),
            disnake.SelectOption(label="Venda de Membros", description="Sistema de venda de membros OAuth2.", value="extensao_salers")
        ]
    )
    components = [[select_menu], [disnake.ui.Button(label="Voltar",emoji=voltar, custom_id="VoltarPainelExtensoes")]]
    return None, components

def obter_painel_instalar_like_ff(inter: disnake.MessageInteraction):
    embed = disnake.Embed(title=f"Extensão Free Fire", color=0xFF8C00,
        description=f"# Extensão Oficial\n- Use essa extensão para envio de likes para free fire, de forma grátis e rápida\n\n> **Máximo de 100 likes diariamente e com cooldawn de 24 horas, não é possível modificar isso.**")
    embed.set_image(url="https://i.postimg.cc/3RmnHNyK/images-69.jpg")
    components = [
        disnake.ui.ActionRow(
            disnake.ui.Button(label="Instalar",emoji=check, style=disnake.ButtonStyle.success, custom_id="InstalarExtensao_like_ff"),
            disnake.ui.Button(label="Apresentação", style=disnake.ButtonStyle.link, url="https://google.com")
        ),
        disnake.ui.ActionRow(disnake.ui.Button(label="Voltar para loja",emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="VoltarParaLoja"))
    ]
    return embed, components

def obter_painel_gerenciar_like_ff(inter: disnake.MessageInteraction):
    config = obter_config()
    ext_config = config['extensoes']['like_ff']
    status_cargo = f"<@&{ext_config['idCargo']}>" if ext_config.get('idCargo') else "Nenhum cargo definido"
    embed = disnake.Embed(title="Like Free Fire", color=disnake.Color.green(),
        description="# GERENCIAMENTO EXTENSÃO\n- Utilize os botões abaixo para configurar a extensão para ficar de acordo com seu servidor\n\n> Extensão em fase de testes, então caso ache algum erro, entre em contato com a equipe **[Anti Ethical](https://discord.gg/amopeitos)**")
    embed.add_field(name="Cargo obrigadorio", value=status_cargo, inline=False)
    embed.add_field(name="Status", value="Instalada", inline=True)
    row1 = disnake.ui.ActionRow(
        disnake.ui.Button(label="Configurar Mensagem",emoji=editar, style=disnake.ButtonStyle.primary, custom_id="ConfigurarMensagem_like_ff"),
        disnake.ui.Button(label="Configurar Cargo",emoji=cargo, style=disnake.ButtonStyle.primary, custom_id="ConfigurarCargo_like_ff"))
    row2 = disnake.ui.ActionRow(disnake.ui.Button(label="Enviar Painel",emoji=arrow, style=disnake.ButtonStyle.success, custom_id="EnviarPainel_like_ff"))
    if ext_config.get("mensagem_enviada", {}).get("message_id"):
        row2.append_item(disnake.ui.Button(label="Sincronizar",emoji=reload, style=disnake.ButtonStyle.secondary, custom_id="Sincronizar_like_ff"))
    row3 = disnake.ui.ActionRow(
        disnake.ui.Button(label="Excluir extensão",emoji=apagar, style=disnake.ButtonStyle.danger, custom_id="ExcluirExtensao_like_ff"),
        disnake.ui.Button(label="Voltar para loja",emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="VoltarParaLoja"))
    return embed, [row1, row2, row3]

def obter_painel_configurar_mensagem(inter: disnake.MessageInteraction):
    config = obter_config()
    msg_config = config['extensoes']['like_ff']['config_msg']
    embed = disnake.Embed(title="📝 Configuração da Mensagem de Verificação", description="Configure todos os aspectos da mensagem que será enviada para os usuários.", color=disnake.Color.yellow())
#    embed.add_field(name="Conteúdo de Texto", value=f"```{msg_config.get('content') or 'Não definido'}```", inline=False)
#    embed.add_field(name="Embed", value="✅ Configurada" if msg_config.get('embed', {}).get('title') else "❌ Não configurada", inline=True)
#    embed.add_field(name="Botão", value=f"✅ {msg_config.get('button',{}).get('label')}", inline=True)
    content_rem_disabled = not msg_config.get('content')
    embed_rem_disabled = not msg_config.get('embed', {}).get('title')
    row1 = [ disnake.ui.Button(emoji=mensagem, label="Definir Content", custom_id="ConfigContent_like_ff"), disnake.ui.Button(emoji=apagar, custom_id="RemContent_like_ff", disabled=content_rem_disabled, style=disnake.ButtonStyle.danger)]
    row2 = [ disnake.ui.Button(emoji=embedE, label="Definir Embed", custom_id="ConfigEmbed_like_ff"), disnake.ui.Button(emoji=apagar, custom_id="RemEmbed_like_ff", disabled=embed_rem_disabled, style=disnake.ButtonStyle.danger)]
    row3 = [ disnake.ui.Button(emoji=editar, label="Definir Botão", custom_id="ConfigBotao_like_ff"), disnake.ui.Button(emoji=preview, label="Preview", custom_id="Preview_like_ff", style=disnake.ButtonStyle.secondary), disnake.ui.Button(emoji=voltar, label="Voltar", custom_id="VoltarGerenciar_like_ff", style=disnake.ButtonStyle.grey)]
    return None, [row1, row2, row3]

class ExtensoesCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener("on_button_click")
    async def extensoes_button_listener(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id
        config = obter_config()

        # Extensão Like FF desativada/removida
        if isinstance(custom_id, str) and "like_ff" in custom_id:
            try:
                if not inter.response.is_done():
                    return await inter.response.send_message(f"{negativo} Esta extensão foi desativada.", ephemeral=True)
            except Exception:
                pass
            try:
                return await inter.followup.send(f"{negativo} Esta extensão foi desativada.", ephemeral=True)
            except Exception:
                return
        if custom_id == "AbrirLojaExtensoes":
            try:
                if not inter.response.is_done():
                    await inter.response.defer()
                _, components = obter_painel_loja(inter)
                await inter.edit_original_message(content=None, embeds=[], components=components)
            except Exception as e:
                print(f"[Erro] AbrirLojaExtensoes: {e}")
                try:
                    await inter.followup.send(f"{negativo} Erro ao abrir loja. Tente novamente.", ephemeral=True)
                except:
                    pass
        elif custom_id == "VoltarPainelExtensoes":
            try:
                if not inter.response.is_done():
                    await inter.response.defer()
                from ..Painel import ObterPainelInicialBotoes
                content, components, _ = ObterPainelInicialBotoes(inter.guild)
                await inter.edit_original_message(content=content, embed=None, components=components)
            except Exception as e:
                print(f"[Erro] VoltarPainelExtensoes: {e}")
        elif custom_id == "VoltarParaLoja":
            try:
                if not inter.response.is_done():
                    await inter.response.defer()
                _, components = obter_painel_loja(inter)
                await inter.edit_original_message(content=None, embeds=[], components=components)
            except Exception as e:
                print(f"[Erro] VoltarParaLoja: {e}")
        elif custom_id == "VoltarGerenciar_like_ff":
            embed, components = obter_painel_gerenciar_like_ff(inter)
            await inter.response.edit_message(embed=embed, components=components)
        elif custom_id == "InstalarExtensao_like_ff":
            await inter.response.edit_message(content=f"{carregarAnimado} Instalando Extensão...", embed=None, components=None)
            await asyncio.sleep(5)
            config["extensoes"]["like_ff"]["instalado"] = True
            salvar_config(config)
            embed, components = obter_painel_gerenciar_like_ff(inter)
            await inter.edit_original_message(content=None, embed=embed, components=components)
        elif custom_id == "ExcluirExtensao_like_ff":
            config["extensoes"]["like_ff"]["instalado"] = False
            salvar_config(config)
            embed, components = obter_painel_instalar_like_ff(inter)
            await inter.response.edit_message(embed=embed, components=components)
        elif custom_id == "ConfigurarMensagem_like_ff":
            embed, components = obter_painel_configurar_mensagem(inter)
            await inter.response.edit_message(embed=None, components=components)
        elif custom_id == "ConfigurarCargo_like_ff":
            view = disnake.ui.View()
            view.add_item(disnake.ui.RoleSelect(custom_id="SelectRole_like_ff", placeholder="Clique para escolher um cargo"))
            view.add_item(disnake.ui.Button(label="Voltar", style=disnake.ButtonStyle.red, custom_id="VoltarGerenciar_like_ff"))
            await inter.response.edit_message(embed=None, view=view)
        elif custom_id == "ConfigContent_like_ff":
            await inter.response.send_modal(ModalConfigContent(config))
        elif custom_id == "RemContent_like_ff":
            config['extensoes']['like_ff']['config_msg']['content'] = None
            salvar_config(config)
            embed, components = obter_painel_configurar_mensagem(inter)
            await inter.response.edit_message(embed=embed, components=components)
        elif custom_id == "ConfigEmbed_like_ff":
            await inter.response.send_modal(ModalConfigEmbed(config))
        elif custom_id == "RemEmbed_like_ff":
            config['extensoes']['like_ff']['config_msg']['embed'] = {}
            salvar_config(config)
            embed, components = obter_painel_configurar_mensagem(inter)
            await inter.response.edit_message(embed=embed, components=components)
        elif custom_id == "ConfigBotao_like_ff":
            await inter.response.send_modal(ModalConfigBotao(config))
        elif custom_id == "Preview_like_ff":
            content, embed, components_preview = gerar_preview(config['extensoes']['like_ff'])
            if not content and not embed:
                return await inter.response.send_message(f"{negativo} Nada para pré-visualizar.", ephemeral=True)
            kwargs = {"content": content, "components": components_preview, "ephemeral": True}
            if embed is not None:
                kwargs["embed"] = embed
            await inter.response.send_message(**kwargs)
        elif custom_id == "EnviarPainel_like_ff":
            msg_config = config['extensoes']['like_ff']['config_msg']
            if not msg_config.get('content') and not msg_config.get('embed', {}).get('title'):
                return await inter.response.send_message(f"{negativo} Configure uma mensagem antes de enviar!", ephemeral=True)
            view = disnake.ui.View()
            view.add_item(disnake.ui.ChannelSelect(custom_id="SelectChannelToSend_like_ff", placeholder="Selecione o canal para envio"))
            await inter.response.send_message(content="Selecione o canal onde a mensagem será enviada:", view=view, ephemeral=True)
        elif custom_id == "Sincronizar_like_ff":
            await inter.response.defer(ephemeral=True)
            msg_ids = config['extensoes']['like_ff']['mensagem_enviada']
            if not msg_ids.get("message_id"):
                return await inter.followup.send(f"{negativo} Nenhuma mensagem para sincronizar.", ephemeral=True)
            try:
                channel = self.bot.get_channel(int(msg_ids['channel_id']))
                message = await channel.fetch_message(int(msg_ids['message_id']))
                content, embed, components_list = gerar_preview(config['extensoes']['like_ff'])
                if components_list:
                    components_list[0].disabled = False
                await message.edit(content=content, embed=embed, components=components_list)
                await inter.followup.send(f"{positivo} Mensagem sincronizada com sucesso!", ephemeral=True)
            except disnake.NotFound:
                await inter.followup.send(f"{negativo} Erro: A mensagem original não foi encontrada.", ephemeral=True)
            except Exception as e:
                await inter.followup.send(f"{negativo} Ocorreu um erro inesperado: {e}", ephemeral=True)

    @commands.Cog.listener("on_dropdown")
    async def extensoes_dropdown_listener(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id
        config = obter_config()
        try:
            if not isinstance(config, dict):
                config = {}
            if "extensoes" not in config or not isinstance(config.get("extensoes"), dict):
                config["extensoes"] = {}
            if "like_ff" not in config["extensoes"] or not isinstance(config["extensoes"].get("like_ff"), dict):
                config["extensoes"]["like_ff"] = {
                    "instalado": False,
                    "idCargo": None,
                    "mensagem_enviada": {"channel_id": None, "message_id": None},
                    "config_msg": {
                        "content": None,
                        "embed": {},
                        "button": {"label": None, "emoji": None, "style": "blurple"},
                    },
                }
                salvar_config(config)
        except Exception:
            pass
        
        if custom_id == "SelecionarExtensaoLoja":
            selecao = inter.values[0]
            if selecao == "extensao_like_ff":
                return await inter.response.send_message(f"{negativo} Esta extensão foi desativada.", ephemeral=True)

            elif selecao == "extensao_tools":
                if config["extensoes"]["tools"].get("instalado"):
                    embed, components = extensao_tools.obter_painel_gerenciar_tools()
                else:
                    embed, components = extensao_tools.obter_painel_instalar_tools()
                await inter.response.edit_message(embed=embed, components=components, content=None)
            
            elif selecao == "extensao_salers":
                if config.get("salers_members", {}).get("instalado"):
                    embed, components = salers_ext.obter_painel_gerenciar_salers()
                else:
                    embed, components = salers_ext.obter_painel_instalar_salers()
                await inter.response.edit_message(embed=embed, components=components, content=None)

        elif custom_id == "SelectColorBotao_like_ff":
            cor_selecionada = inter.values[0]
            config['extensoes']['like_ff']['config_msg']['button']['style'] = cor_selecionada
            salvar_config(config)
            await inter.response.send_message(f"{positivo} Cor do botão definida como **{cor_selecionada}**!", ephemeral=True)
            embed, components = obter_painel_configurar_mensagem(inter)
            await inter.message.edit(embed=embed, components=components)
        elif custom_id == "SelectRole_like_ff":
            role_id = inter.values[0]
            config['extensoes']['like_ff']['idCargo'] = int(role_id)
            salvar_config(config)
            embed, components = obter_painel_gerenciar_like_ff(inter)
            await inter.response.edit_message(embed=embed, components=components)
            await inter.followup.send(f"{positivo} Cargo <@&{role_id}> definido com sucesso!", ephemeral=True)
        elif custom_id == "SelectChannelToSend_like_ff":
            await inter.response.defer(ephemeral=True)
            channel_id = inter.values[0]
            channel = self.bot.get_channel(int(channel_id))
            if not channel:
                return await inter.followup.send(f"{negativo} Canal não encontrado.", ephemeral=True)

            content, embed, components_list = gerar_preview(config['extensoes']['like_ff'])
            if components_list:
                components_list[0].disabled = False
            try:
                msg_enviada = await channel.send(content=content, embed=embed, components=components_list)
                config['extensoes']['like_ff']['mensagem_enviada'] = {
                    "channel_id": msg_enviada.channel.id,
                    "message_id": msg_enviada.id
                }
                salvar_config(config)
                await inter.edit_original_response(content=f"{positivo} Painel enviado com sucesso em {channel.mention}!", view=None)
                await asyncio.sleep(3)
                await inter.delete_original_response()
            except Exception as e:
                await inter.edit_original_response(content=f"{negativo} Falha ao enviar a mensagem: {e}", view=None)

def setup(bot: commands.Bot):
    bot.add_cog(ExtensoesCommand(bot))