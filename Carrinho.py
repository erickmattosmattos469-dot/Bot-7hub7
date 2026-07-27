import disnake
from disnake import *
from disnake.ext import commands, tasks
import json
import os
import random
import string
import asyncio
from datetime import datetime, timedelta
import re

# Imports para visuais e funcionalidades
from Functions.CarregarEmojis import * # Importação dos seus emojis personalizados
from Functions.CarregarEmojis import safe_emoji
from Functions.Config.FormasPagamentos import MercadoPagoPagamento, EfiBankPagamento, NubankImapPagamento, SemiAutoPagamento, ObterFormasPagamento
from Functions.Config.FormasPagamento.Mensagens import ObterMensagemLogs
from Functions.Config.Produto import ObterProduto, ObterCampo, ObterCupom, SincronizarMensagens
from Functions.VerificarPerms import verificar_permissao
from Functions.VendaInfo import ObterVenda, ObterVendaPainel

tasks = {} 
tasksPagamento = {}

async def _edit_inter_message(inter, **kwargs):
    try:
        if hasattr(inter, "response") and not inter.response.is_done():
            return await inter.response.edit_message(**kwargs)
    except Exception:
        pass
    try:
        if hasattr(inter, "edit_original_response"):
            return await inter.edit_original_response(**kwargs)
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

# --- DICIONÁRIO DE TEMAS PARA O SISTEMA DE PERSONALIZAÇÃO ---
THEMES = {
    "Preto": {"color": 0x000001, "emojis": {"add": f"{maispreto}", "remove": f"{menospreto}", "positive": f"{checkpreto}", "negative": f"{negativopreto}", "cart": f"{carrinhopreto}", "proceed": f"{arrowpreto}", "edit": f"{editarpreto}", "coupon": f"{cupompreto}", "cancel": f"{apagarpreto}", "wallet": f"{carteirapreto}", "info": "▫️", "copy_paste": f"{copypastpreto}", "money": f"{dollar}", "box": f"{caixa}"}},
    "Azul": {"color": 0x0080FF, "emojis": {"add": f"{maisazul}", "remove": f"{menosazul}", "positive": f"{checkazul}", "negative": f"{negativoazul}", "cart": f"{carrinhoazul}", "proceed": f"{arrowazul}", "edit": f"{editarazul}", "coupon": f"{cupomazul}", "cancel": f"{apagarazul}", "wallet": f"{carteiraazul}", "info": "▫️", "copy_paste": f"{copypastazul}", "money": f"{dollar}", "box": f"{caixa}"}},
    "Vermelho": {"color": 0xFF0000, "emojis": {"add": f"{maisvermelho}", "remove": f"{menosvermelho}", "positive": f"{checkvermelho}", "negative": f"{negativovermelho}", "cart": f"{carrinhovermelho}", "proceed": f"{arrowvermelho}", "edit": f"{editarvermelho}", "coupon": f"{cupomvermelho}", "cancel": f"{apagarvermelho}", "wallet": f"{carteiravermelho}", "info": "▫️", "copy_paste": f"{copypastvermelho}", "money": f"{dollar}", "box": f"{caixa}"}},
    "Verde": {"color": 0x00FF00, "emojis": {"add": f"{maisverde}", "remove": f"{menosverde}", "positive": f"{checkverde}", "negative": f"{negativoverde}", "cart": f"{carrinhoverde}", "proceed": f"{arrowverde}", "edit": f"{editarverde}", "coupon": f"{cupomverde}", "cancel": f"{apagarverde}", "wallet": f"{carteiraverde}", "info": "▫️", "copy_paste": f"{copypastverde}", "money": f"{dollar}", "box": f"{caixa}"}},
    "Amarelo": {"color": 0xFFFF00, "emojis": {"add": f"{maisamarelo}", "remove": f"{menosamarelo}", "positive": f"{checkamarelo}", "negative": f"{negativoamarelo}", "cart": f"{carrinhoamarelo}", "proceed": f"{arrowamarelo}", "edit": f"{editaramarelo}", "coupon": f"{cupomamarelo}", "cancel": f"{apagaramarelo}", "wallet": f"{carteiraamarelo}", "info": "▫️", "copy_paste": f"{copypastamarelo}", "money": f"{dollar}", "box": f"{caixa}"}},
    "Roxo": {"color": 0x8000FF, "emojis": {"add": f"{maisroxo}", "remove": f"{menosroxo}", "positive": f"{checkroxo}", "negative": f"{negativoroxo}", "cart": f"{carrinhoroxo}", "proceed": f"{arrowroxo}", "edit": f"{editarroxo}", "coupon": f"{cupomroxo}", "cancel": f"{apagarroxo}", "wallet": f"{carteiraroxo}", "info": "▫️", "copy_paste": f"{copypastroxo}", "money": f"{dollar}", "box": f"{caixa}"}},
    "Laranja": {"color": 0xFF8000, "emojis": {"add": f"{maislaranja}", "remove": f"{menoslaranja}", "positive": f"{checklaranja}", "negative": f"{negativolaranja}", "cart": f"{carrinholaranja}", "proceed": f"{arrowlaranja}", "edit": f"{editarlaranja}", "coupon": f"{cupomlaranja}", "cancel": f"{apagarlaranja}", "wallet": f"{carteiralaranja}", "info": "▫️", "copy_paste": f"{copypastlaranja}", "money": f"{dollar}", "box": f"{caixa}"}},
    "Branco": {"color": 0xFFFFFF, "emojis": {"add": f"{mais2}", "remove": f"{menos2}", "positive": f"{check}", "negative": f"{negativo}", "cart": f"{carrinho}", "proceed": f"{arrow}", "edit": f"{editar}", "coupon": f"{cupom}", "cancel": f"{apagar}", "wallet": f"{carteira}", "info": "▫️", "copy_paste": f"{copypastbranco}", "money": f"{dollar}", "box": f"{caixa}"}}
}

def obter_config_e_tema():
    try:
        with open("Database/Vendas/configuracao.json", "r", encoding='utf-8-sig') as f: config = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError): config = {}
    config.setdefault("tema", "Azul")
    theme_name = config.get("tema", "Azul")
    theme_data = THEMES.get(theme_name, THEMES["Azul"])
    return config, theme_data

def GerarString(): return ''.join(random.choices(string.ascii_letters + string.digits, k=13))

def _load_carrinhos_db():
    path = "Database/Vendas/carrinhos.json"
    try:
        with open(path, "rb") as bf:
            raw_bytes = bf.read().replace(b"\x00", b"")
        raw = raw_bytes.decode("utf-8-sig", errors="ignore").strip()
        data = json.loads(raw) if raw else {}
    except FileNotFoundError:
        data = {}
    except json.JSONDecodeError:
        data = {}

    if isinstance(data, list):
        migrated = {}
        for idx, item in enumerate(data):
            if not isinstance(item, dict):
                continue
            cid = item.get("id") or item.get("carrinhoID") or item.get("carrinho_id")
            if not cid:
                cid = f"migrated_{idx}"
            migrated[str(cid)] = item
        data = migrated
        _save_carrinhos_db(data)

    if not isinstance(data, dict):
        data = {}
        _save_carrinhos_db(data)

    return data

def _save_carrinhos_db(db):
    path = "Database/Vendas/carrinhos.json"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8-sig") as f:
            json.dump(db, f, indent=4, ensure_ascii=False)
    except Exception:
        pass

def ObterCarrinho(carrinhoID):
    db = _load_carrinhos_db()
    return db.get(carrinhoID)

class Pagamentos:
    @staticmethod
    def SalvarPagamento(carrinho, carrinhoID):
        db = _load_carrinhos_db()
        db[carrinhoID] = carrinho
        _save_carrinhos_db(db)

    @staticmethod
    def GerarPagamento(carrinhoID: str):
        fp = ObterFormasPagamento()
        carrinho = ObterCarrinho(carrinhoID)
        valor = float(carrinho["info"]["valorFinal"])
        try:
            mp = fp.get("mercadopago", {}) if isinstance(fp, dict) else {}
            efi = fp.get("efi", {}) if isinstance(fp, dict) else {}
            semi = fp.get("semiauto", {}) if isinstance(fp, dict) else {}
            print(
                "[Pagamentos] flags:",
                {
                    "mp": {"habilitado": mp.get("habilitado"), "configurado": mp.get("configurado"), "has_access_key": bool(mp.get("access_key"))},
                    "efi": {"habilitado": efi.get("habilitado"), "configurado": efi.get("configurado"), "has_client": bool(efi.get("clientID")) and bool(efi.get("clientSecret")), "has_pix": bool(efi.get("chavePix"))},
                    "semiauto": {"habilitado": semi.get("habilitado"), "configurado": semi.get("configurado"), "has_pix": bool(semi.get("chavePix"))},
                },
            )
        except Exception:
            pass
        if fp.get("mercadopago", {}).get("habilitado") and fp.get("mercadopago", {}).get("configurado"):
            qr_code, qrcodeURL, payment = MercadoPagoPagamento.GerarPagamento(valor)
            if qr_code:
                carrinho["info"]["pagamento"].update({"metodo": "MercadoPago", "url": qrcodeURL, "paymentID": payment, "copiacola": qr_code})
                Pagamentos.SalvarPagamento(carrinho, carrinhoID)
                return "MercadoPago"
        if fp.get("efi", {}).get("habilitado") and fp.get("efi", {}).get("configurado"):
            qr_code, qrcodeURL, txid = EfiBankPagamento.GerarPagamento(valor)
            if qr_code:
                carrinho["info"]["pagamento"].update({"metodo": "EfiBank", "url": qrcodeURL, "txid": txid, "copiacola": qr_code})
                Pagamentos.SalvarPagamento(carrinho, carrinhoID)
                return "EfiBank"
        if fp.get("nubank_imap", {}).get("habilitado") and fp.get("nubank_imap", {}).get("configurado"):
            payload, qrcodeURL, valor_unico = NubankImapPagamento.GerarPixUnico(carrinho)
            if payload:
                carrinho["info"]["pagamento"].update(
                    {
                        "metodo": "NubankIMAP",
                        "url": qrcodeURL,
                        "copiacola": payload,
                        "valor_unico": f"{float(valor_unico):.2f}" if valor_unico is not None else None,
                    }
                )
                Pagamentos.SalvarPagamento(carrinho, carrinhoID)
                return "NubankIMAP"
        if fp.get("semiauto", {}).get("habilitado") and fp.get("semiauto", {}).get("configurado"):
            chave, qr_code = SemiAutoPagamento.GerarPagamento()
            if chave:
                carrinho["info"]["pagamento"].update({"metodo": "SemiAuto", "copiacola": chave, "url": qr_code})
                Pagamentos.SalvarPagamento(carrinho, carrinhoID)
                return "SemiAuto"
        return None

class Cupom:
    @staticmethod
    def Estatisticas(carrinhoID):
        carrinho = ObterCarrinho(carrinhoID)
        cupom_nome = carrinho["info"]["cupom"]["usado"]
        if not cupom_nome or not carrinho.get('itens'): return
        with open("Database/Vendas/produtos.json", "r+", encoding='utf-8-sig') as f:
            db = json.load(f)
            try:
                produtoID = carrinho['itens'][0]['produtoID']
                if produtoID in db and cupom_nome in db[produtoID]["cupons"]:
                    valor_antes = float(carrinho["info"]["cupom"]["valorAntes"])
                    valor_final = float(carrinho["info"]["valorFinal"])
                    db[produtoID]["cupons"][cupom_nome]["estatistics"]["uses"] += 1
                    db[produtoID]["cupons"][cupom_nome]["estatistics"]["economizado"] += (valor_antes - valor_final)
                    f.seek(0); json.dump(db, f, indent=4); f.truncate()
            except (KeyError, IndexError): pass

class MessageGenerator:
    def __init__(self, inter, carrinho_id):
        self.inter = inter
        self.carrinho_id = carrinho_id
        self.config, self.theme_data = obter_config_e_tema()
        self.emojis = self.theme_data['emojis']
        self.carrinho = ObterCarrinho(carrinho_id)

    def get_review_message(self):
        carrinho = self.carrinho
        embed = disnake.Embed(color=self.theme_data['color'], timestamp=datetime.now())
        is_empty = not carrinho or not carrinho.get('itens')

        # Calcula o tempo de expiração
        tempo_expiracao_min = self.config.get("tempo_fechamento", 10)
        expiracao_text = ""
        if tempo_expiracao_min > 0:
            expiracao_dt = datetime.now() + timedelta(minutes=tempo_expiracao_min)
            expiracao_text = f"• Hoje às {expiracao_dt.strftime('%H:%M')}"

        embed.set_author(name=self.inter.user.name, icon_url=getattr(self.inter.user, "display_avatar", None))
        embed.title = "Revisão do Pedido"
        
        if not is_empty:
            # Pega o primeiro item para detalhes (modelo da imagem foca em um produto principal ou no primeiro do carrinho)
            item_principal = carrinho['itens'][0]
            produto = ObterProduto(item_principal['produtoID'])
            campo = ObterCampo(item_principal['produtoID'], item_principal['campoID'])
            
            # Descrição do produto (bullets como na imagem)
            desc = produto.get('desc', 'Nenhuma descrição disponível.')
            embed.description = desc

            # Campos Valor / Em estoque
            valor_total_carrinho = carrinho.get("info", {}).get("valorFinal", "0.00")
            embed.add_field(name=f"{self.emojis['money']} Valor", value=f"R$ {valor_total_carrinho}", inline=True)
            embed.add_field(name=f"{self.emojis['box']} Em estoque", value=f"{len(campo.get('estoque', []))}", inline=True)

            # Seção Carrinho
            itens_desc = []
            for item in carrinho['itens']:
                p = ObterProduto(item['produtoID'])
                c = ObterCampo(item['produtoID'], item['campoID'])
                if p and c:
                    itens_desc.append(f"{item['quantidade']}x {p['nome']} - {c['nome']}")
            
            embed.add_field(name=f"{self.emojis['cart']} Carrinho", value="\n".join(itens_desc), inline=False)

            # Imagem do produto ou banner
            if produto.get("image_url"):
                embed.set_image(url=produto.get("image_url"))
            elif produto.get("assets", {}).get("banner"):
                embed.set_image(url=produto["assets"]["banner"])
        else:
            embed.description = "Seu carrinho está vazio."

        embed.set_footer(text=f"{self.inter.guild.name} #{self.carrinho_id[-4:]} {expiracao_text}", icon_url=self.inter.guild.icon)

        is_disabled = is_empty
        components = [
            disnake.ui.Button(style=ButtonStyle.green, label="Ir para o Pagamento", emoji=self.emojis['positive'], custom_id=f"ProsseguirPagamento_{self.carrinho_id}", disabled=is_disabled),
            disnake.ui.Button(style=ButtonStyle.blurple, label="Editar Quantidade", emoji=self.emojis['edit'], custom_id=f"EditarItem_{self.carrinho_id}", disabled=is_disabled),
            disnake.ui.Button(style=ButtonStyle.grey, label="Usar Cupom", emoji=self.emojis['coupon'], custom_id=f"UsarCupom_{self.carrinho_id}", disabled=is_disabled),
            disnake.ui.Button(style=ButtonStyle.red, label="Cancelar", emoji=self.emojis['cancel'], custom_id=f"CancelarCarrinho_{self.carrinho_id}")
        ]
        
        if not is_empty and len(carrinho['itens']) == 1:
            components[1].custom_id = f"EditarUnicoItem_{self.carrinho_id}"
            
        return embed, components
      
    def get_dm_message(self, message_type: str, **kwargs):
        carrinho = self.carrinho
        embed = disnake.Embed(timestamp=datetime.now())
        embed.set_footer(text=f"{self.inter.guild.name} • {datetime.now().strftime('%d/%m/%Y %H:%M')}", icon_url=self.inter.guild.icon)
        
        # Obter emojis do tema atual
        emojis = self.theme_data.get('emojis', {})
        
        # --- Lógica de Detalhes do Pedido ---
        desc_agregada = []
        if carrinho and carrinho.get('itens'):
            for item in carrinho['itens']:
                produto = ObterProduto(item['produtoID'])
                campo = ObterCampo(item['produtoID'], item['campoID'])
                if produto and campo:
                    desc_agregada.append(f"1x {campo['nome']} - {produto['nome']} | R$ {float(item.get('valor_unitario', 0)):.2f}")
        
        info_pedido_str = "\n".join(desc_agregada)
        carrinho_id_display = self.carrinho_id if self.carrinho_id else "N/A"

        if message_type == "cart_created":
            embed.title = f"{emojis.get('cart', '🛍️')} Pedido solicitado"
            embed.description = "Seu pedido foi criado e está aguardando a confirmação do pagamento."
            embed.color = 0xFFD700
            embed.add_field(name="Detalhes", value=f"```{info_pedido_str}```", inline=False)
            embed.add_field(name="ID do Pedido", value=f"`{carrinho_id_display}`", inline=False)

        elif message_type == "payment_approved":
            embed.title = f"{emojis.get('positive', '✅')} Pedido aprovado"
            embed.description = "Seu pagamento foi aprovado, e o processo de entrega já foi iniciado."
            embed.color = 0x2ECC71
            embed.add_field(name="Detalhes", value=f"```{info_pedido_str}```", inline=False)
            embed.add_field(name="ID do Pedido", value=f"`{carrinho_id_display}`", inline=False)

        elif message_type == "final_delivery":
            embed.title = f"{emojis.get('cart', '📦')} Entrega realizada!"
            embed.description = "Seu pedido foi entregue com sucesso."
            embed.color = 0x5865F2
            embed.add_field(name="Detalhes", value=f"```{info_pedido_str}```", inline=False)
            embed.add_field(name="ID do Pedido", value=f"`{carrinho_id_display}`", inline=False)
            
            # Incluir o produto dentro da embed conforme solicitado
            if kwargs.get('conteudo_final'):
                embed.add_field(name="SEU PRODUTO ABAIXO", value=f"```\n{kwargs.get('conteudo_final')}\n```", inline=False)
            else:
                embed.add_field(name="SEU PRODUTO ABAIXO", value="```Setado Automatico```", inline=False)

        elif message_type == "cart_closed":
            embed.title = f"{emojis.get('cancel', '❌')} Carrinho fechado"
            embed.description = kwargs.get("reason", "O seu carrinho foi encerrado com sucesso.")
            embed.color = 0xFF0000
            embed.add_field(name="ID do Pedido", value=f"`{carrinho_id_display}`", inline=False)
            
        return embed













  
class CarrinhoExtension(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def recalcular_carrinho(self, carrinhoID: str):
        carrinho = ObterCarrinho(carrinhoID)
        if not carrinho:
            return

        try:
            itens = carrinho.get("itens", [])
            valor_antes = 0.0
            for item in itens:
                try:
                    valor_antes += float(item.get("valor_total", 0) or 0)
                except (TypeError, ValueError):
                    try:
                        qtd = int(item.get("quantidade", 0) or 0)
                    except (TypeError, ValueError):
                        qtd = 0
                    try:
                        vu = float(item.get("valor_unitario", 0) or 0)
                    except (TypeError, ValueError):
                        vu = 0.0
                    valor_antes += (qtd * vu)

            valor_final = valor_antes
            cupom = carrinho.get("info", {}).get("cupom", {})
            cupom_nome = cupom.get("usado")
            if cupom_nome and itens:
                cupom_info = ObterCupom(itens[0].get("produtoID"), cupom_nome)
                if cupom_info:
                    try:
                        porcentagem = float(cupom_info.get("porcentagem", 0) or 0)
                    except (TypeError, ValueError):
                        porcentagem = 0.0

                    try:
                        minvalue_raw = cupom_info.get("usage", {}).get("minvalue", "")
                        minvalue = float(minvalue_raw) if str(minvalue_raw).strip() != "" else None
                    except (TypeError, ValueError):
                        minvalue = None

                    if minvalue is None or valor_antes >= minvalue:
                        valor_final = max(valor_antes - (valor_antes * (porcentagem / 100.0)), 0.0)

            carrinho.setdefault("info", {})
            carrinho["info"].setdefault("cupom", {})
            carrinho["info"]["cupom"]["valorAntes"] = f"{valor_antes:.2f}"
            carrinho["info"]["valorFinal"] = f"{valor_final:.2f}"

            db = _load_carrinhos_db()
            db[carrinhoID] = carrinho
            _save_carrinhos_db(db)
        except Exception:
            return

    def ObterEstoque(self, quantidade, produtoID, campoID):
        with open("Database/Vendas/produtos.json", "r", encoding='utf-8-sig') as f:
            db = json.load(f)
        campo = db[produtoID]["campos"][campoID]
        itens_entregues = []
        for _ in range(quantidade):
            if campo["estoque"]:
                itens_entregues.append(campo["estoque"].pop(0))
        with open("Database/Vendas/produtos.json", "w", encoding='utf-8-sig') as f:
            json.dump(db, f, indent=4)
        return "\n".join(itens_entregues)

    def RegistrarVenda(self, carrinhoID):
        carrinho = ObterCarrinho(carrinhoID)
        with open("Database/Vendas/historicos.json", encoding='utf-8-sig') as f:
            db = json.load(f)
        db[carrinhoID] = carrinho
        db[carrinhoID]["info"]["timestamp"] = datetime.now().strftime("%d/%m/%Y %H:%M")
        db[carrinhoID]["info"]["reembolso"] = False
        with open("Database/Vendas/historicos.json", "w", encoding='utf-8-sig') as f:
            json.dump(db, f, indent=4)
        return carrinhoID

    async def RegistrarEntregaLog(self, inter, carrinhoID, conteudo_entregue):
        carrinho = ObterCarrinho(carrinhoID)
        if not carrinho: return
        try:
            user = inter.guild.get_member(int(carrinho["server"]["usuario"])) or await self.bot.fetch_user(int(carrinho["server"]["usuario"]))
        except (ValueError, disnake.NotFound):
            return

        vendaID = self.RegistrarVenda(carrinhoID)

        pasta_destino = "Database/Vendas/entregas"
        os.makedirs(pasta_destino, exist_ok=True)
        entrega_path = os.path.join(pasta_destino, f"{vendaID}.txt")
        with open(entrega_path, "w", encoding='utf-8') as f: f.write(conteudo_entregue)

        with open("Database/Server/canais.json", "r", encoding='utf-8-sig') as f: canais = json.load(f)
        vendas_channel_id = canais.get("vendas")
        logs_channel_id = canais.get("logs")
        feedback_channel_id = canais.get("feedbacks")

        itens_nomes = []
        for item in carrinho.get('itens', []):
            prod = ObterProduto(item['produtoID'])
            camp = ObterCampo(item['produtoID'], item['campoID'])
            if prod and camp:
                itens_nomes.append(f"{item['quantidade']}x {prod['nome']} - {camp['nome']}")
        
        desc_agregada = "\n".join(itens_nomes)

        if vendas_channel_id:
            try:
                channel = inter.guild.get_channel(int(vendas_channel_id))
                if channel:
                    # Enviar a mensagem de Log de Entrega (Público) conforme a imagem
                    embed_entrega, components_entrega = ObterMensagemLogs(inter, "4", carrinhoID)
                    await channel.send(embed=embed_entrega, components=components_entrega)
            except: pass
        
        if feedback_channel_id:
            try:
                channel = inter.guild.get_channel(int(feedback_channel_id))
                if channel:
                    # Mencionar o usuário no canal de feedbacks e apagar 3 segundos depois
                    mention_msg = await channel.send(content=f"{user.mention}")
                    await asyncio.sleep(3)
                    await mention_msg.delete()
            except: pass
        
        if logs_channel_id:
            try:
                channel = inter.guild.get_channel(int(logs_channel_id))
                if channel:
                    embed_log, _ = ObterMensagemLogs(inter, "venda_realizada", carrinhoID)
                    
                    log_components = [
                        disnake.ui.Button(label="Info da Compra", custom_id=f"VendaInfo_{vendaID}", style=ButtonStyle.blurple),
                        disnake.ui.Button(label="Reembolsar", custom_id=f"ReembolsarProduto_{vendaID}", style=ButtonStyle.danger, disabled=not carrinho.get("info", {}).get("pagamento", {}).get("paymentID"))
                    ]
                    await channel.send(embed=embed_log, components=log_components, files=[disnake.File(entrega_path)])
            except: pass

        if feedback_channel_id:
            # Mantido apenas para lógica futura se necessário, 
            # as mensagens públicas agora vão para o canal de vendas.
            pass

        return vendaID

    async def atualizar_mensagem_carrinho(self, inter, carrinhoID):
        carrinho = ObterCarrinho(carrinhoID)
        if not carrinho: return
        try:
            channel = await self.bot.fetch_channel(carrinho['server']['carrinho'])
            review_msg_id = carrinho['server'].get('review_msg_id')
            if not review_msg_id:
                return
            review_msg = await channel.fetch_message(review_msg_id)
            msg_generator = MessageGenerator(inter, carrinhoID)
            embed, components = msg_generator.get_review_message()
            await review_msg.edit(content=None, embed=embed, components=components)
        except Exception:
            return

    def VerificarID(self, inter, produtoID, campoID):
        campo = ObterCampo(produtoID, campoID)
        if not campo:
            return False
        try:
            restricted_roles_ids = {str(role_id) for role_id in campo.get("condicoes", {}).get("idCargo", [])}
            if not restricted_roles_ids:
                return True
            user_roles_ids = {str(role.id) for role in inter.author.roles}
            return not user_roles_ids.intersection(restricted_roles_ids)
        except Exception:
            return True

    def VerificarQuantidade(self, produtoID, campoID, quantidade):
        campo = ObterCampo(produtoID, campoID)
        if not campo: return False
        return quantidade <= len(campo.get("estoque", []))

    async def AdicionarCargos(self, inter, carrinhoID):
        carrinho = ObterCarrinho(carrinhoID)
        if not carrinho: return
        try:
            user = inter.guild.get_member(int(carrinho["server"]["usuario"]))
            if not user: return
            with open("Database/Server/cargos.json", encoding='utf-8-sig') as f: cargos_db = json.load(f)
            if cargos_db.get("cliente"):
                try:
                    cargo = inter.guild.get_role(int(cargos_db["cliente"]))
                    if cargo: await user.add_roles(cargo)
                except: pass
            for item in carrinho.get('itens', []):
                campo = ObterCampo(item['produtoID'], item['campoID'])
                if not campo: continue
                for cargoID in campo.get("cargos", {}).get("add", []):
                    try:
                        cargo = inter.guild.get_role(int(cargoID))
                        if cargo: await user.add_roles(cargo)
                    except: pass
        except (KeyError, ValueError, disnake.NotFound): pass

    async def CriarOuAdicionar(self, inter: disnake.MessageInteraction, produtoID, campoID):
        await inter.response.send_message(f"{carregarAnimado} Processando seu pedido...", ephemeral=True)
        config, theme_data = obter_config_e_tema()
        emojis = theme_data['emojis']

        if not self.VerificarID(inter, produtoID, campoID):
            return await _edit_inter_message(inter, content=f"{emojis['negative']} Você não tem permissão para comprar este item.", embed=None, components=None)
        
        campo = ObterCampo(produtoID, campoID)
        if not campo or not campo.get('estoque'):
            return await _edit_inter_message(inter, content=f"{emojis['negative']} Produto indisponível ou sem estoque.", embed=None, components=None)

        db = _load_carrinhos_db()
        carrinho_id = next((c_id for c_id, c_data in db.items() if isinstance(c_data, dict) and str(c_data.get("server", {}).get("usuario")) == str(inter.user.id)), None)
            
        if carrinho_id and db.get(carrinho_id):
            carrinho = db[carrinho_id]
            item_existente = next((item for item in carrinho.get('itens', []) if item['produtoID'] == produtoID and item['campoID'] == campoID), None)
            if item_existente:
                nova_qtd = item_existente['quantidade'] + 1
                if not self.VerificarQuantidade(produtoID, campoID, nova_qtd):
                    return await _edit_inter_message(inter, content=f"{emojis['negative']} Quantidade máxima em estoque atingida.", embed=None, components=None)
                item_existente['quantidade'] = nova_qtd
                item_existente['valor_total'] = f"{float(item_existente['valor_unitario']) * nova_qtd:.2f}"
            else:
                carrinho.setdefault('itens', []).append({"produtoID": produtoID, "campoID": campoID, "quantidade": 1, "valor_unitario": campo['preco'], "valor_total": campo['preco']})
            
            db[carrinho_id] = carrinho
            _save_carrinhos_db(db)
            self.recalcular_carrinho(carrinho_id)
            await self.atualizar_mensagem_carrinho(inter, carrinho_id)
            channel_url = f"https://discord.com/channels/{carrinho['server']['guildID']}/{carrinho['server']['carrinho']}"
            return await _edit_inter_message(inter, content=f"{emojis['positive']} Item adicionado ao seu carrinho!", components=[disnake.ui.Button(label="Ir para o Carrinho", url=channel_url)], embed=None)

        carrinho_id = GerarString()
        carrinho_nome = f"{inter.user.name}・revisão・carrinho"
        
        # ADICIONADO: Tratamento de erro para a criação do canal
        try:
            topic = await inter.channel.create_thread(name=carrinho_nome, type=disnake.ChannelType.private_thread, invitable=False)
        except disnake.Forbidden:
            return await _edit_inter_message(inter, content=f"{emojis['negative']} **ERRO DE PERMISSÃO!**\nNão consigo criar um canal para o seu carrinho. Peça a um administrador para verificar se eu tenho a permissão de `Criar Tópicos Privados` neste canal.", embed=None, components=None)
        except disnake.HTTPException as e:
            return await _edit_inter_message(inter, content=f"{emojis['negative']} Ocorreu um erro de comunicação com o Discord. Tente novamente.\n`{e}`", embed=None, components=None)

        novo_carrinho = {"server": {"guildID": inter.guild.id, "carrinho": topic.id, "usuario": inter.user.id, "review_msg_id": None}, "itens": [{"produtoID": produtoID, "campoID": campoID, "quantidade": 1, "valor_unitario": campo['preco'], "valor_total": campo['preco']}], "info": {"valorFinal": campo['preco'], "pagamento": {}, "cupom": {"usado": None, "valorAntes": campo['preco']}}}
        msg_generator = MessageGenerator(inter, carrinho_id)
        msg_generator.carrinho = novo_carrinho
        embed, components = msg_generator.get_review_message()
        
        # Obter menção do cargo administrador para o carrinho inicial
        admin_mention = ""
        try:
            with open("Database/Server/cargos.json", "r", encoding="utf-8-sig") as f:
                cargos_db = json.load(f)
            admin_role_id = cargos_db.get("administrador")
            if admin_role_id:
                admin_mention = f"<@&{admin_role_id}>"
        except: pass

        try:
            review_msg = await topic.send(f"{inter.author.mention} {admin_mention}", embed=embed, components=components)
        except disnake.Forbidden:
             return await _edit_inter_message(inter, content=f"{emojis['negative']} Carrinho criado, mas não consigo enviar mensagens nele. Verifique minhas permissões.", embed=None, components=None)

        with open("Database/Server/canais.json", "r", encoding='utf-8-sig') as f: canais = json.load(f)
        vendas_channel_id = canais.get("vendas")
        logs_channel_id = canais.get("logs")

        if logs_channel_id:
            try:
                channel = inter.guild.get_channel(int(logs_channel_id))
                if channel:
                    embed_log, _ = ObterMensagemLogs(inter, "carrinho_aberto", carrinho_id)
                    await channel.send(embed=embed_log)
            except: pass

        novo_carrinho["server"]["review_msg_id"] = review_msg.id
        db[carrinho_id] = novo_carrinho
        _save_carrinhos_db(db)
        
        dm_embed = msg_generator.get_dm_message("cart_created", user_mention=inter.author.mention)
        try: await inter.author.send(embed=dm_embed)
        except (disnake.Forbidden, disnake.HTTPException): pass
        
        await _edit_inter_message(inter, content=f"{emojis['positive']} Carrinho criado: {topic.jump_url}", components=[disnake.ui.Button(label="Ir para o carrinho", url=topic.jump_url)], embed=None)
        tasks[carrinho_id] = asyncio.create_task(self.IniciarCountdownCarrinho(carrinho_id, inter))

    async def Cancelar(self, inter: disnake.MessageInteraction, carrinhoID: str, expirado=False, sucesso=False, send_dm=True):
        await self.CancelarCountdown(carrinhoID)
        await self.CancelarPagamento(carrinhoID)
        carrinho = ObterCarrinho(carrinhoID)
        if not carrinho: return

        # Log de carrinho fechado
        with open("Database/Server/canais.json", "r", encoding='utf-8-sig') as f: canais = json.load(f)
        logs_channel_id = canais.get("logs")
        if logs_channel_id:
            try:
                channel = inter.guild.get_channel(int(logs_channel_id))
                if channel:
                    if sucesso: cid_log = f"{carrinhoID}_sucesso"
                    elif expirado: cid_log = f"{carrinhoID}_expirado"
                    else: cid_log = carrinhoID
                    
                    embed_log, _ = ObterMensagemLogs(inter, "carrinho_fechado", cid_log)
                    await channel.send(embed=embed_log)
            except: pass

        try:
            channel = await self.bot.fetch_channel(carrinho["server"]["carrinho"])
            await channel.delete()
        except (disnake.NotFound, disnake.Forbidden, AttributeError): pass
        db = _load_carrinhos_db()
        if carrinhoID in db:
            del db[carrinhoID]
            _save_carrinhos_db(db)
        if send_dm:
            try:
                msg_generator = MessageGenerator(inter, carrinhoID)
                msg_generator.carrinho = carrinho
                reason = "O seu carrinho foi encerrado por inatividade." if expirado else "O seu carrinho foi encerrado com sucesso."
                dm_embed = msg_generator.get_dm_message("cart_closed", reason=reason)
                user = await self.bot.fetch_user(carrinho['server']['usuario'])
                await user.send(embed=dm_embed)
            except (disnake.Forbidden, AttributeError, KeyError): pass
          
    async def CancelarCountdown(self, carrinhoID):
        if carrinhoID in tasks:
            tasks[carrinhoID].cancel()
            del tasks[carrinhoID]

    async def CancelarPagamento(self, carrinhoID):
        if carrinhoID in tasksPagamento:
            tasksPagamento[carrinhoID].cancel()
            del tasksPagamento[carrinhoID]

    async def IniciarCountdownCarrinho(self, carrinho_id: str, inter: disnake.MessageInteraction):
        config, _ = obter_config_e_tema()
        tempo_minutos = config.get("tempo_fechamento", 10)
        if tempo_minutos <= 0: return 
        await asyncio.sleep(tempo_minutos * 60)
        if carrinho_id in tasks:
            del tasks[carrinho_id]
            if ObterCarrinho(carrinho_id):
                await self.Cancelar(inter, carrinho_id, expirado=True)

    async def ProsseguirPagamento(self, inter: disnake.MessageInteraction, carrinhoID: str):
        await self.CancelarCountdown(carrinhoID)
        await inter.response.defer(ephemeral=True)
        carrinho = ObterCarrinho(carrinhoID)
        if not carrinho: return await _edit_inter_message(inter, content="Carrinho não encontrado.")
        config, theme_data = obter_config_e_tema()
        emojis = theme_data['emojis']
        for item in carrinho.get('itens', []):
            if not self.VerificarQuantidade(item['produtoID'], item['campoID'], item['quantidade']):
                return await _edit_inter_message(inter, content=f"{emojis['negative']} O item {ObterProduto(item['produtoID'])['nome']} não tem estoque suficiente.")
        if float(carrinho["info"]["valorFinal"]) <= 0:
            await self.EntregarPedido(inter, carrinhoID)
            return await _edit_inter_message(inter, content="Entrega gratuita processada!")
        forma = Pagamentos.GerarPagamento(carrinhoID)
        if not forma:
            return await _edit_inter_message(inter, content=f"{emojis['negative']} Nenhum método de pagamento disponível.")
        try:
            topic = await self.bot.fetch_channel(carrinho['server']['carrinho'])
            review_msg = await topic.fetch_message(carrinho['server']['review_msg_id'])
            
            # Atualizar nome do tópico para pagamento
            try:
                await topic.edit(name=f"{inter.author.name}・pagamento・carrinho")
            except: pass
        except (disnake.NotFound, disnake.Forbidden, KeyError, disnake.HTTPException):
            return await _edit_inter_message(inter, content=f"{emojis['negative']} Não foi possível encontrar a mensagem do carrinho para atualizar.")
        embed_pagamento, components = ObterMensagemLogs(inter, "2", carrinhoID)
        
        # Obter menção do administrador para o pagamento
        admin_mention = ""
        try:
            with open("Database/Server/cargos.json", "r", encoding="utf-8-sig") as f:
                cargos_db = json.load(f)
            admin_role_id = cargos_db.get("administrador")
            if admin_role_id:
                admin_mention = f"<@&{admin_role_id}>"
        except: pass

        msg_generator = MessageGenerator(inter, carrinhoID)
        # Removido envio de DM intermediária em ProsseguirPagamento e adicionado menções fora da embed
        await review_msg.edit(content=f"|| {inter.author.mention} {admin_mention} ||", embed=embed_pagamento, components=components)
        
        # Enviar mensagem de instrução para Semi-Automático
        if forma == "SemiAuto":
            try:
                # Adicionando o usuário explicitamente ao tópico e garantindo que não esteja trancado
                try:
                    await topic.add_user(inter.author)
                    await topic.edit(locked=False, archived=False)
                except Exception as pe:
                    print(f"Aviso: Não foi possível ajustar o tópico: {pe}")
            except Exception as e:
                print(f"Erro ao configurar SemiAuto: {e}")

        # Removida mensagem efêmera de painel gerado
        tasks[carrinhoID] = asyncio.create_task(self.IniciarCountdownCarrinho(carrinhoID, inter))
        if forma == "MercadoPago": tasksPagamento[carrinhoID] = asyncio.create_task(self.VerificarPagamentoMercadoPago(inter, carrinhoID))
        elif forma == "EfiBank": tasksPagamento[carrinhoID] = asyncio.create_task(self.VerificarPagamentoEfiBank(inter, carrinhoID))
      
    async def EntregarPedido(self, inter: disnake.Interaction, carrinhoID: str):
        await self.CancelarCountdown(carrinhoID)
        await self.CancelarPagamento(carrinhoID)
        carrinho = ObterCarrinho(carrinhoID)
        if not carrinho: return
        user = await self.bot.fetch_user(int(carrinho["server"]["usuario"]))
        msg_generator = MessageGenerator(inter, carrinhoID)
        config, theme_data = obter_config_e_tema()
        emojis = theme_data['emojis']
        entrega_manual = any(not ObterProduto(item['produtoID']).get('entrega', True) for item in carrinho.get('itens', []))
        if entrega_manual:
            embed, _ = ObterMensagemLogs(inter, "ticket", carrinhoID)
            try:
                review_msg = await self.bot.get_channel(carrinho['server']['carrinho']).fetch_message(carrinho['server']['review_msg_id'])
                await review_msg.edit(content=None, embed=embed, components=None)
            except (disnake.NotFound, disnake.Forbidden): pass
            return
        try: await user.send(embed=msg_generator.get_dm_message("payment_approved"))
        except disnake.Forbidden: pass
        conteudo_agregado = []
        for item in carrinho.get('itens', []):
            estoque_raw = self.ObterEstoque(item['quantidade'], item['produtoID'], item['campoID'])
            # Se vier uma lista ou similar, tratar para string
            if isinstance(estoque_raw, list):
                estoque_str = "\n".join(estoque_raw)
            else:
                estoque_str = str(estoque_raw)
            conteudo_agregado.append(f"--- {item['quantidade']}x {ObterProduto(item['produtoID'])['nome']} - {ObterCampo(item['produtoID'], item['campoID'])['nome']} ---\n{estoque_str}")
        
        conteudo_final = "\n\n".join(conteudo_agregado)
        dm_final_embed = msg_generator.get_dm_message("final_delivery")
        
        try:
            # Enviar produtos diretamente na DM dentro da embed
            dm_final_embed = msg_generator.get_dm_message("final_delivery", conteudo_final=conteudo_final)
            
            # Adicionar botões na DM
            view_dm = disnake.ui.View()
            view_dm.add_item(disnake.ui.Button(label="Copiar produto entregue", style=disnake.ButtonStyle.blurple, custom_id=f"CopiarProduto_{carrinhoID}"))
            
            # Botão de comprar novamente (link para o canal do produto se disponível)
            try:
                prod_id = carrinho['itens'][0]['produtoID']
                prod_data = ObterProduto(prod_id)
                if prod_data and prod_data.get("ids"):
                    # Pega o link do primeiro canal onde o produto está postado
                    channel_id = list(prod_data["ids"][0].keys())[0]
                    msg_id = list(prod_data["ids"][0].values())[0]
                    url = f"https://discord.com/channels/{inter.guild.id}/{channel_id}/{msg_id}"
                    view_dm.add_item(disnake.ui.Button(label="Comprar novamente", style=disnake.ButtonStyle.link, url=url))
            except: pass

            await user.send(embed=dm_final_embed, view=view_dm)
            
            # Fallback de arquivo apenas se for gigante (> 4000 caracteres no total da embed)
            if len(conteudo_final) > 3000:
                with open(f"{carrinhoID}_entrega.txt", "w", encoding='utf-8') as f: f.write(conteudo_final)
                await user.send(file=disnake.File(f"{carrinhoID}_entrega.txt"))
                os.remove(f"{carrinhoID}_entrega.txt")

            review_msg = await self.bot.get_channel(carrinho['server']['carrinho']).fetch_message(carrinho['server']['review_msg_id'])
            
            # No carrinho, apenas botão de ir para a DM
            view_ir_dm = disnake.ui.View()
            view_ir_dm.add_item(disnake.ui.Button(label="Ir para a DM", style=disnake.ButtonStyle.link, url=f"https://discord.com/users/{self.bot.user.id}"))
            
            await review_msg.edit(content=f"{emojis['positive']} Pagamento aprovado! Seu produto foi enviado para sua DM.", embed=None, view=view_ir_dm)
            
            # Atualizar nome do tópico para entrega
            try:
                topic = await self.bot.fetch_channel(carrinho['server']['carrinho'])
                await topic.edit(name=f"{user.name}・entrega・carrinho")
            except: pass
        except (disnake.Forbidden, disnake.HTTPException):
            try:
                channel = await self.bot.fetch_channel(carrinho["server"]["carrinho"])
                await channel.send(f"{user.mention}, sua DM está fechada! A entrega foi cancelada.")
            except (disnake.NotFound, disnake.Forbidden): pass
            return
        await self.RegistrarEntregaLog(inter, carrinhoID, conteudo_final)
        if carrinho.get("info", {}).get("cupom", {}).get("usado"): Cupom.Estatisticas(carrinhoID)
        
        # Apagar a mensagem de instrução se existir
        try:
            instruction_msg_id = carrinho.get("server", {}).get("instruction_msg_id")
            if instruction_msg_id:
                topic = await self.bot.fetch_channel(carrinho["server"]["carrinho"])
                instruction_msg = await topic.fetch_message(instruction_msg_id)
                await instruction_msg.delete()
        except: pass

        await self.AdicionarCargos(inter, carrinhoID)
        for item in carrinho.get('itens', []): await SincronizarMensagens(inter, item['produtoID'])
        await asyncio.sleep(25)
        await self.Cancelar(inter, carrinhoID, sucesso=True, send_dm=False)

    async def VerificarPagamentoMercadoPago(self, inter, carrinhoID):
        await asyncio.sleep(20)
        max_tentativas = 120
        for tentativa in range(max_tentativas):
            if not carrinhoID in tasksPagamento or not ObterCarrinho(carrinhoID): return await self.CancelarPagamento(carrinhoID)
            try:
                status = await MercadoPagoPagamento.VerificarPagamento(carrinhoID)
                if status is True: return await self.EntregarPedido(inter, carrinhoID)
                if status == "cancelled": return await self.Cancelar(inter, carrinhoID)
            except Exception as e:
                print(f"ERRO ao verificar pagamento Mercado Pago para {carrinhoID}: {e}")
            await asyncio.sleep(15)
        if carrinhoID in tasksPagamento: await self.Cancelar(inter, carrinhoID, expirado=True, send_dm=True)

    async def VerificarPagamentoEfiBank(self, inter, carrinhoID):
        await asyncio.sleep(20)
        max_tentativas = 180
        try: txid = ObterCarrinho(carrinhoID)["info"]["pagamento"]["txid"]
        except (KeyError, TypeError): return await self.CancelarPagamento(carrinhoID)
        for tentativa in range(max_tentativas):
            if not carrinhoID in tasksPagamento or not ObterCarrinho(carrinhoID): return await self.CancelarPagamento(carrinhoID)
            try:
                status = EfiBankPagamento.VerificarPagamento(txid)
                if status == "CONCLUIDA": return await self.EntregarPedido(inter, carrinhoID)
                if status in ["REMOVIDA_PELO_USUARIO_RECEBEDOR", "REMOVIDA_PELO_PSP"]: return await self.Cancelar(inter, carrinhoID)
            except Exception as e:
                print(f"ERRO ao verificar pagamento Efi Bank para {carrinhoID}: {e}")
            await asyncio.sleep(10)
        if carrinhoID in tasksPagamento: await self.Cancelar(inter, carrinhoID, expirado=True, send_dm=True)

    class EditarUnicoModal(disnake.ui.Modal):
        def __init__(self, carrinhoID, cog_instance):
            self.carrinhoID, self.cog = carrinhoID, cog_instance
            item = ObterCarrinho(carrinhoID)['itens'][0]
            components = [disnake.ui.TextInput(label="Nova Quantidade", custom_id="quantidade", value=str(item['quantidade']))]
            super().__init__(title="Alterar Quantidade", components=components)
        async def callback(self, inter: disnake.ModalInteraction):
            await inter.response.defer(ephemeral=True)
            try: nova_qtd = int(inter.text_values["quantidade"])
            except ValueError: return await inter.followup.send("A quantidade deve ser um número.", ephemeral=True)
            with open("Database/Vendas/carrinhos.json", "r+", encoding='utf-8-sig') as f:
                db = json.load(f)
                item = db[self.carrinhoID]['itens'][0]
                if nova_qtd > 0:
                    if not self.cog.VerificarQuantidade(item['produtoID'], item['campoID'], nova_qtd):
                        return await inter.followup.send("Quantidade inválida ou fora de estoque.", ephemeral=True)
                    item['quantidade'], item['valor_total'] = nova_qtd, f"{float(item['valor_unitario']) * nova_qtd:.2f}"
                else: db[self.carrinhoID]['itens'].pop(0)
                f.seek(0); json.dump(db, f, indent=4, ensure_ascii=False); f.truncate()
            self.cog.recalcular_carrinho(self.carrinhoID)
            await self.cog.atualizar_mensagem_carrinho(inter, self.carrinhoID)
            await _edit_inter_message(inter, content="Carrinho atualizado.")

    class EditarItemSelect(disnake.ui.StringSelect):
        def __init__(self, carrinhoID, cog_instance):
            self.carrinhoID, self.cog = carrinhoID, cog_instance
            options = []
            for i, item in enumerate(ObterCarrinho(carrinhoID)['itens']):
                label = f"{ObterProduto(item['produtoID'])['nome']} - {ObterCampo(item['produtoID'], item['campoID'])['nome']}"
                options.append(disnake.SelectOption(label=label[:100], value=str(i), description=f"Qtd: {item['quantidade']}"))
            super().__init__(placeholder="Selecione um item para editar...", options=options, custom_id=f"select_edit_item_{carrinhoID}")
        async def callback(self, inter: disnake.MessageInteraction):
            await inter.response.send_modal(self.cog.EditarQuantidadeModal(self.carrinhoID, int(self.values[0]), self.cog))

    class EditarQuantidadeModal(disnake.ui.Modal):
        def __init__(self, carrinhoID, item_index, cog_instance):
            self.carrinhoID, self.item_index, self.cog = carrinhoID, item_index, cog_instance
            item = ObterCarrinho(carrinhoID)['itens'][item_index]
            components = [disnake.ui.TextInput(label="Nova Quantidade", custom_id="quantidade", value=str(item['quantidade']))]
            super().__init__(title="Alterar Quantidade", components=components)
        async def callback(self, inter: disnake.ModalInteraction):
            await inter.response.defer(ephemeral=True)
            try: nova_qtd = int(inter.text_values["quantidade"])
            except ValueError: return await inter.followup.send("A quantidade deve ser um número.", ephemeral=True)
            with open("Database/Vendas/carrinhos.json", "r+", encoding='utf-8-sig') as f:
                db = json.load(f)
                item = db[self.carrinhoID]['itens'][self.item_index]
                if nova_qtd > 0:
                    if not self.cog.VerificarQuantidade(item['produtoID'], item['campoID'], nova_qtd):
                        return await inter.followup.send("Quantidade inválida ou fora de estoque.", ephemeral=True)
                    item['quantidade'], item['valor_total'] = nova_qtd, f"{float(item['valor_unitario']) * nova_qtd:.2f}"
                else: db[self.carrinhoID]['itens'].pop(self.item_index)
                f.seek(0); json.dump(db, f, indent=4, ensure_ascii=False); f.truncate()
            self.cog.recalcular_carrinho(self.carrinhoID)
            await self.cog.atualizar_mensagem_carrinho(inter, self.carrinhoID)
            await inter.edit_original_response(content="Carrinho atualizado.")

    class RemoverItemSelect(disnake.ui.StringSelect):
        def __init__(self, carrinhoID, cog_instance):
            self.carrinhoID, self.cog = carrinhoID, cog_instance
            options = []
            for i, item in enumerate(ObterCarrinho(carrinhoID)['itens']):
                label = f"{ObterProduto(item['produtoID'])['nome']} - {ObterCampo(item['produtoID'], item['campoID'])['nome']}"
                options.append(disnake.SelectOption(label=label[:100], value=str(i)))
            super().__init__(placeholder="Selecione um item para remover...", options=options, custom_id=f"select_remove_item_{carrinhoID}")
        async def callback(self, inter: disnake.MessageInteraction):
            await inter.response.defer(ephemeral=True)
            with open("Database/Vendas/carrinhos.json", "r+", encoding='utf-8-sig') as f:
                db = json.load(f)
                db[self.carrinhoID]['itens'].pop(int(self.values[0]))
                f.seek(0); json.dump(db, f, indent=4); f.truncate()
            self.cog.recalcular_carrinho(self.carrinhoID)
            await self.cog.atualizar_mensagem_carrinho(inter, self.carrinhoID)
            await _edit_inter_message(inter, content="Item removido.")
    
    class AlterarCupom(disnake.ui.Modal):
        def __init__(self, carrinhoID, cog_instance):
            self.carrinhoID, self.cog = carrinhoID, cog_instance
            components = [disnake.ui.TextInput(label="Cupom", placeholder="Insira o código do cupom", custom_id="cupom")]
            super().__init__(title="Adicionar Cupom", components=components)
        async def callback(self, inter: disnake.ModalInteraction):
            await inter.response.defer(ephemeral=True)
            cupom_nome = inter.text_values["cupom"]
            carrinho = ObterCarrinho(self.carrinhoID)
            if not carrinho.get('itens'): return await inter.followup.send("Adicione itens ao carrinho antes de usar um cupom.", ephemeral=True)
            cupom_info = ObterCupom(carrinho['itens'][0]['produtoID'], cupom_nome)
            if not cupom_info: return await inter.followup.send("Cupom inválido.", ephemeral=True)
            with open("Database/Vendas/carrinhos.json", "r+", encoding='utf-8-sig') as f:
                db = json.load(f)
                db[self.carrinhoID]['info']['cupom']['usado'] = cupom_nome
                f.seek(0); json.dump(db, f, indent=4); f.truncate()
            self.cog.recalcular_carrinho(self.carrinhoID)
            await self.cog.atualizar_mensagem_carrinho(inter, self.carrinhoID)
            await _edit_inter_message(inter, content=f"Cupom `{cupom_nome}` aplicado com sucesso!")

    @commands.Cog.listener("on_button_click")
    async def CarrinhoListener(self, inter: disnake.MessageInteraction):
        cid = inter.component.custom_id
        if cid.startswith("ComprarProduto_"):
            _, produtoID, campoID = cid.split("_")
            await self.CriarOuAdicionar(inter, produtoID, campoID)
        elif cid.startswith("ProsseguirPagamento_"):
            carrinhoID = cid.replace("ProsseguirPagamento_", "")
            await self.ProsseguirPagamento(inter, carrinhoID)
        elif cid.startswith("VoltarRevisaoCarrinho_"):
            carrinhoID = cid.replace("VoltarRevisaoCarrinho_", "")
            await inter.response.defer()
            carrinho = ObterCarrinho(carrinhoID)
            if not carrinho:
                return await _edit_inter_message(inter, content="Carrinho não encontrado.")
            try:
                topic = await self.bot.fetch_channel(carrinho['server']['carrinho'])
                review_msg = await topic.fetch_message(carrinho['server']['review_msg_id'])
                try:
                    await topic.edit(name=f"{inter.author.name}・revisão・carrinho")
                except Exception:
                    pass
                msg_generator = MessageGenerator(inter, carrinhoID)
                msg_generator.carrinho = carrinho
                embed, components = msg_generator.get_review_message()
                await review_msg.edit(content=None, embed=embed, components=components)
            except (disnake.NotFound, disnake.Forbidden, KeyError, disnake.HTTPException):
                return await _edit_inter_message(inter, content="Não foi possível voltar para a revisão do carrinho.")
        elif cid.startswith("EditarUnicoItem_"):
            carrinhoID = cid.replace("EditarUnicoItem_", "")
            await inter.response.send_modal(self.EditarUnicoModal(carrinhoID, self))
        elif cid.startswith("EditarItem_"):
            carrinhoID = cid.replace("EditarItem_", "")
            view = disnake.ui.View(); view.add_item(self.EditarItemSelect(carrinhoID, self))
            await inter.response.send_message("Qual item você deseja editar?", view=view, ephemeral=True)
        elif cid.startswith("RemoverItem_"):
            carrinhoID = cid.replace("RemoverItem_", "")
            view = disnake.ui.View(); view.add_item(self.RemoverItemSelect(carrinhoID, self))
            await inter.response.send_message("Qual item você deseja remover?", view=view, ephemeral=True)
        elif cid.startswith("UsarCupom_"):
            carrinhoID = cid.replace("UsarCupom_", "")
            await inter.response.send_modal(self.AlterarCupom(carrinhoID, self))
        elif cid.startswith("CodigoCopiaCola_"):
            carrinhoID = cid.replace("CodigoCopiaCola_", "")
            carrinho = ObterCarrinho(carrinhoID)
            if carrinho: await inter.response.send_message(carrinho['info']['pagamento']['copiacola'], ephemeral=True)
        elif cid.startswith("CancelarCarrinho_"):
            carrinhoID = cid.replace("CancelarCarrinho_", "")
            await inter.response.defer()
            await self.Cancelar(inter, carrinhoID)
        elif cid.startswith("ConfirmarPagamentoManual_"):
            config, theme_data = obter_config_e_tema()
            emojis = theme_data['emojis']
            if not verificar_permissao(inter.author.id): 
                return await inter.response.send_message(f"{emojis['negative']} Você não tem permissão para aprovar pagamentos.", ephemeral=True)
            
            await inter.response.defer()
            carrinhoID = cid.replace("ConfirmarPagamentoManual_", "")
            await self.EntregarPedido(inter, carrinhoID)
            await _edit_inter_message(inter, content=f"{positivo} Pagamento confirmado manualmente! O pedido será entregue.", embed=None, components=None)
        elif cid.startswith("CopiarProduto_"):
            carrinhoID = cid.replace("CopiarProduto_", "")
            # Obter o conteúdo da entrega (historico ou cache)
            # Como o arquivo físico na pasta entregas contém o que foi entregue:
            try:
                entrega_path = f"Database/Vendas/entregas/{carrinhoID}.txt"
                if os.path.exists(entrega_path):
                    with open(entrega_path, "r", encoding='utf-8') as f:
                        conteudo = f.read()
                    
                    if len(conteudo) < 1900:
                        await inter.response.send_message(content=f"```\n{conteudo}\n```", ephemeral=True)
                    else:
                        await inter.response.send_message(content="O conteúdo é muito grande para exibir aqui, verifique sua DM.", ephemeral=True)
                else:
                    await inter.response.send_message(content="Não foi possível recuperar o conteúdo do produto.", ephemeral=True)
            except Exception as e:
                await inter.response.send_message(content=f"Erro ao copiar produto: {e}", ephemeral=True)

    @commands.Cog.listener("on_dropdown")
    async def CarrinhoDropdownListener(self, inter: disnake.MessageInteraction):
        if inter.component.custom_id.startswith("ComprarCampo_"):
            produtoID = inter.component.custom_id.replace("ComprarCampo_", "")
            campoID = inter.values[0]
            await self.CriarOuAdicionar(inter, produtoID, campoID)

def setup(bot: commands.Bot):
    bot.add_cog(CarrinhoExtension(bot))