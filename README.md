# Estúdio por Voz com typesafe-sdk

Projeto do seminário de LP2. Biblioteca apresentada: **typesafe-sdk** (https://docs.typesafe.ai/sdk/python).

A pessoa fala do próprio negócio e o app monta site, identidade visual, posts, e-mail e anúncio. Quem decide estilo,
estrutura e tom é o modelo Jev, respondendo a perguntas tipadas (`Noul`, `Choice`, `Score`) com probabilidades; o código
decide o que fazer com as respostas.

## O que há neste repositório

- `gateway.py`: servidor em Python que recebe as perguntas do app, converte para os tipos do `typesafe-sdk`, chama o Jev e
  devolve as respostas. Também repassa à Groq o pedido dos textos.

A interface é o app "Estúdio por Voz" do Jev Showcase, um caso de uso público do Jev, usado aqui sem alterações. Este
projeto substitui o servidor de decisões dele por um gateway em Python que usa a biblioteca.
