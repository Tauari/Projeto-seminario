# Estúdio por Voz com typesafe-sdk

Projeto do seminário de LP2. A biblioteca apresentada é a typesafe-sdk (https://docs.typesafe.ai/sdk/python).

Você fala do seu negócio e o app monta site, identidade visual, posts, e-mail e anúncio. O estilo e o tom saem das
respostas do modelo Jev a perguntas tipadas (`Noul`, `Choice`, `Score`), que vêm com probabilidades. O código lê essas
respostas e escolhe o que montar.

## Arquivos

- `gateway.py`: servidor em Python que recebe as perguntas do app, converte para os tipos do `typesafe-sdk`, chama o Jev e
  devolve as respostas. Também repassa à Groq o pedido dos textos.
- `rodar.sh`: sobe o gateway e a interface.
- `test_gateway.py`: teste sem API, com o Jev simulado.

A interface é o app "Estúdio por Voz" do Jev Showcase, um exemplo público de uso do Jev, e não foi alterada. O que muda é
o servidor que fala com o Jev: no lugar do original, entra o `gateway.py`.

## Como rodar

Requer Python 3.12, Node 22 e o Chrome (o microfone do app usa a fala do navegador).

    pip install -r requirements.txt
    export TYPESAFE_API_KEY=...
    export GROQ_API_KEY=...
    export JEV_SHOWCASE=/caminho/para/jev-showcase
    ./rodar.sh

Depois abra http://localhost:4116 no Chrome. A chave da Groq é opcional: sem ela, os textos escritos por IA ficam desligados.

Para testar sem gastar API: `TYPESAFE_API_KEY=teste python test_gateway.py`

## Slides que escutam (`slides_voz/`)

A apresentação do seminário, que passa sozinha. O Chrome transcreve a fala, o Jev dá uma nota para cada tópico do slide
pelo typesafe-sdk e o código marca o tópico e troca o slide.

- `slides.md`: o texto dos slides (`# título`, `- tópico` e blocos de código entre ```).
- `perguntas.py`: tudo o que vai para o Jev (um `Score` por tópico e dois `Noul` para a troca de slide).
- `regras.py`: o que o código faz com as notas, sem chamar a API.
- `app.py`: o servidor; `index.html`: a tela.
- `test_slides.py`: testes sem chave; `sondar.py`: testa as perguntas com o Jev de verdade.

Para rodar:

    cd slides_voz
    export TYPESAFE_API_KEY=...
    python app.py

Depois abra http://localhost:4120 no Chrome. Para testar sem gastar API: `python test_slides.py`
