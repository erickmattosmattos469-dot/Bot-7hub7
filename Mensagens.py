import json
import disnake
from disnake import *
from datetime import *

from Functions.CarregarEmojis import *

def ObterProduto(produtoID):
    with open("Database/Vendas/produtos.json", "r", encoding="utf-8-sig") as f:
        db = json.load(f)
        try:
            produto = db[produtoID]
        except:
            produto = None
        return produto

def ObterCampo(produtoID, campoID):
    with open("Database/Vendas/produtos.json", "r", encoding="utf-8-sig") as f:
        db = json.load(f)
        try:
            produto = db[produtoID]
            campo = produto["campos"][campoID]
        except:
            campo = None
        return campo

def ObterCarrinho(carrinhoID):
    with open("Database/Vendas/carrinhos.json", "r", encoding="utf-8-sig") as f:
        db = json.load(f)
        carrinho = db[carrinhoID]
        return carrinho

def ObterMensagemLogs(inter: disnake.CommandInteraction, type: str, carrinhoID):
    carrinho = ObterCarrinho(carrinhoID)

    buyer_id = None
    try:
        buyer_id = int(carrinho.get("server", {}).get("usuario"))
    except Exception:
        buyer_id = None

    buyer_member = None
    if buyer_id and getattr(inter, "guild", None):
        try:
            buyer_member = inter.guild.get_member(buyer_id)
        except Exception:
            buyer_member = None

    # --- Lógica de Agregação para Múltiplos Produtos ---
    desc_agregada = []
    if carrinho and carrinho.get('itens'):
        for item in carrinho['itens']:
            produto = ObterProduto(item['produtoID'])
            campo = ObterCampo(item['produtoID'], item['campoID'])
            if produto and campo:
                desc_agregada.append(f"{item['quantidade']}x {campo['nome']} - {produto['nome']}")
    
    info_pedido_str = " | ".join(desc_agregada) + f" | R${carrinho['info']['valorFinal']}"

    # Obter tema
    from Commands.Admin.Plugins.Carrinho import obter_config_e_tema
    _, theme_data = obter_config_e_tema()

    if type == "1":
        embed = disnake.Embed(
            title=f"{carrinho} Pedido solicitado",
            description=(
                "Seu pedido foi criado e agora está aguardando a confirmação do pagamento\n\n"
                "**Detalhes**\n"
                f"{info_pedido_str}\n\n"
                "**Forma de Pagamento**\n"
                f"Pix - {carrinho.get('info', {}).get('pagamento', {}).get('metodo', 'Semiautomático')}"
            ),
            color=disnake.Color.orange(),
            timestamp=datetime.now()
        )
        _buyer_for_author = buyer_member or getattr(inter, "user", None)
        embed.set_author(name=getattr(_buyer_for_author, "name", "Usuário"), icon_url=getattr(_buyer_for_author, "display_avatar", None))
        embed.set_footer(text=f"{inter.guild.name} #{carrinhoID[-4:]} • Hoje às {datetime.now().strftime('%H:%M')}", icon_url=inter.guild.icon)
        components = [
            disnake.ui.Button(label="Ir para carrinho", url=inter.channel.jump_url, emoji=caixa)
        ]

    elif type == "2":
        embed = disnake.Embed(
            title=f"{pix} Pagamento via PIX criado",
            description=(
                f"{positivo} **Ambiente Seguro**\n"
                f"Seu pagamento será processado em um ambiente 100% seguro e protegido.\n\n"
                f"{positivo} **Efetue o pagamento**\n"
                f"- Após o pagamento envie o comprovante"
            ),
            color=disnake.Color(0x00FFFF),
            timestamp=datetime.now()
        )

        itens_desc = []
        if carrinho and carrinho.get('itens'):
            for item in carrinho['itens']:
                produto = ObterProduto(item['produtoID'])
                campo = ObterCampo(item['produtoID'], item['campoID'])
                if produto and campo:
                    itens_desc.append(f"{item.get('quantidade', 1)}x {campo['nome']} - {produto['nome']}")

        total = 0.0
        try:
            total = float(carrinho.get('info', {}).get('valorFinal', 0) or 0)
        except (TypeError, ValueError):
            total = 0.0

        embed.add_field(
            name=f"{theme_data['emojis'].get('cart', '')} Produtos",
            value=("\n".join(itens_desc) if itens_desc else "Nenhum item"),
            inline=False,
        )
        embed.add_field(
            name=f"{theme_data['emojis'].get('money', '')} Total a pagar",
            value=f"```R$ {total:.2f}```",
            inline=False,
        )
        embed.add_field(
            name=f"{mensagem} Código copia e cola",
            value=f"```{carrinho['info']['pagamento'].get('copiacola', '')}```",
            inline=False,
        )

        embed.set_footer(text=f"{inter.guild.name} #{carrinhoID[-4:]} - Pagamento expira em 10 minutos.", icon_url=inter.guild.icon)
        _buyer_for_author = buyer_member or getattr(inter, "user", None)
        embed.set_author(name=getattr(_buyer_for_author, "name", "Usuário"), icon_url=getattr(_buyer_for_author, "display_avatar", None))
        qr_url = carrinho['info']['pagamento'].get('url')
        if qr_url:
            embed.set_image(url=qr_url)

        components = [
            disnake.ui.Button(
                label="Código copia e cola",
                emoji=f"{mensagem}",
                custom_id=f"CodigoCopiaCola_{carrinhoID}"
            ),
            disnake.ui.Button(style=disnake.ButtonStyle.grey, label="Voltar", emoji=voltar, custom_id=f"VoltarRevisaoCarrinho_{carrinhoID}"),
            disnake.ui.Button(style=disnake.ButtonStyle.green, label="Aprovar", emoji=theme_data['emojis']['positive'], custom_id=f"ConfirmarPagamentoManual_{carrinhoID}"),
            disnake.ui.Button(style=disnake.ButtonStyle.red, label="Cancelar", emoji=apagar, custom_id=f"CancelarCarrinho_{carrinhoID}")
        ]
    
    elif type == "3":
        embed = disnake.Embed(
            title=f"{positivo} Pagamento confirmado",
            description=(
                f"Usuário {(buyer_member.mention if buyer_member else 'desconhecido')} pagou `R$ {carrinho['info']['valorFinal']}` via PIX.\n\n"
                f"**Detalhes**\n"
                f"{info_pedido_str}\n\n"
                f"**Forma de Pagamento**\n"
                f"Pix - {carrinho.get('info', {}).get('pagamento', {}).get('metodo', 'Automático')}"
            ),
            timestamp=datetime.now(),
            color=disnake.Color(0x0be34c)
        )
        embed.set_footer(text=f"{inter.guild.name} #{carrinhoID[-4:]} • Hoje às {datetime.now().strftime('%H:%M')}", icon_url=inter.guild.icon)
        _buyer_for_author = buyer_member or getattr(inter, "user", None)
        embed.set_author(name=getattr(_buyer_for_author, "name", "Usuário"), icon_url=getattr(_buyer_for_author, "display_avatar", None))
        components = []

    elif type == "4":
        # Formatação para o Carrinho (estilo imagem do usuário)
        itens_formatados = []
        if carrinho and carrinho.get('itens'):
            for item in carrinho['itens']:
                prod = ObterProduto(item['produtoID'])
                camp = ObterCampo(item['produtoID'], item['campoID'])
                if prod and camp:
                    itens_formatados.append(f"1x {camp['nome']} - {prod['nome']}")
        
        carrinho_str = "\n".join(itens_formatados) if itens_formatados else "Nenhum item"

        embed = disnake.Embed(
            description=(
                f"{bag} **Entrega Realizada!**\n\n"
                f"O usuário **{(buyer_member.name if buyer_member else 'desconhecido')}** teve seu pedido entregue.\n\n"
                f"**Carrinho**\n"
                f"``` {carrinho_str} ```\n"
                f"**Valor pago**\n"
                f"``` R$ {float(carrinho['info']['valorFinal']):.2f} ```"
            ),
            color=disnake.Color.green(),
            timestamp=datetime.now()
        )
        # Autor do embed deve representar o comprador, não o administrador que aprovou
        if buyer_member is not None:
            embed.set_author(name=f"{buyer_member.name}", icon_url=getattr(buyer_member, "display_avatar", None))
        else:
            # Se não conseguir resolver o comprador, usa um autor genérico em vez do admin
            embed.set_author(name="Comprador", icon_url=None)
        embed.set_footer(text=f"{inter.guild.name} #{carrinhoID[-4:]} • Hoje às {datetime.now().strftime('%H:%M')}", icon_url=inter.guild.icon)
        
        # Botão de comprar conforme imagem
        comprar_url = None
        try:
            guild_id = carrinho.get("server", {}).get("guildID")
            carrinho_channel_id = carrinho.get("server", {}).get("carrinho")
            if guild_id and carrinho_channel_id:
                comprar_url = f"https://discord.com/channels/{guild_id}/{carrinho_channel_id}"
        except Exception:
            comprar_url = None
        if not comprar_url:
            comprar_url = inter.channel.jump_url
        components = [
            disnake.ui.Button(label="Comprar", emoji=link, url=comprar_url)
        ]

    elif type == "venda_realizada":
        embed = disnake.Embed(
            title="⚠️ Alteração detectada",
            description=(
                "Este canal foi configurado para registrar alterações no servidor.\n\n"
                f"• **Mudança:** `Venda Realizada`\n"
                f"• **Quem comprou:** {(buyer_member.mention if buyer_member else 'desconhecido')} ({buyer_id if buyer_id else 'N/A'})"
            ),
            color=disnake.Color.orange(),
            timestamp=datetime.now()
        )
        embed.set_footer(text=f"{inter.guild.name} • Hoje às {datetime.now().strftime('%H:%M')}", icon_url=inter.guild.icon)
        # Autor aqui também deve ser o comprador (quando disponível)
        if buyer_member is not None:
            buyer_disc = getattr(buyer_member, "discriminator", None)
            buyer_tag = f"{buyer_member.name}#{buyer_disc}" if buyer_disc else f"{buyer_member.name}"
            embed.set_author(name=buyer_tag, icon_url=getattr(buyer_member, "display_avatar", None))
        else:
            embed.set_author(name="Comprador", icon_url=None)
        components = []

    elif type == "blocked":
        embed = disnake.Embed(
            title=f"{bancoBloqueado} Banco bloqueado",
            description=f'O banco que você utilizou no pagamento foi bloqueado pela loja.\nPor causa disso, reembolsamos seu pagamento (`R${carrinho["info"]["valorFinal"]}`)\nCaso ocorreu algum engano, contate o suporte.',
            color=disnake.Color(0xe31e10),
            timestamp=datetime.now()
        )
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon)
        components = None
    
    elif type == "ticket":
        with open("Database/Server/cargos.json", "r", encoding='utf-8-sig') as db:
            cargos = json.load(db)
        with open("config.json", "r", encoding='utf-8-sig') as config:
            owner = json.load(config).get("owner")
            
        suporte = cargos.get("suporte")
        if not suporte: suporte = f"<@{owner}>" 
        else: suporte = f"<@&{suporte}>"
        content = f"{inter.user.mention} {suporte}"

        embed = disnake.Embed(
            title="Entrega não automática",
            description="Utilize o ticket atual para receber sua entrega.\nAbaixo estão as informações do carrinho.",
            color=disnake.Color(0x00FFFF),
            timestamp=datetime.now()
        )
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon)
        embed.add_field(
            name="Informações do pedido",
            value=f"```{info_pedido_str}```",
            inline=False
        )
        embed.add_field(
            name="ID do Pedido",
            value=f"`{carrinhoID}`"
        )
        embed.set_thumbnail(url="https://media.discordapp.net/attachments/1327815504865398854/1333664443258900583/a_d78e7542df8823e9c10eac06609d7473.gif")
        components = [
            disnake.ui.Button(style=disnake.ButtonStyle.red, label="Fechar", emoji=apagar, custom_id=f"CancelarCarrinho_{carrinhoID}")
        ]
    
    elif type == "indisponivel":
        embed = disnake.Embed(
            title=f"{carrinhoCancelado} Produto indisponível",
            description="Não foi possível separar seu pedido pois o estoque acabou, se o método de pagamento usado for extornável, seu dinheiro foi devolvido.",
            color=disnake.Color(0xe31e10),
            timestamp=datetime.now()
        )
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon)
        embed.add_field(
            name="ID da Compra",
            value=f"`{carrinhoID}`"
        )
        # Botão de Gerenciar Estoque é ambíguo em um carrinho de múltiplos produtos, então foi removido do log.
        components = []
    
    elif type == "carrinho_aberto":
        embed = disnake.Embed(
            title="⚠️ Alteração detectada",
            description=(
                "Este canal foi configurado para registrar alterações no servidor.\n\n"
                f"• **Mudança:** `Carrinho Aberto`\n"
                f"• **Quem fez:** {inter.user.mention} ({inter.user.id})\n"
                f"• **Produtos:** {info_pedido_str}"
            ),
            color=disnake.Color.blue(),
            timestamp=datetime.now()
        )
        embed.set_footer(text=f"{inter.guild.name} • Hoje às {datetime.now().strftime('%H:%M')}", icon_url=inter.guild.icon)
        embed.set_author(name=f"{inter.user.name}#{inter.user.discriminator}", icon_url=getattr(inter.user, "display_avatar", None))
        components = []

    elif type == "carrinho_fechado":
        if "expirado" in str(carrinhoID).lower():
            mudanca = "Carrinho Expirado"
        elif "sucesso" in str(carrinhoID).lower():
            mudanca = "Carrinho Finalizado (Sucesso)"
        else:
            mudanca = "Carrinho Cancelado"
            
        real_id = str(carrinhoID).replace("_expirado", "").replace("_sucesso", "")
        embed = disnake.Embed(
            title="⚠️ Alteração detectada",
            description=(
                "Este canal foi configurado para registrar alterações no servidor.\n\n"
                f"• **Mudança:** `{mudanca}`\n"
                f"• **Quem fez:** {inter.user.mention} ({inter.user.id})\n"
                f"• **ID:** `{real_id}`"
            ),
            color=disnake.Color.red(),
            timestamp=datetime.now()
        )
        embed.set_footer(text=f"{inter.guild.name} • Hoje às {datetime.now().strftime('%H:%M')}", icon_url=inter.guild.icon)
        embed.set_author(name=f"{inter.user.name}#{inter.user.discriminator}", icon_url=getattr(inter.user, "display_avatar", None))
        components = []

    return embed, components