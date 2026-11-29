"""Tudo o que vai para o Jev: o state, as perguntas e os limiares que o código usa nas respostas.

A escala dos tópicos vem da receita Intelliprompter da TypeSafe (docs.typesafe.ai/cookbooks/intelliprompter), com
os níveis 1 e 2 reescritos: num slide, uma frase direta sobre o tópico já conta como ter falado dele.
"""
from typesafe_sdk import Noul, Score

NIVEIS = [
    "Não falou disso",
    "Só tocou no assunto de passagem ou de forma indireta",
    "Falou disso, mesmo que numa frase só",
    "Explicou a maior parte",
    "Explicou bem, com detalhes",
]
TRANSCRICAO = ("Transcrição automática do Chrome, em português e sem pontuação. Palavras em inglês e nomes técnicos "
               "podem aparecer escritos do jeito que soam em português.")
LIMIAR_TOPICO = 1.5  # o score vai de 0 a 4; a receita marca a partir de 1,5 (2,5 na escala de 1 a 5 dela)
LIMIAR_AVANCO = 0.7
PALAVRAS_FIM = 25  # o fim da fala que decide a troca de slide, uns 10 segundos falando
PALAVRAS_SLIDE = 400  # shortcut: só o fim de uma fala muito longa vai para o Jev; aumentar se um slide passar de 3 min


def montar(slide: dict, proximo: dict | None, feitos: set[int], fala: str) -> tuple[dict, dict]:
    """Uma chamada por atualização da fala: um Score por tópico ainda não marcado e dois Nouls para a troca de slide."""
    palavras = fala.split()
    state, questions = {"transcricao": TRANSCRICAO}, {}
    faltam = [i for i in range(len(slide["topicos"])) if i not in feitos]
    if faltam:
        state["fala_neste_slide"] = " ".join(palavras[-PALAVRAS_SLIDE:])
    for i in faltam:
        questions[f"t{i}"] = Score(
            instructions=f'Quão completamente o apresentador já falou deste tópico do slide "{slide["titulo"]}" '
            f'em `fala_neste_slide`: "{slide["topicos"][i]}"?',
            criteria=NIVEIS,
        )
    if proximo:
        state["fim_da_fala"] = " ".join(palavras[-PALAVRAS_FIM:])
        assunto = "; ".join(proximo["topicos"]) or proximo["subtitulo"]
        questions["assunto"] = Noul(
            instructions=f'No fim de `fim_da_fala`, o apresentador já está falando do assunto do próximo slide, '
            f'"{proximo["titulo"]}"' + (f" ({assunto})" if assunto else "") + "?",
            criteria={
                "true": f'As últimas palavras já tratam de "{proximo["titulo"]}".',
                "false": f'As últimas palavras ainda tratam de "{slide["titulo"]}".',
            },
        )
        questions["pedido"] = Noul(
            instructions="No fim de `fim_da_fala`, o apresentador pede para passar para o próximo slide?",
            criteria={
                "true": 'Ele pede a troca, como em "próximo slide", "pode passar" ou "vamos para o próximo".',
                "false": "Ele continua explicando; falar de trocar de slide como assunto da explicação não é um pedido.",
            },
        )
    return state, questions
