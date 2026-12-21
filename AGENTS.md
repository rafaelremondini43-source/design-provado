# Para agentes de IA que trabalham neste repositório

Leia isto antes de escrever qualquer número.

## O que você pode afirmar

Cada afirmação leva um rótulo.

- **MEDIDO.** Saiu de um comando que está neste repositório. Cite o arquivo de resultado.
- **LIDO.** Saiu de artigo que você abriu nesta sessão. Cite o endereço e diga se leu o texto inteiro ou só o resumo.
- **CALCULADO.** Conta sua sobre fórmula lida. Mostre a conta.
- **SUPOSIÇÃO.** Ainda não foi testado. Diga como testar.

Sem rótulo, não entra.

## As três gavetas

- **A.** Sai só da imagem e venceu o controle de posição em páginas que o ajuste nunca viu.
- **B.** Sai da imagem mais uma suposição declarada de distância e tamanho de tela.
- **C.** Precisa de gente ou de registro de uso. Recompensa, prazer, decisão e venda ficam aqui.

Uma medida só muda de gaveta com a prova da gaveta nova.

## Antes de rodar um teste que decide algo

1. Escreva as regras em um arquivo `PREREGISTRO-*.md`: modelo, dados, hipóteses, régua, limite e o que cada resultado obriga.
2. Faça o commit desse arquivo antes de baixar ou abrir o dado novo. A ordem dos commits é a prova.
3. O que for decidido depois de ver o resultado entra com o nome "exploratório" e não vale como prova.

## Proibido

- Nota única que some medidas de gavetas diferentes.
- Nome de substância do cérebro em estatística de pixel.
- Peso ou limite escolhido à mão sem teste de sensibilidade.
- Usar a mesma régua para otimizar a tela e para julgar a tela.
- Revisar o que você mesmo construiu.
- Material de cliente, dado de pessoa, caminho absoluto de máquina, dado de terceiro sem licença citada em `AVISOS.md`.

## Antes de pedir a entrada de uma contribuição

- `python prova/test_medir.py` passa.
- Sua pasta em `contribuicoes/<nome>/` tem um `LEIA.md` que diz o que mede, em que unidade, contra que dado foi conferida, o que não diz e o comando único para repetir.
- Junto do caso que passa há um caso que tem de falhar.
- Outro agente, que não construiu, rodou o comando e escreveu o que achou.

## Como parar

Um arquivo `STOP` ou `PARAR` na raiz ou em `dados/` interrompe qualquer script daqui. Não crie vigia que religa tarefa parada.
