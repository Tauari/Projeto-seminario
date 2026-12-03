# Biblioteca TypeSafe SDK

# O Jev é uma IA de decisão
O ChatGPT responde com frases. O Jev responde com números.
- Noul: responde sim ou não
- Choice: escolhe uma opção de uma lista que você define
- Score: dá uma nota numa escala que você programa antes
- Box: mostra onde algo está numa imagem

# A biblioteca: typesafe-sdk
TypeSafe SDK é uma biblioteca que permite utilizar o Jev dentro dos projetos de programação.
O SDK facilita:
- Enviar informações para o Jev.
- Criar perguntas estruturadas.
- Receber respostas organizadas.
- Trabalhar com classificações e pontuações.
- Integrar o Jev em aplicações Python ou JavaScript.

# A dificuldade ao apresentar
- Parar a fala para trocar de slide
- Esquecer um ponto importante no meio
- Dar um branco na hora de passar o slide

# Como estes slides funcionam
Cada chamada ao Jev: cerca de 180 ms e US$ 0,00004
- O Chrome transcreve a minha voz
- A cada meio segundo, o Jev dá uma nota para cada tópico
- Passou da nota mínima, o tópico ganha o check

# O código
```python
# 1. Cada tópico do slide vira uma pergunta (perguntas.py)
for i, topico in enumerate(slide["topicos"]):
    questions[f"t{i}"] = Score(
        instructions=f'Quão completamente o apresentador já falou de "{topico}"?',
        criteria=NIVEIS,  # 5 níveis, de "Não falou disso" até "Explicou bem"
    )
questions["pedido"] = Noul(instructions="O apresentador pede para passar o slide?")

# 2. Todas as perguntas vão numa chamada só (app.py)
resp = cliente.system_one(state=state, questions=questions)

# 3. O Jev julga, o código decide (regras.py)
if resp.scores["t0"].score >= LIMIAR_TOPICO:    # 1,5 numa nota de 0 a 4
    feitos.add(0)                               # marca o tópico
if resp.nouls["pedido"].noul >= LIMIAR_AVANCO:  # 0,7 = 70% de chance
    ir_para(estado, n + 1)                      # passa o slide
```

# Na empresa
- Atendimento automatizado e classificação de solicitações
- Identificação de clientes com intenção de compra
- Análise de eventos em câmeras de segurança
- Classificação e verificação de documentos

# Obrigado
Perguntas?
