import json
import disnake

def configurar_cargos_exemplo():
    """
    Função para configurar os cargos de suporte e administrador
    Execute esta função uma vez para configurar os cargos no seu servidor
    """
    
    # Exemplo de configuração - substitua pelos IDs reais dos seus cargos
    configuracao = {
        "suporte": "ID_DO_CARGO_SUPORTE_AQUI",  # Substitua pelo ID real do cargo de suporte
        "administrador": "ID_DO_CARGO_ADMIN_AQUI",  # Substitua pelo ID real do cargo de administrador
        "cargos_staff": []  # Lista adicional de cargos que podem usar funções de staff (opcional)
    }
    
    # Salva no arquivo de configuração
    with open("Database/Server/cargos.json", "w", encoding="utf-8") as f:
        json.dump(configuracao, f, indent=4)
    
    print("✅ Configuração de cargos salva com sucesso!")
    print("📝 Não se esqueça de substituir os IDs dos cargos pelos IDs reais do seu servidor.")
    print("\n🔍 Como encontrar o ID de um cargo:")
    print("1. Ative o 'Modo Desenvolvedor' nas configurações do Discord")
    print("2. Clique com o botão direito no cargo desejado")
    print("3. Selecione 'Copiar ID do Cargo'")

def obter_id_cargo_por_nome(bot: disnake.Client, guild_id: int, nome_cargo: str):
    """
    Função auxiliar para obter o ID de um cargo pelo nome
    """
    guild = bot.get_guild(guild_id)
    if not guild:
        return None
    
    for role in guild.roles:
        if role.name.lower() == nome_cargo.lower():
            return str(role.id)
    
    return None

# Exemplo de uso (comente ou remova após usar)
if __name__ == "__main__":
    configurar_cargos_exemplo()
