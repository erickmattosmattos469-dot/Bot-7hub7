# AnuncioCommand.py
import disnake
import json
from disnake.ext import commands
from disnake import (
    TextInputStyle, ButtonStyle, ChannelType,
    MessageInteraction, ModalInteraction, ApplicationCommandInteraction
)
from datetime import datetime
import uuid
from typing import Optional, Dict, Any
from Functions.CarregarEmojis import * # Certifique-se de que este import está correto para seu ambiente

# --- Funções de Database ---
def ObterDatabase():
    filepath = "Database/Server/acoesauto.json"
    try:
        with open(filepath, "r", encoding='utf-8') as f:
            db = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        db = {}
    if "mensagens_automaticas" not in db:
        db["mensagens_automaticas"] = []
    return db

def SalvarDatabase(db):
    with open("Database/Server/acoesauto.json", "w", encoding='utf-8') as f:
        json.dump(db, f, indent=4, ensure_ascii=False)

# --- Modais ---
class ModalAnuncioConteudo(disnake.ui.Modal):
    def __init__(self, ann_id: str, content: Optional[str]):
        super().__init__(
            title="Editar Conteúdo do Anúncio", custom_id=f"ann:m:cont:{ann_id}",
            components=[disnake.ui.TextInput(label="Conteúdo da Mensagem", custom_id="content", style=TextInputStyle.paragraph, value=content, required=False, max_length=2000)]
        )

class ModalAnuncioEmbed(disnake.ui.Modal):
    def __init__(self, ann_id: str, embed_data: dict):
        color_value = embed_data.get("color")
        initial_hex = f"#{color_value:06x}" if isinstance(color_value, int) else ""
        super().__init__(
            title="Editar Embed do Anúncio", custom_id=f"ann:m:emb:{ann_id}",
            components=[
                disnake.ui.TextInput(label="Título", custom_id="title", value=embed_data.get("title"), required=False, max_length=256),
                disnake.ui.TextInput(label="Descrição", custom_id="description", style=TextInputStyle.paragraph, value=embed_data.get("description"), required=False, max_length=4000),
                disnake.ui.TextInput(label="URL da Imagem Principal", custom_id="image_url", value=(embed_data.get("image") or {}).get("url"), required=False),
                disnake.ui.TextInput(label="URL da Thumbnail", custom_id="thumbnail_url", value=(embed_data.get("thumbnail") or {}).get("url"), required=False),
                disnake.ui.TextInput(label="Cor (HEX, ex: #2b2d31)", custom_id="color", value=initial_hex, required=False, max_length=7),
            ]
        )

class ModalAnuncioAparenciaBotao(disnake.ui.Modal):
    def __init__(self, ann_id: str, btn_id: str, btn_config: dict):
        super().__init__(
            title="Editar Aparência do Botão", custom_id=f"ann:m:btn_apr:{ann_id}:{btn_id}",
            components=[
                disnake.ui.TextInput(label="Label (Texto do Botão)", custom_id="label", value=str(btn_config.get("label") or ""), max_length=80),
                disnake.ui.TextInput(label="Emoji (Opcional)", custom_id="emoji", value=str(btn_config.get("emoji") or ""), required=False, max_length=50),
                disnake.ui.TextInput(label="Estilo (primary, secondary, success, danger)", custom_id="style", value=btn_config.get("style", "secondary"), max_length=10),
                disnake.ui.TextInput(label="Linha (0 a 4)", custom_id="row", value=str(btn_config.get("row", "0")), max_length=1),
            ]
        )

class ModalAnuncioAcaoLink(disnake.ui.Modal):
    def __init__(self, ann_id: str, btn_id: str, action_data: dict):
        super().__init__(title="Configurar Ação de Link", custom_id=f"ann:m:acao_link:{ann_id}:{btn_id}", components=[disnake.ui.TextInput(label="URL do Link", custom_id="url", value=action_data.get("url"), required=True)])

class ModalAnuncioAcaoMensagem(disnake.ui.Modal):
    def __init__(self, ann_id: str, btn_id: str, action_data: dict):
        embed_data = action_data.get("embed", {}) or {}
        super().__init__(title="Configurar Ação: Enviar Mensagem", custom_id=f"ann:m:acao_msg:{ann_id}:{btn_id}", components=[disnake.ui.TextInput(label="Conteúdo da Resposta", custom_id="content", style=TextInputStyle.paragraph, value=action_data.get("content"), required=False, max_length=2000), disnake.ui.TextInput(label="Título do Embed da Resposta", custom_id="title", value=embed_data.get("title"), required=False), disnake.ui.TextInput(label="Descrição do Embed da Resposta", custom_id="description", style=TextInputStyle.paragraph, value=embed_data.get("description"), required=False)])

# --- COG DE ANÚNCIO ---

class AnuncioCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.temp_announcements: Dict[str, Dict[str, Any]] = {}

    # --- Métodos de UI ---

    def _get_control_view(self, ann_id: str, ann_data: Dict[str, Any]) -> disnake.ui.View:
        """Cria a view de botões de controle padrão, com botões de limpar dinâmicos."""
        has_content = bool(ann_data.get("content"))
        has_embed = any(v for k, v in ann_data.get("embed", {}).items() if v is not None)

        view = disnake.ui.View(timeout=None)
        # Linha 0: Conteúdo
        view.add_item(disnake.ui.Button(label="Configurar Conteúdo", custom_id=f"ann:b:modal_cont:{ann_id}", style=ButtonStyle.secondary, emoji=mensagem, row=0))
        view.add_item(disnake.ui.Button(custom_id=f"ann:b:clear_cont:{ann_id}", style=ButtonStyle.danger, disabled=not has_content, emoji=apagar, row=0))
        # Linha 1: Embed
        view.add_item(disnake.ui.Button(label="Configurar Embed", custom_id=f"ann:b:modal_emb:{ann_id}", style=ButtonStyle.secondary, emoji=embedE, row=1))
        view.add_item(disnake.ui.Button(custom_id=f"ann:b:clear_emb:{ann_id}", style=ButtonStyle.danger, disabled=not has_embed, emoji=apagar, row=1))
        # Linha 2: Outras Ações
        view.add_item(disnake.ui.Button(label="Gerenciar Botões", custom_id=f"ann:b:gbtn:{ann_id}", style=ButtonStyle.blurple, emoji=editar, row=2))
        view.add_item(disnake.ui.Button(label="Atualizar Preview", custom_id=f"ann:b:preview:{ann_id}", style=ButtonStyle.primary, emoji=reload, row=2))
        # Linha 3: Envio
        is_empty = not (has_content or has_embed)
        is_edited = ann_data.get("edited", False)
        
        view.add_item(disnake.ui.Button(
            label="Enviar", 
            custom_id=f"ann:b:send_start:{ann_id}", 
            style=ButtonStyle.green, 
            emoji=arrow, 
            row=3,
            disabled=is_empty or not is_edited
        ))
        return view

    async def _update_panel(self, inter: MessageInteraction, ann_id: str, panel_type: str, btn_id: Optional[str] = None):
        """Método central para atualizar qualquer painel."""
        if panel_type == "preview":
            await self._show_preview_panel(inter, ann_id)
        elif panel_type == "gbtn":
            await self._show_panel_gerenciar_botoes(inter, ann_id)
        elif panel_type == "cbtn":
            await self._show_panel_config_botao(inter, ann_id, btn_id)
        elif panel_type == "dacao":
            await self._show_panel_definir_acao(inter, ann_id, btn_id)

    async def _show_preview_panel(self, inter: MessageInteraction, ann_id: str):
        """Mostra a pré-visualização real do anúncio."""
        ann_data = self.temp_announcements.get(ann_id)
        if not ann_data:
            return await inter.response.edit_message("Editor expirado.", view=None, embed=None, content=None)

        content = ann_data.get("content")
        embed_data = ann_data.get("embed", {})
        
        embed = disnake.Embed.from_dict(embed_data) if any(v for k, v in embed_data.items() if v is not None) else None

        if not content and not embed:
            content = None

        view = self._get_control_view(ann_id, ann_data)
        await inter.response.edit_message(content=content, embed=embed, view=view)


    async def _show_panel_gerenciar_botoes(self, inter: MessageInteraction, ann_id: str):
        ann_data = self.temp_announcements[ann_id]
        buttons = ann_data.get("buttons", [])
        embed = disnake.Embed(title="Gerenciando Botões do Anúncio", description="Selecione um botão para editar ou adicione um novo.", color=0x2f3136)
        options = [disnake.SelectOption(label=f"{b.get('emoji', '')} {b.get('label', 'S/ Label')}".strip(), value=f"ann:s_nav:cbtn:{ann_id}:{b['id']}", description=f"Ação: {b.get('action', {}).get('type', 'Nenhuma')}") for b in buttons] or [disnake.SelectOption(label="Nenhum botão configurado", value="null")]
        view = disnake.ui.View(timeout=None)
        view.add_item(disnake.ui.StringSelect(placeholder="Selecione um botão para editar", options=options, custom_id="ann_nav_select", disabled=not buttons))
        view.add_item(disnake.ui.Button(label="Adicionar Novo Botão", custom_id=f"ann:b:add_btn:{ann_id}", style=ButtonStyle.green, emoji=mais2))
        view.add_item(disnake.ui.Button(label="Voltar ao Preview", custom_id=f"ann:b:preview:{ann_id}", emoji=voltar))
        await inter.response.edit_message(embed=embed, view=view, content=None)

    async def _show_panel_config_botao(self, inter: MessageInteraction, ann_id: str, btn_id: str):
        btn_config = next((b for b in self.temp_announcements[ann_id].get("buttons", []) if b["id"] == btn_id), None)
        if not btn_config:
            return await self._show_panel_gerenciar_botoes(inter, ann_id)
        action_type = btn_config.get("action", {}).get("type", "Nenhuma")
        embed = disnake.Embed(title=f"Configurando Botão: {btn_config.get('label')}", description=f"**Ação Atual:** `{action_type}`", color=0x2f3136)
        view = disnake.ui.View(timeout=None)
        view.add_item(disnake.ui.Button(label="Editar Aparência", custom_id=f"ann:b:modal_btn_apr:{ann_id}:{btn_id}", emoji=personalizarE))
        view.add_item(disnake.ui.Button(label="Definir Ação", custom_id=f"ann:b:dacao:{ann_id}:{btn_id}", style=ButtonStyle.blurple, emoji=config3))
        view.add_item(disnake.ui.Button(label="Deletar Botão", custom_id=f"ann:b:del_btn:{ann_id}:{btn_id}", style=ButtonStyle.danger, emoji=apagar))
        view.add_item(disnake.ui.Button(label="Voltar", custom_id=f"ann:b:gbtn:{ann_id}", emoji=voltar))
        await inter.response.edit_message(embed=embed, view=view, content=None)

    async def _show_panel_definir_acao(self, inter: MessageInteraction, ann_id: str, btn_id: str):
        btn_config = next((b for b in self.temp_announcements[ann_id].get("buttons", []) if b["id"] == btn_id), None)
        if not btn_config:
            return await self._show_panel_gerenciar_botoes(inter, ann_id)
        action_type = btn_config.get("action", {}).get("type")
        options = [disnake.SelectOption(label="Enviar Mensagem", value="send_message"), disnake.SelectOption(label="Adicionar Cargo", value="add_role"), disnake.SelectOption(label="Remover Cargo", value="remove_role"), disnake.SelectOption(label="Alternar Cargo", value="toggle_role"), disnake.SelectOption(label="Definir como Link", value="open_link")]
        view = disnake.ui.View(timeout=None)
        view.add_item(disnake.ui.StringSelect(custom_id=f"ann:s_action:atype:{ann_id}:{btn_id}", placeholder="Selecione o tipo de ação...", options=options))
        if action_type == "send_message": view.add_item(disnake.ui.Button(label="Editar Resposta", custom_id=f"ann:b:modal_acao_msg:{ann_id}:{btn_id}", emoji=editar))
        elif action_type in ["add_role", "remove_role", "toggle_role"]: view.add_item(disnake.ui.RoleSelect(custom_id=f"ann:s_action:arole:{ann_id}:{btn_id}", placeholder="Selecione o cargo para a ação"))
        elif action_type == "open_link": view.add_item(disnake.ui.Button(label="Definir URL", custom_id=f"ann:b:modal_acao_link:{ann_id}:{btn_id}", emoji="🔗"))
        view.add_item(disnake.ui.Button(label="Voltar", custom_id=f"ann:b:cbtn:{ann_id}:{btn_id}", emoji=voltar))
        await inter.response.edit_message(content=f"**Configurando a Ação do Botão**\nTipo atual: `{action_type or 'Nenhum'}`", view=view, embed=None)

    # --- Comando Principal ---
    @commands.slash_command(name="announcement", description="Cria e envia um anúncio customizável.")
    @commands.has_permissions(mention_everyone=True)
    async def announcement(self, inter: ApplicationCommandInteraction):
        ann_id = str(uuid.uuid4())
        self.temp_announcements[ann_id] = {"content": None, "embed": {}, "buttons": [], "id": ann_id, "edited": False}
        
        view = self._get_control_view(ann_id, self.temp_announcements[ann_id])
        await inter.response.send_message(
            content=None,
            view=view,
            ephemeral=True
        )

    # --- Listeners ---
    @commands.Cog.listener("on_button_click")
    async def announcement_button_listener(self, inter: MessageInteraction):
        custom_id = inter.component.custom_id
        if not custom_id.startswith("ann:b:"): return

        _, _, action, context = custom_id.split(":", 3)
        params = context.split(":")
        ann_id = params[0]

        if ann_id not in self.temp_announcements:
            return await inter.response.edit_message(content="Este editor de anúncio expirou.", view=None, embed=None)
        
        ann_data = self.temp_announcements[ann_id]
        btn_id = params[1] if len(params) > 1 else None

        if action.startswith("modal_"):
            modal_type = action.split("_", 1)[1]
            if modal_type == "cont": await inter.response.send_modal(ModalAnuncioConteudo(ann_id, ann_data.get("content")))
            elif modal_type == "emb": await inter.response.send_modal(ModalAnuncioEmbed(ann_id, ann_data.get("embed", {})))
            elif modal_type == "btn_apr":
                btn_cfg = next((b for b in ann_data.get("buttons", []) if b.get("id") == btn_id), None)
                if not btn_cfg:
                    return await inter.response.send_message(f"{negativo} Botão não encontrado.", ephemeral=True)
                await inter.response.send_modal(ModalAnuncioAparenciaBotao(ann_id, btn_id, btn_cfg))
            elif modal_type == "acao_link":
                btn_cfg = next((b for b in ann_data.get("buttons", []) if b.get("id") == btn_id), None)
                if not btn_cfg:
                    return await inter.response.send_message(f"{negativo} Botão não encontrado.", ephemeral=True)
                await inter.response.send_modal(ModalAnuncioAcaoLink(ann_id, btn_id, (btn_cfg.get("action") or {})))
            elif modal_type == "acao_msg":
                btn_cfg = next((b for b in ann_data.get("buttons", []) if b.get("id") == btn_id), None)
                if not btn_cfg:
                    return await inter.response.send_message(f"{negativo} Botão não encontrado.", ephemeral=True)
                await inter.response.send_modal(ModalAnuncioAcaoMensagem(ann_id, btn_id, (btn_cfg.get("action") or {})))
        
        elif action.startswith("clear_"):
            clear_type = action.split("_", 1)[1]
            if clear_type == "cont":
                ann_data["content"] = None
            elif clear_type == "emb":
                ann_data["embed"] = {}
            await self._update_panel(inter, ann_id, "preview") # Atualiza o preview após limpar

        elif action == "add_btn":
            new_btn_id = str(uuid.uuid4())
            ann_data["edited"] = True
            ann_data.setdefault("buttons", []).append({"id": new_btn_id, "label": "Novo Botão", "style": "secondary", "row": 0, "action": {}})
            await self._update_panel(inter, ann_id, "cbtn", new_btn_id)
        
        elif action == "del_btn":
            ann_data["edited"] = True
            ann_data["buttons"] = [b for b in ann_data.get("buttons", []) if b["id"] != btn_id]
            await self._update_panel(inter, ann_id, "gbtn")
        
        elif action == "send_start":
            view = disnake.ui.View()
            view.add_item(disnake.ui.ChannelSelect(custom_id=f"ann:s_action:send_confirm:{ann_id}", placeholder="Selecione os canais para o envio", min_values=1, max_values=25, channel_types=[ChannelType.text]))
            view.add_item(disnake.ui.Button(label="Cancelar", custom_id=f"ann:b:preview:{ann_id}", style=ButtonStyle.danger))
            await inter.response.edit_message(content="**Selecione os canais para publicar o anúncio.**", view=view, embed=None)
        
        else:
            await self._update_panel(inter, ann_id, action, btn_id)

    @commands.Cog.listener("on_dropdown")
    async def announcement_dropdown_listener(self, inter: MessageInteraction):
        custom_id = inter.component.custom_id
        if not custom_id.startswith("ann:"): return
        
        if custom_id == "ann_nav_select":
            if inter.values[0] == "null": return await inter.response.defer()
            _, _, action, ann_id, btn_id = inter.values[0].split(":")
            
            if not inter.guild:
                return await inter.response.send_message(f"{negativo} Este comando só pode ser usado em servidores.", ephemeral=True)
                
            await self._update_panel(inter, ann_id, action, btn_id)
        
        elif custom_id.startswith("ann:s_action:"):
            _, _, action, context = custom_id.split(":", 3)
            params = context.split(":")
            ann_id = params[0]

            if ann_id not in self.temp_announcements: return

            if action == "send_confirm":
                ann_data = self.temp_announcements.pop(ann_id, None)
                if not ann_data: return await inter.response.edit_message(content="Já foi enviado.", view=None, embed=None)
                
                if not inter.guild:
                    return await inter.response.send_message(f"{negativo} Este comando só pode ser usado em servidores.", ephemeral=True)

                await inter.response.defer()
                target_channels = []
                for c_id in inter.values:
                    channel = inter.guild.get_channel(int(c_id))
                    if channel:
                        target_channels.append(channel)
                
                content = ann_data.get("content")
                embed = disnake.Embed.from_dict(ann_data["embed"]) if any(v for k,v in ann_data.get("embed", {}).items() if v is not None) else None
                
                buttons = sorted(ann_data.get("buttons", []), key=lambda x: x.get("row", 0))
                final_view = disnake.ui.View(timeout=None) if buttons else None
                if final_view:
                    style_map = {"primary": ButtonStyle.primary, "secondary": ButtonStyle.secondary, "success": ButtonStyle.success, "danger": ButtonStyle.danger, "link": ButtonStyle.link}
                    for btn in buttons:
                        action_type = btn.get("action", {}).get("type")
                        url = btn.get("action", {}).get("url") if action_type == "open_link" else None
                        final_view.add_item(disnake.ui.Button(style=style_map.get(btn.get("style", "secondary"), ButtonStyle.secondary), label=btn.get("label"), emoji=btn.get("emoji"), custom_id=f"ma:b:{ann_id}:{btn['id']}" if action_type != "open_link" else None, url=url, row=btn.get("row", 0)))
                
                sent_to, failed_to = [], []
                for channel in target_channels:
                    if channel:
                        try: await channel.send(content=content, embed=embed, view=final_view)
                        except Exception: failed_to.append(channel.mention)
                        else: sent_to.append(channel.mention)
                
                db = ObterDatabase()
                ann_data["sistema_ativo"] = True # Marcar como ativo para o sistema de botões
                ann_data.setdefault("name", f"Anúncio {datetime.now().strftime('%d/%m %H:%M')}")
                ann_data.setdefault("canais", [int(c_id) for c_id in inter.values if str(c_id).isdigit()])
                ann_data.setdefault("delay", None)
                db["mensagens_automaticas"].append(ann_data)
                SalvarDatabase(db)
                
                msg = f"{positivo} **Anúncio enviado e salvo!**\n\n**Enviado para:** {', '.join(sent_to) if sent_to else 'Nenhum.'}"
                if failed_to: msg += f"\n{negativo}**Falhou em:** {', '.join(failed_to)}"
                await inter.edit_original_message(content=msg, view=None, embed=None)
            else:
                btn_id = params[1]
                btn_config = next(b for b in self.temp_announcements[ann_id].get("buttons", []) if b["id"] == btn_id)
                if action == "atype":
                    btn_config["action"] = {"type": inter.values[0]}
                    if inter.values[0] == "open_link": btn_config["style"] = "link"
                elif action == "arole":
                    btn_config["action"]["role_id"] = int(inter.values[0])
                
                self.temp_announcements[ann_id]["edited"] = True
                await self._update_panel(inter, ann_id, "dacao", btn_id)

    @commands.Cog.listener("on_modal_submit")
    async def announcement_modal_submit_listener(self, inter: ModalInteraction):
        custom_id = inter.custom_id
        if not custom_id.startswith("ann:m:"): return

        _, _, modal_type, context = custom_id.split(":", 3)
        parts = context.split(":")
        ann_id = parts[0]

        if ann_id not in self.temp_announcements:
            return await inter.response.send_message("Editor expirado.", ephemeral=True)
        
        ann_data = self.temp_announcements[ann_id]

        if modal_type == "cont":
            ann_data["content"] = inter.text_values["content"] or None
        elif modal_type == "emb":
            color_str = inter.text_values["color"]
            try: color_val = int(color_str.lstrip("#"), 16) if color_str else None
            except (ValueError, TypeError): color_val = None
            ann_data["embed"] = {"title": inter.text_values["title"] or None, "description": inter.text_values["description"] or None, "image": {"url": u} if (u := inter.text_values["image_url"]) else None, "thumbnail": {"url": u} if (u := inter.text_values["thumbnail_url"]) else None, "color": color_val}
        elif len(parts) >= 2:
            btn_id = parts[1]
            btn_config = next((b for b in ann_data.get("buttons", []) if b["id"] == btn_id), None)
            if btn_config:
                if modal_type == "btn_apr":
                    row_str = inter.text_values["row"]
                    style_raw = (inter.text_values.get("style") or "").strip().lower()
                    allowed_styles = {"primary", "secondary", "success", "danger", "link"}
                    style = style_raw if style_raw in allowed_styles else "secondary"
                    row = int(row_str) if row_str.isdigit() and 0 <= int(row_str) <= 4 else 0
                    btn_config.update(
                        {
                            "label": inter.text_values.get("label") or "",
                            "emoji": (inter.text_values.get("emoji") or "").strip() or None,
                            "style": style,
                            "row": row,
                        }
                    )
                elif modal_type == "acao_link":
                    btn_config.update({"action": {"type": "open_link", "url": inter.text_values["url"]}, "style": "link", "label": btn_config.get("label") or inter.text_values.get("url") or "Link"})
                elif modal_type == "acao_msg":
                    action = btn_config.setdefault("action", {"type": "send_message", "ephemeral": True})
                    action.update({"content": inter.text_values["content"] or None, "embed": {"title": inter.text_values["title"] or None, "description": inter.text_values["description"] or None}})
        
        ann_data["edited"] = True
        await self._show_preview_panel(inter, ann_id)

def setup(bot: commands.Bot):
    bot.add_cog(AnuncioCommand(bot))