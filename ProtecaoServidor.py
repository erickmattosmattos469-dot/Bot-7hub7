import disnake
import json
from disnake.ext import commands
from datetime import datetime
from Functions.CarregarEmojis import *
from Functions.CarregarEmojis import safe_emoji

def _default_protecao_db():
    return {
        "canais": {
            "logs_channel_id": None,
            "criar": {"sistema": False, "limite": 0, "tempo_segundos": 0, "acao": "ban", "imunes_cargos": [], "imunes_categorias": []},
            "editar": {"sistema": False, "limite": 0, "tempo_segundos": 0, "acao": "ban", "imunes_cargos": [], "imunes_categorias": []},
            "excluir": {"sistema": False, "limite": 0, "tempo_segundos": 0, "acao": "ban", "imunes_cargos": [], "imunes_categorias": []},
        },
        "cargos": {
            "logs_channel_id": None,
            "criar": {"sistema": False, "limite": 0, "tempo_segundos": 0, "acao": "ban", "imunes_cargos": []},
            "editar": {"sistema": False, "limite": 0, "tempo_segundos": 0, "acao": "ban", "imunes_cargos": []},
            "excluir": {"sistema": False, "limite": 0, "tempo_segundos": 0, "acao": "ban", "imunes_cargos": []},
        },
        "banimento": {"sistema": False, "limite": 0, "tempo_segundos": 0, "acao": "reverter", "logs_channel_id": None, "imunes_cargos": []},
        "expulsao": {"sistema": False, "limite": 0, "tempo_segundos": 0, "acao": "reverter", "logs_channel_id": None, "imunes_cargos": []},
        "mencao": {"sistema": False, "limite_mencoes": 0, "limite": 0, "tempo_segundos": 0, "acao": "silenciar", "logs_channel_id": None, "imunes_cargos": []},
        "adicionar_bot": {"sistema": False, "logs_channel_id": None, "acao": "ban_adicionador", "imunes_cargos": [], "whitelist_bots": []},
    }

def _merge_defaults(defaults: dict, current: dict):
    if not isinstance(current, dict):
        current = {}
    merged = {}
    for k, v in defaults.items():
        if isinstance(v, dict):
            merged[k] = _merge_defaults(v, current.get(k, {}))
        else:
            merged[k] = current.get(k, v)
    # mantém chaves extras que existirem
    for k, v in current.items():
        if k not in merged:
            merged[k] = v
    return merged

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

def ObterDatabaseProtecao():
    try:
        with open("Database/Server/protecao.json", "r", encoding="utf-8-sig") as f:
            raw = f.read().strip()
            db = json.loads(raw) if raw else {}
    except (FileNotFoundError, json.JSONDecodeError):
        db = {}

    defaults = _default_protecao_db()
    merged = _merge_defaults(defaults, db)
    if merged != db:
        try:
            with open("Database/Server/protecao.json", "w", encoding="utf-8-sig") as f:
                json.dump(merged, f, indent=4, ensure_ascii=False)
        except Exception:
            pass
    return merged

def salvar_database(db):
    with open("Database/Server/protecao.json", "w", encoding="utf-8-sig") as f:
        json.dump(db, f, indent=4, ensure_ascii=False)

class ConfigurarProtecaoGeralModal(disnake.ui.Modal):
    def __init__(self, protecao_type: str, sub_type: str = None, current_config: dict = None):
        self.protecao_type = protecao_type
        self.sub_type = sub_type
        self.config = current_config or {}

        title_map = {
            "canais_criar": "Configurar Criação de Canais", "canais_editar": "Configurar Edição de Canais",
            "canais_excluir": "Configurar Exclusão de Canais", "cargos_criar": "Configurar Criação de Cargos",
            "cargos_editar": "Configurar Edição de Cargos", "cargos_excluir": "Configurar Exclusão de Cargos",
            "banimento": "Configurar Proteção de Banimento", "expulsao": "Configurar Proteção de Expulsão",
            "mencao": "Configurar Proteção de Menção", "adicionar_bot": "Configurar Proteção de Adição de Bot"
        }
        modal_title = title_map.get(f"{protecao_type}_{sub_type}" if sub_type else protecao_type, "Configuração de Proteção")

        components = [
            disnake.ui.TextInput(label="Limite de Ações", placeholder="Ex: 3", custom_id="limite", 
                               style=disnake.TextInputStyle.short, required=True, value=str(self.config.get("limite", 0))),
            disnake.ui.TextInput(label="Tempo (segundos)", placeholder="Ex: 60", custom_id="tempo_segundos",
                               style=disnake.TextInputStyle.short, required=True, value=str(self.config.get("tempo_segundos", 0))),
            disnake.ui.TextInput(label="Ação", placeholder="ban, kick, timeout, reverter", custom_id="acao",
                               style=disnake.TextInputStyle.short, required=True, value=str(self.config.get("acao", "ban"))),
            disnake.ui.TextInput(label="Ativar Sistema", placeholder="true ou false", custom_id="sistema_ativo",
                               style=disnake.TextInputStyle.short, required=True, value=str(self.config.get("sistema", False)).lower())
        ]

        if protecao_type == "mencao":
            components.insert(1, disnake.ui.TextInput(label="Limite Menções/Msg", placeholder="Ex: 5", custom_id="limite_mencoes",
                                                    style=disnake.TextInputStyle.short, required=True, 
                                                    value=str(self.config.get("limite_mencoes", 0))))
            components = components[:5]

        super().__init__(title=modal_title, components=components)

    async def callback(self, inter: disnake.ModalInteraction):
        await inter.response.edit_message(f"{carregarAnimado} Salvando configurações...", embed=None, components=None)
        
        try:
            limite = int(inter.text_values["limite"])
            tempo_segundos = int(inter.text_values["tempo_segundos"])
            sistema_ativo = inter.text_values["sistema_ativo"].lower() == "true"
            acao = inter.text_values["acao"]
            limite_mencoes = int(inter.text_values["limite_mencoes"]) if "limite_mencoes" in inter.text_values else None
        except ValueError as e:
            await inter.followup.send(f"{negativo} Erro: Valores inválidos ({e})", ephemeral=True, delete_after=5)
            embed, components = Panels.ObterPainelProtecao(inter, self.protecao_type, self.sub_type)
            await _edit_inter_message(inter, content=None, embed=embed, components=components)
            return

        db = ObterDatabaseProtecao()
        config_path = db[self.protecao_type][self.sub_type] if self.sub_type else db[self.protecao_type]
        
        config_path.update({"limite": limite, "tempo_segundos": tempo_segundos, "sistema": sistema_ativo, "acao": acao})
        if self.protecao_type == "mencao" and limite_mencoes is not None:
            config_path["limite_mencoes"] = limite_mencoes

        salvar_database(db)
        embed, components = Panels.ObterPainelProtecao(inter, self.protecao_type, self.sub_type)
        await _edit_inter_message(inter, content=None, embed=embed, components=components)
        await inter.followup.send(f"{positivo} Configurações salvas!", ephemeral=True, delete_after=3)

class SelecionarCanaisView(disnake.ui.View):
    def __init__(self, protecao_type: str, action_type: str = "logs"):
        super().__init__(timeout=300)
        self.protecao_type = protecao_type
        self.action_type = action_type

    @disnake.ui.channel_select(
        placeholder="Selecione um canal...",
        min_values=0,
        max_values=1,
        channel_types=[disnake.ChannelType.text],
        custom_id="selecionar_canal"
    )
    async def selecionar_canal(self, select: disnake.ui.ChannelSelect, inter: disnake.MessageInteraction):
        try:
            await inter.response.edit_message(f"{carregarAnimado} Configurando canal...", embed=None, view=None)
        except Exception:
            pass

        if not getattr(select, "values", None):
            embed, components = Panels.ObterPainelProtecao(inter, self.protecao_type)
            await _edit_inter_message(inter, content=None, embed=embed, components=components)
            return

        selected = select.values[0]
        channel_id = int(getattr(selected, "id", selected))
        db = ObterDatabaseProtecao()

        if self.action_type == "logs":
            db[self.protecao_type]["logs_channel_id"] = channel_id

        salvar_database(db)
        embed, components = Panels.ObterPainelProtecao(inter, self.protecao_type)
        await _edit_inter_message(inter, content=None, embed=embed, components=components)
        await inter.followup.send(f"{positivo} Canal configurado com sucesso!", ephemeral=True, delete_after=3)

    @disnake.ui.button(label="Cancelar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="cancelar_select_canal")
    async def cancelar(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        embed, components = Panels.ObterPainelProtecao(inter, self.protecao_type)
        await _edit_inter_message(inter, content=None, embed=embed, components=components)

class SelecionarCargosView(disnake.ui.View):
    def __init__(self, protecao_type: str, action_type: str, sub_type: str = None):
        super().__init__(timeout=300)
        self.protecao_type = protecao_type
        self.action_type = action_type
        self.sub_type = sub_type

    @disnake.ui.role_select(
        placeholder="Selecione cargos para adicionar/remover...",
        min_values=1,
        max_values=25,
        custom_id="selecionar_cargos"
    )
    async def selecionar_cargos(self, select: disnake.ui.RoleSelect, inter: disnake.MessageInteraction):
        try:
            await inter.response.edit_message(f"{carregarAnimado} Configurando cargos imunes...", embed=None, view=None)
        except Exception:
            pass

        selected_ids = []
        for item in (getattr(select, "values", None) or []):
            selected_ids.append(int(getattr(item, "id", item)))
        db = ObterDatabaseProtecao()
        
        if self.protecao_type in ["canais", "cargos"]:
            if self.sub_type:
                current_imunes = db[self.protecao_type][self.sub_type].get("imunes_cargos", [])
            else:
                for sub in ["criar", "editar", "excluir"]:
                    current_imunes = db[self.protecao_type][sub].get("imunes_cargos", [])
                    # Adiciona novos cargos que não estão na lista
                    for cargo_id in selected_ids:
                        if cargo_id not in current_imunes:
                            current_imunes.append(cargo_id)
                        else:
                            current_imunes.remove(cargo_id)  # Remove se já existir (toggle)
                    db[self.protecao_type][sub]["imunes_cargos"] = current_imunes
        else:
            current_imunes = db[self.protecao_type].get("imunes_cargos", [])
            for cargo_id in selected_ids:
                if cargo_id not in current_imunes:
                    current_imunes.append(cargo_id)
                else:
                    current_imunes.remove(cargo_id)
            db[self.protecao_type]["imunes_cargos"] = current_imunes
        
        salvar_database(db)
        embed, components = Panels.ObterPainelProtecao(inter, self.protecao_type)
        await _edit_inter_message(inter, content=None, embed=embed, components=components)
        await inter.followup.send(f"{positivo} Cargos imunes atualizados!", ephemeral=True, delete_after=3)

    @disnake.ui.button(label="Cancelar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="cancelar_select_cargos")
    async def cancelar(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        embed, components = Panels.ObterPainelProtecao(inter, self.protecao_type)
        await _edit_inter_message(inter, content=None, embed=embed, components=components)

class SelecionarCategoriasView(disnake.ui.View):
    def __init__(self, protecao_type: str):
        super().__init__(timeout=300)
        self.protecao_type = protecao_type

    @disnake.ui.channel_select(
        placeholder="Selecione categorias para adicionar/remover...",
        min_values=1,
        max_values=25,
        channel_types=[disnake.ChannelType.category],
        custom_id="selecionar_categorias"
    )
    async def selecionar_categorias(self, select: disnake.ui.ChannelSelect, inter: disnake.MessageInteraction):
        try:
            await inter.response.edit_message(f"{carregarAnimado} Configurando categorias imunes...", embed=None, view=None)
        except Exception:
            pass

        selected_ids = []
        for item in (getattr(select, "values", None) or []):
            selected_ids.append(int(getattr(item, "id", item)))
        db = ObterDatabaseProtecao()
        
        for sub in ["criar", "editar", "excluir"]:
            current_imunes = db[self.protecao_type][sub].get("imunes_categorias", [])
            for categoria_id in selected_ids:
                if categoria_id not in current_imunes:
                    current_imunes.append(categoria_id)
                else:
                    current_imunes.remove(categoria_id)
            db[self.protecao_type][sub]["imunes_categorias"] = current_imunes
        
        salvar_database(db)
        embed, components = Panels.ObterPainelProtecao(inter, self.protecao_type)
        await _edit_inter_message(inter, content=None, embed=embed, components=components)
        await inter.followup.send(f"{positivo} Categorias imunes atualizadas!", ephemeral=True, delete_after=3)

    @disnake.ui.button(label="Cancelar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="cancelar_select_categorias")
    async def cancelar(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        embed, components = Panels.ObterPainelProtecao(inter, self.protecao_type)
        await _edit_inter_message(inter, content=None, embed=embed, components=components)

class SelecionarBotsView(disnake.ui.View):
    def __init__(self, protecao_type: str):
        super().__init__(timeout=300)
        self.protecao_type = protecao_type

    @disnake.ui.user_select(
        placeholder="Selecione bots para whitelist...",
        min_values=1,
        max_values=25,
        custom_id="selecionar_bots"
    )
    async def selecionar_bots(self, select: disnake.ui.UserSelect, inter: disnake.MessageInteraction):
        try:
            await inter.response.edit_message(f"{carregarAnimado} Configurando whitelist de bots...", embed=None, view=None)
        except Exception:
            pass

        selected_ids = []
        for item in (getattr(select, "values", None) or []):
            selected_ids.append(int(getattr(item, "id", item)))
        db = ObterDatabaseProtecao()
        
        current_whitelist = db[self.protecao_type].get("whitelist_bots", [])
        for bot_id in selected_ids:
            if bot_id not in current_whitelist:
                current_whitelist.append(bot_id)
            else:
                current_whitelist.remove(bot_id)
        
        db[self.protecao_type]["whitelist_bots"] = current_whitelist
        salvar_database(db)
        
        embed, components = Panels.ObterPainelProtecao(inter, self.protecao_type)
        await _edit_inter_message(inter, content=None, embed=embed, components=components)
        await inter.followup.send(f"{positivo} Whitelist de bots atualizada!", ephemeral=True, delete_after=3)

    @disnake.ui.button(label="Cancelar", emoji=voltar, style=disnake.ButtonStyle.grey, custom_id="cancelar_select_bots")
    async def cancelar(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        embed, components = Panels.ObterPainelProtecao(inter, self.protecao_type)
        await _edit_inter_message(inter, content=None, embed=embed, components=components)

class SelecionarPunicaoView(disnake.ui.View):
    def __init__(self, protecao_type: str, sub_type: str):
        super().__init__(timeout=300)
        self.protecao_type = protecao_type
        self.sub_type = sub_type

    @disnake.ui.string_select(
        placeholder="Selecione a punição...",
        min_values=1,
        max_values=1,
        custom_id="selecionar_punicao",
        options=[
            disnake.SelectOption(label="Banir", value="ban", emoji=hammer, description="Banir o usuário do servidor"),
            disnake.SelectOption(label="Expulsar", value="kick", emoji=kick, description="Expulsar o usuário do servidor"),
            disnake.SelectOption(label="Mutar", value="timeout", emoji=mute, description="Colocar o usuário em timeout"),
            disnake.SelectOption(label="Reverter", value="reverter", emoji=reload, description="Reverter a ação realizada")
        ]
    )
    async def selecionar_punicao(self, select: disnake.ui.StringSelect, inter: disnake.MessageInteraction):
        await inter.response.edit_message(f"{carregarAnimado} Configurando punição...", embed=None, view=None)
        
        acao_selecionada = select.values[0]
        db = ObterDatabaseProtecao()
        
        if self.sub_type:
            db[self.protecao_type][self.sub_type]["acao"] = acao_selecionada
        else:
            db[self.protecao_type]["acao"] = acao_selecionada
        
        salvar_database(db)
        embed, components = Panels.ObterPainelProtecao(inter, self.protecao_type)
        await _edit_inter_message(inter, content=None, embed=embed, components=components)
        await inter.followup.send(f"{positivo} Punição configurada para: **{acao_selecionada}**!", ephemeral=True, delete_after=3)

class Panels:
    @staticmethod
    def ObterPainelProtecaoGeral(inter):
        embed = disnake.Embed(title="Proteção do Servidor", 
                            description="Selecione uma categoria de proteção para configurar.",
                            timestamp=datetime.now(), color=0x00FFFF)
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon.url if inter.guild.icon else None)

        options = [
            disnake.SelectOption(label="Proteção de Canais", value="canais", emoji=canalText),
            disnake.SelectOption(label="Proteção de Cargos", value="cargos", emoji=cargo),
            disnake.SelectOption(label="Proteção de Banimento", value="banimento", emoji=hammer),
            disnake.SelectOption(label="Proteção de Expulsão", value="expulsao", emoji=hammer),
            disnake.SelectOption(label="Proteção de Menção", value="mencao", emoji=cargo),
            disnake.SelectOption(label="Proteção de Bot", value="adicionar_bot", emoji=bot)
        ]

        return None, [
            disnake.ui.StringSelect(placeholder="Clique aqui para selecionar uma opção", custom_id="SelecionarProtecaoGeral", 
                                  options=options, min_values=1, max_values=1),
            disnake.ui.Button(label="Voltar", emoji=voltar, custom_id="PainelInicial")
        ]

    @staticmethod
    def ObterPainelProtecao(inter, protecao_type: str, sub_type: str = None):
        db = ObterDatabaseProtecao()
        config = db.get(protecao_type, {}) or {}
        
        title_map = {"canais": "Canais", "cargos": "Cargos", "banimento": "Banimento", 
                    "expulsao": "Expulsão", "mencao": "Menção", "adicionar_bot": "Adição de Bot"}
        
        embed = disnake.Embed(title=f"{safety} Proteção de {title_map.get(protecao_type, 'Desconhecida')}",
                            description=f"Configure as opções de proteção de forma intuitiva.",
                            timestamp=datetime.now(), color=0x00FFFF)
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon.url if inter.guild.icon else None)
        
        logs_channel_id = config.get("logs_channel_id")
        logs_text = f"<#{logs_channel_id}>" if logs_channel_id else f"{negativo} Não definido"
        embed.add_field(name="Canal de Logs", value=logs_text, inline=False)
        
        components = []
        
        if protecao_type in ["canais", "cargos"]:
            for subtype in ["criar", "editar", "excluir"]:
                sub_config = (config.get(subtype) or {})
                status = f"{positivo} Ativo" if sub_config.get("sistema") else f"{negativo} Inativo"
                
                acao_emoji = {"ban": f"{hammer}", "kick": f"{kick}", "timeout": f"{mute}", "reverter": f"{reload}"}.get(sub_config.get("acao", "ban"), f"{config3}")
                
                embed.add_field(name=f"{subtype.capitalize()} {acao_emoji}", 
                              value=f"{status}\nLimite: `{sub_config.get('limite', 0)}` em `{sub_config.get('tempo_segundos', 0)}s`\nAção: `{sub_config.get('acao', 'N/A')}`",
                              inline=True)
            
            imunes_cargos = config.get("criar", {}).get("imunes_cargos", [])
            embed.add_field(name="Cargos Imunes", 
                          value=", ".join([f"<@&{r}>" for r in imunes_cargos[:5]]) + (f" e mais {len(imunes_cargos)-5}..." if len(imunes_cargos) > 5 else "") if imunes_cargos else f"{negativo} Nenhum",
                          inline=False)
            
            if protecao_type == "canais":
                imunes_categorias = config.get("criar", {}).get("imunes_categorias", [])
                embed.add_field(name="Categorias Imunes",
                              value=", ".join([f"<#{c}>" for c in imunes_categorias[:5]]) + (f" e mais {len(imunes_categorias)-5}..." if len(imunes_categorias) > 5 else "") if imunes_categorias else f"{negativo} Nenhuma",
                              inline=False)

            # Botões de configuração
            components.extend([
                disnake.ui.Button(label="Config. Criação", style=disnake.ButtonStyle.blurple, emoji=mais2, custom_id=f"ConfigurarProtecaoGeral_{protecao_type}_criar"),
                disnake.ui.Button(label="Config. Edição", style=disnake.ButtonStyle.blurple, emoji=editar, custom_id=f"ConfigurarProtecaoGeral_{protecao_type}_editar"),
                disnake.ui.Button(label="Config. Exclusão", style=disnake.ButtonStyle.blurple, emoji=apagar, custom_id=f"ConfigurarProtecaoGeral_{protecao_type}_excluir"),
                disnake.ui.Button(label="Canal de Logs", style=disnake.ButtonStyle.gray, emoji=canalText, custom_id=f"SelecionarCanal_{protecao_type}_logs"),
                disnake.ui.Button(label="Cargos Imunes", style=disnake.ButtonStyle.gray, emoji=cargo, custom_id=f"SelecionarCargos_{protecao_type}")
            ])
            
            if protecao_type == "canais":
                components.append(disnake.ui.Button(label="Categorias Imunes", style=disnake.ButtonStyle.gray, emoji=safety, custom_id=f"SelecionarCategorias_{protecao_type}"))
            
            # Select para punições
            punicao_options = [
                disnake.SelectOption(label="Punição: Criação", value=f"punicao_{protecao_type}_criar", emoji=mais2),
                disnake.SelectOption(label="Punição: Edição", value=f"punicao_{protecao_type}_editar", emoji=editar),
                disnake.SelectOption(label="Punição: Exclusão", value=f"punicao_{protecao_type}_excluir", emoji=apagar)
            ]
            components.append(disnake.ui.StringSelect(placeholder="Configurar Punições", custom_id=f"SelecionarPunicaoType_{protecao_type}",
                                                    options=punicao_options, min_values=1, max_values=1))

        else:
            sistema = config.get("sistema", False)
            limite = config.get("limite", "N/A")
            tempo = config.get("tempo_segundos", "N/A")
            acao = config.get("acao", "N/A")
            acao_emoji = {"ban": f"{hammer}", "kick": f"{kick}", "timeout": f"{mute}", "reverter": f"{reload}", "ban_adicionador": f"{hammer}", "silenciar": f"{mute}"}.get(acao, f"{config3}")

            embed.add_field(name="Status", value=f"{positivo} Habilitado" if sistema else f"{negativo} Desabilitado", inline=True)
            embed.add_field(name="Limite", value=f"`{limite}`", inline=True)
            embed.add_field(name="Tempo", value=f"`{tempo}s`", inline=True)
            embed.add_field(name=f"Ação {acao_emoji}", value=f"`{acao}`", inline=True)

            if protecao_type == "mencao":
                embed.add_field(name="Limite Menções/Msg", value=f"`{config.get('limite_mencoes', 'N/A')}`", inline=True)
            
            imunes_cargos = config.get("imunes_cargos", [])
            embed.add_field(name="Cargos Imunes", 
                          value=", ".join([f"<@&{r}>" for r in imunes_cargos[:5]]) + (f" e mais {len(imunes_cargos)-5}..." if len(imunes_cargos) > 5 else "") if imunes_cargos else f"{negativo} Nenhum",
                          inline=False)

            if protecao_type == "adicionar_bot":
                whitelist_bots = config.get("whitelist_bots", [])
                embed.add_field(name="Bots Permitidos", 
                              value=", ".join([f"<@{b}>" for b in whitelist_bots[:5]]) + (f" e mais {len(whitelist_bots)-5}..." if len(whitelist_bots) > 5 else "") if whitelist_bots else f"{negativo} Nenhum",
                              inline=False)
                components.extend([
                    disnake.ui.Button(label="Whitelist Bots", style=disnake.ButtonStyle.blurple, emoji=bot, custom_id=f"SelecionarBots_{protecao_type}"),
                    disnake.ui.Button(label="Configurar", style=disnake.ButtonStyle.blurple, emoji=config3, custom_id=f"ConfigurarProtecaoGeral_{protecao_type}"),
                    disnake.ui.Button(label="Canal de Logs", style=disnake.ButtonStyle.gray, emoji=canalText, custom_id=f"SelecionarCanal_{protecao_type}_logs"),
                    disnake.ui.Button(label="Cargos Imunes", style=disnake.ButtonStyle.gray, emoji=cargo, custom_id=f"SelecionarCargos_{protecao_type}"),
                    disnake.ui.Button(label="Definir Punição", style=disnake.ButtonStyle.gray, emoji=hammer, custom_id=f"SelecionarPunicao_{protecao_type}")
                ])
            else:
                components.extend([
                    disnake.ui.Button(label="Configurar", style=disnake.ButtonStyle.blurple, emoji=config3, custom_id=f"ConfigurarProtecaoGeral_{protecao_type}"),
                    disnake.ui.Button(label="Canal de Logs", style=disnake.ButtonStyle.gray, emoji=canalText, custom_id=f"SelecionarCanal_{protecao_type}_logs"),
                    disnake.ui.Button(label="Cargos Imunes", style=disnake.ButtonStyle.gray, emoji=cargo, custom_id=f"SelecionarCargos_{protecao_type}"),
                    disnake.ui.Button(label="Definir Punição", style=disnake.ButtonStyle.gray, emoji=hammer, custom_id=f"SelecionarPunicao_{protecao_type}")
                ])

        components.append(disnake.ui.Button(label="Voltar", emoji=voltar, style=disnake.ButtonStyle.red, custom_id="GerenciarProtecaoServidor"))
        return embed, components

class ProtecaoServidorCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener("on_button_click")
    async def ProtecaoServidorButtonListener(self, inter: disnake.MessageInteraction):
        if inter.component.custom_id == "GerenciarProtecaoServidor":
            await inter.response.edit_message(f"{carregarAnimado} Carregando painel de proteção...", embed=None, components=None)
            embed, components = Panels.ObterPainelProtecaoGeral(inter)
            await _edit_inter_message(inter, content=None, embed=embed, components=components)

        elif inter.component.custom_id.startswith("ConfigurarProtecaoGeral_"):
            parts = inter.component.custom_id.split('_')
            protecao_type, sub_type = parts[1], parts[2] if len(parts) > 2 else None
            
            db = ObterDatabaseProtecao()
            current_config = db.get(protecao_type, {}).get(sub_type, {}) if sub_type else db.get(protecao_type, {})
            await inter.response.send_modal(ConfigurarProtecaoGeralModal(protecao_type, sub_type, current_config))

        elif inter.component.custom_id.startswith("SelecionarCanal_"):
            parts = inter.component.custom_id.split('_')
            protecao_type = parts[1]
            action_type = parts[2] if len(parts) > 2 else "logs"
            
            await inter.response.edit_message(f"{carregarAnimado} Carregando canais...", embed=None, components=None)

            view = SelecionarCanaisView(protecao_type, action_type)
            embed = disnake.Embed(
                title="Selecionar Canal de Logs",
                description="Escolha o canal onde serão enviados os logs de proteção.",
                color=0x00FFFF
            )

            await _edit_inter_message(inter, content=None, embed=embed, view=view)

        elif inter.component.custom_id.startswith("SelecionarCargos_"):
            protecao_type = inter.component.custom_id.replace("SelecionarCargos_", "")
            
            await inter.response.edit_message(f"{carregarAnimado} Carregando cargos...", embed=None, components=None)
            view = SelecionarCargosView(protecao_type, "imunes")
            embed = disnake.Embed(
                title="Gerenciar Cargos Imunes",
                description="Selecione os cargos que serão imunes à proteção.\n✅ = Atualmente imune | ❌ = Não imune\n\n**Clique para adicionar/remover da lista de imunes**",
                color=0x00FFFF
            )

            await _edit_inter_message(inter, content=None, embed=embed, view=view)

        elif inter.component.custom_id.startswith("SelecionarCategorias_"):
            protecao_type = inter.component.custom_id.replace("SelecionarCategorias_", "")
            
            await inter.response.edit_message(f"{carregarAnimado} Carregando categorias...", embed=None, components=None)
            view = SelecionarCategoriasView(protecao_type)
            embed = disnake.Embed(
                title="Gerenciar Categorias Imunes",
                description="Selecione as categorias que serão imunes à proteção.\n✅ = Atualmente imune | ❌ = Não imune\n\n**Clique para adicionar/remover da lista de imunes**",
                color=0x00FFFF
            )

            await _edit_inter_message(inter, content=None, embed=embed, view=view)

        elif inter.component.custom_id.startswith("SelecionarBots_"):
            protecao_type = inter.component.custom_id.replace("SelecionarBots_", "")
            
            await inter.response.edit_message(f"{carregarAnimado} Carregando bots...", embed=None, components=None)
            view = SelecionarBotsView(protecao_type)
            embed = disnake.Embed(
                title="🤖 Gerenciar Whitelist de Bots",
                description="Selecione os bots que poderão ser adicionados sem restrições.\n✅ = Permitido | ❌ = Não permitido\n\n**Clique para adicionar/remover da whitelist**",
                color=0x00FFFF
            )

            await _edit_inter_message(inter, content=None, embed=embed, view=view)

        elif inter.component.custom_id.startswith("SelecionarPunicao_"):
            protecao_type = inter.component.custom_id.replace("SelecionarPunicao_", "")
            
            await inter.response.edit_message(f"{carregarAnimado} Carregando opções de punição...", embed=None, components=None)
            
            view = SelecionarPunicaoView(protecao_type, None)
            
            embed = disnake.Embed(
                title="⚡ Definir Punição",
                description="Escolha qual ação será tomada quando a proteção for ativada.",
                color=0x00FFFF
            )
            
            await _edit_inter_message(inter, content=None, embed=None, view=view)

    @commands.Cog.listener("on_dropdown")
    async def ProtecaoServidorDropdownListener(self, inter: disnake.MessageInteraction):
        try:
            if inter.component.custom_id == "SelecionarProtecaoGeral":
                await inter.response.edit_message(f"{carregarAnimado} Carregando proteção...", embed=None, components=None)
                embed, components = Panels.ObterPainelProtecao(inter, inter.values[0])
                await _edit_inter_message(inter, content=None, embed=embed, components=components)

            elif inter.component.custom_id.startswith("SelecionarPunicaoType_"):
                protecao_type = inter.component.custom_id.replace("SelecionarPunicaoType_", "")
                selected_value = inter.values[0]
                
                # Extrair o sub_type do valor selecionado (ex: "punicao_canais_criar" -> "criar")
                sub_type = selected_value.split('_')[-1]
                
                await inter.response.edit_message(f"{carregarAnimado} Carregando opções de punição...", embed=None, components=None)
                
                view = SelecionarPunicaoView(protecao_type, sub_type)
                
                embed = disnake.Embed(
                    title=f"⚡ Definir Punição - {sub_type.capitalize()}",
                    description=f"Escolha qual ação será tomada para **{sub_type}** de {protecao_type}.",
                    color=0x00FFFF
                )
                
                await _edit_inter_message(inter, content=None, embed=None, view=view)

        except Exception as e:
            try:
                await inter.followup.send(f"{negativo} Erro: {e}", ephemeral=True, delete_after=10)
            except:
                pass

def setup(bot: commands.Bot):
    bot.add_cog(ProtecaoServidorCommand(bot))