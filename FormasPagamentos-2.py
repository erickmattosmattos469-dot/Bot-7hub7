import disnake
from disnake import *
import json
import os
import re
from datetime import *
import requests
import mercadopago
from efipay import EfiPay
import asyncio
import random
import string
import base64
import shutil

def GerarString():
    caracteres = string.ascii_letters + string.digits
    return ''.join(random.choices(caracteres, k=33))

def ObterCarrinho(carrinhoID):
    with open("Database/Vendas/carrinhos.json", encoding="utf-8-sig") as f:
        db = json.load(f)
        return db.get(carrinhoID)

def ObterFormasPagamento():
    try:
        with open("Database/Vendas/pagamentos.json", encoding="utf-8-sig") as f:
            db = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        db = {}

    if not isinstance(db, dict):
        db = {}

    changed = False
    if "semiauto" not in db or not isinstance(db.get("semiauto"), dict):
        db["semiauto"] = {}
        changed = True
    if "mercadopago" not in db or not isinstance(db.get("mercadopago"), dict):
        db["mercadopago"] = {}
        changed = True
    if "efi" not in db or not isinstance(db.get("efi"), dict):
        db["efi"] = {}
        changed = True
    if "nubank_imap" not in db or not isinstance(db.get("nubank_imap"), dict):
        db["nubank_imap"] = {}
        changed = True

    semiauto_defaults = {"habilitado": False, "configurado": False, "chavePix": "", "tipoPix": "", "qrCodeURL": ""}
    mp_defaults = {"habilitado": False, "configurado": False, "access_key": ""}
    efi_defaults = {"habilitado": False, "configurado": False, "clientID": "", "clientSecret": "", "chavePix": ""}
    nubank_defaults = {"habilitado": False, "configurado": False, "email": "", "senha": "", "chave_pix": ""}

    for k, v in semiauto_defaults.items():
        if k not in db["semiauto"]:
            db["semiauto"][k] = v
            changed = True
    for k, v in mp_defaults.items():
        if k not in db["mercadopago"]:
            db["mercadopago"][k] = v
            changed = True
    for k, v in efi_defaults.items():
        if k not in db["efi"]:
            db["efi"][k] = v
            changed = True

    for k, v in nubank_defaults.items():
        if k not in db["nubank_imap"]:
            db["nubank_imap"][k] = v
            changed = True

    if changed:
        try:
            with open("Database/Vendas/pagamentos.json", "w", encoding="utf-8-sig") as f:
                json.dump(db, f, indent=4, ensure_ascii=False)
        except Exception:
            pass

    return db

def SalvarFormasPagamento(dados):
    with open("Database/Vendas/pagamentos.json", "w", encoding="utf-8-sig") as f:
        json.dump(dados, f, indent=4, ensure_ascii=False)

def criar_qr_code(response_data):
    try:
        with open("Database/Vendas/vendas.json") as f: db = json.load(f)
        corMain = db.get("marca", {}).get("cores", {}).get("principal", "000000")
        corSec = db.get("marca", {}).get("cores", {}).get("sec", "000000")
        logoUrl = db.get("marca", {}).get("url", "")
    except (FileNotFoundError, json.JSONDecodeError):
        corMain, corSec, logoUrl = "000000", "000000", ""

    logo_id = None
    if logoUrl:
        try:
            logo_response = requests.get(logoUrl, stream=True)
            if logo_response.status_code == 200:
                with open("logo_temp.png", "wb") as file:
                    shutil.copyfileobj(logo_response.raw, file)
                
                with open("logo_temp.png", "rb") as image_file:
                    files = {"file": ("logo.png", image_file, "image/png")}
                    upload_response = requests.post("https://api.qrcode-monkey.com/qr/uploadImage", files=files)
                
                if upload_response.status_code == 200:
                    logo_id = upload_response.json().get("file")
        except Exception as e:
            print(f"DEBUG: Erro ao processar logo para QR Code: {e}")
        finally:
            if os.path.exists("logo_temp.png"): os.remove("logo_temp.png")

    payload = {
        "data": str(response_data),
        "config": {
            "body": "square", "eye": "frame0", "eyeBall": "ball0",
            "bodyColor": f"#{corMain}", "bgColor": "#FFFFFF",
            "eye1Color": f"#{corMain}", "eye2Color": f"#{corMain}", "eye3Color": f"#{corMain}",
            "eyeBall1Color": f"#{corSec}", "eyeBall2Color": f"#{corSec}", "eyeBall3Color": f"#{corSec}",
            "gradientColor1": f"#{corMain}", "gradientColor2": f"#{corSec}",
            "gradientType": "linear", "gradientOnEyes": True,
            "logo": logo_id
        }, "size": 600, "download": "imageUrl", "file": "png"
    }
    
    qr_response = requests.post(url="https://api.qrcode-monkey.com/qr/custom", json=payload)
    if qr_response.status_code == 200:
        return f"https:{qr_response.json()['imageUrl']}"
    else:
        print(f"DEBUG: Erro ao gerar QR Code: {qr_response.text}")
        return None

class MercadoPagoPagamento():
    @staticmethod
    def GerarPagamento(valor: float):
        db = ObterFormasPagamento()
        mp = db["mercadopago"]
        sdk = mercadopago.SDK(str(mp["access_key"]))
        payment_data = {"transaction_amount": valor, "payment_method_id": "pix", "payer": {"email": "test@test.com"}}
        payment_response = sdk.payment().create(payment_data)
        payment = payment_response.get("response", {})
        if "point_of_interaction" in payment:
            qr_code = payment["point_of_interaction"]["transaction_data"]["qr_code"]
            payment_id = payment["id"]
            qrcodeURL = criar_qr_code(qr_code)
            return qr_code, qrcodeURL, payment_id
        return None, None, None
    
    @staticmethod
    async def VerificarPagamento(carrinhoID: str):
        db = ObterFormasPagamento()
        mp = db["mercadopago"]
        sdk = mercadopago.SDK(str(mp["access_key"]))
        carrinho = ObterCarrinho(carrinhoID)
        paymentID = carrinho["info"]["pagamento"]["paymentID"]
        payment_info_response = sdk.payment().get(paymentID)
        payment_info = payment_info_response["response"]
        if payment_info["status"] == "approved":
            return True
        return False

class EfiBankPagamento():
    @staticmethod
    def ObterAccessToken():
        db = ObterFormasPagamento()["efi"]
        credentials = {"client_id": db["clientID"], "client_secret": db["clientSecret"]}
        certificado = 'Database/Vendas/certificado.pem'
        auth = base64.b64encode(f"{credentials['client_id']}:{credentials['client_secret']}".encode()).decode()
        url = "https://pix.api.efipay.com.br/oauth/token"
        payload="{\"grant_type\": \"client_credentials\"}"
        headers = {'Authorization': f"Basic {auth}", 'Content-Type': 'application/json'}
        try:
            response = requests.post(url, headers=headers, data=payload, cert=certificado)
            return response.json()["access_token"]
        except Exception as e:
            print(f"DEBUG: Erro ao obter Access Token Efi: {e}")
            return None

    @staticmethod
    def GerarPagamento(valor: float):
        db = ObterFormasPagamento()["efi"]
        credentials = {'client_id': db["clientID"],'client_secret': db["clientSecret"],'sandbox': False,'certificate': 'Database/Vendas/certificado.pem'}
        efi = EfiPay(credentials)
        body = {'calendario': {'expiracao': 600}, 'valor': {'original': f"{valor:.2f}"}, "chave": f"{db['chavePix']}"}
        try:
            response =  efi.pix_create_immediate_charge(body=body)
            if "txid" in response:
                qrcodeURL = criar_qr_code(response["pixCopiaECola"])
                return response["pixCopiaECola"], qrcodeURL, response["txid"]
        except Exception as e:
            print(f"DEBUG: Erro ao gerar cobrança Efi: {e}")
        return None, None, None

class NubankImapPagamento:
    @staticmethod
    def _gerar_payload_brcode(chave_pix, valor, nome, cidade):
        # Implementação simplificada do BRCODE
        ID_PAYLOAD_FORMAT = '000201'
        ID_MERCHANT_ACCOUNT_INFO = '26'
        ID_MERCHANT_ACCOUNT_GUI = '0014BR.GOV.BCB.PIX'
        ID_MERCHANT_ACCOUNT_KEY = f'01{len(chave_pix):02}{chave_pix}'
        ID_MERCHANT_CATEGORY_CODE = '52040000'
        ID_TRANSACTION_CURRENCY = '5303986'
        ID_TRANSACTION_AMOUNT = f'54{len(f"{valor:.2f}"):02}{valor:.2f}'
        ID_COUNTRY_CODE = '5802BR'
        ID_MERCHANT_NAME = f'59{len(nome):02}{nome}'
        ID_MERCHANT_CITY = f'60{len(cidade):02}{cidade}'
        ID_CRC16 = '6304'
        
        payload_sem_crc = (f"{ID_PAYLOAD_FORMAT}"
                           f"{ID_MERCHANT_ACCOUNT_INFO}{len(ID_MERCHANT_ACCOUNT_GUI + ID_MERCHANT_ACCOUNT_KEY):02}"
                           f"{ID_MERCHANT_ACCOUNT_GUI}{ID_MERCHANT_ACCOUNT_KEY}"
                           f"{ID_MERCHANT_CATEGORY_CODE}"
                           f"{ID_TRANSACTION_CURRENCY}"
                           f"{ID_TRANSACTION_AMOUNT}"
                           f"{ID_COUNTRY_CODE}"
                           f"{ID_MERCHANT_NAME}"
                           f"{ID_MERCHANT_CITY}"
                           f"{ID_CRC16}")

        # Cálculo do CRC16 (simplificado, ideal seria usar uma biblioteca)
        crc = 0xFFFF
        for c in payload_sem_crc:
            crc ^= ord(c) << 8
            for _ in range(8):
                if crc & 0x8000:
                    crc = (crc << 1) ^ 0x1021
                else:
                    crc <<= 1
        crc &= 0xFFFF
        
        return f"{payload_sem_crc}{crc:04X}"
        
    @staticmethod
    def GerarPixUnico(carrinho):
        fp = ObterFormasPagamento()
        nubank_config = fp.get("nubank_imap", {})
        chave_pix = nubank_config.get("chave_pix")
        if not chave_pix: return None, None, None

        valor_total = float(carrinho["info"]["valorFinal"])
        valor_unico = round(valor_total + (random.randint(1, 99) / 100), 2)
        
        # Gera o payload BRCODE para o copia e cola
        payload = NubankImapPagamento._gerar_payload_brcode(chave_pix, valor_unico, "Sua Loja", "SAO PAULO")
        qr_code_url = criar_qr_code(payload)

        return payload, qr_code_url, valor_unico

class SemiAutoPagamento():
    @staticmethod
    def GerarPagamento():
        db = ObterFormasPagamento()
        chave = db["semiauto"]["chavePix"]
        qrcode_url = db["semiauto"].get("qrCodeURL")
        # Se não houver QR Code configurado, não geramos um automático (retornamos None)
        if not qrcode_url:
            return chave, None
        return chave, qrcode_url