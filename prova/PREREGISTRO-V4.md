# Teste de confirmação, regras escritas antes de baixar as páginas novas (21/12/2026)

O resultado de 0,770 saiu de 27 páginas que eu já tinha olhado. Este teste usa páginas que o modelo nunca viu e que eu nunca abri. Este arquivo entra no git antes de qualquer página nova ser baixada. O commit dele é a prova da ordem.

## Modelo, congelado

`prova/modelo-m4.json`, SHA-256 `c9f9650a3e498e58623c7b6836e2333a3604b258a39a362e9a26abb4c244d3d6`, do commit `6c3d7e7`. Três pesos e um mapa de posição, ajustados nas 27 páginas web de teste do UEyes. Nada é reajustado antes de medir.

## Páginas novas

As 468 páginas da categoria `web` marcadas `Train` em `image_types.csv` do UEyes (doi 10.5281/zenodo.8010312), com as máscaras de 7 segundos. A rede FastSal foi treinada em fotos e não viu nenhuma delas. Entra toda página que baixar e conferir o CRC do ZIP. Página que falhar no download é contada e listada, não substituída.

## Mapas comparados em cada página

- M4 congelado.
- O mapa de posição do próprio M4, sozinho.
- Rede C sozinha.
- Centro da tela, só para descrever.

Mesma grade de largura 256 e mesma conta de AUC por página das provas anteriores.

## Duas hipóteses

- C1. M4 vence o seu mapa de posição sozinho. É a regra de entrada da gaveta A.
- C2. M4 vence a rede C sozinha.

Diferença pareada por página, Wilcoxon dos dois lados, correção de Holm nos dois testes, limite 0,05. "Vence" pede p corrigido abaixo de 0,05 e mediana da diferença acima de zero.

## O que cada resultado obriga

- C1 falha. O M4 sai da gaveta A e o documento do método diz isso na primeira página.
- C1 passa e C2 falha. O M4 fica, mas a frase "melhor que a rede sozinha" sai.
- As duas passam. O 0,770 é trocado pelo número medido aqui, seja maior ou menor.

## Depois, com outro nome

Só depois de gravar o resultado acima, um modelo "v2" pode ser reajustado nessas 468 páginas e medido nas 27 antigas. Ele é outro modelo e não conserta nem confirma este teste.

## Limite que nenhum resultado tira

Mesmo laboratório, mesmo protocolo, páginas de computador, observação livre de 7 segundos, sem tarefa. Não é teste de celular, de compra nem de loja nenhuma.
