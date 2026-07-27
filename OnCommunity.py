import disnake
from disnake.ext import commands
import json
import os
import uuid
import io
import aiohttp
import re
import asyncio
from Functions.CarregarEmojis import *

# Funções e constantes necessárias para os sistemas adicionados
def carregar_json(caminho, default=None):
    if default is None: default = {}
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    try:
        with open(caminho, "r", encoding="utf-8-sig") as f:
            raw = f.read()
            return json.loads(raw) if raw else default
    except (FileNotFoundError, json.JSONDecodeError):
        salvar_json(caminho, default)
        return default

def salvar_json(caminho, data):
    with open(caminho, "w", encoding='utf-8') as f: json.dump(data, f, indent=4)

# Funções base do seu arquivo
def ObterCanais(): return carregar_json("Database/Server/canais.json", {"logsformulario": None})
def verificar_permissao(user_id): return True

# Classe principal que agora contém todos os sistemas
class CogComunidade(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.active_topic_forms = {}
        self.active_temp_calls = {}

    # ================================================================================= #
    #                                SISTEMA DE FORMULÁRIO (INTOCADO)
    # ================================================================================= #

    async def _enviar_log_formulario(self, guild, form_id, applicant, questions, answers):
        canais = ObterCanais()
        log_channel_id = canais.get("logsformulario")
        if not log_channel_id:
            print(f"AVISO: Canal 'logsformulario' não configurado no servidor {guild.id}.")
            return
            
        log_channel = guild.get_channel(int(log_channel_id))
        if not log_channel:
            print(f"AVISO: Canal de logs de formulário com ID {log_channel_id} não encontrado.")
            return

        embed = disnake.Embed(title="📝 Novo Formulário Recebido", color=disnake.Color.blue())
        embed.set_author(name=f"{applicant.name} ({applicant.id})", icon_url=applicant.display_avatar.url)
        embed.set_thumbnail(url=applicant.display_avatar.url)
        
        for i, question in enumerate(questions):
            answer = answers[i] if i < len(answers) else "Não respondido"
            embed.add_field(name=f"❓ {question}", value=f"```\n{answer}\n```", inline=False)
            
        embed.set_footer(text=f"ID do Formulário: {form_id}")
        components = [
            disnake.ui.Button(label="Aprovar", style=disnake.ButtonStyle.success, custom_id=f"form_approve_{form_id}_{applicant.id}"),
            disnake.ui.Button(label="Recusar", style=disnake.ButtonStyle.danger, custom_id=f"form_refuse_{form_id}_{applicant.id}")
        ]
        await log_channel.send(embed=embed, components=components)

    # ================================================================================= #
    #                                LISTENERS UNIFICADOS
    # ================================================================================= #

    @commands.Cog.listener("on_message")
    async def on_message_handler(self, message: disnake.Message):
        if message.author.bot or not message.guild: return

        # Lógica de Formulário em Tópico (original)
        if message.author.id in self.active_topic_forms:
            if isinstance(message.channel, disnake.Thread) and message.channel.id == self.active_topic_forms[message.author.id]["thread_id"]:
                await self.on_topic_form_message(message)
                return

        # Lógica de Resgate de Keys (novo sistema com botão)
        config_keys = carregar_json("Database/Comunidade/keys_config.json")
        if config_keys.get("status") and message.channel.id == config_keys.get("canal_resgate_id"):
            # No novo sistema, o resgate é feito via botão, não digitando
            # Apenas deletar mensagens que não são comandos do bot
            if not message.content.startswith("!"):
                await message.delete()
            return

    @commands.Cog.listener("on_button_click")
    async def on_button_click_handler(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id

        # Lógica de Formulário (original)
        if custom_id.startswith("open_form_") or custom_id.startswith("form_topic_start_") or custom_id.startswith("form_approve_") or custom_id.startswith("form_refuse_"):
            await self.on_form_button_click(inter)
        
        # Lógica de Resgate de Keys (novo sistema)
        elif custom_id == "resgate_key_button":
            await self.handle_key_redemption_button(inter)
        elif custom_id.startswith("resgate_confirmar_"):
            await self.confirmar_resgate_key(inter)

    @commands.Cog.listener("on_modal_submit")
    async def on_modal_submit_handler(self, inter: disnake.ModalInteraction):
        custom_id = inter.custom_id

        # Lógica de Formulário (original)
        if custom_id.startswith("submit_form_modal_"):
            await self.on_form_modal_submit(inter)

        # Lógica de Temp Call (adicionada)
        elif custom_id.startswith("tempcall_"):
            await self.temp_call_modal_handler(inter)
        
        # Lógica de Resgate de Keys (novo sistema)
        elif custom_id == "modal_resgate_key":
            await self.handle_key_redemption_modal(inter)

    @commands.Cog.listener("on_voice_state_update")
    async def temp_call_handler(self, member: disnake.Member, before: disnake.VoiceState, after: disnake.VoiceState):
        config = carregar_json("Database/Comunidade/calltemp.json")
        # Deletar canal vazio
        if before.channel and before.channel.id in self.active_temp_calls and len(before.channel.members) == 0:
            try:
                await before.channel.delete(reason="Canal temporário vazio.")
                if (text_channel_id := self.active_temp_calls[before.channel.id].get("text_channel_id")) and (text_channel := member.guild.get_channel(text_channel_id)):
                    await text_channel.delete()
                del self.active_temp_calls[before.channel.id]
            except (disnake.NotFound, KeyError): pass
        
        # Criar canal novo
        if not after.channel or after.channel.id != config.get("canal_voz_id"): return
        if not (categoria_id := config.get("categoria_id")) or not (category := member.guild.get_channel(categoria_id)):
            # Silencioso se não configurado
            return
        
        if (cargo_id := config.get("cargo_id")) and not any(role.id == cargo_id for role in member.roles):
            try:
                await member.move_to(None, reason="TempCall: Sem permissão de cargo.")
            except disnake.HTTPException: pass
            return
            
        try:
            temp_vc = await category.create_voice_channel(name=f"Call de {member.display_name}", reason="Canal de Voz Temporário")
            await member.move_to(temp_vc)

            text_channel = None
            if config.get("ativo", False): # Se o painel estiver ativo nas configs
                overwrites = { member.guild.default_role: disnake.PermissionOverwrite(read_messages=False), member: disnake.PermissionOverwrite(read_messages=True, send_messages=True) }
                text_channel = await category.create_text_channel(name=f"painel-{member.name.lower()}", overwrites=overwrites, reason="Painel da Call Temporária")
                embed = disnake.Embed(title=f"Painel de Controle - {temp_vc.name}", description="Use o menu abaixo para gerenciar seu canal.", color=disnake.Color.blurple())
                select_menu = disnake.ui.StringSelect(custom_id=f"tempcall_control_{temp_vc.id}", placeholder="Escolha uma opção...", options=[
                        disnake.SelectOption(label="Mudar Nome", value="rename", emoji="✏️"),
                        disnake.SelectOption(label="Alterar Limite", value="limit", emoji="👥"),
                        disnake.SelectOption(label="Trancar/Destrancar Canal", value="lock", emoji="🔒"),
                    ])
                await text_channel.send(member.mention, embed=embed, components=[select_menu])
            
            self.active_temp_calls[temp_vc.id] = {"owner_id": member.id, "text_channel_id": text_channel.id if text_channel else None}
        except Exception:
            try:
                await member.move_to(None)
            except disnake.HTTPException: pass
    
    @commands.Cog.listener("on_dropdown")
    async def temp_call_dropdown_handler(self, inter: disnake.MessageInteraction):
        # A ID personalizada está no objeto 'component' da interação para dropdowns
        if not inter.component.custom_id.startswith("tempcall_control_"): return
        
        vc_id = int(inter.component.custom_id.split('_')[2])
        if vc_id not in self.active_temp_calls or self.active_temp_calls[vc_id]["owner_id"] != inter.author.id:
            return await inter.response.send_message("Você não é o dono desta call ou ela não tem um painel ativo.", ephemeral=True)
            
        action = inter.values[0]
        if action == "rename":
            await inter.response.send_modal(title="Novo nome da Call", custom_id=f"tempcall_rename_{vc_id}", components=[disnake.ui.TextInput(label="Nome", custom_id="new_name", required=True)])
        elif action == "limit":
            await inter.response.send_modal(title="Novo limite de usuários", custom_id=f"tempcall_limit_{vc_id}", components=[disnake.ui.TextInput(label="Limite (0 para ilimitado)", custom_id="new_limit", required=True)])
        elif action == "lock":
            await inter.response.defer(ephemeral=True)
            voice_channel = inter.guild.get_channel(vc_id)
            if not voice_channel: return await inter.followup.send("Call não existe mais.", ephemeral=True)
            
            current_perms = voice_channel.overwrites_for(inter.guild.default_role)
            if current_perms.connect is False:
                await voice_channel.set_permissions(inter.guild.default_role, connect=None)
                await inter.followup.send("🔓 Canal destrancado.", ephemeral=True)
            else:
                await voice_channel.set_permissions(inter.guild.default_role, connect=False)
                await inter.followup.send("🔒 Canal trancado.", ephemeral=True)
            
    # ================================================================================= #
    #                       FUNÇÕES DO SISTEMA DE FORMULÁRIO (INTOCADAS)
    # ================================================================================= #
    
    async def on_form_modal_submit(self, inter: disnake.ModalInteraction):
        form_id = inter.custom_id.replace("submit_form_modal_", "")
        formularios = carregar_json("Database/Comunidade/formularios.json")
        form_data = formularios.get(form_id)
        if not form_data: return await inter.response.send_message("Este formulário não existe mais.", ephemeral=True)

        await inter.response.defer(ephemeral=True)
        questions = form_data.get("perguntas", [])
        answers = [inter.text_values.get(f"form_q_{i}") for i in range(len(questions))]
        await self._enviar_log_formulario(inter.guild, form_id, inter.author, questions, answers)
        await inter.followup.send("✅ Seu formulário foi enviado com sucesso para análise!", ephemeral=True)

    async def on_topic_form_message(self, message: disnake.Message):
        state = self.active_topic_forms[message.author.id]
        try: await message.delete()
        except disnake.Forbidden: pass

        state["answers"].append(message.content)
        state["question_index"] += 1
        
        formularios = carregar_json("Database/Comunidade/formularios.json")
        form_data = formularios.get(state["form_id"])
        questions = form_data.get("perguntas", [])
        bot_message = await message.channel.fetch_message(state["message_id"])

        if state["question_index"] < len(questions):
            next_question = questions[state["question_index"]]
            embed = bot_message.embeds[0]; embed.title = f"Pergunta {state['question_index'] + 1}/{len(questions)}"; embed.description = next_question
            await bot_message.edit(embed=embed)
        else:
            embed = bot_message.embeds[0]; embed.title = "Formulário Concluído!"; embed.description = "Obrigado! Sua aplicação foi enviada e este tópico será fechado em breve."
            await bot_message.edit(embed=embed, components=None)
            await self._enviar_log_formulario(message.guild, state["form_id"], message.author, questions, state["answers"])
            del self.active_topic_forms[message.author.id]
            await asyncio.sleep(20)
            await message.channel.edit(archived=True, locked=True)

    async def on_form_button_click(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id
        
        if custom_id.startswith("open_form_"):
            parts = custom_id.split('_'); form_type = parts[2]; form_id = parts[3]
            formularios = carregar_json("Database/Comunidade/formularios.json"); form_data = formularios.get(form_id)
            
            if not form_data: return await inter.response.send_message("Este formulário não existe mais.", ephemeral=True)
            if not form_data.get("perguntas"): return await inter.response.send_message("Este formulário está em manutenção (sem perguntas) e não pode ser respondido.", ephemeral=True)

            if form_type == "modal":
                modal_components = [disnake.ui.TextInput(label=pergunta[:45], custom_id=f"form_q_{i}", style=disnake.TextInputStyle.long) for i, pergunta in enumerate(form_data["perguntas"])]
                await inter.response.send_modal(title=form_data.get("embed", {}).get("title", "Formulário")[:45], custom_id=f"submit_form_modal_{form_id}", components=modal_components)
            
            elif form_type == "topic":
                if inter.author.id in self.active_topic_forms: return await inter.response.send_message("Você já tem um formulário em andamento.", ephemeral=True)
                await inter.response.defer(ephemeral=True)
                try:
                    thread = await inter.channel.create_thread(name=f"Formulário - {inter.author.name}", type=disnake.ChannelType.private_thread)
                except disnake.Forbidden:
                    return await inter.followup.send("Não tenho permissão para criar tópicos neste canal.", ephemeral=True)

                embed = disnake.Embed(title="Iniciando Formulário", description=f"Olá {inter.author.mention}, bem-vindo(a)! Clique abaixo para começar.", color=disnake.Color.green())
                start_button = disnake.ui.Button(label="Começar", style=disnake.ButtonStyle.success, custom_id=f"form_topic_start_{form_id}_{inter.author.id}")
                msg = await thread.send(content=inter.author.mention, embed=embed, components=[start_button])
                
                self.active_topic_forms[inter.author.id] = {"form_id": form_id, "question_index": 0, "answers": [], "thread_id": thread.id, "message_id": msg.id}
                await inter.followup.send(f"Seu formulário foi iniciado em {thread.mention}!", ephemeral=True)

        elif custom_id.startswith("form_topic_start_"):
            parts = custom_id.split('_'); form_id, user_id = parts[3], int(parts[4])
            if inter.author.id != user_id: return await inter.response.send_message("Este formulário não é para você.", ephemeral=True)
            
            formularios = carregar_json("Database/Comunidade/formularios.json"); form_data = formularios.get(form_id, {}); questions = form_data.get("perguntas", [])
            if not questions: return await inter.response.edit_message(content="Este formulário não tem perguntas.", embed=None, components=None)

            first_question = questions[0]; embed = inter.message.embeds[0]; embed.title = f"Pergunta 1/{len(questions)}"; embed.description = first_question
            await inter.response.edit_message(embed=embed, components=None)

        elif custom_id.startswith("form_approve_") or custom_id.startswith("form_refuse_"):
            if not verificar_permissao(inter.author.id): return await inter.response.send_message("Você não tem permissão para esta ação.", ephemeral=True)
            await inter.response.defer()

            parts = custom_id.split('_'); action = parts[1]; form_id = parts[2]; applicant_id = int(parts[3])
            applicant = inter.guild.get_member(applicant_id)
            if not applicant: return await inter.followup.send("Membro não encontrado.", ephemeral=True)

            formularios = carregar_json("Database/Comunidade/formularios.json"); form_data = formularios.get(form_id)
            role_id = form_data.get("cargo_aprovado") if form_data else None; role = inter.guild.get_role(role_id) if role_id else None
            original_embed = inter.message.embeds[0]
            
            if action == "approve":
                original_embed.color = disnake.Color.green(); original_embed.title = "✅ Formulário APROVADO"
                original_embed.add_field(name="Aprovado por", value=inter.author.mention, inline=False)
                dm_message = "Parabéns! Seu formulário foi aprovado."
                if role:
                    try:
                        await applicant.add_roles(role, reason=f"Aprovado em formulário por {inter.author.name}")
                        dm_message += f" Você recebeu o cargo **{role.name}**."
                    except disnake.Forbidden: await inter.followup.send(f"Não tenho permissão para dar o cargo `{role.name}`.", ephemeral=True)
                try: await applicant.send(dm_message)
                except disnake.Forbidden: pass
            
            else: # refuse
                original_embed.color = disnake.Color.red(); original_embed.title = "❌ Formulário RECUSADO"
                original_embed.add_field(name="Recusado por", value=inter.author.mention, inline=False)
                try: await applicant.send("Infelizmente seu formulário foi recusado.")
                except disnake.Forbidden: pass

            await inter.message.edit(embed=original_embed, components=None)
            await inter.followup.send("Ação concluída.", ephemeral=True)

    # ================================================================================= #
    #                       FUNÇÕES DOS NOVOS SISTEMAS
    # ================================================================================= #

    async def handle_key_redemption(self, message: disnake.Message):
        key_attempt = message.content.strip()
        config, all_keys = carregar_json("Database/Comunidade/keys.json"), carregar_json("Database/Comunidade/generated_keys.json", [])
        log_channel = self.bot.get_channel(config.get("canal_logs_id"))
        await message.delete()
        if key_attempt in all_keys:
            if not (role := message.guild.get_role(config.get("cargo_id"))):
                embed_err = disnake.Embed(description=f"{warn} Cargo de recompensa não configurado. Contate um administrador.", color=disnake.Color.orange())
                return await message.channel.send(embed=embed_err, delete_after=5)
            try:
                await message.author.add_roles(role, reason=f"Resgate de Key")
                all_keys.remove(key_attempt); salvar_json("Database/Comunidade/generated_keys.json", all_keys)
                
                embed_success = disnake.Embed(title=f"{positivo} Key Resgatada com Sucesso!", description=f"Parabéns {message.author.mention}! Você resgatou uma key e recebeu o cargo {role.mention}.", color=0x2ecc71)
                embed_success.add_field(name=f"{cadeado} Key Utilizada", value=f"```\n{key_attempt}\n```")
                embed_success.set_thumbnail(url=message.author.display_avatar.url)
                embed_success.set_footer(text=f"Sistema de Recompensas • {disnake.utils.utcnow().strftime('%H:%M')}", icon_url=self.bot.user.display_avatar.url)
                await message.channel.send(embed=embed_success, delete_after=10)
                
                if log_channel: 
                    embed_log = disnake.Embed(title=f"{positivo} Resgate (Sucesso)", color=0x2ecc71)
                    embed_log.add_field(name=f"{user} Usuário", value=f"{message.author.mention} (`{message.author.id}`)", inline=True)
                    embed_log.add_field(name=f"{cargo} Cargo", value=role.mention, inline=True)
                    embed_log.add_field(name=f"{cadeado} Key", value=f"`{key_attempt}`", inline=False)
                    embed_log.set_thumbnail(url=message.author.display_avatar.url)
                    embed_log.set_footer(text=f"ID do Usuário: {message.author.id}")
                    embed_log.timestamp = disnake.utils.utcnow()
                    await log_channel.send(embed=embed_log)
            except disnake.Forbidden:
                embed_no_perm = disnake.Embed(description=f"{negativo} Não tenho permissão para gerenciar seus cargos. Verifique a hierarquia dos cargos.", color=disnake.Color.red())
                await message.channel.send(embed=embed_no_perm, delete_after=5)
        else:
            embed_invalid = disnake.Embed(title=f"{negativo} Key Inválida ou Expirada", description=f"{message.author.mention}, a key informada não existe ou já foi utilizada.", color=0xff4757)
            await message.channel.send(embed=embed_invalid, delete_after=10)
            if log_channel:
                embed_log_fail = disnake.Embed(title=f"{warn} Tentativa (Falha)", color=0xff4757)
                embed_log_fail.add_field(name=f"{user} Usuário", value=f"{message.author.mention} (`{message.author.id}`)", inline=True)
                embed_log_fail.add_field(name=f"{cadeado} Tentativa", value=f"`{key_attempt}`", inline=True)
                embed_log_fail.set_thumbnail(url=message.author.display_avatar.url)
                embed_log_fail.set_footer(text=f"ID do Usuário: {message.author.id}")
                embed_log_fail.timestamp = disnake.utils.utcnow()
                await log_channel.send(embed=embed_log_fail)

    # ================================================================================= #
    #                       FUNÇÕES DO NOVO SISTEMA DE KEYS
    # ================================================================================= #

    async def handle_key_redemption_button(self, inter: disnake.MessageInteraction):
        """Handler quando usuário clica no botão de resgatar key"""
        # Verificar se o sistema está ativo
        config = carregar_json("Database/Comunidade/keys_config.json")
        if not config.get("status", False):
            return await inter.response.send_message(f"{negativo} O sistema de keys está desativado.", ephemeral=True)
        
        # Verificar blacklist
        blacklist = config.get("blacklist", [])
        if any(entry.get("user_id") == inter.author.id for entry in blacklist):
            return await inter.response.send_message(f"{negativo} Você está na blacklist e não pode resgatar keys.", ephemeral=True)
        
        # Verificar se já tem acesso ativo
        acessos = carregar_json("Database/Comunidade/acessos_ativos.json")
        if str(inter.author.id) in acessos:
            return await inter.response.send_message(f"{warn} Você já possui um acesso ativo!", ephemeral=True)
        
        # Abrir modal para inserir a key
        await inter.response.send_modal(
            title="Resgatar Key",
            custom_id="modal_resgate_key",
            components=[
                disnake.ui.TextInput(
                    label="Sua Key",
                    custom_id="key_code",
                    placeholder="Digite sua key (ex: KEY-XXXXXXXX)",
                    max_length=50,
                    required=True
                )
            ]
        )

    async def handle_key_redemption_modal(self, inter: disnake.ModalInteraction):
        """Processa o modal de resgate de key"""
        key_code = inter.text_values["key_code"].strip().upper()
        
        # Carregar dados
        config = carregar_json("Database/Comunidade/keys_config.json")
        keys_ativas = carregar_json("Database/Comunidade/keys_ativas.json")
        acessos = carregar_json("Database/Comunidade/acessos_ativos.json")
        
        canal_logs = self.bot.get_channel(config.get("canal_logs_id")) if config.get("canal_logs_id") else None
        
        # Verificar se a key existe e não foi usada
        key_data = keys_ativas.get(key_code)
        
        if not key_data or key_data.get("usada"):
            # Log de tentativa falha
            if canal_logs:
                embed_log = disnake.Embed(title=f"{warn} Tentativa de Resgate (Falha)", color=0xff4757)
                embed_log.add_field(name=f"{user} Usuário", value=f"{inter.author.mention} (`{inter.author.id}`)", inline=False)
                embed_log.add_field(name=f"{cadeado} Key", value=f"`{key_code}`", inline=False)
                embed_log.add_field(name=f"{negativo} Motivo", value="Key inválida ou já utilizada", inline=False)
                embed_log.set_thumbnail(url=inter.author.display_avatar.url)
                embed_log.timestamp = disnake.utils.utcnow()
                await canal_logs.send(embed=embed_log)
            
            return await inter.response.send_message(
                f"{negativo} Key inválida ou já foi utilizada!",
                ephemeral=True
            )
        
        # Obter cargo
        cargo = inter.guild.get_role(key_data["cargo_id"])
        if not cargo:
            return await inter.response.send_message(
                f"{negativo} Cargo configurado para esta key não encontrado!",
                ephemeral=True
            )
        
        # Verificar se o usuário já tem o cargo
        if cargo in inter.author.roles:
            return await inter.response.send_message(
                f"{warn} Você já possui o cargo {cargo.mention}!",
                ephemeral=True
            )
        
        # Tudo ok, mostrar confirmação
        expiracao = key_data.get("expiracao_dias", 0)
        exp_text = f"{expiracao} dias" if expiracao > 0 else "Permanente"
        
        embed = disnake.Embed(
            title=f"{check} Confirmar Resgate",
            description="Revise as informações antes de confirmar:",
            color=0x2ecc71
        )
        embed.add_field(name=f"{cargo} Cargo", value=cargo.mention, inline=True)
        embed.add_field(name=f"{clock} Duração", value=exp_text, inline=True)
        
        await inter.response.edit_message(
            embed=embed,
            components=[
                disnake.ui.Button(
                    label="Confirmar Resgate",
                    emoji=positivo,
                    style=disnake.ButtonStyle.success,
                    custom_id=f"resgate_confirmar_{key_code}"
                ),
                disnake.ui.Button(
                    label="Cancelar",
                    emoji=negativo,
                    style=disnake.ButtonStyle.danger,
                    custom_id="resgate_cancelar"
                )
            ]
        )

    async def confirmar_resgate_key(self, inter: disnake.MessageInteraction):
        """Confirma o resgate da key e adiciona o cargo"""
        key_code = inter.component.custom_id.replace("resgate_confirmar_", "")
        
        # Carregar dados
        config = carregar_json("Database/Comunidade/keys_config.json")
        keys_ativas = carregar_json("Database/Comunidade/keys_ativas.json")
        acessos = carregar_json("Database/Comunidade/acessos_ativos.json")
        
        key_data = keys_ativas.get(key_code)
        if not key_data:
            return await inter.response.send_message(f"{negativo} Key não encontrada!", ephemeral=True)
        
        cargo = inter.guild.get_role(key_data["cargo_id"])
        if not cargo:
            return await inter.response.send_message(f"{negativo} Cargo não encontrado!", ephemeral=True)
        
        canal_logs = self.bot.get_channel(config.get("canal_logs_id")) if config.get("canal_logs_id") else None
        
        try:
            # Adicionar cargo
            await inter.author.add_roles(cargo, reason=f"Resgate de Key: {key_code}")
            
            # Marcar key como usada
            keys_ativas[key_code]["usada"] = True
            keys_ativas[key_code]["usada_por"] = inter.author.id
            keys_ativas[key_code]["usada_em"] = datetime.utcnow().isoformat()
            salvar_json("Database/Comunidade/keys_ativas.json", keys_ativas)
            
            # Registrar acesso
            expiracao_dias = key_data.get("expiracao_dias", 0)
            expira_em = None
            if expiracao_dias > 0:
                expira_em = (datetime.utcnow() + timedelta(days=expiracao_dias)).isoformat()
            
            acessos[str(inter.author.id)] = {
                "cargo_id": key_data["cargo_id"],
                "key": key_code,
                "resgatado_em": datetime.utcnow().isoformat(),
                "expira_em": expira_em
            }
            salvar_json("Database/Comunidade/acessos_ativos.json", acessos)
            
            # Embed de sucesso
            embed_success = disnake.Embed(
                title=f"{positivo} Key Resgatada com Sucesso!",
                description=f"Parabéns {inter.author.mention}! Você resgatou uma key e recebeu o cargo {cargo.mention}.",
                color=0x2ecc71
            )
            embed_success.add_field(name=f"{cadeado} Key", value=f"`{key_code}`", inline=False)
            if expira_em:
                exp_date = datetime.fromisoformat(expira_em)
                embed_success.add_field(name=f"{clock} Expira em", value=f"<t:{int(exp_date.timestamp())}:R>", inline=False)
            else:
                embed_success.add_field(name=f"{ligado} Duração", value="Permanente", inline=False)
            embed_success.set_thumbnail(url=inter.author.display_avatar.url)
            
            await inter.response.edit_message(embed=embed_success, components=[])
            
            # Log de sucesso
            if canal_logs:
                embed_log = disnake.Embed(title=f"{positivo} Key Resgatada", color=0x2ecc71)
                embed_log.add_field(name=f"{user} Usuário", value=f"{inter.author.mention} (`{inter.author.id}`)", inline=True)
                embed_log.add_field(name=f"{cargo} Cargo", value=cargo.mention, inline=True)
                embed_log.add_field(name=f"{cadeado} Key", value=f"`{key_code}`", inline=False)
                if expira_em:
                    embed_log.add_field(name=f"{clock} Expira em", value=f"<t:{int(datetime.fromisoformat(expira_em).timestamp())}:R>", inline=False)
                embed_log.set_thumbnail(url=inter.author.display_avatar.url)
                embed_log.timestamp = disnake.utils.utcnow()
                await canal_logs.send(embed=embed_log)
            
        except disnake.Forbidden:
            await inter.response.send_message(
                f"{negativo} Não tenho permissão para adicionar o cargo! Verifique a hierarquia dos cargos.",
                ephemeral=True
            )

    async def verificar_expiracoes(self):
        """Verifica e remove cargos expirados (chamar periodicamente)"""
        acessos = carregar_json("Database/Comunidade/acessos_ativos.json")
        config = carregar_json("Database/Comunidade/keys_config.json")
        canal_logs = self.bot.get_channel(config.get("canal_logs_id")) if config.get("canal_logs_id") else None
        
        agora = datetime.utcnow()
        expirados = []
        
        for user_id, acesso in list(acessos.items()):
            if acesso.get("expira_em"):
                expira_em = datetime.fromisoformat(acesso["expira_em"])
                if agora >= expira_em:
                    expirados.append((user_id, acesso))
        
        for user_id, acesso in expirados:
            # Remover cargo em todos os guilds
            for guild in self.bot.guilds:
                member = guild.get_member(int(user_id))
                if member:
                    cargo = guild.get_role(acesso["cargo_id"])
                    if cargo and cargo in member.roles:
                        try:
                            await member.remove_roles(cargo, reason="Key expirada")
                            
                            # Embed de expiração
                            embed_exp = disnake.Embed(
                                title=f"{warn} Acesso Expirado",
                                description=f"O acesso do usuário {member.mention} ao cargo {cargo.mention} expirou e foi removido automaticamente.",
                                color=0xe74c3c
                            )
                            embed_exp.add_field(name=f"{user} Usuário", value=f"{member.name} (`{user_id}`)", inline=True)
                            embed_exp.add_field(name=f"{cargo} Cargo Removido", value=cargo.mention, inline=True)
                            embed_exp.timestamp = disnake.utils.utcnow()
                            
                            if canal_logs:
                                await canal_logs.send(embed=embed_exp)
                            
                        except disnake.Forbidden:
                            pass
            
            # Remover do acessos ativos
            del acessos[user_id]
        
        if expirados:
            salvar_json("Database/Comunidade/acessos_ativos.json", acessos)

    async def temp_call_modal_handler(self, inter: disnake.ModalInteraction):
        await inter.response.defer(ephemeral=True)
        vc_id = int(inter.custom_id.split('_')[2])
        if vc_id not in self.active_temp_calls or self.active_temp_calls[vc_id]["owner_id"] != inter.author.id: return
        if not (voice_channel := inter.guild.get_channel(vc_id)): return
        action = inter.custom_id.split('_')[1]
        if action == "rename":
            await voice_channel.edit(name=inter.text_values["new_name"]); await inter.followup.send(f"Nome alterado.", ephemeral=True)
        elif action == "limit":
            try:
                new_limit = int(inter.text_values["new_limit"])
                if not 0 <= new_limit <= 99: raise ValueError
                await voice_channel.edit(user_limit=new_limit); await inter.followup.send(f"Limite alterado.", ephemeral=True)
            except ValueError: await inter.followup.send("Insira um número válido (0-99).", ephemeral=True)

def setup(bot: commands.Bot):
    bot.add_cog(CogComunidade(bot))