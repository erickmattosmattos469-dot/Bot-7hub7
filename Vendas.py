from disnake.ext import commands
from datetime import *
from disnake import *
import requests
import disnake
import random
import string
import json
import re
import os

from Functions.CarregarEmojis import *
from Functions.CarregarEmojis import safe_emoji
from Functions.VerificarPerms import *
from Functions.Config.Produto import *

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

# Modais

class AlterarInstrucoesModal(disnake.ui.Modal):
    def __init__(self):
        with open("Database/Vendas/vendas.json", encoding="utf-8-sig") as f:
            db = json.load(f)

        if "instrucoes" not in db:
            db["instrucoes"] = ""
            try:
                with open("Database/Vendas/vendas.json", "w", encoding="utf-8-sig") as wf:
                    json.dump(db, wf, indent=4, ensure_ascii=False)
            except Exception:
                pass

        components = [
            disnake.ui.TextInput(
                label="Instruções",
                custom_id="instructions",
                value=db["instrucoes"],
                style=TextInputStyle.paragraph,
                required=False
            ),
        ]
        super().__init__(title="Configurar Instruções", components=components)

    async def callback(self, inter: disnake.ModalInteraction):
        instructions = inter.text_values["instructions"]
        with open("Database/Vendas/vendas.json", encoding="utf-8-sig") as f:
            db = json.load(f)
        
        db["instrucoes"] = instructions

        with open("Database/Vendas/vendas.json", "w", encoding="utf-8-sig") as f:
            json.dump(db, f, indent=4, ensure_ascii=False)
        
        await inter.response.send_message(f"{positivo} Alterações salvas com sucesso.", ephemeral=True)

class AlterarMarcaModal(disnake.ui.Modal):
    def __init__(self):
        with open("Database/Vendas/vendas.json", encoding="utf-8-sig") as f:
            db = json.load(f)

        changed = False
        if "marca" not in db or not isinstance(db.get("marca"), dict):
            db["marca"] = {}
            changed = True
        if "url" not in db["marca"]:
            db["marca"]["url"] = ""
            changed = True
        if "cores" not in db["marca"] or not isinstance(db["marca"].get("cores"), dict):
            db["marca"]["cores"] = {}
            changed = True
        if "principal" not in db["marca"]["cores"]:
            db["marca"]["cores"]["principal"] = "000000"
            changed = True
        if "sec" not in db["marca"]["cores"]:
            db["marca"]["cores"]["sec"] = "000000"
            changed = True

        if changed:
            try:
                with open("Database/Vendas/vendas.json", "w", encoding="utf-8-sig") as wf:
                    json.dump(db, wf, indent=4, ensure_ascii=False)
            except Exception:
                pass

        components = [
            disnake.ui.TextInput(
                label="URL da sua imagem",
                custom_id="url",
                value=db["marca"]["url"],
                required=False,
                style=TextInputStyle.short,
            ),
            disnake.ui.TextInput(
                label="Cor primária (HEX)",
                custom_id="pri",
                max_length=6,
                min_length=6,
                required=False,
                value=db["marca"]["cores"]["principal"],
                style=TextInputStyle.short,
            ),
            disnake.ui.TextInput(
                label="Cor secundária (HEX)",
                custom_id="sec",
                value=db["marca"]["cores"]["sec"],
                max_length=6,
                min_length=6,
                required=False,
                style=TextInputStyle.short,
            ),
        ]
        super().__init__(title="Configurar Marca", components=components)

    async def callback(self, inter: disnake.ModalInteraction):
        url = inter.text_values.get("url")
        cor_primaria = inter.text_values.get("pri")
        cor_secundaria = inter.text_values.get("sec")
        erro = f"{negativo} Você forneceu alguma informação errada. Tente novamente"

        def cor_hex_valida(cor):
            return bool(re.fullmatch(r"^[0-9A-Fa-f]{6}$", cor))

        if not cor_hex_valida(cor_primaria):
            return await inter.response.send_message(erro, ephemeral=True)

        if not cor_hex_valida(cor_secundaria):
            return await inter.response.send_message(erro, ephemeral=True)

        with open("Database/Vendas/vendas.json", encoding="utf-8-sig") as f:
            db = json.load(f)

        db["marca"]["url"] = url
        db["marca"]["cores"]["principal"] = cor_primaria
        db["marca"]["cores"]["sec"] = cor_secundaria

        with open("Database/Vendas/vendas.json", "w") as f:
            json.dump(db, f, indent=4)

        await inter.response.send_message(f"{positivo} Configurações atualizadas com sucesso!", ephemeral=True)

# Databases

def ObterDatabase():
    with open("Database/Vendas/produtos.json", encoding="utf-8-sig") as f:
        db = json.load(f)
        return db

def ObterProduto(produtoID):
    with open("Database/Vendas/produtos.json", encoding="utf-8-sig") as f:
        db = json.load(f)
        try:
            produto = db[produtoID]
        except:
            produto = None
        return produto

def ObterCampo(produtoID, campoID):
    with open("Database/Vendas/produtos.json", encoding="utf-8-sig") as f:
        db = json.load(f)
        try:
            produto = db[produtoID]
            campo = produto["campos"][campoID]
        except:
            campo = None
        return campo

def ObterCupom(produtoID, cupom):
    with open("Database/Vendas/produtos.json", encoding="utf-8-sig") as f:
        db = json.load(f)
        try:
            produto = db[produtoID]
            cupom = produto["cupons"][cupom]
        except:
            cupom = None
        return cupom    

def GerarString():
    return ''.join(random.choices(string.ascii_letters + string.digits, k=13))

# Paineis

def ObterPainelPrincipal(inter: disnake.MessageInteraction):
    db = ObterDatabase()

    # Em texto de embed, emojis custom podem virar :nome: se o bot não tiver permissão de emojis externos.
    try:
        _me = getattr(inter.guild, "me", None)
        can_use_external = bool(_me and _me.guild_permissions and _me.guild_permissions.use_external_emojis)
    except Exception:
        can_use_external = False

    caixa_txt = str(caixa) if can_use_external else "📦"

    embed = disnake.Embed(
        title="Gerenciar Painel de Vendas",
        description=f"""
Olá, **{inter.user.name}**,
Utilize este painel para gerenciar o sistema de vendas.
        """,
        color=disnake.Color(0x00FFFF),
        timestamp=datetime.now()
    )
    embed.add_field(name="Total de produtos fornecidos", value=f"{caixa_txt} ``{len(db)} produto(s)``")
    embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon)
    embed.set_thumbnail(url="https://cdn.discordapp.com/attachments/1328079619026321563/1362201918658842874/0cb46b4b0e7ffcef2c33a922b215d228.jpg?ex=680231a5&is=6800e025&hm=3ae126a7e289f424d79ce141dc47527c1d3d51bec8dcdc33b5533c16b444c905&")

    components = [
        [
            disnake.ui.Button(style=disnake.ButtonStyle.green, label="Criar Produto", emoji=safe_emoji(mais2), custom_id="CriarProdutoVendas"),
            disnake.ui.Button(style=disnake.ButtonStyle.green, label="Gerenciar Produtos", emoji=safe_emoji(config3), custom_id="GerenciarProdutosVendas"),
            disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Personalizar Loja", emoji=safe_emoji(wand), custom_id="GerenciarPersonalizarLoja")
        ],
        [ # adicionar Sistema de personalizar loja -> tudo isso daqui
         #    disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Configurar Cargos", emoji=cargo, custom_id="GerenciarCargosVendas"),
             disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Configurar Marca", emoji=safe_emoji(recibo), custom_id="GerenciarMarcaVendas"),
             disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Definir instruções", emoji=safe_emoji(attach), custom_id="DefinirInstrucoesVendas"),
             disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Definir Termos", emoji=safe_emoji(termos), custom_id="GerenciarTermos"),
        ], # dps adicionar sistema de saldo
        [
            disnake.ui.Button(label="Extensões", emoji=safe_emoji(extensao), custom_id="GerenciarExtensoesDeSaldo"),
            disnake.ui.Button(label="Botão Dúvidas", emoji=safe_emoji(duvida), custom_id="GerenciarBotaoDuvidas"),
            disnake.ui.Button(label="Voltar", emoji=safe_emoji(voltar), custom_id="PainelInicial"),
        ],
    ]

    return embed, components

class Produto():
    class CriarProdutoModal(disnake.ui.Modal):
        def __init__(self):
            components = [
                disnake.ui.TextInput(
                    label="Nome",
                    custom_id="name",
                    placeholder="Insira o nome do seu produto",
                    style=TextInputStyle.short,
                ),
                disnake.ui.TextInput(
                    label="Descrição",
                    custom_id="desc",
                    placeholder="Insira uma descrição para seu produto",
                    required=False,
                    style=TextInputStyle.long,
                ),
                disnake.ui.TextInput(
                    label="Ícone (Opcional)",
                    placeholder="Insira uma URL de uma imagem ou gif",
                    custom_id="icon",
                    required=False,
                    style=TextInputStyle.short,
                ),
                disnake.ui.TextInput(
                    label="Banner (Opcional)",
                    placeholder="Insira uma URL de uma imagem ou gif",
                    custom_id="banner",
                    required=False,
                    style=TextInputStyle.short,
                ),
            ]
            super().__init__(title="Criar Produto", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, components=None)
            db = ObterDatabase()
            
            produtoID = GerarString()
            nome = inter.text_values["name"]
            descricao = inter.text_values.get("desc", None)
            entrega_auto = "s"
            icone = inter.text_values.get("icon", None)
            banner = inter.text_values.get("banner", None)

            if entrega_auto == "s" or entrega_auto == "n":
                db[produtoID] = {
                    "nome": nome,
                    "desc": descricao,
                    "entrega": True if entrega_auto == "s" else False,
                    "assets": {
                        "icon": icone,
                        "banner": banner,
                        "hex": "00FFFF"
                    },
                    "campos": {},
                    "criadoEm": int(datetime.now().timestamp()),
                    "cupons": {},
                    "ids": []
                }

                with open("Database/Vendas/produtos.json", "w") as f:
                    json.dump(db, f, indent=4)
                
                embed, components = Produto.ObterPainelGerenciarProduto(inter, produtoID)
                await _edit_inter_message(inter, content="", embed=embed, components=components)
                await inter.followup.send(f"{positivo} Produto **{nome}** criado com sucesso", delete_after=3, ephemeral=True)
            else:
                await _edit_inter_message(inter, content=f"{negativo} Você não informou corretamente a entrega automática.")

    class EditarProdutoModal(disnake.ui.Modal):
        def __init__(self, produtoID):
            self.produtoID = produtoID
            db = ObterProduto(produtoID)
            components = [
                disnake.ui.TextInput(label="Título do Embed", custom_id="name", placeholder="Insira o nome do seu produto", style=TextInputStyle.short, value=db.get("nome")),
                disnake.ui.TextInput(label="Descrição do Embed", custom_id="desc", placeholder="Insira uma descrição para seu produto", required=False, value=db.get("desc"), style=TextInputStyle.long),
                disnake.ui.TextInput(label="Ícone do Embed (URL)", custom_id="icon", required=False, value=db.get("assets", {}).get("icon"), style=TextInputStyle.short),
                disnake.ui.TextInput(label="Banner do Embed (URL)", custom_id="banner", required=False, value=db.get("assets", {}).get("banner"), style=TextInputStyle.short),
                disnake.ui.TextInput(label="Cor em HEX (sem #)", custom_id="hex", placeholder="Ex: 00FFFF", style=TextInputStyle.short, value=db.get("assets", {}).get("hex"), min_length=6, max_length=6),
            ]
            super().__init__(title=f"Editar Embed do Produto", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            await inter.response.defer()
            db = ObterDatabase()
            produto = db[self.produtoID]
            def cor_hex_valida(cor): return bool(re.fullmatch(r"^[0-9A-Fa-f]{6}$", cor))
            hex_val = inter.text_values["hex"]
            if not cor_hex_valida(hex_val): return await inter.followup.send(f"{negativo} O código HEX é inválido.", ephemeral=True)
            produto["nome"] = inter.text_values["name"]
            produto["desc"] = inter.text_values.get("desc")
            produto["assets"]["icon"] = inter.text_values.get("icon")
            produto["assets"]["banner"] = inter.text_values.get("banner")
            produto["assets"]["hex"] = hex_val
            with open("Database/Vendas/produtos.json", "w") as f: json.dump(db, f, indent=4)
            await inter.followup.send(f"{positivo} Embed atualizada!", ephemeral=True, delete_after=3)
            await SincronizarMensagens(inter, self.produtoID)
            embed, components = Produto.ObterPainelEditarProduto(inter, self.produtoID)
            await _edit_inter_message(inter, embed=embed, components=components)

    class EditarContentModal(disnake.ui.Modal):
        def __init__(self, produtoID):
            self.produtoID = produtoID
            produto = ObterProduto(produtoID)
            components = [disnake.ui.TextInput(label="Conteúdo da Mensagem (texto fora do embed)", custom_id="content", style=TextInputStyle.paragraph, value=produto.get("content", ""), required=False)]
            super().__init__(title="Editar Conteúdo", components=components)
        async def callback(self, inter: disnake.ModalInteraction):
            await inter.response.defer()
            db = ObterDatabase()
            db[self.produtoID]["content"] = inter.text_values["content"] or None
            with open("Database/Vendas/produtos.json", "w") as f: json.dump(db, f, indent=4)
            await inter.followup.send(f"{positivo} Conteúdo atualizado!", ephemeral=True, delete_after=3)
            await SincronizarMensagens(inter, self.produtoID)
            embed, components = Produto.ObterPainelEditarProduto(inter, self.produtoID)
            await _edit_inter_message(inter, embed=embed, components=components)

    class ConfigurarImagemModal(disnake.ui.Modal):
        def __init__(self, produtoID):
            self.produtoID = produtoID
            produto = ObterProduto(produtoID)
            components = [disnake.ui.TextInput(label="URL da Imagem Avulsa", custom_id="image_url", placeholder="Insira o link da imagem a ser exibida.", style=TextInputStyle.short, value=produto.get("image_url", ""), required=False)]
            super().__init__(title="Configurar Imagem Avulsa", components=components)
        async def callback(self, inter: disnake.ModalInteraction):
            await inter.response.defer()
            db = ObterDatabase()
            db[self.produtoID]["image_url"] = inter.text_values["image_url"] or None
            with open("Database/Vendas/produtos.json", "w") as f: json.dump(db, f, indent=4)
            await inter.followup.send(f"{positivo} Imagem atualizada!", ephemeral=True, delete_after=3)
            await SincronizarMensagens(inter, self.produtoID)
            embed, components = Produto.ObterPainelEditarProduto(inter, self.produtoID)
            await _edit_inter_message(inter, embed=embed, components=components)

    @staticmethod
    async def GerenciarProdutos(inter: disnake.MessageInteraction):
        await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, components=None)
        db = ObterDatabase()

        options = []
        for product_id, product_data in db.items():
            options.append(
                disnake.SelectOption(
                    label=product_data["nome"],
                    description=f"Campos: {len(product_data['campos'])} | Cupons: {len(product_data['cupons'])}",
                    value=product_id,
                    emoji=safe_emoji(caixa)
                )
            )
        
        if not options:
            options.append(
                disnake.SelectOption(
                    label="Nenhum produto disponível",
                ) 
            )
        
        select = disnake.ui.StringSelect(
            placeholder=f"[{len(db)}] Clique aqui para selecionar",
            custom_id="SelecionarProdutoDropdownVendas",
            options=options,
            disabled=True if len(db) == 0 else False
        )

        components = [
            select,
            disnake.ui.Button(style=disnake.ButtonStyle.green, label="Criar Produto", emoji=safe_emoji(mais2), custom_id="CriarProdutoVendas"),
            disnake.ui.Button(label="Voltar", emoji=safe_emoji(voltar), custom_id="GerenciarPainelVendas"),
        ]
        await _edit_inter_message(inter, content=f"{inter.user.mention} Qual produto deseja gerenciar?", embed=None, components=components)

    @staticmethod
    def ObterPainelGerenciarProduto(inter: disnake.MessageInteraction, produtoID: str):
        db = ObterDatabase()
        produto = ObterProduto(produtoID)
        desc = f"{negativo} ``Não definida``" if produto["desc"] == "" else produto["desc"]

        embed = disnake.Embed(
            description=f"""
    ### Detalhes
    **Descrição do produto:**
    {desc}
            """,
            color=disnake.Color(0x00FFFF),
            timestamp=datetime.now()
        )
        embed.set_author(name=f"Gerenciando o produto: {produto['nome']}")
        embed.add_field(name=f"Campos", value=f"-# {len(produto['campos'])} campo(s) fornecidos", inline=True)
        embed.add_field(name=f"Cupons", value=f"-# {len(produto['cupons'])} cupom(ns)", inline=True)
        embed.add_field(name=f"Informações das vendas", value=f"-# {len(produto['cupons'])} cupom(ns)", inline=True)
        embed.add_field(name=f"Entrega automática", value="-# Sim" if produto["entrega"] == True else "-# Não", inline=True)
        embed.add_field(name=f"Criado em", value=f"-# <t:{produto['criadoEm']}:f>", inline=True)
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon)

        components = [
            [
                disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Editar Produto", emoji=safe_emoji(editar), custom_id=f"EditarProduto_{produtoID}"),
                disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Gerenciar Campos", emoji=safe_emoji(caixa), custom_id=f"GerenciarCampos_{produtoID}"),
                disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Gerenciar Cupons", emoji=safe_emoji(cupom), custom_id=f"GerenciarCupons_{produtoID}"),
            ],
            [
                disnake.ui.Button(style=disnake.ButtonStyle.green, label="Colocar a venda", emoji=safe_emoji(arrow), custom_id=f"ColocarVenda_{produtoID}"),
                disnake.ui.Button(
                    label="Entrega automática",
                    emoji=safe_emoji(reload),
                    style=disnake.ButtonStyle.green if produto["entrega"] == True else disnake.ButtonStyle.red,
                    custom_id=f"AtivarDesativarEntregaAuto_{produtoID}"
                ),
                disnake.ui.Button(style=disnake.ButtonStyle.red, label="Excluir produto", emoji=safe_emoji(apagar), custom_id=f"ApagarProduto_{produtoID}"),
            ],
            [
                disnake.ui.Button(label="Sincronizar Mensagens", emoji=safe_emoji(reload), custom_id=f"SincronizarProduto_{produtoID}"),
                disnake.ui.Button(label="Voltar", emoji=safe_emoji(voltar), custom_id="GerenciarProdutosVendas"),
            ]
        ]

        return embed, components

    @staticmethod
    def ObterPainelEditarProduto(inter: disnake.MessageInteraction, produtoID: str):
        produto = ObterProduto(produtoID)
        is_content_set = bool(produto.get("content"))
        is_embed_set = bool(produto.get("desc") or produto.get("nome") != "Produto Sem Nome" or produto.get("assets", {}).get("icon") or produto.get("assets", {}).get("banner"))
        is_image_set = bool(produto.get("image_url"))
        
        embed = disnake.Embed(title=f"Painel de Edição: {produto.get('nome')}", description="Selecione o que você deseja editar neste produto.", color=disnake.Color(0x00FFFF))
        
        row1 = disnake.ui.ActionRow()
        row1.add_button(label="Editar Conteúdo", emoji=safe_emoji(editar), custom_id=f"EditarConteudo_{produtoID}", style=ButtonStyle.primary)
        row1.add_button(emoji=safe_emoji(apagar), custom_id=f"LimparConteudo_{produtoID}", style=ButtonStyle.red, disabled=not is_content_set)
        
        row2 = disnake.ui.ActionRow()
        row2.add_button(label="Editar Embed", emoji=safe_emoji(editar), custom_id=f"EditarEmbed_{produtoID}", style=ButtonStyle.primary)
        row2.add_button(emoji=safe_emoji(apagar), custom_id=f"LimparEmbed_{produtoID}", style=ButtonStyle.red, disabled=not is_embed_set)
        
        row3 = disnake.ui.ActionRow()
        row3.add_button(label="Configurar Imagem", emoji=safe_emoji(config3), custom_id=f"ConfigurarImagem_{produtoID}", style=ButtonStyle.secondary)
        row3.add_button(emoji=safe_emoji(apagar), custom_id=f"LimparImagem_{produtoID}", style=ButtonStyle.red, disabled=not is_image_set)
        
        row4 = disnake.ui.ActionRow()
        row4.add_button(label="Voltar", emoji=safe_emoji(voltar), custom_id=f"GerenciarProduto_{produtoID}")

        return embed, [row1, row2, row3, row4]

    @staticmethod
    def Apagar(produtoID: str):
        db = ObterDatabase()

        del(db[produtoID])

        with open("Database/Vendas/produtos.json", "w") as f:
            json.dump(db, f, indent=4)

class Campo():
    class Criar(disnake.ui.Modal):
        def __init__(self, produtoID):
            self.produtoID = produtoID
            components = [
                disnake.ui.TextInput(
                    label="Nome do campo",
                    placeholder="Insira o nome desejado",
                    custom_id="name",
                    style=TextInputStyle.short,
                    max_length=50,
                ),
                disnake.ui.TextInput(
                    label="Descrição do campo",
                    placeholder="Insira a descrição desejada",
                    custom_id="desc",
                    required=False,
                    style=TextInputStyle.paragraph,
                ),
                disnake.ui.TextInput(
                    label="Preço do campo",
                    placeholder="Insira o preço desejado (BRL)",
                    custom_id="price",
                    style=TextInputStyle.short,
                ),
              disnake.ui.TextInput(
                    label="Emoji do campo (Opcional)",
                    placeholder="Ex: 🛒 ou <:emoji:12345>",
                    custom_id="emoji",
                    style=TextInputStyle.short,
                    required=False
                ),
            ]
            super().__init__(title="Criar Campo", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            db = ObterDatabase()
            produto = ObterProduto(self.produtoID)
            campoID = GerarString()
            nome = inter.text_values["name"]
            desc = inter.text_values["desc"]
            preco = inter.text_values["price"]
            emoji = inter.text_values.get("emoji", None) # --- ADICIONE ESTA LINHA ---
          

            try:
                preco = float(preco)
                preco = "{:.2f}".format(preco)
            except: return await inter.response.send_message(f"{negativo} Você informou um valor errado. Utilize números inteiros/quebrados positivos.", ephemeral=True)

            await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, components=None)

            db[self.produtoID]["campos"][campoID] = {
                "nome": nome,
                "desc": desc,
                "preco": preco,
                "emoji": emoji,
                "condicoes": {
                    "valorMin": None,
                    "valorMax": None,
                    "quantidadeMin": None,
                    "quantidadeMax": None,
                    "idCargo": []
                },
                "estoque": [],
                "estoqueinfo": {
                    "last": None,
                    "alertas": []
                },
                "cargos": {
                    "add": [],
                    "rem": []
                }
            }

            with open("Database/Vendas/produtos.json", "w") as f:
                json.dump(db, f, indent=4)
            
            embed, components = Campo.ObterPainelGerenciarCampo(inter, self.produtoID, campoID)
            await _edit_inter_message(inter, content="", embed=embed, components=components)
            await SincronizarMensagens(inter, self.produtoID)

    class Editar(disnake.ui.Modal):
        def __init__(self, produtoID, campoID):
            self.produtoID = produtoID
            self.campoID = campoID

            campo = ObterCampo(produtoID=produtoID, campoID=campoID)

            components = [
                disnake.ui.TextInput(
                    label="Nome do campo",
                    placeholder="Insira o nome desejado",
                    custom_id="name",
                    value=campo["nome"],
                    style=TextInputStyle.short,
                    max_length=50,
                ),
                disnake.ui.TextInput(
                    label="Descrição do campo",
                    placeholder="Insira a descrição desejada",
                    custom_id="desc",
                    required=False,
                    value=campo["desc"],
                    style=TextInputStyle.paragraph,
                ),
                disnake.ui.TextInput(
                    label="Preço do campo",
                    placeholder="Insira o preço desejado (BRL)",
                    custom_id="price",
                    value=f"{campo['preco']}",
                    style=TextInputStyle.short,
                ),
              disnake.ui.TextInput(
                    label="Emoji do campo (Opcional)",
                    placeholder="Ex: 🛒 ou <:emoji:12345>",
                    custom_id="emoji",
                    style=TextInputStyle.short,
                    required=False,
                    value=campo.get("emoji", "") # Pré-preenche com o emoji existente
                ),
            ]
            super().__init__(title="Criar Campo", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            db = ObterDatabase()
            produto = ObterProduto(self.produtoID)
            nome = inter.text_values["name"]
            desc = inter.text_values["desc"]
            preco = inter.text_values["price"]
            emoji = inter.text_values.get("emoji", None) # --- ADICIONE ESTA LINHA ---
      
            try:
                preco = float(preco)
                preco = "{:.2f}".format(preco)
            except: return await inter.response.send_message(f"{negativo} Você informou um valor errado. Utilize números inteiros/quebrados positivos.", ephemeral=True)

            await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, components=None)

            db[self.produtoID]["campos"][self.campoID]["nome"] = nome
            db[self.produtoID]["campos"][self.campoID]["desc"] = desc
            db[self.produtoID]["campos"][self.campoID]["preco"] = preco
            db[self.produtoID]["campos"][self.campoID]["emoji"] = emoji # --- ADICIONE ESTA LINHA ---

            with open("Database/Vendas/produtos.json", "w") as f:
                json.dump(db, f, indent=4)
            
            embed, components = Campo.ObterPainelGerenciarCampo(inter, self.produtoID, self.campoID)
            await _edit_inter_message(inter, content="", embed=embed, components=components)
            await SincronizarMensagens(inter, self.produtoID)

    class Condicoes(disnake.ui.Modal):
        def __init__(self, produtoID, campoID):
            self.produtoID = produtoID
            self.campoID = campoID

            campo = ObterCampo(produtoID=produtoID, campoID=campoID)
            idsFormatado = "\n".join(map(str, campo["condicoes"]["idCargo"]))
            valorMin = str(campo["condicoes"]["valorMin"]) if campo["condicoes"]["valorMin"] else ""
            valorMax = str(campo["condicoes"]["valorMin"]) if campo["condicoes"]["valorMax"] else ""
            quantidadeMin = str(campo["condicoes"]["quantidadeMin"]) if campo["condicoes"]["quantidadeMin"] else ""
            quantidadeMax = str(campo["condicoes"]["quantidadeMax"]) if campo["condicoes"]["quantidadeMax"] else ""

            components = [
                disnake.ui.TextInput(
                    label="Valor mínimo",
                    placeholder="Coloque o valor mínimo para comprar",
                    custom_id="valuemin",
                    required=False,
                    value=valorMin,
                    style=TextInputStyle.short,
                    max_length=50,
                ),
                disnake.ui.TextInput(
                    label="Valor máximo",
                    placeholder="Coloque o valor máximo para comprar",
                    custom_id="valuemax",
                    required=False,
                    value=valorMax,
                    style=TextInputStyle.short,
                ),
                disnake.ui.TextInput(
                    label="Quantidade mínima",
                    placeholder="Coloque a quantidade mínima para comprar",
                    custom_id="quantidademin",
                    required=False,
                    value=quantidadeMin,
                    style=TextInputStyle.short,
                ),
                disnake.ui.TextInput(
                    label="Quantidade máxima",
                    placeholder="Coloque a quantidade máxima para comprar",
                    custom_id="quantidademax",
                    required=False,
                    value=quantidadeMax,
                    style=TextInputStyle.short, 
                ),
            ]
            super().__init__(title="Gerenciar Condições", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            try:
                valuemin = float(inter.text_values["valuemin"]) if inter.text_values["valuemin"] else None
                valuemax = float(inter.text_values["valuemax"]) if inter.text_values["valuemax"] else None
                quantidademin = int(inter.text_values["quantidademin"]) if inter.text_values["quantidademin"] else None
                quantidademax = int(inter.text_values["quantidademax"]) if inter.text_values["quantidademax"] else None
            except:
                await inter.response.send_message(f"{negativo} Você informou algum valor inválido.")

            db = ObterDatabase()
            campo = db[self.produtoID]["campos"][self.campoID]
            campo["condicoes"]["valorMin"] = valuemin
            campo["condicoes"]["valorMax"] = valuemax
            campo["condicoes"]["quantidadeMin"] = quantidademin
            campo["condicoes"]["quantidadeMax"] = quantidademax
        
            with open("Database/Vendas/produtos.json", "w") as f:
                json.dump(db, f, indent=4)
            
            embed, components = Campo.ObterPainelGerenciarCampo(inter, self.produtoID, self.campoID)
            await inter.response.edit_message(embed=embed, components=components)

    class Cargos():
        @staticmethod
        def ObterDropdown(inter: disnake.MessageInteraction, produtoID: str, campoID: str):
            campo = ObterCampo(produtoID=produtoID, campoID=campoID)

            roleAdd = []
            for roleID in campo["cargos"]["add"]:
                try:
                    role = inter.guild.get_role(int(roleID))
                    if role:
                        roleAdd.append(SelectDefaultValue(id=role.id, type=SelectDefaultValueType.role))
                except: 
                    pass

            roleRem = []
            for roleID in campo["cargos"]["rem"]:
                try:
                    role = inter.guild.get_role(int(roleID))
                    if role:
                        roleRem.append(SelectDefaultValue(id=role.id, type=SelectDefaultValueType.role))
                except: 
                    pass

            dropdownCargos = [
                disnake.ui.RoleSelect(
                    placeholder="Selecione os cargos para serem adicionados",
                    max_values=25,
                    min_values=0,
                    custom_id=f"GerenciarCargos_Adicionar_{produtoID}_{campoID}",
                    default_values=roleAdd if roleAdd else None
                ),
                disnake.ui.RoleSelect(
                    placeholder="Selecione os cargos para serem removidos",
                    max_values=25,
                    min_values=0,
                    custom_id=f"GerenciarCargos_Remover_{produtoID}_{campoID}",
                    default_values=roleRem if roleRem else None
                ),
            ]

            return dropdownCargos
        
        @staticmethod
        def atualizarDB(produtoID: str, campoID: str, cargosAdd=None, cargosRem=None):
            db = ObterDatabase()

            if cargosAdd:
                db[produtoID]["campos"][campoID]["cargos"]["add"] = cargosAdd if cargosAdd else []
            
            if cargosRem:
                db[produtoID]["campos"][campoID]["cargos"]["rem"] = cargosRem if cargosRem else []

            with open("Database/Vendas/produtos.json", "w") as f:
                json.dump(db, f, indent=4)

    @staticmethod
    async def Apagar(inter, produtoID: str, campoID: str):
        db = ObterDatabase()
        del(db[produtoID]["campos"][campoID])

        with open("Database/Vendas/produtos.json", "w") as f:
            json.dump(db, f, indent=4)

        await SincronizarMensagens(inter, produtoID)


    @staticmethod
    async def GerenciarCampos(inter: disnake.MessageInteraction, produtoID: str):
        await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, components=None)
        db = ObterDatabase()
        campos = db[produtoID]["campos"]

        options = []
        for campoID, campodata in campos.items():
            options.append(
                disnake.SelectOption(
                    label=campodata["nome"],
                    description=f"R${campodata['preco']}",
                    value=f"{produtoID}_{campoID}",
                    emoji=config3
                )
            )
        
        if not options:
            options.append(
                disnake.SelectOption(
                    label="Nenhum campo disponível",
                ) 
            )
        
        select = disnake.ui.StringSelect(
            placeholder=f"[{len(campos)}] Clique aqui para selecionar",
            custom_id="SelecionarCampoDropdownVendas",
            options=options,
            disabled=True if len(campos) == 0 else False
        )

        components = [
            select,
            disnake.ui.Button(style=disnake.ButtonStyle.green, label="Criar Campo", emoji=mais2, custom_id=f"CriarCampo_{produtoID}"),
            disnake.ui.Button(label="Voltar", emoji=voltar, custom_id=f"GerenciarProduto_{produtoID}"),
        ]
        await _edit_inter_message(inter, content=f"{inter.user.mention} Qual campo deseja gerenciar?", embed=None, components=components)

    @staticmethod
    def ObterPainelGerenciarCampo(inter: disnake.MessageInteraction, produtoID: str, campoID: str):
        produto = ObterProduto(produtoID=produtoID)
        campo = ObterCampo(produtoID=produtoID, campoID=campoID)
        emoji_configurado = campo.get("emoji") or f"{negativo} ``Não definido``"
        cond = campo["condicoes"]
        valor_min_str = f"{negativo} ``Não informado``" if cond["valorMin"] == None else f"`R${cond['valorMin']}`"
        valor_max_str = f"{negativo} ``Não informado``" if cond["valorMax"] == None else f"`R${cond['valorMax']}`"
        qtd_min_str = f"{negativo} ``Não informado``" if cond["quantidadeMin"] == None else f"`{cond['quantidadeMin']}`"
        qtd_max_str = f"{negativo} ``Não informado``" if cond["quantidadeMax"] == None else f"`{cond['quantidadeMax']}`"
        ultima_rep_str = f"<t:{campo['estoqueinfo']['last']}:f>" if campo["estoqueinfo"]["last"] else f"{negativo} ``Não disponível``"

        embed = disnake.Embed(
            description=f"""
### Detalhes
**Nome do produto:** ``{produto["nome"]}``
**Nome do campo:** ``{campo["nome"]}``
**Preço do campo:** ``R${campo["preco"]}``
**Emoji do campo:** {emoji_configurado} 
**Descrição:**
{f"{negativo} ``Não informado``" if campo["desc"] == "" else campo["desc"]}
            """,
            color=disnake.Color(0x00FFFF),
            timestamp=datetime.now()
        )
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon)
        embed.add_field(name="Condições", 
        value=f"""
-# Valor mínimo: {valor_min_str}
-# Valor máximo: {valor_max_str}
-# Quantidade mínima: {qtd_min_str}
-# Quantidade máxima: {qtd_max_str}
-# Quem não pode comprar? {len(cond['idCargo'])} cargos
        """,
        inline=False)
        embed.add_field(name="Estoque disponível", value=f"``{len(campo['estoque'])}``", inline=True)
        embed.add_field(name="Última reposição", value=f"{ultima_rep_str}", inline=True)
        embed.add_field(name="Cargos", value=f"""
-# Para adicionar: `{len(campo["cargos"]["add"])}`
-# Para remover: `{len(campo["cargos"]["rem"])}`
        """,
        inline=False)

        components = [
            [
                disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Editar Campo", emoji=editar, custom_id=f"EditarCampo_{produtoID}_{campoID}"),
                disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Gerenciar Estoque", emoji=caixa, custom_id=f"GerenciarEstoque_{produtoID}_{campoID}"),
            ],
            [
                disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Gerenciar Condições", emoji=attach, custom_id=f"GerenciarCondicoes_{produtoID}_{campoID}"),
                disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Gerenciar Cargos", emoji=users, custom_id=f"GerenciarCargos_{produtoID}_{campoID}"),
            ],
            [

                disnake.ui.Button(style=disnake.ButtonStyle.red, label="Excluir campo", emoji=apagar, custom_id=f"ApagarCampo_{produtoID}_{campoID}"),
                disnake.ui.Button(style=disnake.ButtonStyle.red, label="Limpar Estoque", emoji=wand, custom_id=f"LimparEstoque_{produtoID}_{campoID}"),
            ],
            [
                disnake.ui.Button(label="Sincronizar Mensagens", emoji=reload, custom_id=f"SincronizarProduto_{produtoID}"),
                disnake.ui.Button(label="Voltar", emoji=voltar, custom_id=f"GerenciarProduto_{produtoID}"),
            ]
        ]

        return embed, components

    class Estoque():
        class AdicionarEstoqueFantasmaModal(disnake.ui.Modal):
            def __init__(self, produtoID: str, campoID: str):
                self.produtoID = produtoID
                self.campoID = campoID
                components = [
                    disnake.ui.TextInput(
                        label="Quantidade do Estoque Fantasma",
                        custom_id="quantidade_fantasma",
                        style=disnake.TextInputStyle.short,
                        placeholder="Digite a quantidade (número inteiro)",
                    ),
                    disnake.ui.TextInput(
                        label="Valor/Informação Entregue",
                        custom_id="valor_fantasma",
                        style=disnake.TextInputStyle.paragraph,
                        placeholder="Exemplo: Abra um suporte para resolver o problema",
                        required=True
                    ),
                ]
                super().__init__(title="Adicionar Estoque Fantasma", components=components)

            async def callback(self, inter: disnake.ModalInteraction):
                quantidade_texto = inter.text_values.get("quantidade_fantasma", "").strip()
                valor_fantasma = inter.text_values.get("valor_fantasma", "").strip()

                try:
                    quantidade = int(quantidade_texto)
                    if quantidade <= 0:
                        return await inter.response.send_message(f"{negativo} Quantidade inválida: insira um número inteiro maior que zero.", ephemeral=True)
                except ValueError:
                    await inter.response.send_message(f"{negativo} Quantidade inválida: insira um número inteiro maior que zero.", ephemeral=True)
                    return
            
                db = ObterDatabase()
                estoque_fantasma = [valor_fantasma] * quantidade
                db[self.produtoID]["campos"][self.campoID]["estoque"].extend(estoque_fantasma)
                db[self.produtoID]["campos"][self.campoID]["estoqueinfo"]["last"] = int(datetime.now().timestamp())

                with open("Database/Vendas/produtos.json", "w") as f:
                    json.dump(db, f, indent=4)

                embed, components = Campo.ObterPainelGerenciarCampo(inter, self.produtoID, self.campoID)
                await inter.response.edit_message("", embed=embed, components=components)
                await inter.followup.send(f"{positivo} Estoque adicionado com sucesso.\nInformações: ``{quantidade_texto}x {valor_fantasma}``", ephemeral=True)
                await SincronizarMensagens(inter, self.produtoID)
                await NotificarUserEstoque(inter, self.produtoID, self.campoID)

        class AdicionarEstoqueModal(disnake.ui.Modal):
            def __init__(self, produtoID, campoID):
                self.produtoID = produtoID
                self.campoID = campoID
                components = [
                    disnake.ui.TextInput(
                        label="Estoque (separado por linha)",
                        custom_id="estoque",
                        style=TextInputStyle.long,
                    ),
                ]
                super().__init__(title="Adicionar Estoque", components=components)

            async def callback(self, inter: disnake.ModalInteraction):
                await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, components=None)

                estoque_texto = inter.text_values.get("estoque")
                estoque_itens = [item.strip() for item in estoque_texto.split("\n") if item.strip()]
                
                if not estoque_itens:
                    await inter.response.send_message(f"{negativo} Nenhum item válido detectado no estoque.", ephemeral=True)
                    return

                db = ObterDatabase()
                db[self.produtoID]["campos"][self.campoID]["estoque"].extend(estoque_itens)
                db[self.produtoID]["campos"][self.campoID]["estoqueinfo"]["last"] = int(datetime.now().timestamp())

                with open("Database/Vendas/produtos.json", "w") as f:
                    json.dump(db, f, indent=4)

                embed, components = Campo.ObterPainelGerenciarCampo(inter, self.produtoID, self.campoID)
                await _edit_inter_message(inter, content="", embed=embed, components=components)
                await inter.followup.send(f"{positivo} Estoque adicionado com sucesso.", ephemeral=True)
                await SincronizarMensagens(inter, self.produtoID)
                await NotificarUserEstoque(inter, self.produtoID, self.campoID)

        @staticmethod
        def ObterPainelGerenciarEstoque(inter: disnake.MessageInteraction, produtoID: str, campoID: str):
            embed = None
            components = [
                [
                    disnake.ui.Button(style=disnake.ButtonStyle.green, label="Adicionar", emoji=mais2, custom_id=f"AdicionarEstoque_{produtoID}_{campoID}"),
                    disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Adicionar Estoque Fantasma", emoji=fantasma, custom_id=f"AdicionarEstoqueFantasma_{produtoID}_{campoID}"),
                ],
                [
                    disnake.ui.Button(style=disnake.ButtonStyle.green, label="Enviar Arquivo", emoji=diretorio, custom_id=f"EnviarArquivoEstoque_{produtoID}_{campoID}"),
                    disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Pegar item do estoque", emoji=arrow, custom_id=f"PegarItemEstoque_{produtoID}_{campoID}"),
                ],
                [
                   disnake.ui.Button(label="Ver estoque", emoji=lupa, custom_id=f"VerEstoque_{produtoID}_{campoID}"),
                   disnake.ui.Button(label="Voltar", emoji=voltar, custom_id=f"GerenciarCampo_{produtoID}_{campoID}"),
                ]
            ]

            return embed, components
    
        @staticmethod
        async def AdicionarEstoqueArquivo(inter: disnake.MessageInteraction, produtoID: str, campoID: str):
            db = ObterDatabase()
            await inter.response.send_message("Envie o arquivo `.txt` contendo o estoque.", ephemeral=True)
            
            def check(message):
                return message.author == inter.author and isinstance(message, disnake.Message) and message.attachments
            
            try:
                msg = await inter.bot.wait_for("message", check=check, timeout=60.0)
            except Exception as e:
                return await _edit_inter_message(inter, content=f"{negativo} Tempo esgotado. Operação cancelada.")
            
            for attachment in msg.attachments:
                if attachment.filename.endswith(".txt"):
                    file_content = await attachment.read()
                    file_content = file_content.decode("utf-8")
                    
                    estoque_itens = [item.strip() for item in file_content.split("\n") if item.strip()]
                    
                    db[produtoID]["campos"][campoID]["estoque"].extend(estoque_itens)
                    db[produtoID]["campos"][campoID]["estoqueinfo"]["last"] = int(datetime.now().timestamp())
                    
                    with open("Database/Vendas/produtos.json", "w") as f:
                        json.dump(db, f, indent=4)
                    
                    await msg.delete()
            
            embed, components = Campo.ObterPainelGerenciarCampo(inter, produtoID, campoID)
            await _edit_inter_message(inter, content="", embed=embed, components=components)
            
            await inter.followup.send(f"{positivo} Estoque adicionado com sucesso.", ephemeral=True)
            await SincronizarMensagens(inter, produtoID)
            await NotificarUserEstoque(inter, produtoID, campoID)

        @staticmethod
        def ApagarEstoque(produtoID: str, campoID: str):
            db = ObterDatabase()
            db[produtoID]["campos"][campoID]["estoque"] = []

            with open("Database/Vendas/produtos.json", "w") as f:
                json.dump(db, f, indent=4)

        @staticmethod
        def ObterEstoque(produtoID: str, campoID: str):
            nome_arquivo = f"Estoque_{produtoID}_{campoID}.txt"
            caminho_pasta = os.path.join("Database", "Vendas", "temp")
            caminho_completo = os.path.join(caminho_pasta, nome_arquivo)
            
            campo = ObterCampo(produtoID, campoID)
            os.makedirs(caminho_pasta, exist_ok=True)
            
            with open(caminho_completo, "w", encoding="utf-8") as arquivo:
                for linha in campo["estoque"]:
                    arquivo.write(linha + "\n")
            
            return caminho_completo

        @staticmethod
        def ObterItemEstoque(produtoID: str, campoID: str):
            db = ObterDatabase()
            estoque = db[produtoID]["campos"][campoID]["estoque"]
            item = estoque.pop(0)
            
            with open("Database/Vendas/produtos.json", "w") as f:
                json.dump(db, f, indent=4)
            
            return item

class Cupom():
    class CriarModal(disnake.ui.Modal):
        def __init__(self, produtoID: str):
            self.produtoID = produtoID
            components = [
                disnake.ui.TextInput(
                    label="Código do cupom",
                    placeholder="Ex: DESCONTO10",
                    custom_id="code",
                    style=disnake.TextInputStyle.short,
                    max_length=50,
                ),
                disnake.ui.TextInput(
                    label="Porcentagem de desconto (%)",
                    placeholder="Ex: 10 para 10% ou 5.5 para 5,5%",
                    custom_id="porcentagem",
                    style=disnake.TextInputStyle.short,
                ),
            ]
            super().__init__(title="Criar Cupom", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            nome_cupom = inter.text_values["code"].strip()
            porcentagem_texto = inter.text_values["porcentagem"].strip()

            try:
                porcentagem = float(porcentagem_texto)
                if porcentagem <= 0 or porcentagem > 100:
                    return await inter.response.send_message(f"{negativo} Insira um valor numérico válido entre 0 e 100!", ephemeral=True)
            except ValueError:
                return await inter.response.send_message(f"{negativo} Insira um valor numérico válido entre 0 e 100!", ephemeral=True)

            Cupom.Criar(nome_cupom, porcentagem, self.produtoID)
            embed, components = Cupom.ObterPainel(inter, self.produtoID, nome_cupom)
            await inter.response.edit_message("", embed=embed, components=components)

    class EditarModal(disnake.ui.Modal):
        def __init__(self, produtoID: str, nome: str):
            self.produtoID = produtoID
            self.nome = nome

            cupom = ObterCupom(produtoID, nome)

            components = [
                disnake.ui.TextInput(
                    label="Código do cupom",
                    placeholder="Ex: DESCONTO10",
                    custom_id="code",
                    style=disnake.TextInputStyle.short,
                    value=cupom["nome"],
                    max_length=50,
                ),
                disnake.ui.TextInput(
                    label="Porcentagem de desconto (%)",
                    placeholder="Ex: 10 para 10% ou 5.5 para 5,5%",
                    custom_id="porcentagem",
                    value=f"{cupom['porcentagem']}",
                    style=disnake.TextInputStyle.short,
                ),
            ]
            super().__init__(title="Editar Cupom", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            nome_cupom = inter.text_values["code"].strip()
            porcentagem_texto = inter.text_values["porcentagem"].strip()

            try:
                porcentagem = float(porcentagem_texto)
                if porcentagem <= 0 or porcentagem > 100:
                    return await inter.response.send_message(f"{negativo} Insira um valor numérico válido entre 0 e 100!", ephemeral=True)
            except ValueError:
                return await inter.response.send_message(f"{negativo} Insira um valor numérico válido entre 0 e 100!", ephemeral=True)

            Cupom.Editar(nome_cupom, porcentagem, self.produtoID)
            embed, components = Cupom.ObterPainel(inter, self.produtoID, nome_cupom)
            await inter.response.edit_message("", embed=embed, components=components)

    class AvançadosModal(disnake.ui.Modal):
        def __init__(self, produtoID: str, nome: str):
            self.produtoID = produtoID
            self.nome = nome

            cupom = ObterCupom(produtoID, nome)

            components = [
                disnake.ui.TextInput(
                    label="Valor mínimo para usar",
                    placeholder="Ex: 10 para 10 reais",
                    custom_id="value",
                    required=False,
                    style=disnake.TextInputStyle.short,
                    value=cupom["usage"]["minvalue"],
                ),
                disnake.ui.TextInput(
                    label="Uso máximos (TOTAL)",
                    placeholder="Ex: 10 para 10 usos total",
                    custom_id="uses",
                    required=False,
                    value=cupom["usage"]["maxuses"],
                    style=disnake.TextInputStyle.short,
                ),
            ]
            super().__init__(title="Editar Avançados Cupom", components=components)

        async def callback(self, inter: disnake.ModalInteraction):
            try:
                valormin = int(inter.text_values["value"].strip()) if inter.text_values["value"].strip() else ""
                usemax = int(inter.text_values["uses"].strip()) if inter.text_values["uses"].strip() else ""
            except:
                return await inter.response.send_message(f"{negativo} Forneça números válidos.", ephemeral=True)

            db = ObterDatabase()
            db[self.produtoID]["cupons"][self.nome] = {
                "nome": db[self.produtoID]["cupons"][self.nome]["nome"],
                "porcentagem": db[self.produtoID]["cupons"][self.nome]["porcentagem"],
                "usage": {
                    "minvalue": valormin,
                    "maxuses": usemax
                },
                "estatistics": {
                    "uses": db[self.produtoID]["cupons"][self.nome]["estatistics"]["uses"],
                    "economizado": db[self.produtoID]["cupons"][self.nome]["estatistics"]["economizado"]
                },
            }

            with open("Database/Vendas/produtos.json", "w") as f:
                json.dump(db, f, indent=4)

            embed, components = Cupom.ObterPainel(inter, self.produtoID, self.nome)
            await inter.response.edit_message("", embed=embed, components=components)

    @staticmethod
    def Criar(nome, porcentagem, produtoID):
        db = ObterDatabase()

        db[produtoID]["cupons"][nome] = {
            "nome": nome,
            "porcentagem": float(porcentagem),
            "usage": {
                "minvalue": "",
                "maxuses": ""
            },
            "estatistics": {
                "uses": 0,
                "economizado": 0
            },
        }

        with open("Database/Vendas/produtos.json", "w") as f:
            json.dump(db, f, indent=4)

    @staticmethod
    def Editar(nome, porcentagem, produtoID):
        db = ObterDatabase()

        db[produtoID]["cupons"][nome] = {
            "nome": nome,
            "porcentagem": float(porcentagem),
            "usage": {
                "minvalue": db[produtoID]["cupons"][nome]["usage"]["minvalue"],
                "maxuses": db[produtoID]["cupons"][nome]["usage"]["maxuses"]
            },
            "estatistics": {
                "uses": db[produtoID]["cupons"][nome]["estatistics"]["uses"],
                "economizado": db[produtoID]["cupons"][nome]["estatistics"]["economizado"]
            },
        }

        with open("Database/Vendas/produtos.json", "w") as f:
            json.dump(db, f, indent=4)
    
    @staticmethod
    def Apagar(produtoID, nome):
        db = ObterDatabase()
        del db[produtoID]["cupons"][nome]

        with open("Database/Vendas/produtos.json", "w") as f:
            json.dump(db, f, indent=4)


    @staticmethod
    async def GerenciarCupons(inter: disnake.MessageInteraction, produtoID: str):
        await inter.response.edit_message(f"{carregarAnimado} Carregando cupons...", embed=None, components=None)

        db = ObterDatabase()

        product_data = db[produtoID]
        cupons = product_data.get("cupons", {})

        options = []
        for cupom_id, cupom_data in cupons.items():
            desconto = cupom_data.get("porcentagem", "Desconhecido")
            options.append(
                disnake.SelectOption(
                    label=f"{cupom_id}",
                    description=f"Porcentagem: {desconto}%",
                    value=f"{produtoID}_{cupom_id}"
                )
            )

        if not options:
            options.append(
                disnake.SelectOption(
                    label="Nenhum cupom disponível",
                    value="nenhum",
                    description="Não há cupons cadastrados."
                )
            )

        select = disnake.ui.StringSelect(
            placeholder=f"[{len(cupons)}] Selecione um cupom para gerenciar",
            custom_id="SelecionarCupomDropdownVendas",
            options=options,
            disabled=len(options) == 1 and options[0].value == "nenhum"
        )

        components = [
            select,
            disnake.ui.Button(style=disnake.ButtonStyle.green, label="Adicionar Cupom", emoji=mais2, custom_id=f"AdicionarCupom_{produtoID}"),
            disnake.ui.Button(label="Voltar", emoji=voltar, custom_id=f"GerenciarProduto_{produtoID}"),
        ]

        await _edit_inter_message(
            inter,
            content=f"{inter.user.mention} Qual cupom deseja gerenciar?",
            embed=None,
            components=components
        )

    @staticmethod
    def ObterPainel(inter, produtoID, nome):
        db = ObterDatabase()
        cupom = db[produtoID]["cupons"][nome]
        usage = cupom["usage"]
        stats = cupom["estatistics"]
        valorMin = f"R${usage['minvalue']}" if usage["minvalue"] != "" else f"Não definido"
        maxUses = f"{usage['maxuses']}" if usage["maxuses"] != "" else f"Não definido"
        usos = f"{stats['uses']}"
        economizado = f"R${stats['economizado']}"

        embed = disnake.Embed(
            description=f"""
### Detalhes
**Nome/Código:** ``{nome}``
**Porcentagem:** ``{cupom["porcentagem"]}%``
            """,
            color=disnake.Color(0x00FFFF),
            timestamp=datetime.now()
        )
        embed.set_author(name=f"Gerenciando o cupom: {nome}")
        embed.add_field(name="Informações Avançadas", value=f"-# Valor mínimo: {valorMin}\n-# Usos máximos: {maxUses}", inline=True)
        embed.add_field(name="Estatísticas", value=f"-# Usos: {usos}\n-# Valor economizado: {economizado}", inline=True)
        embed.set_footer(text=inter.guild.name, icon_url=inter.guild.icon)

        components = [
            [
                disnake.ui.Button(style=disnake.ButtonStyle.blurple, label="Editar", emoji=editar, custom_id=f"EditarCupom_{produtoID}_{nome}"),
                disnake.ui.Button(style=disnake.ButtonStyle.grey, label="Avançados", emoji=config2, custom_id=f"Avancados_{produtoID}_{nome}"),
            ],
            [

                disnake.ui.Button(style=disnake.ButtonStyle.red, label="Excluir Cupom", emoji=apagar, custom_id=f"ApagarCupom_{produtoID}_{nome}"),
                disnake.ui.Button(label="Voltar", emoji=voltar, custom_id=f"GerenciarCupons_{produtoID}"),
            ]
        ]

        if cupom: return embed, components
        else: return None, None

# Personalizar Loja
class PersonalizarLoja():
    async def PersonalizarLoja(inter: disnake.MessageInteraction):
        with open("Database/Vendas/vendas.json") as f:
            config = json.load(f)
        
        embed = disnake.Embed(
            title="Personalizar Loja",
            description="""
Aqui você consegue personalizar e configurar a sua loja do seu jeito. Use sua criatividade para alterar cores, cargos e instruções.
**Lembre-se:** as alterações são utilizadas apenas na parte do carrinho.
""",
            color=disnake.Color(0x00FFFF),
            timestamp=datetime.now()
        )

# Events Listener

class VendasCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Commands

    @commands.slash_command()
    async def manage(self, inter):
        pass

    @manage.sub_command(description="Use to manage a specific product")
    async def produto(
        self,
        inter: disnake.ApplicationCommandInteraction,
        produto: str = commands.Param(description="Selecione um produto", autocomplete=True),
    ):
        if not VerificarDM(inter):
            return await inter.response.send_message(f"{negativo} Use este comando apenas em servidores", ephemeral=True)
        
        if produto != "FaltamPermissoes":
            embed, components = Produto.ObterPainelGerenciarProduto(inter, produto)
            await inter.response.send_message(embed=embed, components=components, ephemeral=True)
        else: await inter.response.send_message(f"{negativo} Faltam permissões.", ephemeral=True)

    @produto.autocomplete("produto")
    async def produto_autocomplete(
        self, inter: disnake.ApplicationCommandInteraction, string: str
    ):
        produtos_db = ObterDatabase()

        if verificar_permissao(inter.user.id):
            suggestions = [
                disnake.OptionChoice(
                    name=f"🛒 {dados['nome']}",
                    value=produto_id
                )
                for produto_id, dados in produtos_db.items()
                if string.lower() in dados["nome"].lower()
            ]
        else:
            suggestions = [
                disnake.OptionChoice(
                    name="❌ Faltam permissões",
                    value="FaltamPermissoes"
                )
            ]

        return suggestions[:25]

    @manage.sub_command(description="Use to manage a specific item")
    async def item(
        self,
        inter: disnake.ApplicationCommandInteraction,
        opcao: str = commands.Param(description="Selecione um produto e campo", autocomplete=True),
    ):
        if not VerificarDM(inter):
            return await inter.response.send_message(f"{negativo} Use este comando apenas em servidores", ephemeral=True)
        
        if opcao != "FaltamPermissoes":
            produto_id, campo_id = opcao.split(":")
            embed, components = Campo.ObterPainelGerenciarCampo(inter, produto_id, campo_id)
            await inter.response.send_message(embed=embed, components=components, ephemeral=True)
        else: await inter.response.send_message(f"{negativo} Faltam permissões.", ephemeral=True)

    @item.autocomplete("opcao")
    async def campo_autocomplete(
        self, inter: disnake.ApplicationCommandInteraction, string: str
    ):
        produtos_db = ObterDatabase()

        if verificar_permissao(inter.user.id):
            suggestions = []
            for produto_id, produto_data in produtos_db.items():
                nome_produto = produto_data["nome"]
                campos = produto_data.get("campos", {})
                for campo_id, campo_data in campos.items():
                    nome_campo = campo_data["nome"]

                    display_name = f"🛒 {nome_produto} ⭢ {nome_campo}"
                    value = f"{produto_id}:{campo_id}"
                    if string.lower() in display_name.lower():
                        suggestions.append(disnake.OptionChoice(name=display_name, value=value))
        else:
            suggestions = [
                disnake.OptionChoice(
                    name="❌ Faltam permissões",
                    value="FaltamPermissoes"
                )
            ]

        return suggestions[:25]

    @manage.sub_command(description="Acessar o painel de gerenciamento de módulos")
    async def modules(
        self,
        inter: disnake.ApplicationCommandInteraction,
    ):
        if not VerificarDM(inter):
            return await inter.response.send_message(f"{negativo} Use este comando apenas em servidores", ephemeral=True)
        
        if not verificar_permissao(inter.user.id):
            return await inter.response.send_message(f"{negativo} Faltam permissões.", ephemeral=True)
        
        # Leva direto pro painel de loja (o que aparece ao clicar em "acessar loja")
        from .extensao import obter_painel_loja
        _, components = obter_painel_loja(inter)
        await inter.response.send_message(content=None, embeds=[], components=components, ephemeral=True)

    # Listener


         # Dentro de Vendas.py

    @commands.Cog.listener("on_button_click")
    async def VendasButtonListener(self, inter: disnake.MessageInteraction):
        cid = inter.component.custom_id

        if cid == "GerenciarPainelVendas":
            await inter.response.edit_message(f"{carregarAnimado} Carregando...", embed=None, components=None)
            embed, components = ObterPainelPrincipal(inter)
            await _edit_inter_message(inter, content="", embed=embed, components=components)
        
        elif inter.component.custom_id == "GerenciarExtensoesDeSaldo":
            # Vai direto pro painel de loja (selecionar modulos)
            await inter.response.edit_message(content=f"{carregarAnimado} Carregando extensões...", embed=None, components=None)
            
            extensoes_cog = self.bot.get_cog("ExtensoesCommand")
            if extensoes_cog:
                from .extensao import obter_painel_loja
                
                _, components = obter_painel_loja(inter)
                
                await _edit_inter_message(inter, content=None, embeds=[], components=components)
            else:
                await _edit_inter_message(inter, content=f"{negativo} Erro: A Cog de extensões não foi carregada.")
              
        elif inter.component.custom_id == "DefinirInstrucoesVendas": 
            await inter.response.send_modal(AlterarInstrucoesModal())
        
        # ...e assim por diante para os outros elifs.
        elif inter.component.custom_id == "GerenciarMarcaVendas": await inter.response.send_modal(AlterarMarcaModal())

        elif inter.component.custom_id == "CriarProdutoVendas": await inter.response.send_modal(Produto.CriarProdutoModal())
        elif inter.component.custom_id == "GerenciarProdutosVendas": await Produto.GerenciarProdutos(inter=inter)

        elif cid.startswith("EditarProduto_"):
            produtoID = cid.replace("EditarProduto_", "")
            await inter.response.edit_message(f"{carregarAnimado} Carregando painel de edição...", embed=None, components=None)
            embed, components = Produto.ObterPainelEditarProduto(inter, produtoID)
            await _edit_inter_message(inter, embed=embed, components=components)
        elif cid.startswith("EditarConteudo_"):
            produtoID = cid.replace("EditarConteudo_", "")
            await inter.response.send_modal(Produto.EditarContentModal(produtoID))
        elif cid.startswith("LimparConteudo_"):
            await inter.response.defer(ephemeral=True)
            produtoID = cid.replace("LimparConteudo_", "")
            db = ObterDatabase()
            db[produtoID]["content"] = None
            with open("Database/Vendas/produtos.json", "w") as f: json.dump(db, f, indent=4)
            await SincronizarMensagens(inter, produtoID)
            await inter.followup.send(f"{positivo} Conteúdo limpo com sucesso!", ephemeral=True)
        elif cid.startswith("EditarEmbed_"):
            produtoID = cid.replace("EditarEmbed_", "")
            await inter.response.send_modal(Produto.EditarProdutoModal(produtoID))
        elif cid.startswith("LimparEmbed_"):
            await inter.response.defer(ephemeral=True)
            produtoID = cid.replace("LimparEmbed_", "")
            db = ObterDatabase()
            db[produtoID]["nome"] = "Produto Sem Nome"; db[produtoID]["desc"] = None
            db[produtoID]["assets"] = {"icon": None, "banner": None, "hex": "000000"}
            with open("Database/Vendas/produtos.json", "w") as f: json.dump(db, f, indent=4)
            await SincronizarMensagens(inter, produtoID)
            await inter.followup.send(f"{positivo} Embed limpa com sucesso!", ephemeral=True)
        elif cid.startswith("ConfigurarImagem_"):
            produtoID = cid.replace("ConfigurarImagem_", "")
            await inter.response.send_modal(Produto.ConfigurarImagemModal(produtoID))
        elif cid.startswith("LimparImagem_"):
            await inter.response.defer(ephemeral=True)
            produtoID = cid.replace("LimparImagem_", "")
            db = ObterDatabase()
            db[produtoID]["image_url"] = None
            with open("Database/Vendas/produtos.json", "w") as f: json.dump(db, f, indent=4)
            await SincronizarMensagens(inter, produtoID)
            await inter.followup.send(f"{positivo} Imagem limpa com sucesso!", ephemeral=True)
        
        elif inter.component.custom_id.startswith("GerenciarProduto_"):
            await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, components=None)
            produtoID = inter.component.custom_id.replace("GerenciarProduto_", "")
            produto = ObterProduto(produtoID)
            if produto:
                embed, components = Produto.ObterPainelGerenciarProduto(inter, produtoID)
                await _edit_inter_message(inter, content="", embed=embed, components=components)
            else:
                await _edit_inter_message(inter, content=f"{negativo} O produto não foi encontrado. Tente novamente.")

        elif inter.component.custom_id.startswith("ApagarProduto_"):
            produtoID = inter.component.custom_id.replace("ApagarProduto_", "")
            Produto.Apagar(produtoID)
            await Produto.GerenciarProdutos(inter)
            await SincronizarMensagens(inter, produtoID)

        elif inter.component.custom_id.startswith("GerenciarCupons_"):
            produtoID = inter.component.custom_id.replace("GerenciarCupons_", "")
            await Cupom.GerenciarCupons(inter, produtoID)
        
        elif inter.component.custom_id.startswith("AdicionarCupom_"):
            produtoID = inter.component.custom_id.replace("AdicionarCupom_", "")
            await inter.response.send_modal(Cupom.CriarModal(produtoID))

        elif inter.component.custom_id.startswith("EditarCupom_"):
            _, produtoID, cupom = inter.component.custom_id.split("_")
            await inter.response.send_modal(Cupom.EditarModal(produtoID=produtoID, nome=cupom))

        elif inter.component.custom_id.startswith("Avancados_"):
            _, produtoID, cupom = inter.component.custom_id.split("_")
            await inter.response.send_modal(Cupom.AvançadosModal(produtoID, cupom))

        elif inter.component.custom_id.startswith("ApagarCupom_"):
            _, produtoID, cupom = inter.component.custom_id.split("_")
            Cupom.Apagar(produtoID=produtoID, nome=cupom)

            await Cupom.GerenciarCupons(inter, produtoID)

        elif inter.component.custom_id.startswith("GerenciarCampos_"):
            produtoID = inter.component.custom_id.replace("GerenciarCampos_", "")
            await Campo.GerenciarCampos(inter, produtoID)
        
        elif inter.component.custom_id.startswith("CriarCampo_"):
            produtoID = inter.component.custom_id.replace("CriarCampo_", "")
            await inter.response.send_modal(Campo.Criar(produtoID))

        elif inter.component.custom_id.startswith("GerenciarCampo_"):
            await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, components=None)
            _, produtoID, campoID = inter.component.custom_id.split("_")
            embed, components = Campo.ObterPainelGerenciarCampo(inter, produtoID, campoID)
            await _edit_inter_message(inter, content="", embed=embed, components=components)

        elif inter.component.custom_id.startswith("EditarCampo_"):
            _, produtoID, campoID = inter.component.custom_id.split("_")
            await inter.response.send_modal(Campo.Editar(produtoID=produtoID, campoID=campoID))
        
        elif inter.component.custom_id.startswith("ApagarCampo_"):
            _, produtoID, campoID = inter.component.custom_id.split("_")
            await Campo.Apagar(inter, produtoID, campoID)
            await Campo.GerenciarCampos(inter, produtoID)
        
        elif inter.component.custom_id.startswith("GerenciarCondicoes_"):
            _, produtoID, campoID = inter.component.custom_id.split("_")
            await inter.response.send_modal(Campo.Condicoes(produtoID=produtoID, campoID=campoID))
        
        elif inter.component.custom_id.startswith("GerenciarCargos_"):
            _, produtoID, campoID = inter.component.custom_id.split("_")
            components = Campo.Cargos.ObterDropdown(inter, produtoID, campoID)
            components.append(
                disnake.ui.Button(
                    label="Voltar",
                    emoji=voltar,
                    custom_id=f"GerenciarCampo_{produtoID}_{campoID}"),
            )
            await inter.response.edit_message(components=components)

        elif inter.component.custom_id.startswith("GerenciarEstoque_"):
            await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, components=None)
            if verificar_permissao(inter.user.id):
                _, produtoID, campoID = inter.component.custom_id.split("_")
                embed, components = Campo.Estoque.ObterPainelGerenciarEstoque(inter, produtoID, campoID)
                await _edit_inter_message(inter, content="", embed=embed, components=components)
            else:
                await _edit_inter_message(inter, content=f"{negativo} Você não tem permissão para executar essa função.")
            
        elif inter.component.custom_id.startswith("LimparEstoque_"):
            await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, components=None)
            _, produtoID, campoID = inter.component.custom_id.split("_")
            Campo.Estoque.ApagarEstoque(produtoID, campoID)
            embed, components = Campo.ObterPainelGerenciarCampo(inter, produtoID, campoID)
            await _edit_inter_message(inter, content="", embed=embed, components=components)
            await SincronizarMensagens(inter, produtoID)

        elif inter.component.custom_id.startswith("AdicionarEstoqueFantasma_"):
            _, produtoID, campoID = inter.component.custom_id.split("_")
            await inter.response.send_modal(Campo.Estoque.AdicionarEstoqueFantasmaModal(produtoID, campoID))

        elif inter.component.custom_id.startswith("AdicionarEstoque_"):
            _, produtoID, campoID = inter.component.custom_id.split("_")
            await inter.response.send_modal(Campo.Estoque.AdicionarEstoqueModal(produtoID, campoID))

        elif inter.component.custom_id.startswith("VerEstoque_"):
            _, produtoID, campoID = inter.component.custom_id.split("_")
            campo = ObterCampo(produtoID, campoID)
            if len(campo["estoque"]) <= 0:
                return await inter.response.send_message(f"{negativo} Não há estoque no produto.", ephemeral=True, delete_after=3)
            
            estoquefp = Campo.Estoque.ObterEstoque(produtoID, campoID)
            await inter.response.send_message(files=[disnake.File(fp=estoquefp)], ephemeral=True)
            os.remove(estoquefp)
        
        elif inter.component.custom_id.startswith("PegarItemEstoque_"):
            _, produtoID, campoID = inter.component.custom_id.split("_")
            campo = ObterCampo(produtoID, campoID)
            if len(campo["estoque"]) <= 0:
                return await inter.response.send_message(f"{negativo} Não há estoque no produto.", ephemeral=True, delete_after=3)
            
            item = Campo.Estoque.ObterItemEstoque(produtoID, campoID)
            await inter.response.send_message(f"{positivo} Seu item está pronto:\n```{item}```", ephemeral=True)
            await SincronizarMensagens(inter, produtoID)

        elif inter.component.custom_id.startswith("EnviarArquivoEstoque_"):
            _, produtoID, campoID = inter.component.custom_id.split("_")
            await Campo.Estoque.AdicionarEstoqueArquivo(inter, produtoID, campoID)

        elif inter.component.custom_id.startswith("ColocarVenda_"):
            produtoID = inter.component.custom_id.replace("ColocarVenda_", "")
            select = disnake.ui.ChannelSelect(
                placeholder="Selecione o canal onde o produto será enviado",
                custom_id=f"EnviarProduto_{produtoID}",
                channel_types=[ChannelType.text]
            )
            await inter.response.send_message(components=select, ephemeral=True)

        elif inter.component.custom_id.startswith("SincronizarProduto_"):
            await inter.response.send_message(f"{carregarAnimado} Sincronizando mensagens", ephemeral=True)
            produtoID = inter.component.custom_id.replace("SincronizarProduto_", "")
            await SincronizarMensagens(inter, produtoID)
            await _edit_inter_message(inter, content=f"{positivo} Mensagens sincronizadas com sucesso")

        elif inter.component.custom_id.startswith("AtivarDesativarEntregaAuto_"):
            produtoID = inter.component.custom_id.replace("AtivarDesativarEntregaAuto_", "")
            await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, components=None)
            db = ObterDatabase()
            produto = ObterProduto(produtoID)
            if not produto:
                return await _edit_inter_message(inter, content=f"{negativo} Produto não encontrado")

            db[produtoID]["entrega"] = True if produto["entrega"] == False else False

            with open("Database/Vendas/produtos.json", "w") as f:
                json.dump(db, f, indent=4)
            
            embed, components = Produto.ObterPainelGerenciarProduto(inter, produtoID)
            await _edit_inter_message(inter, content="", embed=embed, components=components)

        # --- MANAGE MODULES BUTTONS ---
        elif cid == "manage_modules_revenda":
            embed, components = obter_painel_revenda_membros()
            await inter.response.edit_message(embed=embed, components=components)
            
        elif cid == "manage_modules_extras":
            embed, components = obter_painel_modulos_extras()
            await inter.response.edit_message(embed=embed, components=components)
            
        elif cid == "manage_modules_voltar":
            embed, components = obter_painel_gerenciar_modulos()
            await inter.response.edit_message(embed=embed, components=components)
            
        elif cid == "manage_modules_toggle_revenda":
            from Commands.Admin.Plugins.ExpansionExtension import obter_config_e_garantir_estrutura, salvar_config
            config = obter_config_e_garantir_estrutura()
            revenda_cfg = config.setdefault("revenda_membros", {})
            current_status = revenda_cfg.get("enabled", False)
            revenda_cfg["enabled"] = not current_status
            salvar_config(config)
            
            status_text = "ativada" if not current_status else "desativada"
            await inter.response.send_message(
                f"{positivo if not current_status else negativo} Sistema de revenda de membros **{status_text}**!",
                ephemeral=True
            )
            
            embed, components = obter_painel_revenda_membros()
            await inter.message.edit(embed=embed, components=components)
            
        elif cid == "manage_modules_config_preco":
            await inter.response.send_modal(
                title=f"Configurar Preço",
                custom_id="manage_modules_preco_modal",
                components=[
                    disnake.ui.TextInput(
                        label="Preço por membro (R$)",
                        custom_id="preco",
                        placeholder="Ex: 5.00",
                        max_length=10,
                        required=True
                    )
                ]
            )
            
        elif cid == "manage_modules_config_cargo":
            embed = inter.message.embeds[0] if inter.message and inter.message.embeds else None
            components = [
                disnake.ui.RoleSelect(
                    custom_id="manage_modules_select_cargo",
                    placeholder="Selecione o cargo de revenda",
                ),
                disnake.ui.Button(label="Cancelar", emoji=voltar, style=disnake.ButtonStyle.danger, custom_id="manage_modules_voltar_revenda"),
            ]
            await inter.response.edit_message(embed=embed, components=components)
            
        elif cid == "manage_modules_config_canal":
            embed = inter.message.embeds[0] if inter.message and inter.message.embeds else None
            components = [
                disnake.ui.ChannelSelect(
                    custom_id="manage_modules_select_canal",
                    channel_types=[disnake.ChannelType.text],
                    placeholder="Selecione o canal de transações",
                ),
                disnake.ui.Button(label="Cancelar", emoji=voltar, style=disnake.ButtonStyle.danger, custom_id="manage_modules_voltar_revenda"),
            ]
            await inter.response.edit_message(embed=embed, components=components)
            
        elif cid == "manage_modules_voltar_revenda":
            embed, components = obter_painel_revenda_membros()
            await inter.response.edit_message(embed=embed, components=components)
            
        elif cid.startswith("manage_modules_toggle_"):
            from Commands.Admin.Plugins.ExpansionExtension import obter_config_e_garantir_estrutura, salvar_config
            module_key = cid.replace("manage_modules_toggle_", "")
            config = obter_config_e_garantir_estrutura()
            modulos_cfg = config.setdefault("modulos_extras", {})
            modulo_cfg = modulos_cfg.setdefault(module_key, {})
            
            current_status = modulo_cfg.get("enabled", False)
            modulo_cfg["enabled"] = not current_status
            salvar_config(config)
            
            status_text = "ativado" if not current_status else "desativado"
            await inter.response.send_message(
                f"{positivo if not current_status else negativo} Módulo **{module_key}** {status_text}!",
                ephemeral=True
            )
            
            embed, components = obter_painel_modulos_extras()
            await inter.message.edit(embed=embed, components=components)

    @commands.Cog.listener("on_dropdown")
    async def VendasDropdownListener(self, inter: disnake.MessageInteraction):
        cid = inter.component.custom_id
        if cid == "SelecionarProdutoDropdownVendas":
            if inter.values[0] == "null": return await inter.response.defer()
            await inter.response.edit_message(f"{carregarAnimado} Carregando...", embed=None, components=None)
            embed, components = Produto.ObterPainelGerenciarProduto(inter, inter.values[0])
            await _edit_inter_message(inter, content="", embed=embed, components=components)
          
        elif inter.component.custom_id == "SelecionarCampoDropdownVendas":
            await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, components=None)
            produtoID, campoID = inter.values[0].split("_")
            embed, components = Campo.ObterPainelGerenciarCampo(inter, produtoID, campoID)
            await _edit_inter_message(inter, content="", embed=embed, components=components)

        elif inter.component.custom_id == "SelecionarCupomDropdownVendas":
            await inter.response.edit_message(f"{carregarAnimado} Carregando informações", embed=None, components=None)
            produtoID, cupomID = inter.values[0].split("_")
            embed, components = Cupom.ObterPainel(inter, produtoID, cupomID)
            await _edit_inter_message(inter, content="", embed=embed, components=components)

        elif cid.startswith("EnviarProduto_"):
            channel_id = inter.values[0]
            produtoID = cid.replace("EnviarProduto_", "")
            channel = inter.guild.get_channel(int(channel_id))
            
            # --- CORREÇÃO DO ValueError AQUI ---
            payload = GerarPainelProduto(inter, produtoID, para_venda=True)
            
            if not payload.get("content") and not payload.get("embeds"):
                return await inter.response.edit_message(f"{negativo} Impossível enviar: o produto está vazio.", components=None)
            
            try:
                msg = await channel.send(**payload)
                db = ObterDatabase()
                db[produtoID]["ids"].append({f"{msg.channel.id}": f"{msg.id}"})
                with open("Database/Vendas/produtos.json", "w") as f: json.dump(db, f, indent=4)
                await inter.response.edit_message(f"{positivo} Mensagem enviada com sucesso em: {msg.jump_url}", components=None)
            except Exception as e:
                await inter.response.edit_message(f"{negativo} Ocorreu um erro ao enviar o produto: {e}", components=None)
              
        elif inter.component.custom_id.startswith("GerenciarCargos_"):
            _, type, produtoID, campoID = inter.component.custom_id.split("_")
            
            if type == "Adicionar":
                if inter.values:
                    cargosAdd = [int(role_id) for role_id in inter.values]
                else: cargosAdd = []
                Campo.Cargos.atualizarDB(produtoID, campoID, cargosAdd=cargosAdd)
            elif type == "Remover":
                if inter.values:
                    cargosRem = [int(role_id) for role_id in inter.values]
                else: cargosRem = []
                Campo.Cargos.atualizarDB(produtoID, campoID, cargosRem=cargosRem)

            embed, components = Campo.ObterPainelGerenciarCampo(inter, produtoID, campoID)
            await inter.response.edit_message("", embed=embed, components=components)

        # --- MANAGE MODULES DROPDOWNS ---
        elif cid == "manage_modules_select_cargo":
            from Commands.Admin.Plugins.ExpansionExtension import obter_config_e_garantir_estrutura, salvar_config
            role_id = int(inter.values[0])
            config = obter_config_e_garantir_estrutura()
            revenda_cfg = config.setdefault("revenda_membros", {})
            revenda_cfg["cargo_revenda"] = role_id
            salvar_config(config)
            
            embed, components = obter_painel_revenda_membros()
            await inter.response.edit_message(embed=embed, components=components)
            await inter.followup.send(f"{positivo} Cargo de revenda <@&{role_id}> definido!", ephemeral=True)
            
        elif cid == "manage_modules_select_canal":
            from Commands.Admin.Plugins.ExpansionExtension import obter_config_e_garantir_estrutura, salvar_config
            channel_id = int(inter.values[0])
            config = obter_config_e_garantir_estrutura()
            revenda_cfg = config.setdefault("revenda_membros", {})
            revenda_cfg["canal_transacoes"] = channel_id
            salvar_config(config)
            
            embed, components = obter_painel_revenda_membros()
            await inter.response.edit_message(embed=embed, components=components)
            await inter.followup.send(f"{positivo} Canal de transações <#{channel_id}> definido!", ephemeral=True)

    @commands.Cog.listener("on_modal_submit")
    async def VendasModalListener(self, inter: disnake.ModalInteraction):
        cid = inter.custom_id
        
        # --- MANAGE MODULES MODALS ---
        if cid == "manage_modules_preco_modal":
            from Commands.Admin.Plugins.ExpansionExtension import obter_config_e_garantir_estrutura, salvar_config
            try:
                preco = float(inter.text_values["preco"])
                if preco < 0.01:
                    return await inter.response.send_message(f"{negativo} O preço deve ser maior que R$ 0,01!", ephemeral=True)
                
                config = obter_config_e_garantir_estrutura()
                revenda_cfg = config.setdefault("revenda_membros", {})
                revenda_cfg["preco_membro"] = preco
                salvar_config(config)
                
                await inter.response.send_message(f"{positivo} Preço configurado para R$ {preco:.2f} por membro!", ephemeral=True)
                
                embed, components = obter_painel_revenda_membros()
                await inter.message.edit(embed=embed, components=components)
            except ValueError:
                await inter.response.send_message(f"{negativo} Por favor, insira um valor numérico válido!", ephemeral=True)

# --- MANAGE MODULES HELPER FUNCTIONS ---

def obter_painel_gerenciar_modulos():
    """Retorna o painel principal de gerenciamento de módulos"""
    embed = disnake.Embed(
        title=f"{config2} Painel de Gerenciamento de Módulos",
        description="Gerencie os módulos disponíveis no bot.",
        color=0x2b2d31,
        timestamp=datetime.now()
    )
    
    embed.add_field(
        name=f"{users} Revenda de Membros",
        value="Configure o sistema de revenda de membros para seu servidor.",
        inline=False
    )
    
    embed.add_field(
        name=f"{caixa} Módulos Extras",
        value="Ative ou desative módulos adicionais do bot.",
        inline=False
    )
    
    components = [
        disnake.ui.ActionRow(
            disnake.ui.Button(
                style=disnake.ButtonStyle.primary,
                label="Revenda de Membros",
                custom_id="manage_modules_revenda",
                emoji=users
            ),
            disnake.ui.Button(
                style=disnake.ButtonStyle.primary,
                label="Módulos Extras",
                custom_id="manage_modules_extras",
                emoji=caixa
            )
        )
    ]
    
    return embed, components


def obter_painel_revenda_membros():
    """Retorna o painel de revenda de membros"""
    from Commands.Admin.Plugins.ExpansionExtension import obter_config_e_garantir_estrutura
    config = obter_config_e_garantir_estrutura()
    revenda_cfg = config.get("revenda_membros", {})
    
    is_enabled = revenda_cfg.get("enabled", False)
    status_emoji = ligado if is_enabled else desligado
    status_text = f"{status_emoji} {'Ativado' if is_enabled else 'Desativado'}"
    
    preco = revenda_cfg.get("preco_membro", 0)
    preco_text = f"R$ {preco:.2f}" if preco > 0 else f"{negativo} Não configurado"
    
    cargo_id = revenda_cfg.get("cargo_revenda")
    cargo_text = f"<@&{cargo_id}>" if cargo_id else f"{negativo} Não configurado"
    
    canal_id = revenda_cfg.get("canal_transacoes")
    canal_text = f"<#{canal_id}>" if canal_id else f"{negativo} Não configurado"
    
    embed = disnake.Embed(
        title=f"{users} Revenda de Membros",
        description="Configure o sistema de revenda de membros.",
        color=0x2ecc71 if is_enabled else 0xe74c3c,
        timestamp=datetime.now()
    )
    
    embed.add_field(name=f"{ligado} Status", value=status_text, inline=True)
    embed.add_field(name=f"{money} Preço", value=preco_text, inline=True)
    embed.add_field(name=f"{cargo} Cargo Revenda", value=cargo_text, inline=True)
    embed.add_field(name=f"{canalText} Canal", value=canal_text, inline=True)
    
    if not is_enabled:
        embed.add_field(
            name=f"{warn} Como usar",
            value=(
                "1. **Ative** o sistema\n"
                "2. Configure o **preço** por membro\n"
                "3. Defina o **cargo** de revenda\n"
                "4. Configure o **canal** de transações"
            ),
            inline=False
        )
    
    components = [
        disnake.ui.ActionRow(
            disnake.ui.Button(
                style=disnake.ButtonStyle.success if not is_enabled else disnake.ButtonStyle.danger,
                label="Ativar" if not is_enabled else "Desativar",
                custom_id="manage_modules_toggle_revenda",
                emoji=positivo if not is_enabled else negativo
            ),
            disnake.ui.Button(
                style=disnake.ButtonStyle.primary,
                label="Configurar Preço",
                custom_id="manage_modules_config_preco",
                emoji=money
            ),
            disnake.ui.Button(
                style=disnake.ButtonStyle.primary,
                label="Cargo",
                custom_id="manage_modules_config_cargo",
                emoji=cargo
            )
        ),
        disnake.ui.ActionRow(
            disnake.ui.Button(
                style=disnake.ButtonStyle.primary,
                label="Canal",
                custom_id="manage_modules_config_canal",
                emoji=canalText
            ),
            disnake.ui.Button(
                style=disnake.ButtonStyle.secondary,
                label="Voltar",
                custom_id="manage_modules_voltar",
                emoji=voltar
            )
        )
    ]
    
    return embed, components


def obter_painel_modulos_extras():
    """Retorna o painel de módulos extras"""
    from Commands.Admin.Plugins.ExpansionExtension import obter_config_e_garantir_estrutura
    config = obter_config_e_garantir_estrutura()
    modulos_cfg = config.get("modulos_extras", {})
    
    embed = disnake.Embed(
        title=f"{caixa} Módulos Extras",
        description="Ative ou desative módulos adicionais do bot.",
        color=0x3498db,
        timestamp=datetime.now()
    )
    
    # Lista de módulos extras disponíveis
    modulos_disponiveis = [
        ("sistema_niveis", f"{trofeu} Sistema de Níveis", "Sistema de XP e níveis para membros"),
        ("economia", f"{money} Economia", "Sistema de moeda virtual do servidor"),
        ("sorteios", f"{presente} Sorteios", "Sistema de sorteios/giveaways"),
        ("contador", f"{users} Contador de Membros", "Canal com contador de membros"),
        ("logs", f"{logs} Logs Avançados", "Sistema de logs detalhados"),
        ("formulario", f"{mensagem} Formulários", "Crie formulários customizados"),
        ("keys_system", f"{cadeado} Sistema de Keys", "Sistema de resgate de keys com painel configurável"),
    ]
    
    for module_key, nome, descricao in modulos_disponiveis:
        modulo_cfg = modulos_cfg.get(module_key, {})
        is_enabled = modulo_cfg.get("enabled", False)
        status = f"{ligado} Ativado" if is_enabled else f"{desligado} Desativado"
        embed.add_field(
            name=nome,
            value=f"{descricao}\n{status}",
            inline=True
        )
    
    # Botões para cada módulo
    components = []
    row = disnake.ui.ActionRow()
    
    for i, (module_key, nome, _) in enumerate(modulos_disponiveis):
        modulo_cfg = modulos_cfg.get(module_key, {})
        is_enabled = modulo_cfg.get("enabled", False)
        
        row.append_item(
            disnake.ui.Button(
                style=disnake.ButtonStyle.success if not is_enabled else disnake.ButtonStyle.danger,
                label=nome.split()[1] if len(nome.split()) > 1 else nome,
                custom_id=f"manage_modules_toggle_{module_key}",
                emoji=positivo if not is_enabled else negativo
            )
        )
        
        # Máximo 4 botões por linha
        if len(row.children) == 4 or i == len(modulos_disponiveis) - 1:
            components.append(row)
            row = disnake.ui.ActionRow()
    
    # Adiciona botão voltar na última linha
    if row.children:
        row.append_item(
            disnake.ui.Button(
                style=disnake.ButtonStyle.secondary,
                label="Voltar",
                custom_id="manage_modules_voltar",
                emoji=voltar
            )
        )
        components.append(row)
    else:
        components.append(
            disnake.ui.ActionRow(
                disnake.ui.Button(
                    style=disnake.ButtonStyle.secondary,
                    label="Voltar",
                    custom_id="manage_modules_voltar",
                    emoji=voltar
                )
            )
        )
    
    return embed, components

def setup(bot: commands.Bot):
    bot.add_cog(VendasCommand(bot))