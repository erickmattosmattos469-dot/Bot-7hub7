import disnake
import json

def verificar_cargos_staff(member: disnake.Member, cargos_staff: list = None) -> bool:
    """
    Verifica se um membro tem cargos de staff (suporte ou administrador)
    
    Args:
        member: Membro do Discord
        cargos_staff: Lista de IDs de cargos considerados staff (opcional)
    
    Returns:
        bool: True se tiver cargo de staff, False caso contrário
    """
    if not member or not hasattr(member, 'roles'):
        return False
    
    # Se não forneceu lista de cargos, usa os padrões
    if cargos_staff is None:
        cargos_staff = obter_cargos_staff_config()
    
    # Verifica se o membro tem algum dos cargos de staff
    for role in member.roles:
        if str(role.id) in cargos_staff:
            return True
    
    return False

def obter_cargos_staff_config() -> list:
    """
    Obtém a lista de IDs de cargos de staff da configuração
    
    Returns:
        list: Lista de IDs de cargos considerados staff
    """
    try:
        with open("Database/Server/cargos.json", "r", encoding="utf-8-sig") as f:
            config = json.load(f)
        
        # Retorna os cargos configurados como suporte e administrador
        cargos_staff = []
        
        # Adiciona cargo de suporte
        suporte_id = config.get("suporte")
        if suporte_id:
            cargos_staff.append(str(suporte_id))
        
        # Adiciona cargo de administrador
        admin_id = config.get("administrador")
        if admin_id:
            cargos_staff.append(str(admin_id_id))
        
        # Adiciona outros cargos que possam estar configurados
        outros_cargos = config.get("cargos_staff", [])
        if isinstance(outros_cargos, list):
            cargos_staff.extend([str(cargo) for cargo in outros_cargos])
        
        return list(set(cargos_staff))  # Remove duplicados
    
    except (FileNotFoundError, json.JSONDecodeError, KeyError):
        # Se não encontrar configuração, retorna lista vazia
        return []

def tem_permissao_staff(member: disnake.Member) -> bool:
    """
    Verificação simplificada: retorna True se o membro tiver cargo de suporte ou admin
    """
    return verificar_cargos_staff(member)
