# Teste em telas de celular, regras escritas antes de baixar qualquer tela (21/12/2026)

Quase todo o trabalho de design das outras sessões é feito em largura de celular. O mapa da gaveta A só foi medido em páginas de computador, e a ferramenta se recusa a usá-lo em celular. Este teste decide se existe um mapa que valha em tela de celular. Este arquivo entra no git antes de qualquer tela de celular ser baixada.

## Dados

Categoria `mobile` do UEyes (doi 10.5281/zenodo.8010312), máscaras de 7 segundos. São 468 telas marcadas `Train` e 27 marcadas `Test` em `image_types.csv`. Nenhuma foi aberta por mim. Entra toda tela que baixar e conferir o CRC. Falha de download é contada e listada.

## Modelo, ajustado só nas 468 de treino

- Mapa de posição de celular: média das máscaras de treino em grade relativa de 40 por 64, suavizada com desvio 1.
- Redes FastSal A e C com a imagem encaixada sem deformar (proporcional, margem neutra), porque a entrada direta achata a tela em pé.
- Regressão logística do scikit-learn, C = 1, sobre rede A, rede C e posição, cada mapa padronizado por tela, 2.000 pixels sorteados por tela de treino, semente 20261221.

Depois do ajuste o modelo é gravado com hash e não muda mais.

## Medida nas 27 de teste

AUC por tela, grade de largura 256, mesma conta das provas anteriores.

- T1. O modelo de celular vence o seu mapa de posição sozinho.
- T2. O modelo de celular vence o centro da tela.

Diferença pareada por tela, Wilcoxon dos dois lados, Holm nos dois testes, limite 0,05. "Vence" pede p corrigido abaixo de 0,05 e mediana acima de zero.

Só para descrever, sem decidir nada: o modelo de computador congelado (`modelo-m4.json`) aplicado às mesmas 27 telas, e a rede C sozinha.

## O que cada resultado obriga

- T1 falha. Não existe mapa de celular na gaveta A. A ferramenta continua recusando, e o documento diz que em celular só a posição foi medida.
- T1 passa. O modelo de celular entra na gaveta A com o número medido aqui e a ferramenta passa a dar o posto do botão em tela de celular, com este limite escrito ao lado.

## Limite que nenhum resultado tira

São telas de aplicativo de celular mostradas em monitor de laboratório, olhadas por 7 segundos sem tarefa. Não é celular na mão, não é site de loja em celular e não é compra. Vinte e sete telas de teste só acham diferença grande.
