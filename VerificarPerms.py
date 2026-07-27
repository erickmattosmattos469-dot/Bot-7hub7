import json
import disnake
import os

def verificar_permissao(user_id):
    # Owner sempre tem permissão
    if verificar_owner(user_id):
        return True
    
    try:
        with open("Database/perms.json", "r", encoding="utf-8-sig") as perms_file:
            perms = json.load(perms_file)
    except FileNotFoundError:
        return False

    return str(user_id) in perms

def VerificarDM(inter: disnake.MessageInteraction):
    try:
        nome = inter.guild.name
    except:
        return False
    
    if not nome: return False
    return True

def verificar_owner(user_id):
    with open("config.json", "r", encoding="utf-8-sig") as config_file:
        config = json.load(config_file)

    return str(user_id) == str(os.getenv("OWNER") or config.get("owner"))
