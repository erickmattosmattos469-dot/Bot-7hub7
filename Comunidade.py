# Nome do Arquivo: Comunidade.py
import disnake
from disnake.ext import commands
import json
import os
import uuid
import io
from datetime import *

# Assumimos que estes imports e suas respectivas funções existem no seu projeto.
from Functions.CarregarEmojis import *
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

os.makedirs("Database/Comunidade", exist_ok=True)

CORES_TEMAS = {
    "preto": 0x000000, "azul": 0x0066FF, "vermelho": 0xFF0000, "verde": 0x00FF00,
    "amarelo": 0xFFFF00, "roxo": 0x9900FF, "laranja": 0xFF6600, "branco": 0xFFFFFF
}

def carregar_json(caminho, default=None):
    if default is None: default = {}
    try:
        with open(caminho, "r", encoding='utf-8') as f: 
            data = json.load(f)
            if isinstance(data, dict):
                return data
            else:
                print(f"Aviso: {caminho} continha dados inválidos (não era um dicionário). Usando valor padrão.")
                return default
    except (FileNotFoundError, json.JSONDecodeError):
        salvar_json(caminho, default)
        return default

def salvar_json(caminho, data):
    with open(caminho, "w", encoding='utf-8') as f: json.dump(data, f, indent=4)

class ComunidadeCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener("on_button_click")
    async def ComunidadeListener(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id

        # Lista de IDs e Prefixos que pertencem a este plugin
        ids_comunidade = (
            "GerenciarPainelComunidade", "comunidade_", "tempcall_", 
            "form_", "add_pergunta_", "remove_pergunta_", "remover_pergunta_", 
            "enviar_form_", "edit_content_", "clear_content_", "edit_embed_", 
            "reset_embed_", "edit_button_", "keys_"
        )

        # Se o botão não for deste plugin, ignoramos completamente
        if not custom_id.startswith(ids_comunidade):
            return

        # Agora que sabemos que o botão é nosso, verificamos permissão
        if not verificar_permissao(inter.author.id):
            if custom_id == "keys_save_dm": 
                pass
            else: 
                return await inter.response.send_message(f"{negativo} Faltam permissões para executar essa ação.", ephemeral=True)

        #region Navegação Principal e Sub-paineis
        if custom_id == "GerenciarPainelComunidade":
            embed = disnake.Embed(title="Painel de Comunidade", description="Gerencie todas as funcionalidades do sistema de comunidade no seu bot nos botões abaixo:", color=0x00ff00)
            components = [
                [
                    disnake.ui.Button(label="Formulário", emoji=termos, custom_id="comunidade_formulario"),
                    disnake.ui.Button(label="Temp Call", emoji=mensagem, custom_id="comunidade_tempcall")
                ],
                [
                    disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="PainelInicial")
                ]
            ]
            await inter.response.edit_message(embed=embed, components=components, content=None, attachments=[])
        elif custom_id == "comunidade_tempcall": await self.mostrar_painel_tempcall(inter)
        elif custom_id == "comunidade_formulario": await self.mostrar_painel_selecao_formulario(inter)
        #endregion

        #region Handlers Temp Call
        elif custom_id == "tempcall_canal_voz":
            await inter.response.edit_message(components=[
                disnake.ui.ChannelSelect(custom_id="tempcall_select_canal_voz", placeholder="Selecione o canal 'Junte-se para criar'", channel_types=[disnake.ChannelType.voice]),
                disnake.ui.Button(label="Cancelar", style=disnake.ButtonStyle.grey, custom_id="comunidade_tempcall")])
        elif custom_id == "tempcall_categoria":
            await inter.response.edit_message(components=[
                disnake.ui.ChannelSelect(custom_id="tempcall_select_categoria", placeholder="Selecione a categoria para criar as calls", channel_types=[disnake.ChannelType.category]),
                disnake.ui.Button(label="Cancelar", style=disnake.ButtonStyle.grey, custom_id="comunidade_tempcall")])
        elif custom_id == "tempcall_cargo":
            await inter.response.edit_message(components=[
                disnake.ui.RoleSelect(custom_id="tempcall_select_cargo", placeholder="Selecione o cargo de bypass/permissão"),
                disnake.ui.Button(label="Cancelar", style=disnake.ButtonStyle.grey, custom_id="comunidade_tempcall")])
        elif custom_id == "tempcall_toggle":
            config = carregar_json("Database/Comunidade/calltemp.json")
            config["ativo"] = not config.get("ativo", False)
            salvar_json("Database/Comunidade/calltemp.json", config)
            await self.mostrar_painel_tempcall(inter)
        #endregion

        #region Handlers do Sistema de Formulário
        elif custom_id.startswith("form_"):
            parts = custom_id.split('_')
            action = parts[1]
            form_id = parts[2] if len(parts) > 2 else None
            if action == "modal" and parts[2] == "criar": await self.criar_formulario(inter, "modal")
            elif action == "topico" and parts[2] == "criar": await self.criar_formulario(inter, "topico")
            elif action == "delete" and len(parts) >= 4 and parts[2] == "confirm":
                form_id_to_delete = parts[3]
                formularios = carregar_json("Database/Comunidade/formularios.json")
                if form_id_to_delete in formularios:
                    del formularios[form_id_to_delete]
                    salvar_json("Database/Comunidade/formularios.json", formularios)
                await self.mostrar_painel_selecao_formulario(inter, edit=True)
            elif form_id:
                if action == "show": await self.mostrar_painel_formulario(inter, form_id)
                elif action == "aparencia": await self.mostrar_edicao_aparencia(inter, form_id, edit=True)
                elif action == "perguntas": await self.mostrar_edicao_perguntas(inter, form_id, edit=True)
                elif action == "cargo": await self.mostrar_edicao_cargo(inter, form_id)
                elif action == "delete":
                    components = [[disnake.ui.Button(label="Confirmar Exclusão", style=disnake.ButtonStyle.danger, custom_id=f"form_delete_confirm_{form_id}"), disnake.ui.Button(label="Cancelar", style=disnake.ButtonStyle.secondary, custom_id=f"form_show_{form_id}")]]
                    await inter.response.edit_message(content="**Você tem certeza que deseja apagar este formulário? Esta ação é irreversível.**", embed=None, components=components)
        elif custom_id.startswith("add_pergunta_"):
            form_id = custom_id.split('_')[2]
            modal = disnake.ui.Modal(title="Adicionar Nova Pergunta", custom_id=f"modal_form_pergunta_{form_id}", components=[disnake.ui.TextInput(label="Texto da Pergunta", placeholder="Ex: Qual o seu nome e idade?", custom_id="pergunta", style=disnake.TextInputStyle.long, max_length=256, required=True)])
            await inter.response.send_modal(modal)
        elif custom_id.startswith("remove_pergunta_"):
            form_id = custom_id.split('_')[2]
            formularios = carregar_json("Database/Comunidade/formularios.json")
            perguntas = formularios.get(form_id, {}).get("perguntas", [])
            if not perguntas: return await inter.response.send_message("❌ Não há perguntas para remover.", ephemeral=True)
            options = [disnake.SelectOption(label=f"{i+1}. {p[:80]}", value=str(i)) for i, p in enumerate(perguntas)]
            select = disnake.ui.Select(placeholder="Selecione a pergunta para remover...", custom_id=f"remover_pergunta_dropdown_{form_id}", options=options)
            await inter.response.send_message("Selecione uma pergunta para remover.", components=[select], ephemeral=True)
        elif custom_id.startswith("enviar_form_"):
            form_id = custom_id.split('_')[2]
            channel_select = disnake.ui.ChannelSelect(custom_id=f"send_form_channel_select_{form_id}", channel_types=[disnake.ChannelType.text], placeholder="Selecione o canal para enviar")
            await inter.response.send_message("Onde você gostaria de enviar este formulário?", components=[channel_select], ephemeral=True)
        elif custom_id.startswith("edit_content_"):
            form_id = custom_id.split('_')[-1]
            formularios = carregar_json("Database/Comunidade/formularios.json")
            content = formularios.get(form_id, {}).get("content", "")
            await inter.response.send_modal(title="Editar Conteúdo da Mensagem", custom_id=f"modal_edit_content_{form_id}", components=[disnake.ui.TextInput(label="Conteúdo (texto acima do embed)", custom_id="content", style=disnake.TextInputStyle.paragraph, placeholder="Deixe em branco para nenhum.", value=content, max_length=2000, required=False)])
        elif custom_id.startswith("clear_content_"):
            form_id = custom_id.split('_')[-1]
            formularios = carregar_json("Database/Comunidade/formularios.json")
            if form_id in formularios:
                formularios[form_id]["content"] = None
                salvar_json("Database/Comunidade/formularios.json", formularios)
                await self.mostrar_edicao_aparencia(inter, form_id, edit=True)
        elif custom_id.startswith("edit_embed_"):
            form_id = custom_id.split('_')[-1]
            formularios = carregar_json("Database/Comunidade/formularios.json")
            embed_data = formularios.get(form_id, {}).get("embed", {})
            cor_hex = hex(embed_data.get("color", 0x3498db)).replace("0x", "#")
            await inter.response.send_modal(title="Editar Embed", custom_id=f"modal_edit_embed_{form_id}", components=[disnake.ui.TextInput(label="Título", custom_id="title", value=embed_data.get("title", ""), max_length=256, required=True), disnake.ui.TextInput(label="Descrição", custom_id="description", value=embed_data.get("description", ""), style=disnake.TextInputStyle.paragraph, max_length=4000, required=False), disnake.ui.TextInput(label="Cor (Hex ex: #3498db)", custom_id="color", value=cor_hex, max_length=7, required=True),])
        elif custom_id.startswith("reset_embed_"):
            form_id = custom_id.split('_')[-1]
            formularios = carregar_json("Database/Comunidade/formularios.json")
            if form_id in formularios:
                form_data = formularios[form_id]
                form_data["embed"] = {"title": form_data.get("nome", "Formulário"),"description": "Clique no botão abaixo para responder ao formulário.","color": 0x3498db}
                salvar_json("Database/Comunidade/formularios.json", formularios)
                await self.mostrar_edicao_aparencia(inter, form_id, edit=True)
        elif custom_id.startswith("edit_button_"):
            form_id = custom_id.split('_')[-1]
            formularios = carregar_json("Database/Comunidade/formularios.json")
            botao_data = formularios.get(form_id, {}).get("botao", {})
            await inter.response.send_modal(title="Editar Botão do Formulário", custom_id=f"modal_edit_button_{form_id}", components=[disnake.ui.TextInput(label="Texto do Botão (Label)", custom_id="label", value=botao_data.get("label", "Responder"), max_length=80, required=True), disnake.ui.TextInput(label="Emoji do Botão", custom_id="emoji", value=botao_data.get("emoji", ""), max_length=50, required=False), disnake.ui.TextInput(label="Cor (success, danger, primary, secondary)", custom_id="style", value=botao_data.get("style", "success"), max_length=10, required=True),])
        #endregion

        #region Handlers do Sistema de Keys (Novo Sistema)
        elif custom_id.startswith(("gerenciar_keys", "keys_", "key_")):
            # Delegar para o novo sistema de keys
            from Commands.Admin.Plugins.KeysSystem import KeysSystemCommand
            keys_cog = self.bot.get_cog("KeysSystemCommand")
            if keys_cog:
                await keys_cog.KeysListener(inter)
        #endregion

    @commands.Cog.listener("on_dropdown")
    async def ComunidadeDropdownListener(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id
        values = inter.values

        # Lista de IDs e Prefixos que pertencem a este plugin
        ids_comunidade = (
            "GerenciarPainelComunidade", "gerenciar_formulario", "comunidade_", 
            "tempcall_", "form_", "add_pergunta_", "remove_pergunta_", "remover_pergunta_", 
            "enviar_form_", "edit_content_", "clear_content_", "edit_embed_", "reset_embed_", 
            "edit_button_", "selecionar_cargo_form_role_", "send_form_channel_select_"
        )

        if not custom_id.startswith(ids_comunidade):
            return

        if not verificar_permissao(inter.author.id): 
            return await inter.response.send_message(f"{negativo} Faltam permissões para executar essa ação.", ephemeral=True)

        #region Select Handlers Temp Call
        elif custom_id == "tempcall_select_canal_voz":
            config = carregar_json("Database/Comunidade/calltemp.json")
            config["canal_voz_id"] = int(values[0])
            salvar_json("Database/Comunidade/calltemp.json", config)
            await self.mostrar_painel_tempcall(inter)
        elif custom_id == "tempcall_select_categoria":
            config = carregar_json("Database/Comunidade/calltemp.json")
            config["categoria_id"] = int(values[0])
            salvar_json("Database/Comunidade/calltemp.json", config)
            await self.mostrar_painel_tempcall(inter)
        elif custom_id == "tempcall_select_cargo":
            config = carregar_json("Database/Comunidade/calltemp.json")
            config["cargo_id"] = int(values[0])
            salvar_json("Database/Comunidade/calltemp.json", config)
            await self.mostrar_painel_tempcall(inter)
        #endregion

        #region Select Handlers Formulário
        elif custom_id == "gerenciar_formulario": await self.mostrar_painel_formulario(inter, values[0])
        elif custom_id.startswith("selecionar_cargo_form_role_"):
            form_id = custom_id.split('_')[-1]
            cargo_id = int(values[0])
            formularios = carregar_json("Database/Comunidade/formularios.json")
            if form_id in formularios:
                formularios[form_id]["cargo_aprovado"] = cargo_id
                salvar_json("Database/Comunidade/formularios.json", formularios)
                role_obj = inter.guild.get_role(cargo_id)
                await inter.response.edit_message(content=f"{positivo} Cargo de aprovado definido para: {role_obj.mention}", view=None)
            else: await inter.response.edit_message(content=f"{negativo} Formulário não encontrado!", view=None)
        elif custom_id.startswith("remover_pergunta_dropdown_"):
            form_id = custom_id.split('_')[-1]
            pergunta_index = int(values[0])
            formularios = carregar_json("Database/Comunidade/formularios.json")
            if form_id in formularios and pergunta_index < len(formularios[form_id]["perguntas"]):
                formularios[form_id]["perguntas"].pop(pergunta_index)
                salvar_json("Database/Comunidade/formularios.json", formularios)
                await self.mostrar_edicao_perguntas(inter, form_id, edit=True)
            else: await inter.response.edit_message(f"{negativo} Erro ao remover pergunta!", view=None)
        elif custom_id.startswith("send_form_channel_select_"):
            form_id = custom_id.split('_')[-1]
            channel_id = int(values[0])
            channel = inter.guild.get_channel(channel_id)
            if not channel: return await inter.response.edit_message(f"{negativo} Canal não encontrado.", view=None)
            formularios = carregar_json("Database/Comunidade/formularios.json")
            form_data = formularios.get(form_id)
            if not form_data: return await inter.response.edit_message(f"{negativo} Dados do formulário não encontrados.", view=None)
            embed_data, botao_data = form_data.get("embed", {}), form_data.get("botao", {})
            form_embed = disnake.Embed.from_dict(embed_data) if embed_data else disnake.Embed(title="Formulário", description="Clique no botão abaixo para responder.", color=0x3498db)
            btn_custom_id = f"open_form_modal_{form_id}" if form_data.get("tipo") == "modal" else f"open_form_topic_{form_id}"
            form_button = disnake.ui.Button(label=botao_data.get("label", "Responder"), emoji=botao_data.get("emoji"), style=getattr(disnake.ButtonStyle, botao_data.get("style", "green")), custom_id=btn_custom_id)
            try:
                msg = await channel.send(content=form_data.get("content"), embed=form_embed, components=[form_button])
                formularios[form_id]["mensagem_id"], formularios[form_id]["canal_id"] = msg.id, msg.channel.id
                salvar_json("Database/Comunidade/formularios.json", formularios)
                await inter.response.edit_message(f"{positivo} Formulário enviado em {channel.mention}!", view=None)
            except disnake.Forbidden: await inter.response.edit_message(f"{negativo} Sem permissão para enviar em {channel.mention}.", view=None)
            except Exception as e: await inter.response.edit_message(f"{negativo} Erro ao enviar formulário: {str(e)}", view=None)
        #endregion

    @commands.Cog.listener("on_modal_submit")
    async def ComunidadeModalListener(self, inter: disnake.ModalInteraction):
        custom_id = inter.custom_id
        
        # Lista de IDs e Prefixos que pertencem a este plugin
        ids_comunidade = (
            "GerenciarPainelComunidade", "comunidade_", "tempcall_", 
            "form_", "add_pergunta_", "remove_pergunta_", "remover_pergunta_", 
            "enviar_form_", "edit_content_", "clear_content_", "edit_embed_", 
            "reset_embed_", "edit_button_", "modal_form_", "modal_criar_formulario_",
            "modal_edit_content_", "modal_edit_embed_", "modal_edit_button_"
        )

        if not custom_id.startswith(ids_comunidade):
            return

        if not verificar_permissao(inter.author.id): 
            return await inter.response.send_message(f"{negativo} Faltam permissões para executar essa ação.", ephemeral=True)

        #region Modal Handlers Formulário
        elif custom_id.startswith("modal_form_pergunta_"):
            form_id = custom_id.replace("modal_form_pergunta_", "")
            formularios = carregar_json("Database/Comunidade/formularios.json")
            if form_id not in formularios: return await inter.response.send_message(f"{negativo} Formulário não encontrado!", ephemeral=True)
            form_data = formularios[form_id]
            if form_data['tipo'] == 'modal' and len(form_data['perguntas']) >= 5: return await inter.response.send_message("❌ Formulários do tipo Modal só podem ter no máximo 5 perguntas.", ephemeral=True)
            pergunta = inter.text_values["pergunta"]
            form_data["perguntas"].append(pergunta)
            salvar_json("Database/Comunidade/formularios.json", formularios)
            await self.mostrar_edicao_perguntas(inter, form_id, edit=True)
        elif custom_id.startswith("modal_criar_formulario_"):
            tipo = custom_id.split('_')[-1]
            nome = inter.text_values["nome"]
            if not nome or len(nome.strip()) < 3: return await inter.response.send_message(f"{negagivo} Nome do formulário deve ter pelo menos 3 caracteres!", ephemeral=True)
            form_id = str(uuid.uuid4())
            formularios = carregar_json("Database/Comunidade/formularios.json")
            formularios[form_id] = {"nome": nome.strip(),"tipo": tipo,"perguntas": [],"cargo_aprovado": None,"embed": {"title": nome.strip(),"description": "Clique no botão abaixo para responder ao formulário.","color": 0x3498db},"botao": {"label": "Responder","emoji": "📝","style": "success"},"content": None}
            salvar_json("Database/Comunidade/formularios.json", formularios)
            await self.mostrar_painel_formulario(inter, form_id)
        elif custom_id.startswith("modal_edit_content_"):
            form_id = custom_id.replace("modal_edit_content_", "")
            formularios = carregar_json("Database/Comunidade/formularios.json")
            if form_id in formularios:
                content = inter.text_values["content"].strip()
                formularios[form_id]["content"] = content if content else None
                salvar_json("Database/Comunidade/formularios.json", formularios)
                await self.mostrar_edicao_aparencia(inter, form_id, edit=True)
        elif custom_id.startswith("modal_edit_embed_"):
            form_id = custom_id.replace("modal_edit_embed_", "")
            formularios = carregar_json("Database/Comunidade/formularios.json")
            if form_id in formularios:
                try: color_int = int(inter.text_values["color"].replace("#", "").strip(), 16)
                except ValueError: return await inter.response.send_message(f"{negativo} Cor inválida. Use um formato hexadecimal (ex: #FF0000).", ephemeral=True)
                embed_data = formularios[form_id].get("embed", {})
                embed_data["title"], embed_data["description"], embed_data["color"] = inter.text_values["title"], inter.text_values["description"], color_int
                formularios[form_id]["embed"] = embed_data
                salvar_json("Database/Comunidade/formularios.json", formularios)
                await self.mostrar_edicao_aparencia(inter, form_id, edit=True)
        elif custom_id.startswith("modal_edit_button_"):
            form_id = custom_id.replace("modal_edit_button_", "")
            formularios = carregar_json("Database/Comunidade/formularios.json")
            if form_id in formularios:
                label, emoji, style = inter.text_values["label"], inter.text_values["emoji"], inter.text_values["style"].lower().strip()
                valid_styles = ["success", "danger", "primary", "secondary"]
                if style not in valid_styles: return await inter.response.send_message(f"{negativo} Cor/Estilo inválido. Use um dos: {', '.join(valid_styles)}.", ephemeral=True)
                botao_data = formularios[form_id].get("botao", {})
                botao_data["label"], botao_data["emoji"], botao_data["style"] = label, emoji if emoji else None, style
                formularios[form_id]["botao"] = botao_data
                salvar_json("Database/Comunidade/formularios.json", formularios)
                await self.mostrar_edicao_aparencia(inter, form_id, edit=True)
        #endregion

    #region Funções de Exibição de Painel
    async def mostrar_painel_tempcall(self, inter: disnake.Interaction):
        config = carregar_json("Database/Comunidade/calltemp.json", {"categoria_id": None, "cargo_id": None, "ativo": False, "canal_voz_id": None})
        embed = disnake.Embed(title="Sistema Temp Call", description="Configure o sistema de canais de voz temporários:", color=0x9b59b6)
        categoria = inter.guild.get_channel(config.get("categoria_id"))
        role_obj = inter.guild.get_role(config.get("cargo_id"))
        canal_voz = inter.guild.get_channel(config.get("canal_voz_id"))
        embed.add_field(name="Configurações Atuais", value=f"> **Canal 'Junte-se para criar':** {canal_voz.mention if canal_voz else 'Não definido'}\n> **Categoria para Calls:** {categoria.name if categoria else 'Não definida'}\n> **Cargo Bypass:** {role_obj.mention if role_obj else 'Não definido'}\n> **Status:** {'🟢 Ativo' if config.get('ativo') else '🔴 Inativo'}", inline=False)
        components = [[disnake.ui.Button(label="Definir Canal de Voz", emoji=mensagem, custom_id="tempcall_canal_voz"), disnake.ui.Button(label="Definir Categoria", emoji=canalText, custom_id="tempcall_categoria")], [disnake.ui.Button(label="Definir Cargo", emoji=cargo, custom_id="tempcall_cargo"), disnake.ui.Button(label="Desativar" if config.get('ativo') else "Ativar", emoji=reload if config.get('ativo') else reload, style=disnake.ButtonStyle.red if config.get('ativo') else disnake.ButtonStyle.green, custom_id="tempcall_toggle")], [disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="GerenciarPainelComunidade")]]
        await inter.response.edit_message(embed=embed, components=components, content=None, attachments=[])

    #region Funções de Formulário
    async def criar_formulario(self, inter: disnake.Interaction, tipo: str):
        modal = disnake.ui.Modal(title=f"Criar Formulário ({tipo.title()})", custom_id=f"modal_criar_formulario_{tipo}", components=[disnake.ui.TextInput(label="Nome do Formulário", placeholder="Ex: Formulário de Candidatura", custom_id="nome", style=disnake.TextInputStyle.short, max_length=100, required=True)])
        await inter.response.send_modal(modal)
    async def mostrar_painel_selecao_formulario(self, inter: disnake.Interaction, edit: bool = False):
        embed = disnake.Embed(title="Sistema de Formulários", description="Gerencie formulários para sua comunidade:", color=0x3498db)
        embed.add_field(name="Opções Disponíveis", value="> Crie ou selecione um formulário abaixo para gerenciar.", inline=False)
        formularios = carregar_json("Database/Comunidade/formularios.json")
        components = []
        if formularios:
            options = [disnake.SelectOption(label=form_data.get("nome", f"Formulário {form_id[:8]}"), value=form_id, description=f"Tipo: {form_data.get('tipo', 'N/A').title()} | Perguntas: {len(form_data.get('perguntas', []))}") for form_id, form_data in list(formularios.items())]
            if options: components.append([disnake.ui.Select(placeholder="Selecione um formulário para gerenciar...", custom_id="gerenciar_formulario", options=options[:25])])
        components.append([disnake.ui.Button(label="Criar Formulário (Modal)", emoji=mensagem, custom_id="form_modal_criar"), disnake.ui.Button(label="Criar Formulário (Tópico)", emoji=diretorio, custom_id="form_topico_criar")])
        components.append([disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="GerenciarPainelComunidade")])
        await inter.response.edit_message(embed=embed, components=components, content=None, attachments=[])
    async def mostrar_painel_formulario(self, inter, form_id):
        formularios = carregar_json("Database/Comunidade/formularios.json")
        if form_id not in formularios: return await inter.response.send_message(f"{negativo} Formulário não encontrado!", ephemeral=True)
        form_data = formularios[form_id]
        cargo_obj = inter.guild.get_role(form_data.get("cargo_aprovado")) if form_data.get("cargo_aprovado") else None
        embed = disnake.Embed(title=f"Editando: {form_data['nome']}", description=f"Gerencie as configurações do formulário.\n\n**ID:** `{form_id}`\n**Tipo:** {form_data['tipo'].title()}", color=0x3498db)
        embed.add_field(name="Configurações", value=f"**Cargo Aprovado:** {cargo_obj.mention if cargo_obj else 'Não definido'}\n**Perguntas:** {len(form_data['perguntas'])}", inline=False)
        components = [
            [
                disnake.ui.Button(label="Aparência", emoji=personalizarE, custom_id=f"form_aparencia_{form_id}"),
                disnake.ui.Button(label="Perguntas", emoji=duvida, custom_id=f"form_perguntas_{form_id}"),
                disnake.ui.Button(label="Cargo", emoji=cargo, custom_id=f"form_cargo_{form_id}")
            ],
            [
                disnake.ui.Button(label="Enviar", emoji=arrow, style=disnake.ButtonStyle.green, custom_id=f"enviar_form_{form_id}"),
                disnake.ui.Button(label="Apagar", style=disnake.ButtonStyle.danger, emoji=apagar, custom_id=f"form_delete_{form_id}")
            ],
            [
                disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="comunidade_formulario")
            ]
        ]
        try: await inter.response.edit_message(embed=embed, components=components, content=None, attachments=[])
        except disnake.errors.InteractionResponded: await _edit_inter_message(inter, embed=embed, components=components, content=None, attachments=[])
        except Exception: await inter.response.send_message(embed=embed, components=components, ephemeral=True)
    async def mostrar_edicao_perguntas(self, inter, form_id, edit=False):
        formularios = carregar_json("Database/Comunidade/formularios.json")
        form_data = formularios.get(form_id, {})
        perguntas = form_data.get("perguntas", [])
        limite = 5 if form_data.get("tipo") == "modal" else 25
        embed = disnake.Embed(title="Editar Perguntas", description=f"Gerencie as perguntas do formulário.\n\n**Total de perguntas:** {len(perguntas)}/{limite}", color=0xf39c12)
        if perguntas: embed.add_field(name="Perguntas Atuais", value="\n".join([f"{i+1}. {p}" for i, p in enumerate(perguntas)])[:1024], inline=False)
        components = [[disnake.ui.Button(label="Adicionar Pergunta", emoji=mais2, style=disnake.ButtonStyle.success, custom_id=f"add_pergunta_{form_id}", disabled=(len(perguntas) >= limite)), disnake.ui.Button(label="Remover Pergunta", emoji=menos2, style=disnake.ButtonStyle.danger, custom_id=f"remove_pergunta_{form_id}", disabled=(not perguntas))], [disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id=f"form_show_{form_id}")]]
        await inter.response.edit_message(embed=embed, components=components, content=None, attachments=[])
    async def mostrar_edicao_cargo(self, inter, form_id):
        role_select = disnake.ui.RoleSelect(custom_id=f"selecionar_cargo_form_role_{form_id}", placeholder="Selecione o cargo de aprovado...")
        await inter.response.send_message("Selecione o cargo de aprovado para o formulário.", components=[role_select], ephemeral=True)
    async def mostrar_edicao_aparencia(self, inter, form_id, edit=False):
        formularios = carregar_json("Database/Comunidade/formularios.json")
        form_data = formularios.get(form_id, {})
        embed_data = form_data.get("embed", {})
        botao_data = form_data.get("botao", {})
        content = form_data.get("content", "Nenhum")
        embed = disnake.Embed(title="Editar Aparência", description="Configure a aparência da mensagem do seu formulário.", color=embed_data.get("color", 0xe74c3c))
        embed.add_field(name="Conteúdo da Mensagem", value=f"```{content[:1000] if content else 'Nenhum'}```", inline=False)
        embed.add_field(name="Botão", value=f"**Label:** {botao_data.get('label', 'N/A')}\n**Emoji:** {botao_data.get('emoji', 'N/A') or 'Nenhum'}\n**Cor:** {botao_data.get('style', 'N/A').title()}", inline=True)
        embed.add_field(name="Embed", value=f"**Título:** {embed_data.get('title', 'N/A')}", inline=True)
        components = [[disnake.ui.Button(label="Editar Conteúdo", emoji=mensagem, custom_id=f"edit_content_{form_id}"), disnake.ui.Button(emoji=apagar, style=disnake.ButtonStyle.danger, custom_id=f"clear_content_{form_id}")], [disnake.ui.Button(label="Editar Embed", emoji=embedE, custom_id=f"edit_embed_{form_id}"), disnake.ui.Button(emoji=apagar, style=disnake.ButtonStyle.danger, custom_id=f"reset_embed_{form_id}")], [disnake.ui.Button(label="Editar Botão", emoji=editar, custom_id=f"edit_button_{form_id}")], [disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id=f"form_show_{form_id}")]]
        if edit:
            try: await inter.response.edit_message(embed=embed, components=components, content=None)
            except disnake.errors.InteractionResponded: await _edit_inter_message(inter, embed=embed, components=components, content=None)
        else: await inter.response.edit_message(embed=None, components=components, content=None)
    #endregion
    
def setup(bot: commands.Bot):
    bot.add_cog(ComunidadeCommand(bot))