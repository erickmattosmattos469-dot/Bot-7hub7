import json
import os
import re

_BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
_EMOJIS_PATH = os.path.join(_BASE_DIR, "Database", "emojis.json")
emojis = {}
_CUSTOM_EMOJI_RE = re.compile(r"^<a?:[A-Za-z0-9_]{2,32}:[0-9]{17,20}>$")
_RAW_ALIAS_RE = re.compile(r"^:[A-Za-z0-9_]{2,32}:$")

def reload_emojis():
    global emojis
    try:
        with open(_EMOJIS_PATH, "r", encoding="utf-8-sig") as f:
            emojis = json.load(f) or {}
    except FileNotFoundError:
        emojis = {}
    except json.JSONDecodeError:
        emojis = {}

    if isinstance(emojis, dict):
        changed = False
        for k, v in list(emojis.items()):
            if isinstance(v, str):
                if _CUSTOM_EMOJI_RE.match(v):
                    continue
                if _RAW_ALIAS_RE.match(v) or v:
                    emojis[k] = ""
                    changed = True

        if changed:
            try:
                with open(_EMOJIS_PATH, "w", encoding="utf-8") as wf:
                    json.dump(emojis, wf, indent=4, ensure_ascii=False)
            except OSError:
                pass

    g = globals()
    emoji_ref_cls = g.get("EmojiRef")
    if emoji_ref_cls is not None:
        for name, value in list(g.items()):
            if isinstance(value, emoji_ref_cls):
                g[name] = emoji_ref_cls(value.key, value.fallback)
    return emojis

reload_emojis()

class EmojiRef(str):
    def __new__(cls, key: str, fallback: str = ""):
        value = emojis.get(key, "")
        if isinstance(value, str) and _CUSTOM_EMOJI_RE.match(value):
            resolved = value
        else:
            resolved = ""

        obj = super().__new__(cls, str(resolved))
        obj.key = key
        obj.fallback = fallback
        return str.__new__(cls, str(resolved))
    
    def __init__(self, key: str, fallback: str = ""):
        self.key = key
        self.fallback = fallback
    
    def __str__(self):
        value = emojis.get(self.key, "")
        if isinstance(value, str) and _CUSTOM_EMOJI_RE.match(value):
            return str(value)
        return ""
    
    # Adiciona suporte para a API de componentes do Discord
    def to_dict(self):
        """Converte o emoji para o formato esperado pela API do Discord"""
        value = emojis.get(self.key, "")

        # Se for um emoji personalizado (formato <:name:id> ou <a:name:id>)
        custom_emoji_match = re.match(r'^<a?:([a-zA-Z0-9_]{2,32}):([0-9]+)>$', value)
        if custom_emoji_match:
            return {
                'name': custom_emoji_match.group(1),
                'id': int(custom_emoji_match.group(2)),
                'animated': value.startswith('<a:')
            }

        return None

def _E(key: str, fallback: str = ""):
    return EmojiRef(key, fallback)

def safe_emoji(emoji_var):
    """Retorna o emoji se for válido (formato custom <:name:id>), senão retorna None"""
    if not emoji_var:
        return None
    value = str(emoji_var)
    if _CUSTOM_EMOJI_RE.match(value):
        return value
    return None

negativo = _E("negativo")
positivo = _E("positivo")
carrinho = _E("carrinho")
voltar = _E("voltar")

trofeu = _E("trofeu")
money = _E("money")
presente = _E("presente")
logs = _E("logs")
config2 = _E("config2")
mais = _E("mais")
menos = _E("menos")
buscar = _E("buscar")
web = _E("web")
qrcode = _E("qrcode")

mais2 = _E("mais2")
menos2 = _E("menos2")
casa = _E("casa")
mao_oi = _E("mão_oi")
ligado = _E("ligado")
desligado = _E("desligado")
apagar = _E("apagar")
config2 = _E("config2")
config3 = _E("config3")
ticket = _E("ticket")
user = _E("user")
carteira = _E("carteira")
rotas = _E("rotas")
editar = _E("editar")
canalText = _E("canalText")
cargo = _E("cargo")
reload = _E("reload")
preview = _E("preview")
embedE = _E("embedE")
safety = _E("safety")
dev = _E("dev")
diretorio = _E("diretorio")
mensagem = _E("mensagem")
arrow = _E("arrow")
clock = _E("clock")
bot = _E("bot")
mercadopagoE = _E("mercadopagoE", "")
banco = _E("banco")
rendimentos = _E("rendimentos")
caixa = _E("caixa")
cupom = _E("cupom")
attach = _E("attach")
db = _E("db")
carregarAnimado = _E("carregarAnimado")
procurar = _E("procurar")
wand = _E("wand")
bag = _E("bag")
fantasma = _E("fantasma")
sino = _E("sino")
personalizarE = _E("personalizarE")
cloud = _E("cloud")
canal = _E("canal")
users = _E("users")
dollar = _E("dollar")
lupa = _E("lupa")
efibankE = _E("efibankE", "")
caixa_presente = _E("caixa_presente")
fields = _E("fields")
recibo = _E("recibo")
ease = _E("ease", "")
pedidoEntregue = _E("pedidoEntregue")
pedidoSolicitado = _E("pedidoSolicitado")
produtoEntregue = _E("produtoEntregue")
carrinhoCancelado = _E("carrinhoCancelado")
pix = _E("pix", "")
bancoBloqueado = _E("bancoBloqueado")
pedidoRealizado = _E("pedidoRealizado")
arma = _E("arma", "")
nubank = _E("nubank", "")
check = _E("check")
warn = _E("warn")
ethical = _E("ethical", "")
hammer = _E("hammer")
kick = _E("kick", "")
mute = _E("mute", "")
extensao = _E("extensao")
duvida = _E("duvida")
termos = _E("termos")
import1 = _E("import1", "")
text = _E("text")
tools = _E("tools")
staff = _E("staff")
link = _E("link")
cadeado = _E("cadeado")
ia = _E("ia", "")
prompt = _E("prompt", "")
temperatura = _E("temperatura", "")
block = _E("block")
clockbranco = _E("clockbranco")
clocklaranja = _E("clocklaranja")
clockroxo = _E("clockroxo")
clockamarelo = _E("clockamarelo")
clockverde = _E("clockverde")
clockvermelho = _E("clockvermelho")
clockazul = _E("clockazul")
clockpreto = _E("clockpreto")
userbranco = _E("userbranco")
userlaranja = _E("userlaranja")
userroxo = _E("userroxo")
useramarelo = _E("useramarelo")
userverde = _E("userverde")
uservermelho = _E("uservermelho")
userazul = _E("userazul")
userpreto = _E("userpreto")
mnsgbranco = _E("mnsgbranco")
mnsglaranja = _E("mnsglaranja")
mnsgroxo = _E("mnsgroxo")
mnsgamarelo = _E("mnsgamarelo")
mnsgverde = _E("mnsgverde")
mnsgvermelho = _E("mnsgvermelho")
mnsgazul = _E("mnsgazul")
mnsgpreto = _E("mnsgpreto")
foto = _E("foto")
miku = _E("miku", "")
nick = _E("nick", "")
meru = _E("meru", "")
konata = _E("konata", "")
emilia = _E("emilia", "")
draculaura = _E("draculaura", "")
raiobranco = _E("raiobranco", "")
raioazul = _E("raioazul", "")
raiopreto = _E("raiopreto", "")
raiovermelho = _E("raiovermelho", "")
raioverde = _E("raioverde", "")
raioamarelo = _E("raioamarelo", "")
raioroxo = _E("raioroxo", "")
raiolaranja = _E("raiolaranja", "")

enbranco = _E("enbranco")
enazul = _E("enazul")
enpreto = _E("enpreto")
envermelho = _E("envermelho")
enverde = _E("enverde")
enamarelo = _E("enamarelo")
enroxo = _E("enroxo")
enlaranja = _E("enlaranja")

trebranco = _E("trebranco")
treazul = _E("treazul")
trepreto = _E("trepreto")
trevermelho = _E("trevermelho")
treverde = _E("treverde")
treamarelo = _E("treamarelo")
treroxo = _E("treroxo")
trelaranja = _E("trelaranja")

gabranco = _E("gabranco")
gaazul = _E("gaazul")
gapreto = _E("gapreto")
gavermelho = _E("gavermelho")
gaverde = _E("gaverde")
gaamarelo = _E("gaamarelo")
garoxo = _E("garoxo")
galaranja = _E("galaranja")

autbranco = _E("autbranco")
autazul = _E("autazul")
autpreto = _E("autpreto")
autvermelho = _E("autvermelho")
autverde = _E("autverde")
autamarelo = _E("autamarelo")
autroxo = _E("autroxo")
autlaranja = _E("autlaranja")

omabranco = _E("omabranco")
omaazul = _E("omaazul")
omapreto = _E("omapreto")
omavermelho = _E("omavermelho")
omaverde = _E("omaverde")
omaamarelo = _E("omaamarelo")
omaroxo = _E("omaroxo")
omalaranja = _E("omalaranja")

ticbranco = _E("ticbranco")
ticazul = _E("ticazul")
ticpreto = _E("ticpreto")
ticvermelho = _E("ticvermelho")
ticverde = _E("ticverde")
ticamarelo = _E("ticamarelo")
ticroxo = _E("ticroxo")
ticlaranja = _E("ticlaranja")

abranco = _E("abranco")
aazul = _E("aazul")
apreto = _E("apreto")
avermelho = _E("avermelho")
averde = _E("averde")
aamarelo = _E("aamarelo")
aroxo = _E("aroxo")
alaranja = _E("alaranja")
negativobranco = _E("negativobranco")
negativolaranja = _E("negativolaranja")
negativoroxo = _E("negativoroxo")
negativopreto = _E("negativopreto")
negativovermelho = _E("negativovermelho")
negativoazul = _E("negativoazul")
negativoverde = _E("negativoverde")
negativoamarelo = _E("negativoamarelo")

checkbranco = _E("checkbranco")
checklaranja = _E("checklaranja")
checkroxo = _E("checkroxo")
checkpreto = _E("checkpreto")
checkvermelho = _E("checkvermelho")
checkazul = _E("checkazul")
checkverde = _E("checkverde")
checkamarelo = _E("checkamarelo")

carteirabranco = _E("carteirabranco")
carteiralaranja = _E("carteiralaranja")
carteiraroxo = _E("carteiraroxo")
carteirapreto = _E("carteirapreto")
carteiravermelho = _E("carteiravermelho")
carteiraazul = _E("carteiraazul")
carteiraverde = _E("carteiraverde")
carteiraamarelo = _E("carteiraamarelo")

copypastbranco = _E("copypastbranco")
copypastlaranja = _E("copypastlaranja")
copypastroxo = _E("copypastroxo")
copypastpreto = _E("copypastpreto")
copypastvermelho = _E("copypastvermelho")
copypastazul = _E("copypastazul")
copypastverde = _E("copypastverde")
copypastamarelo = _E("copypastamarelo")

maisbranco = _E("maisbranco")
maislaranja = _E("maislaranja")
maisroxo = _E("maisroxo")
maispreto = _E("maispreto")
maisvermelho = _E("maisvermelho")
maisazul = _E("maisazul")
maisverde = _E("maisverde")
maisamarelo = _E("maisamarelo")

menosbranco = _E("menosbranco")
menoslaranja = _E("menoslaranja")
menosroxo = _E("menosroxo")
menospreto = _E("menospreto")
menosvermelho = _E("menosvermelho")
menosazul = _E("menosazul")
menosverde = _E("menosverde")
menosamarelo = _E("menosamarelo")

apagarbranco = _E("apagarbranco")
apagarlaranja = _E("apagarlaranja")
apagarroxo = _E("apagarroxo")
apagarpreto = _E("apagarpreto")
apagarvermelho = _E("apagarvermelho")
apagarazul = _E("apagarazul")
apagarverde = _E("apagarverde")
apagaramarelo = _E("apagaramarelo")

editarbranco = _E("editarbranco")
editarlaranja = _E("editarlaranja")
editarroxo = _E("editarroxo")
editarpreto = _E("editarpreto")
editarvermelho = _E("editarvermelho")
editarazul = _E("editarazul")
editarverde = _E("editarverde")
editaramarelo = _E("editaramarelo")

cupombranco = _E("cupombranco")
cupomlaranja = _E("cupomlaranja")
cupomroxo = _E("cupomroxo")
cupompreto = _E("cupompreto")
cupomvermelho = _E("cupomvermelho")
cupomazul = _E("cupomazul")
cupomverde = _E("cupomverde")
cupomamarelo = _E("cupomamarelo")

arrowbranco = _E("arrowbranco")
arrowlaranja = _E("arrowlaranja")
arrowroxo = _E("arrowroxo")
arrowpreto = _E("arrowpreto")
arrowvermelho = _E("arrowvermelho")
arrowazul = _E("arrowazul")
arrowverde = _E("arrowverde")
arrowamarelo = _E("arrowamarelo")

carrinhobranco = _E("carrinhobranco")
carrinholaranja = _E("carrinholaranja")
carrinhoroxo = _E("carrinhoroxo")
carrinhopreto = _E("carrinhopreto")
carrinhovermelho = _E("carrinhovermelho")
carrinhoazul = _E("carrinhoazul")
carrinhoverde = _E("carrinhoverde")
carrinhoamarelo = _E("carrinhoamarelo")

# Hive Pro logo emojis (divididos em partes)
parte_1 = _E("parte_1")
parte_2 = _E("parte_2")
parte_3 = _E("parte_3")
parte_4 = _E("parte_4")