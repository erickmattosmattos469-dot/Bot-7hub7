import disnake
from typing import Union, Optional

def get_emoji(emoji_ref) -> Optional[Union[str, disnake.Emoji, disnake.PartialEmoji]]:
    """
    Converte um emoji de referência para um formato que o Discord pode usar em componentes.
    
    Args:
        emoji_ref: Pode ser um EmojiRef, string, ou objeto de emoji do Discord
        
    Returns:
        Um objeto de emoji que pode ser usado em componentes do Discord, ou None se inválido
    """
    # Se for None, retorna None
    if emoji_ref is None:
        return None
        
    # Se for um objeto de emoji do Discord, retorna como está
    if isinstance(emoji_ref, (disnake.Emoji, disnake.PartialEmoji)):
        return emoji_ref
    
    # Se for uma string, verifica se é um emoji personalizado
    if isinstance(emoji_ref, str):
        # Se já estiver no formato de menção de emoji (<:name:id> ou <a:name:id>)
        if (emoji_ref.startswith('<:') or emoji_ref.startswith('<a:')) and emoji_ref.endswith('>'):
            # Extrai nome e ID do emoji
            animated = emoji_ref.startswith('<a:')
            parts = emoji_ref[2 if not animated else 3:-1].split(':')
            if len(parts) == 2 and parts[1].isdigit():
                return disnake.PartialEmoji(
                    name=parts[0], 
                    id=int(parts[1]),
                    animated=animated
                )
        # Se for um emoji padrão
        else:
            return emoji_ref
    
    # Se for um EmojiRef, converte para string e processa
    if hasattr(emoji_ref, '__str__'):
        return get_emoji(str(emoji_ref))
    
    # Se não for nenhum dos tipos suportados, retorna None
    return None

def create_button(style, label: str, emoji_ref, custom_id: str, **kwargs):
    """
    Cria um botão com suporte a diferentes tipos de emojis.
    
    Args:
        style: O estilo do botão (ex: disnake.ButtonStyle.primary)
        label: O texto do botão
        emoji_ref: O emoji a ser exibido (pode ser EmojiRef, string, ou objeto de emoji do Discord)
        custom_id: O ID personalizado do botão
        **kwargs: Argumentos adicionais para o botão
        
    Returns:
        Um objeto disnake.ui.Button configurado
    """
    # Obtém o emoji no formato correto
    emoji = get_emoji(emoji_ref)
    
    # Se o emoji for uma string vazia ou None, não o inclui no botão
    if emoji == "" or emoji is None:
        return disnake.ui.Button(
            style=style,
            label=label,
            custom_id=custom_id,
            **kwargs
        )
    
    # Se o emoji for um objeto PartialEmoji ou Emoji, usa o parâmetro emoji
    if isinstance(emoji, (disnake.PartialEmoji, disnake.Emoji)):
        return disnake.ui.Button(
            style=style,
            label=label,
            emoji=emoji,
            custom_id=custom_id,
            **kwargs
        )
    
    # Se for uma string (emoji padrão), usa o parâmetro emoji
    return disnake.ui.Button(
        style=style,
        label=label,
        emoji=emoji,
        custom_id=custom_id,
        **kwargs
    )

def create_select_option(label: str, value: str, emoji_ref=None, description: str = None, **kwargs):
    """
    Cria uma opção de seleção com suporte a diferentes tipos de emojis.
    
    Args:
        label: O texto da opção
        value: O valor da opção
        emoji_ref: O emoji a ser exibido (pode ser EmojiRef, string, ou objeto de emoji do Discord)
        description: A descrição da opção
        **kwargs: Argumentos adicionais para a opção
        
    Returns:
        Um objeto disnake.SelectOption configurado
    """
    emoji = get_emoji(emoji_ref)
    return disnake.SelectOption(
        label=label,
        value=value,
        emoji=emoji,
        description=description,
        **kwargs
    )
