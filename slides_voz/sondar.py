"""Testa as perguntas com o Jev de verdade. Usa a sua TYPESAFE_API_KEY; os 11 casos juntos custam menos de um centavo.

    python sondar.py

Só vão para a TypeSafe as falas abaixo e o texto do slides.md. Os casos usam os slides 1 a 5 do slides.md que vem
no projeto: se mudar esses slides, mude os casos também.
"""
import os

import app
import perguntas

if not os.environ.get("TYPESAFE_API_KEY"):
    raise SystemExit("Falta no terminal: export TYPESAFE_API_KEY=...")

S = app.estado["slides"]
NOMES = {"assunto": "já está no assunto do próximo slide (0 a 1)", "pedido": "pediu para passar o slide (0 a 1)"}
CASOS = [  # slide atual, tópicos já marcados, fala (sem pontuação, como o Chrome transcreve), o que se espera
    (0, set(), "projeto sobre linguagem de programação da fatec então no próximo slide a gente tem que mudar para o "
               "próximo slide", "pedido ALTO (a frase do seu teste)"),
    (0, set(), "e agora a gente parte para os quatro tipos de pergunta", "assunto ALTO (frase de transição)"),
    (1, set(), "o primeiro tipo é o eu não ele responde sim ou não",
     "1º tópico ALTO (o Chrome escreveu 'eu não' no lugar de Noul, como no seu teste)"),
    (1, {0, 1, 2, 3}, "a biblioteca que eu escolhi é o typesafe sdk que deixa usar o jev no python", "assunto ALTO"),
    (2, set(), "com o sdk eu monto as perguntas já estruturadas direto no código", "2º tópico alto"),
    (2, {0, 1, 2, 3, 4}, "e por que eu fiz esse projeto porque apresentar tem as suas dificuldades", "assunto ALTO"),
    (3, set(), "então o primeiro problema é esse toda hora eu preciso parar de falar pra passar o slide",
     "1º tópico alto; pedido BAIXO (é o assunto, não um pedido)"),
    (3, {0, 1}, "e às vezes dá um branco na hora de passar o slide", "3º tópico alto; pedido BAIXO (é o assunto)"),
    (3, set(), "e às vezes a gente esquece alguma coisa mas disso eu falo daqui a pouco", "troca baixa"),
    (3, {0, 1, 2}, "beleza então é isso pode passar", "pedido ALTO"),
    (4, {0, 1, 2}, "agora deixa eu mostrar como isso fica no código", "assunto ALTO (o próximo slide só tem código)"),
]

for n, feitos, fala, esperado in CASOS:
    notas, meta = app.perguntar(*perguntas.montar(S[n], S[n + 1], feitos, fala))
    print(f'\n[{S[n]["titulo"]}] "{fala}"\n  esperado: {esperado}   ({meta["ms"]} ms, {meta["tokens"]} tokens)')
    for k, v in notas.items():
        limiar = perguntas.LIMIAR_TOPICO if k.startswith("t") else perguntas.LIMIAR_AVANCO
        rotulo = NOMES.get(k) or S[n]["topicos"][int(k[1:])] + " (0 a 4)"
        print(f'  {v:5.2f} {"PASSA" if v >= limiar else "     "}  {rotulo}')
