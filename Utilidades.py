"""
Módulo de utilidades gerais para o bot.
"""
import os
import json
import asyncio
import disnake
from typing import Optional, Dict, Any, List, Union, Callable, Coroutine
from datetime import datetime, timedelta

# Emojis padrão (serão sobrescritos pelos emojis carregados)
positivo = "✅"
negativo = "❌"
carregando = "🔄"
warn = "⚠️"
info = "ℹ️"

def _edit_inter_message(inter: disnake.MessageInteraction, **kwargs) -> Optional[Coroutine]:
    """
    Função auxiliar para editar mensagens de interação.
    
    Args:
        inter: A interação do Discord
        **kwargs: Argumentos para edição da mensagem
    
    Returns:
        Optional[Coroutine]: A corrotina de edição ou None
    """
    try:
        if hasattr(inter, "response") and not inter.response.is_done():
            return inter.response.edit_message(**kwargs)
        elif hasattr(inter, "edit_original_response"):
            return inter.edit_original_response(**kwargs)
    except Exception as e:
        print(f"Erro ao editar mensagem: {e}")
    return None

def format_timedelta(delta: timedelta) -> str:
    """Formata um timedelta para uma string legível."""
    days = delta.days
    hours, remainder = divmod(delta.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    
    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if seconds > 0 or not parts:
        parts.append(f"{seconds}s")
        
    return " ".join(parts)

def create_embed(
    title: str = "",
    description: str = "",
    color: Union[disnake.Color, int] = 0x2f3136,
    **kwargs
) -> disnake.Embed:
    """
    Cria um embed com estilo padrão.
    
    Args:
        title: Título do embed
        description: Descrição do embed
        color: Cor do embed (padrão: cinza escuro)
        **kwargs: Argumentos adicionais para o Embed
        
    Returns:
        disnake.Embed: O embed criado
    """
    if isinstance(color, int):
        color = disnake.Color(color)
        
    embed = disnake.Embed(
        title=title,
        description=description,
        color=color,
        **kwargs
    )
    
    return embed

def is_owner():
    """Verifica se o autor do comando é o dono do bot."""
    async def predicate(inter: disnake.ApplicationCommandInteraction) -> bool:
        return await inter.bot.is_owner(inter.author)
    return commands.check(predicate)

def setup(bot):
    """Configura as utilidades no bot."""
    # Adiciona os emojis carregados ao módulo
    if hasattr(bot, 'emojis_loaded') and bot.emojis_loaded:
        for name, emoji in bot.emojis.items():
            if hasattr(emoji, 'to_dict'):
                setattr(sys.modules[__name__], name, emoji)
    
    # Adiciona funções úteis ao bot
    bot.util = sys.modules[__name__]

# Inicialização do módulo
import sys

# Adiciona o diretório pai ao path para permitir importações relativas
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
