import disnake
from disnake.ext import commands, tasks
from datetime import *
import json
import asyncio

from Functions.CarregarEmojis import *

def ObterDatabase():
    try:
        with open("Database/Server/canais.json", "r", encoding="utf-8-sig") as f:
            db = json.load(f)
            return db
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

class EventsOnRegister(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.audit_task.start()

    def _get_general_logs_channel(self, guild: disnake.Guild):
        try:
            db = ObterDatabase()
            canal_id = db.get("logs") or db.get("registroauditoria")
            if not canal_id:
                return None
            return guild.get_channel(int(canal_id))
        except Exception:
            return None

    async def _send_general_log(self, guild: disnake.Guild, embed: disnake.Embed, components=None):
        canal = self._get_general_logs_channel(guild)
        if not canal:
            return
        try:
            await canal.send(embed=embed, components=components)
        except Exception:
            return
        
    def cog_unload(self):
        self.audit_task.cancel()

    @tasks.loop(seconds=10)
    async def audit_task(self):
        try:
            db = ObterDatabase()
            canal_id = db.get("registroauditoria", {})
            if not canal_id:
                return

            canal = self.bot.get_channel(int(canal_id))
            if not canal:
                return

            guild = self.bot.get_guild(canal.guild.id)
            if not guild:
                return

            try:
                async for entry in guild.audit_logs(limit=1):
                    if entry.created_at > datetime.now(tz=entry.created_at.tzinfo) - timedelta(seconds=10):  # Alteração recente
                        # Evita duplicar logs: essas ações já possuem logs específicos neste arquivo
                        ignored_actions = {
                            disnake.AuditLogAction.member_role_update,
                            disnake.AuditLogAction.member_update,
                            disnake.AuditLogAction.ban,
                            disnake.AuditLogAction.unban,
                            disnake.AuditLogAction.kick,
                            disnake.AuditLogAction.channel_create,
                            disnake.AuditLogAction.channel_update,
                            disnake.AuditLogAction.channel_delete,
                            disnake.AuditLogAction.role_create,
                            disnake.AuditLogAction.role_update,
                            disnake.AuditLogAction.role_delete,
                            disnake.AuditLogAction.webhook_create,
                            disnake.AuditLogAction.webhook_update,
                            disnake.AuditLogAction.webhook_delete,
                            disnake.AuditLogAction.emoji_create,
                            disnake.AuditLogAction.emoji_update,
                            disnake.AuditLogAction.emoji_delete,
                            disnake.AuditLogAction.sticker_create,
                            disnake.AuditLogAction.sticker_update,
                            disnake.AuditLogAction.sticker_delete,
                        }
                        if getattr(entry, "action", None) in ignored_actions:
                            return

                        action_name = entry.action.name.replace("_", " ").title() if getattr(entry, "action", None) else "Desconhecido"
                        user_mention = entry.user.mention if getattr(entry, "user", None) else "Desconhecido"
                        user_id = getattr(entry.user, "id", "?") if getattr(entry, "user", None) else "?"

                        embed = disnake.Embed(
                            title=f"{warn} Alteração detectada",
                            description=(
                                "Este canal foi configurado para registrar alterações no servidor.\n\n"
                                f"- **Mudança:** `{action_name}`\n"
                                f"- **Quem fez:** {user_mention} (`{user_id}`)"
                            ),
                            timestamp=datetime.now(),
                            color=disnake.Color.orange()
                        )
                        try:
                            embed.set_author(name=str(entry.user), icon_url=entry.user.display_avatar.url)
                        except Exception:
                            pass
                        embed.set_footer(text=guild.name)
                        await canal.send(embed=embed)
            except Exception as e:
                print(f"Erro ao acessar o registro de auditoria: {e}")
        except: pass

    @commands.Cog.listener()
    async def on_member_join(self, member):
        db = ObterDatabase()
        canal_id = db.get("logsentrada", None)
        if canal_id:
            canal = self.bot.get_channel(int(canal_id))
            if canal:
                member_count = member.guild.member_count or 0
                account_age_days = (datetime.now(timezone.utc) - member.created_at).days
                embed = disnake.Embed(
                    title=f"{positivo} Novo membro!",
                    description=(
                        f"{member.mention} Entrou no servidor!\n\n"
                        f"- **Membro n°:** `{member_count}`\n"
                        f"- **A conta possui:** `{account_age_days}` dia(s) de criação!"
                    ),
                    color=disnake.Color.green(),
                    timestamp=datetime.now()
                )
                embed.set_thumbnail(url=member.display_avatar.url)
                embed.set_footer(text=f"ID: {member.id}")
                await canal.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_ban(self, guild: disnake.Guild, user: disnake.User):
        try:
            await asyncio.sleep(1)
            entry = None
            async for log_entry in guild.audit_logs(limit=5, action=disnake.AuditLogAction.ban):
                if getattr(log_entry, "target", None) and getattr(log_entry.target, "id", None) == user.id:
                    entry = log_entry
                    break

            executor = getattr(entry, "user", None) if entry else None
            reason = getattr(entry, "reason", None) or "Não informado"

            embed = disnake.Embed(
                title=f"{negativo} Ban aplicado",
                description=(
                    f"**Usuário:** <@{user.id}> (`{user.id}`)\n"
                    f"**Responsável:** {executor.mention if executor else 'Desconhecido'} (`{getattr(executor, 'id', '?') if executor else '?'}`)\n"
                    f"**Motivo:** `{reason}`\n\n"
                    f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                ),
                color=disnake.Color.red(),
                timestamp=datetime.now(),
            )
            try:
                embed.set_thumbnail(url=user.display_avatar.url)
            except Exception:
                pass
            embed.set_footer(text=guild.name)
            await self._send_general_log(guild, embed)
        except Exception:
            return

    @commands.Cog.listener()
    async def on_member_unban(self, guild: disnake.Guild, user: disnake.User):
        try:
            await asyncio.sleep(1)
            entry = None
            async for log_entry in guild.audit_logs(limit=5, action=disnake.AuditLogAction.unban):
                if getattr(log_entry, "target", None) and getattr(log_entry.target, "id", None) == user.id:
                    entry = log_entry
                    break

            executor = getattr(entry, "user", None) if entry else None
            reason = getattr(entry, "reason", None) or "Não informado"

            embed = disnake.Embed(
                title=f"{positivo} Unban aplicado",
                description=(
                    f"**Usuário:** <@{user.id}> (`{user.id}`)\n"
                    f"**Responsável:** {executor.mention if executor else 'Desconhecido'} (`{getattr(executor, 'id', '?') if executor else '?'}`)\n"
                    f"**Motivo:** `{reason}`\n\n"
                    f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                ),
                color=disnake.Color.green(),
                timestamp=datetime.now(),
            )
            try:
                embed.set_thumbnail(url=user.display_avatar.url)
            except Exception:
                pass
            embed.set_footer(text=guild.name)
            await self._send_general_log(guild, embed)
        except Exception:
            return

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel: disnake.abc.GuildChannel):
        try:
            guild = channel.guild
            await asyncio.sleep(1)
            entry = None
            async for log_entry in guild.audit_logs(limit=5, action=disnake.AuditLogAction.channel_create):
                if getattr(log_entry, "target", None) and getattr(log_entry.target, "id", None) == channel.id:
                    entry = log_entry
                    break
            executor = getattr(entry, "user", None) if entry else None
            embed = disnake.Embed(
                title=f"{positivo} Canal criado",
                description=(
                    f"**Canal:** {channel.mention if hasattr(channel, 'mention') else channel.name} (`{channel.id}`)\n"
                    f"**Responsável:** {executor.mention if executor else 'Desconhecido'} (`{getattr(executor, 'id', '?') if executor else '?'}`)\n\n"
                    f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                ),
                color=disnake.Color.green(),
                timestamp=datetime.now(),
            )
            embed.set_footer(text=guild.name)
            await self._send_general_log(guild, embed)
        except Exception:
            return

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel: disnake.abc.GuildChannel):
        try:
            guild = channel.guild
            await asyncio.sleep(1)
            entry = None
            async for log_entry in guild.audit_logs(limit=5, action=disnake.AuditLogAction.channel_delete):
                if getattr(log_entry, "target", None) and getattr(log_entry.target, "id", None) == channel.id:
                    entry = log_entry
                    break
            executor = getattr(entry, "user", None) if entry else None
            embed = disnake.Embed(
                title=f"{negativo} Canal deletado",
                description=(
                    f"**Canal:** `{getattr(channel, 'name', 'desconhecido')}` (`{channel.id}`)\n"
                    f"**Responsável:** {executor.mention if executor else 'Desconhecido'} (`{getattr(executor, 'id', '?') if executor else '?'}`)\n\n"
                    f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                ),
                color=disnake.Color.red(),
                timestamp=datetime.now(),
            )
            embed.set_footer(text=guild.name)
            await self._send_general_log(guild, embed)
        except Exception:
            return

    @commands.Cog.listener()
    async def on_guild_channel_update(self, before: disnake.abc.GuildChannel, after: disnake.abc.GuildChannel):
        try:
            guild = after.guild

            try:
                if isinstance(after, (disnake.TextChannel, disnake.ForumChannel)):
                    before_ow = before.overwrites_for(guild.default_role)
                    after_ow = after.overwrites_for(guild.default_role)
                    before_send = getattr(before_ow, "send_messages", None)
                    after_send = getattr(after_ow, "send_messages", None)
                    before_view = getattr(before_ow, "view_channel", None)
                    after_view = getattr(after_ow, "view_channel", None)

                    before_create_pub = getattr(before_ow, "create_public_threads", None)
                    after_create_pub = getattr(after_ow, "create_public_threads", None)
                    before_create_priv = getattr(before_ow, "create_private_threads", None)
                    after_create_priv = getattr(after_ow, "create_private_threads", None)
                    before_send_threads = getattr(before_ow, "send_messages_in_threads", None)
                    after_send_threads = getattr(after_ow, "send_messages_in_threads", None)

                    perm_changed = False
                    if before_send != after_send and after_send in (True, False):
                        perm_changed = True
                    if before_view != after_view and after_view in (True, False):
                        perm_changed = True
                    if before_create_pub != after_create_pub and after_create_pub in (True, False):
                        perm_changed = True
                    if before_create_priv != after_create_priv and after_create_priv in (True, False):
                        perm_changed = True
                    if before_send_threads != after_send_threads and after_send_threads in (True, False):
                        perm_changed = True

                    if perm_changed:
                        await asyncio.sleep(1)
                        entry = None
                        async for log_entry in guild.audit_logs(limit=5, action=disnake.AuditLogAction.channel_update):
                            if getattr(log_entry, "target", None) and getattr(log_entry.target, "id", None) == after.id:
                                entry = log_entry
                                break
                        executor = getattr(entry, "user", None) if entry else None
                        reason = getattr(entry, "reason", None) or "Não informado"

                        title = None
                        icon = warn
                        color = disnake.Color.orange()
                        changed_txt = []
                        if isinstance(after, disnake.TextChannel) and before_send != after_send and after_send in (True, False):
                            is_locked = (after_send is False)
                            title = "Canal bloqueado (Lock)" if is_locked else "Canal desbloqueado (Unlock)"
                            color = disnake.Color.red() if is_locked else disnake.Color.green()
                            icon = negativo if is_locked else positivo
                            changed_txt.append(f"- **Enviar mensagens (@everyone):** `{before_send}` -> `{after_send}`")
                        if before_view != after_view and after_view in (True, False):
                            is_hidden = (after_view is False)
                            title = "Canal ocultado" if is_hidden else "Canal visível"
                            color = disnake.Color.red() if is_hidden else disnake.Color.green()
                            icon = negativo if is_hidden else positivo
                            changed_txt.append(f"- **Ver canal (@everyone):** `{before_view}` -> `{after_view}`")
                        if isinstance(after, disnake.ForumChannel):
                            if before_create_pub != after_create_pub and after_create_pub in (True, False):
                                changed_txt.append(f"- **Criar tópicos públicos (@everyone):** `{before_create_pub}` -> `{after_create_pub}`")
                            if before_create_priv != after_create_priv and after_create_priv in (True, False):
                                changed_txt.append(f"- **Criar tópicos privados (@everyone):** `{before_create_priv}` -> `{after_create_priv}`")
                            if before_send_threads != after_send_threads and after_send_threads in (True, False):
                                changed_txt.append(f"- **Enviar em tópicos (@everyone):** `{before_send_threads}` -> `{after_send_threads}`")

                        if not title:
                            title = "Permissões do canal alteradas"

                        embed = disnake.Embed(
                            title=f"{icon} {title}",
                            description=(
                                f"**Canal:** {after.mention} (`{after.id}`)\n"
                                f"**Responsável:** {executor.mention if executor else 'Desconhecido'} (`{getattr(executor, 'id', '?') if executor else '?'}`)\n"
                                f"**Motivo:** `{reason}`\n\n"
                                + ("\n".join(changed_txt) + "\n\n" if changed_txt else "")
                                + f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                            ),
                            color=color,
                            timestamp=datetime.now(),
                        )
                        embed.set_footer(text=guild.name)
                        await self._send_general_log(guild, embed)
            except Exception:
                pass

            # Outras edições comuns
            if getattr(before, "name", None) != getattr(after, "name", None):
                await asyncio.sleep(1)
                entry = None
                async for log_entry in guild.audit_logs(limit=5, action=disnake.AuditLogAction.channel_update):
                    if getattr(log_entry, "target", None) and getattr(log_entry.target, "id", None) == after.id:
                        entry = log_entry
                        break
                executor = getattr(entry, "user", None) if entry else None
                embed = disnake.Embed(
                    title=f"{warn} Canal editado",
                    description=(
                        f"**Canal:** {after.mention if hasattr(after, 'mention') else after.name} (`{after.id}`)\n"
                        f"**Responsável:** {executor.mention if executor else 'Desconhecido'} (`{getattr(executor, 'id', '?') if executor else '?'}`)\n\n"
                        f"- **Nome antes:** `{getattr(before, 'name', '')}`\n"
                        f"- **Nome depois:** `{getattr(after, 'name', '')}`\n\n"
                        f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                    ),
                    color=disnake.Color.orange(),
                    timestamp=datetime.now(),
                )
                embed.set_footer(text=guild.name)
                await self._send_general_log(guild, embed)
        except Exception:
            return

    @commands.Cog.listener()
    async def on_webhooks_update(self, channel: disnake.abc.GuildChannel):
        try:
            guild = channel.guild
            await asyncio.sleep(1)
            entry = None
            action_name = None
            for action in (disnake.AuditLogAction.webhook_create, disnake.AuditLogAction.webhook_update, disnake.AuditLogAction.webhook_delete):
                try:
                    async for log_entry in guild.audit_logs(limit=3, action=action):
                        entry = log_entry
                        action_name = action
                        break
                except Exception:
                    continue
                if entry:
                    break

            if not entry:
                return

            executor = getattr(entry, "user", None)
            reason = getattr(entry, "reason", None) or "Não informado"
            target = getattr(entry, "target", None)
            webhook_name = getattr(target, "name", None) or "Webhook"
            webhook_id = getattr(target, "id", None) or "?"

            if action_name == disnake.AuditLogAction.webhook_create:
                title = f"{positivo} Webhook criada"
                color = disnake.Color.green()
            elif action_name == disnake.AuditLogAction.webhook_delete:
                title = f"{negativo} Webhook deletada"
                color = disnake.Color.red()
            else:
                title = f"{warn} Webhook editada"
                color = disnake.Color.orange()

            embed = disnake.Embed(
                title=title,
                description=(
                    f"**Webhook:** `{webhook_name}` (`{webhook_id}`)\n"
                    f"**Canal:** {channel.mention if hasattr(channel, 'mention') else getattr(channel, 'name', 'desconhecido')} (`{channel.id}`)\n"
                    f"**Responsável:** {executor.mention if executor else 'Desconhecido'} (`{getattr(executor, 'id', '?') if executor else '?'}`)\n"
                    f"**Motivo:** `{reason}`\n\n"
                    f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                ),
                color=color,
                timestamp=datetime.now(),
            )
            embed.set_footer(text=guild.name)
            await self._send_general_log(guild, embed)
        except Exception:
            return

    @commands.Cog.listener()
    async def on_guild_emojis_update(self, guild: disnake.Guild, before, after):
        try:
            await asyncio.sleep(1)
            before_ids = {e.id for e in before}
            after_ids = {e.id for e in after}

            created = [e for e in after if e.id not in before_ids]
            deleted = [e for e in before if e.id not in after_ids]

            action = None
            if created:
                action = disnake.AuditLogAction.emoji_create
            elif deleted:
                action = disnake.AuditLogAction.emoji_delete
            else:
                action = disnake.AuditLogAction.emoji_update

            entry = None
            try:
                async for log_entry in guild.audit_logs(limit=3, action=action):
                    entry = log_entry
                    break
            except Exception:
                entry = None

            executor = getattr(entry, "user", None) if entry else None
            reason = getattr(entry, "reason", None) or "Não informado"

            if created:
                title = f"{positivo} Emoji adicionada"
                color = disnake.Color.green()
                emoji_list = " | ".join([f"<:{e.name}:{e.id}>" for e in created][:10])
            elif deleted:
                title = f"{negativo} Emoji removida"
                color = disnake.Color.red()
                emoji_list = " | ".join([f"`:{e.name}:`" for e in deleted][:10])
            else:
                title = f"{warn} Emoji atualizada"
                color = disnake.Color.orange()
                emoji_list = "Alteração detectada"

            embed = disnake.Embed(
                title=title,
                description=(
                    f"**Emojis:** {emoji_list}\n"
                    f"**Responsável:** {executor.mention if executor else 'Desconhecido'} (`{getattr(executor, 'id', '?') if executor else '?'}`)\n"
                    f"**Motivo:** `{reason}`\n\n"
                    f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                ),
                color=color,
                timestamp=datetime.now(),
            )
            embed.set_footer(text=guild.name)
            await self._send_general_log(guild, embed)
        except Exception:
            return

    @commands.Cog.listener()
    async def on_guild_stickers_update(self, guild: disnake.Guild, before, after):
        try:
            await asyncio.sleep(1)
            before_ids = {s.id for s in before}
            after_ids = {s.id for s in after}

            created = [s for s in after if s.id not in before_ids]
            deleted = [s for s in before if s.id not in after_ids]

            action = None
            if created:
                action = disnake.AuditLogAction.sticker_create
            elif deleted:
                action = disnake.AuditLogAction.sticker_delete
            else:
                action = disnake.AuditLogAction.sticker_update

            entry = None
            try:
                async for log_entry in guild.audit_logs(limit=3, action=action):
                    entry = log_entry
                    break
            except Exception:
                entry = None

            executor = getattr(entry, "user", None) if entry else None
            reason = getattr(entry, "reason", None) or "Não informado"

            if created:
                title = f"{positivo} Sticker adicionada"
                color = disnake.Color.green()
                items = " | ".join([f"`{s.name}`" for s in created][:10])
            elif deleted:
                title = f"{negativo} Sticker removida"
                color = disnake.Color.red()
                items = " | ".join([f"`{s.name}`" for s in deleted][:10])
            else:
                title = f"{warn} Sticker atualizada"
                color = disnake.Color.orange()
                items = "Alteração detectada"

            embed = disnake.Embed(
                title=title,
                description=(
                    f"**Stickers:** {items}\n"
                    f"**Responsável:** {executor.mention if executor else 'Desconhecido'} (`{getattr(executor, 'id', '?') if executor else '?'}`)\n"
                    f"**Motivo:** `{reason}`\n\n"
                    f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                ),
                color=color,
                timestamp=datetime.now(),
            )
            embed.set_footer(text=guild.name)
            await self._send_general_log(guild, embed)
        except Exception:
            return

    @commands.Cog.listener()
    async def on_guild_role_create(self, role: disnake.Role):
        try:
            guild = role.guild
            await asyncio.sleep(1)
            entry = None
            async for log_entry in guild.audit_logs(limit=5, action=disnake.AuditLogAction.role_create):
                if getattr(log_entry, "target", None) and getattr(log_entry.target, "id", None) == role.id:
                    entry = log_entry
                    break
            executor = getattr(entry, "user", None) if entry else None
            embed = disnake.Embed(
                title=f"{positivo} Cargo criado",
                description=(
                    f"**Cargo:** {role.mention} (`{role.id}`)\n"
                    f"**Responsável:** {executor.mention if executor else 'Desconhecido'} (`{getattr(executor, 'id', '?') if executor else '?'}`)\n\n"
                    f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                ),
                color=disnake.Color.green(),
                timestamp=datetime.now(),
            )
            embed.set_footer(text=guild.name)
            await self._send_general_log(guild, embed)
        except Exception:
            return

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role: disnake.Role):
        try:
            guild = role.guild
            await asyncio.sleep(1)
            entry = None
            async for log_entry in guild.audit_logs(limit=5, action=disnake.AuditLogAction.role_delete):
                if getattr(log_entry, "target", None) and getattr(log_entry.target, "id", None) == role.id:
                    entry = log_entry
                    break
            executor = getattr(entry, "user", None) if entry else None
            embed = disnake.Embed(
                title=f"{negativo} Cargo deletado",
                description=(
                    f"**Cargo:** `{role.name}` (`{role.id}`)\n"
                    f"**Responsável:** {executor.mention if executor else 'Desconhecido'} (`{getattr(executor, 'id', '?') if executor else '?'}`)\n\n"
                    f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                ),
                color=disnake.Color.red(),
                timestamp=datetime.now(),
            )
            embed.set_footer(text=guild.name)
            await self._send_general_log(guild, embed)
        except Exception:
            return

    @commands.Cog.listener()
    async def on_guild_role_update(self, before: disnake.Role, after: disnake.Role):
        try:
            if before.name == after.name and before.color == after.color and before.permissions == after.permissions and before.hoist == after.hoist and before.mentionable == after.mentionable:
                return

            guild = after.guild
            await asyncio.sleep(1)
            entry = None
            async for log_entry in guild.audit_logs(limit=5, action=disnake.AuditLogAction.role_update):
                if getattr(log_entry, "target", None) and getattr(log_entry.target, "id", None) == after.id:
                    entry = log_entry
                    break
            executor = getattr(entry, "user", None) if entry else None

            changes = []
            if before.name != after.name:
                changes.append(f"- **Nome:** `{before.name}` -> `{after.name}`")
            if before.color != after.color:
                changes.append(f"- **Cor:** `{before.color}` -> `{after.color}`")
            if before.hoist != after.hoist:
                changes.append(f"- **Exibir separadamente:** `{before.hoist}` -> `{after.hoist}`")
            if before.mentionable != after.mentionable:
                changes.append(f"- **Mencionável:** `{before.mentionable}` -> `{after.mentionable}`")
            if before.permissions != after.permissions:
                try:
                    before_dict = before.permissions.to_dict()
                    after_dict = after.permissions.to_dict()
                    added = [k.replace('_', ' ') for k, v in after_dict.items() if v and not before_dict.get(k)]
                    removed = [k.replace('_', ' ') for k, v in before_dict.items() if v and not after_dict.get(k)]
                    if added:
                        changes.append(f"- **Permissões adicionadas:** `{', '.join(added[:12])}`")
                    if removed:
                        changes.append(f"- **Permissões removidas:** `{', '.join(removed[:12])}`")
                    if not added and not removed:
                        changes.append(f"- **Permissões:** `alteradas`")
                except Exception:
                    changes.append(f"- **Permissões:** `alteradas`")

            embed = disnake.Embed(
                title=f"{warn} Cargo editado",
                description=(
                    f"**Cargo:** {after.mention} (`{after.id}`)\n"
                    f"**Responsável:** {executor.mention if executor else 'Desconhecido'} (`{getattr(executor, 'id', '?') if executor else '?'}`)\n\n"
                    + "\n".join(changes)
                    + f"\n\nHora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                ),
                color=disnake.Color.orange(),
                timestamp=datetime.now(),
            )
            embed.set_footer(text=guild.name)
            await self._send_general_log(guild, embed)
        except Exception:
            return

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        db = ObterDatabase()
        canal_id = db.get("logssaida", None)
        if canal_id:
            canal = self.bot.get_channel(int(canal_id))
            if canal:
                # Detecta kick via Audit Log (se existir) e envia como log geral
                try:
                    await asyncio.sleep(1)
                    kick_entry = None
                    async for entry in member.guild.audit_logs(limit=5, action=disnake.AuditLogAction.kick):
                        if getattr(entry, "target", None) and getattr(entry.target, "id", None) == member.id:
                            kick_entry = entry
                            break
                    if kick_entry:
                        executor = getattr(kick_entry, "user", None)
                        reason = getattr(kick_entry, "reason", None) or "Não informado"
                        embed_kick = disnake.Embed(
                            title=f"{negativo} Membro expulso (Kick)",
                            description=(
                                f"**Membro:** {member.mention} (`{member.id}`)\n"
                                f"**Responsável:** {executor.mention if executor else 'Desconhecido'} (`{getattr(executor, 'id', '?') if executor else '?'}`)\n"
                                f"**Motivo:** `{reason}`\n\n"
                                f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                            ),
                            color=disnake.Color.red(),
                            timestamp=datetime.now(),
                        )
                        try:
                            embed_kick.set_thumbnail(url=member.display_avatar.url)
                        except Exception:
                            pass
                        embed_kick.set_footer(text=member.guild.name)
                        await self._send_general_log(member.guild, embed_kick)
                except Exception:
                    pass

                member_count = member.guild.member_count or 0
                joined_at_ts = int(member.joined_at.timestamp()) if getattr(member, "joined_at", None) else None
                now_ts = int(datetime.now(timezone.utc).timestamp())
                roles_txt = " | ".join([r.mention for r in member.roles if not r.is_default()][:10])
                if not roles_txt:
                    roles_txt = "Nenhum"
                embed = disnake.Embed(
                    title=f"{negativo} Membro saiu!",
                    description=(
                        f"{member.mention} saiu do servidor!\n\n"
                        f"- **Membros atuais:** `{member_count}`\n"
                        + (f"- **Tempo no servidor:** <t:{joined_at_ts}:R>\n" if joined_at_ts else "")
                        + f"- **Cargos:** {roles_txt}\n"
                        + (f"- **Data de Entrada no Servidor:** <t:{joined_at_ts}:F>\n" if joined_at_ts else "")
                    ),
                    color=disnake.Color.red(),
                    timestamp=datetime.now()
                )
                embed.set_thumbnail(url=member.display_avatar.url)
                embed.set_footer(text=f"ID: {member.id}")
                await canal.send(embed=embed)

    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot:
            return
            
        db = ObterDatabase()
        canal_id = db.get("logsdeletados", None)
        if canal_id:
            canal = self.bot.get_channel(int(canal_id))
            if canal:
                autor_txt = f"{message.author.mention} ({message.author.display_name})"
                canal_txt = f"{message.channel.mention}"
                conteudo_txt = message.content or ""
                if len(conteudo_txt) > 1200:
                    conteudo_txt = conteudo_txt[:1200] + "..."

                embed = disnake.Embed(
                    title=f"{negativo} Mensagem apagada",
                    description=(
                        f"**Autor:** {autor_txt}\n"
                        f"**Canal:** {canal_txt}\n\n"
                        f"- **Conteúdo:**\n"
                        f"```{conteudo_txt}```\n"
                        f"Hora da exclusão • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                    ),
                    color=disnake.Color.red(),
                    timestamp=datetime.now(),
                )
                if message.attachments:
                    embed.add_field(name="Anexos", value=f"`{len(message.attachments)}`", inline=True)

                components = [
                    disnake.ui.Button(label="Ir ao Canal", style=disnake.ButtonStyle.url, url=message.channel.jump_url, emoji=canalText)
                ]
                await canal.send(embed=embed, components=components)

    @commands.Cog.listener()
    async def on_member_update(self, before: disnake.Member, after: disnake.Member):
        try:
            if not before or not after:
                return
            if not after.guild:
                return

            before_timeout = getattr(before, "communication_disabled_until", None)
            after_timeout = getattr(after, "communication_disabled_until", None)
            if before_timeout != after_timeout:
                db = ObterDatabase()
                canal_id = db.get("logs") or db.get("registroauditoria")
                if canal_id:
                    canal = self.bot.get_channel(int(canal_id))
                else:
                    canal = None

                if canal:
                    await asyncio.sleep(1)
                    executor = None
                    reason = None
                    try:
                        async for entry in after.guild.audit_logs(limit=5, action=disnake.AuditLogAction.member_update):
                            if getattr(entry, "target", None) and getattr(entry.target, "id", None) == after.id:
                                executor = getattr(entry, "user", None)
                                reason = getattr(entry, "reason", None)
                                break
                    except Exception:
                        pass

                    executor_txt = executor.mention if executor else "Desconhecido"
                    executor_id = getattr(executor, "id", "?") if executor else "?"
                    reason_txt = reason if reason else "Não informado"

                    if after_timeout is not None:
                        until_ts = int(after_timeout.timestamp())
                        embed = disnake.Embed(
                            title=f"{negativo} Membro silenciado (Timeout)",
                            description=(
                                f"**Membro:** {after.mention} (`{after.id}`)\n"
                                f"**Responsável:** {executor_txt} (`{executor_id}`)\n"
                                f"**Motivo:** `{reason_txt}`\n\n"
                                f"**Expira em:** <t:{until_ts}:R>\n\n"
                                f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                            ),
                            color=disnake.Color.red(),
                            timestamp=datetime.now(),
                        )
                    else:
                        embed = disnake.Embed(
                            title=f"{positivo} Timeout removido",
                            description=(
                                f"**Membro:** {after.mention} (`{after.id}`)\n"
                                f"**Responsável:** {executor_txt} (`{executor_id}`)\n"
                                f"**Motivo:** `{reason_txt}`\n\n"
                                f"Hora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                            ),
                            color=disnake.Color.green(),
                            timestamp=datetime.now(),
                        )
                    try:
                        embed.set_thumbnail(url=after.display_avatar.url)
                    except Exception:
                        pass
                    embed.set_footer(text=after.guild.name)
                    await canal.send(embed=embed)

            before_roles = {r.id: r for r in getattr(before, "roles", []) if r and not r.is_default()}
            after_roles = {r.id: r for r in getattr(after, "roles", []) if r and not r.is_default()}

            added_ids = [rid for rid in after_roles.keys() if rid not in before_roles]
            removed_ids = [rid for rid in before_roles.keys() if rid not in after_roles]
            if not added_ids and not removed_ids:
                return

            db = ObterDatabase()
            canal_id = db.get("logs") or db.get("registroauditoria")
            if not canal_id:
                return
            canal = self.bot.get_channel(int(canal_id))
            if not canal:
                return

            await asyncio.sleep(1)
            executor = None
            reason = None
            try:
                async for entry in after.guild.audit_logs(limit=5, action=disnake.AuditLogAction.member_role_update):
                    if getattr(entry, "target", None) and getattr(entry.target, "id", None) == after.id:
                        executor = getattr(entry, "user", None)
                        reason = getattr(entry, "reason", None)
                        break
            except Exception:
                pass

            added_roles = [after_roles[rid] for rid in added_ids if rid in after_roles]
            removed_roles = [before_roles[rid] for rid in removed_ids if rid in before_roles]

            added_txt = " | ".join([r.mention for r in added_roles][:15])
            removed_txt = " | ".join([r.mention for r in removed_roles][:15])

            action_title = []
            if added_roles:
                action_title.append("Cargo adicionado")
            if removed_roles:
                action_title.append("Cargo removido")
            title = " / ".join(action_title) if action_title else "Alteração de cargos"

            color = disnake.Color.green() if added_roles and not removed_roles else disnake.Color.red() if removed_roles and not added_roles else disnake.Color.orange()
            icon = positivo if added_roles and not removed_roles else negativo if removed_roles and not added_roles else warn

            executor_txt = executor.mention if executor else "Desconhecido"
            executor_id = getattr(executor, "id", "?") if executor else "?"
            reason_txt = reason if reason else "Não informado"

            desc = (
                f"**Membro:** {after.mention} (`{after.id}`)\n"
                f"**Responsável:** {executor_txt} (`{executor_id}`)\n"
                f"**Motivo:** `{reason_txt}`\n\n"
            )
            if added_roles:
                desc += f"- **Adicionado:** {added_txt}\n"
            if removed_roles:
                desc += f"- **Removido:** {removed_txt}\n"
            desc += f"\nHora • {datetime.now().strftime('%d/%m/%Y %H:%M')}"

            embed = disnake.Embed(
                title=f"{icon} {title}",
                description=desc,
                color=color,
                timestamp=datetime.now(),
            )
            try:
                embed.set_thumbnail(url=after.display_avatar.url)
            except Exception:
                pass
            embed.set_footer(text=after.guild.name)

            await canal.send(embed=embed)
        except Exception:
            return

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        if not before or not after:
            return
        if getattr(before.author, "bot", False):
            return
        if before.content == after.content:
            return

        db = ObterDatabase()
        canal_id = db.get("logsedicao") or db.get("logsdeletados") or db.get("logs") or db.get("registroauditoria")
        if not canal_id:
            return
        canal = self.bot.get_channel(int(canal_id))
        if not canal:
            return

        autor_txt = f"{before.author.mention} ({before.author.display_name})"
        canal_txt = f"{before.channel.mention}" if getattr(before, "channel", None) else "# desconhecido"

        antes_txt = before.content or ""
        depois_txt = after.content or ""
        if len(antes_txt) > 900:
            antes_txt = antes_txt[:900] + "..."
        if len(depois_txt) > 900:
            depois_txt = depois_txt[:900] + "..."

        embed = disnake.Embed(
            title=f"{warn} Mensagem editada",
            description=(
                f"**Canal:** {canal_txt}\n"
                f"**Autor:** {autor_txt}\n\n"
                f"- **Antes:**\n"
                f"```{antes_txt}```\n\n"
                f"- **Depois:**\n"
                f"```{depois_txt}```\n\n"
                f"Hora da edição • {datetime.now().strftime('%d/%m/%Y %H:%M')}"
            ),
            color=disnake.Color.gold(),
            timestamp=datetime.now(),
        )

        components = [
            disnake.ui.Button(label="Ver Mensagem Editada", style=disnake.ButtonStyle.url, url=after.jump_url, emoji=link),
            disnake.ui.Button(label="Ir ao Canal", style=disnake.ButtonStyle.url, url=after.channel.jump_url, emoji=canalText),
        ]
        await canal.send(embed=embed, components=components)

    @audit_task.before_loop
    async def before_audit_task(self):
        await self.bot.wait_until_ready()

def setup(bot: commands.Bot):
    bot.add_cog(EventsOnRegister(bot))