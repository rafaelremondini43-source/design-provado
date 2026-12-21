# Regras escritas antes de rodar (21/12/2026)

Este arquivo foi gravado antes do script `prova_v3_d.py` rodar pela primeira vez. Serve para ninguém, nem eu, escolher o vencedor depois de ver o resultado. O que mudar depois entra como "exploratório" no relatório.

## Pergunta

Pesos escolhidos à mão foram reprovados (ver `prova-v3-20261221.json`). A pergunta agora é outra. Pesos aprendidos com olhar humano de verdade, e testados em páginas que o ajuste nunca viu, preveem melhor onde as pessoas olham?

## Dados

As 27 páginas web de teste do UEyes (Jiang e colegas, CHI 2023, CC BY 4.0), com as máscaras de 7 segundos de observação livre. Lista congelada em `Design-com-Provas/estudos/dados-web/pares.json`. A unidade é a página. Não é teste de compra, nem de tarefa, nem de uma loja específica.

## Modelos, fixados antes

Grade de largura 256. Toda luminância em luz linear (sRGB decodificado), cor em OKLab.

- M0. Gaussiana no centro (o controle que já existia).
- M1. Posição média das fixações nas outras páginas, sempre sem a página testada.
- M2. Rede FastSal C sozinha, entrada direta (a que já está no acervo).
- M3. Regressão logística com cinco medidas de imagem (contraste local em duas escalas, diferença de cor local em OKLab, densidade de bordas de Canny, energia de traço fino) mais M1.
- M4. Regressão logística com FastSal A, FastSal C e M1.
- M5. Regressão logística com tudo.

Regressão do scikit-learn, C = 1, sem peso de classe, cada mapa padronizado por página. Treino em 26 páginas, teste na que ficou de fora, 27 vezes. A posição média usada no treino exclui também a página de teste.

## Três hipóteses e como cada uma pode dar errado

- H1. M3 vence M1. Se não vencer, as medidas de imagem feitas à mão não acrescentam nada à posição e saem do método.
- H2. M4 vence M2. Se não vencer, somar posição à rede não ajuda.
- H3. M5 vence M4. Se não vencer, as medidas à mão não acrescentam nada à rede e a rede basta.

## Régua

Principal: AUC por página, a mesma conta do acervo. Diferença pareada por página, teste de Wilcoxon dos dois lados, correção de Holm nas três hipóteses, limite 0,05. "Vence" exige p corrigido abaixo de 0,05 e mediana da diferença acima de zero.
Secundária: média do mapa padronizado dentro da máscara (z). Só descreve, não decide.
Junto de cada modelo sai a dispersão dos pesos aprendidos nas 27 rodadas.

## O que nenhum resultado daqui autoriza dizer

Que a tela dá prazer, que aumenta dopamina, que vende mais, ou que o comprador com uma tarefa olha para o mesmo lugar. Vinte e sete páginas de observação livre não respondem isso.
