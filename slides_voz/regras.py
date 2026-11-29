"""O que o código faz com as notas do Jev. Nada aqui chama a API: dá para testar tudo sem chave."""
from perguntas import LIMIAR_AVANCO, LIMIAR_TOPICO, PALAVRAS_FIM


def ir_para(estado: dict, n: int, inicio: int | None = None) -> None:
    """Troca de slide. O slide novo ouve a fala a partir da palavra `inicio`; sem ele, a partir de agora."""
    estado["atual"] = max(0, min(n, len(estado["slides"]) - 1))
    estado["inicio"] = len(estado["palavras"]) if inicio is None else inicio


def aplicar(estado: dict, notas: dict[str, float], ditas: int) -> None:
    """Marca os tópicos que passaram do limiar e decide a troca de slide.

    `ditas` conta as palavras faladas até agora, inclusive as da frase que o Chrome ainda está reconhecendo.
    """
    n = estado["atual"]
    estado["feitos"][n] |= {int(k[1:]) for k, v in notas.items() if k.startswith("t") and v >= LIMIAR_TOPICO}
    if n + 1 >= len(estado["slides"]):
        return
    if notas.get("pedido", 0.0) >= LIMIAR_AVANCO:
        ir_para(estado, n + 1, ditas)  # o slide novo só ouve o que vier depois do pedido, senão o pedido valeria de novo
    elif notas.get("assunto", 0.0) >= LIMIAR_AVANCO:
        ir_para(estado, n + 1, max(estado["inicio"], ditas - PALAVRAS_FIM))  # o trecho que já é do assunto novo vai junto
