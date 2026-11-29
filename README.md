# Slides que escutam

Projeto do seminário de Linguagem de Programação 2 (FATEC). A biblioteca apresentada é a
[typesafe-sdk](https://docs.typesafe.ai/sdk/python), e o projeto é a própria apresentação: slides que passam sozinhos
enquanto a pessoa fala.

## A biblioteca

O Jev, da TypeSafe, é uma IA de decisão. Ele não escreve texto: recebe um estado (o contexto, em JSON) e um conjunto de
perguntas tipadas, e devolve um número para cada uma. Há quatro tipos de pergunta:

- `Noul`: uma pergunta de sim ou não, que volta como a chance de ser sim (0 a 1).
- `Choice`: escolhe uma opção de uma lista definida pelo programador.
- `Score`: dá uma nota numa escala que o programador descreve nível por nível.
- `Box`: indica onde algo está numa imagem.

A typesafe-sdk é o cliente oficial do Jev em Python. Com ela, cada pergunta é um objeto validado pelo Pydantic, todas as
perguntas vão numa chamada só pelo método `system_one`, e a resposta volta como objetos (`resp.scores`, `resp.nouls`).
A biblioteca lê a chave da variável `TYPESAFE_API_KEY` e tenta de novo sozinha quando a conexão falha.

```python
from typesafe_sdk import Noul, TypeSafeClient

cliente = TypeSafeClient()
resp = cliente.system_one(
    state={"fim_da_fala": "beleza então é isso pode passar"},
    questions={"pedido": Noul(instructions="O apresentador pede para passar o slide?")},
)
print(resp.nouls["pedido"].noul)  # a chance de ser sim, de 0 a 1
```

## Como os slides funcionam

1. O Chrome transcreve a voz de quem apresenta (Web Speech API, em português).
2. A cada meio segundo, o servidor em Python manda ao Jev o que foi dito no slide atual, com um `Score` para cada tópico
   ainda não falado e dois `Noul`: um pergunta se a fala já entrou no assunto do próximo slide, o outro se a pessoa pediu
   para passar ("próximo slide", "pode passar").
3. O código decide com essas notas. Um tópico com nota a partir de 1,5 (numa escala de 0 a 4) ganha o check. O slide
   avança quando um dos dois `Noul` chega a 0,7.

O Jev só julga, e a decisão fica em `regras.py`, que não chama a API e por isso pode ser testada sem chave. Cada chamada
levou cerca de 180 ms nos ensaios e custa uns US$ 0,00004 (o Jev cobra US$ 0,042 por milhão de tokens de entrada).

Na tela, a tecla J abre o raio-X, com a nota de cada pergunta e o custo acumulado. As setas trocam o slide na mão.

## Arquivos

Em `slides_voz/`:

- `slides.md`: o texto dos slides. `# título` abre um slide, `- texto` é um tópico, outra linha vira subtítulo e um bloco
  entre ``` aparece como código.
- `perguntas.py`: tudo o que vai para o Jev: o estado, as perguntas e os limites usados nas respostas.
- `regras.py`: marca os tópicos e troca o slide a partir das notas.
- `app.py`: o servidor, que liga a tela ao Jev.
- `index.html`: a tela da apresentação.
- `test_slides.py`: testes com um Jev simulado, sem chave e sem internet.
- `sondar.py`: testa as perguntas com o Jev de verdade, em 11 falas de exemplo.

## Como rodar

Requer Python 3.10 ou mais novo e o Chrome, porque o reconhecimento de voz é o do navegador.

    pip install -r requirements.txt
    cd slides_voz
    export TYPESAFE_API_KEY=...
    python app.py

Depois abra http://localhost:4120 no Chrome e aperte espaço para ligar o microfone. Se o reconhecimento do Chrome falhar,
o app usa o Whisper da Groq como plano B, desde que `GROQ_API_KEY` esteja definida.

Para testar sem gastar API: `python test_slides.py`

## Estúdio por Voz (pasta raiz)

Um segundo uso da biblioteca. O Estúdio por Voz é um app do Jev Showcase: a pessoa fala do próprio negócio e o app monta
site, identidade visual, posts, e-mail e anúncio. O `gateway.py` substitui o servidor de decisões original. Ele recebe as
perguntas do app, converte cada uma para `Noul`, `Choice` ou `Score` da typesafe-sdk, chama o Jev e devolve as respostas.
Também repassa à Groq o pedido dos textos. A interface do app não foi alterada.

Requer também Node 22 e uma cópia do Jev Showcase.

    export TYPESAFE_API_KEY=...
    export GROQ_API_KEY=...
    export JEV_SHOWCASE=/caminho/para/jev-showcase
    ./rodar.sh

Depois abra http://localhost:4116 no Chrome. A chave da Groq é opcional: sem ela, os textos escritos por IA ficam desligados.

Para testar sem gastar API: `TYPESAFE_API_KEY=teste python test_gateway.py`
