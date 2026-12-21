# Matemática do design, versão 3

21/12/2026. Substitui a nota única de 0 a 100 e os nomes de substâncias do cérebro que a versão anterior usava.

Rótulos. MEDIDO saiu de comando rodado nesta pasta. LIDO saiu de artigo aberto por um agente e conferido por outro em 21/12/2026, vários só pelo resumo do artigo. CALCULADO é conta nossa em cima de fórmula lida. SUPOSIÇÃO ainda não foi testada. Um revisor que não construiu nada disto conferiu os números contra os arquivos e apontou 17 defeitos. Esta edição responde a cada um deles.

## 1. O que caiu

A versão anterior dava uma nota para a tela e batizava as parcelas de dopamina, serotonina, ocitocina e cortisol. Quatro provas derrubaram isso. As telas usadas são capturas privadas de uma loja B2B em construção. Três provas citadas aqui ficam em arquivo não publicado: o teste de JPEG, a conferência das citações dos documentos antigos e as medidas das telas da loja.

| Afirmação antiga | O que a medição mostrou | Fonte |
|---|---|---|
| O mapa de destaque prevê onde o olho vai | Nas 27 páginas com olhar humano gravado, acerta 0,623. Apostar no centro da tela acerta 0,623. Perde em 16 das 27 | MEDIDO, `prova-v3-20261221.json` parte A. Outra sessão achou 0,616 por caminho próprio |
| Os pesos 0,22, 0,18 e 0,10 dão um ranking | Mexendo os pesos em mais ou menos 0,05, a melhor tela muda em 35% dos sorteios e 4 dos 45 pares trocam de ordem | MEDIDO, parte B |
| Os portões 72 e 75 separam tela boa de ruim | Nenhuma das 10 telas passa em nenhum ajuste testado. Com os portões 5 pontos acima, as 10 viram "críticas". Com 10 pontos abaixo, continua sem passar nenhuma e uma segue crítica | MEDIDO, parte B |
| A nota é da tela | Em uma tela, salvar em JPEG subiu a nota 7,0 pontos, com 10,2 de distância entre a melhor e a pior capa. Em outra tela a mesma troca mexeu 0,6 | MEDIDO por outra sessão, em duas telas |
| Substâncias do cérebro medidas na imagem | Não achamos método validado que tire dopamina, opioide, serotonina, ocitocina ou cortisol de uma captura. Em gente, as medidas diretas lidas pedem tomografia ou eletrodo. Ausência não se prova, só não foi achada | LIDO, frente "recompensa", 28 afirmações conferidas, 18 confirmadas, 7 em parte erradas, 3 sem prova |
| Ocitocina é confiança | O efeito não se repetiu em estudo com registro prévio (Declerck 2020). Tamanho da amostra não foi lido | LIDO |
| Agência exige resposta em 16 ms e cai como e^(−t/100 ms) | Os números não estão em Haggard 2017. O estudo original usou atrasos de 250, 450 e 650 ms | LIDO, derrubada por dois verificadores |
| Lei de Fitts medida por altura de 44 px | Fitts precisa da distância e da largura do alvo e de tempos medidos | LIDO |
| Lei de Hick aplicada a contagem de pontos quentes | Liu e colegas (CHI 2020) documentam o uso errado de Hick em menus. A passagem para "pontos quentes" de uma imagem não tem fonte nenhuma | LIDO e sem prova |
| APCA é o contraste do WCAG 3 | O rascunho de 10/09/2026 diz que o algoritmo ainda não foi escolhido. A licença do APCA proíbe uso comercial sem contrato, com exceção para conteúdo web | LIDO |

Uma coisa a nota antiga fazia sem tremer muito. Mudanças pequenas de captura (escala de 3%, ruído, corte de 1%) mexem a nota em 0,8 ponto na mediana e 2,9 no pior caso, contra desvio de 3,2 e amplitude de 9,5 entre telas. Mesmo assim, em 2 das 10 telas a contagem de portões reprovados mudou (MEDIDO, parte C).

## 2. A regra nova

Cada conta fica em uma de três gavetas.

**Gaveta A. Sai só da imagem e foi conferida contra olhar humano.**
Para entrar, tem de vencer o controle de posição em páginas que o ajuste nunca viu.

**Gaveta B. Sai da imagem mais uma suposição declarada de distância e tamanho de tela.**
A suposição vai escrita ao lado do número.

**Gaveta C. Precisa de gente ou de registro de uso.**
Recompensa, curiosidade, prazer, decisão, tempo de clique, venda. A ciência do cérebro entra como ideia a testar, nunca como nota de imagem.

Não existe mais nota única. Existe uma lista de medidas, cada uma na sua unidade, e um teste com pessoas para decidir.

## 3. Gaveta A, o que foi medido hoje

As regras foram escritas em `PREREGISTRO-V3.md` antes de este teste rodar. Não foi às cegas. Quando escrevi as regras eu já sabia, pela parte A, que a rede sozinha fazia 0,745 e o centro 0,623 nessas mesmas páginas. O hash do arquivo de regras fica gravado junto do resultado.

MEDIDO em `prova-v3-d-20261221.json`, 27 páginas, uma de fora por vez.

| Mapa | Acerto mediano (AUC) | Pior página | Melhor página |
|---|---|---|---|
| Tudo junto (M5) | 0,771 | 0,612 | 0,853 |
| Redes A e C mais posição, pesos aprendidos (M4) | 0,770 | 0,615 | 0,852 |
| Rede C sozinha, a que o acervo já usava | 0,745 | 0,590 | 0,852 |
| Cinco medidas feitas à mão mais posição (M3) | 0,742 | 0,589 | 0,838 |
| Redes A e C sem posição | 0,737 | 0,602 | 0,855 |
| Só a posição média das outras páginas | 0,710 | 0,578 | 0,845 |
| Centro da tela | 0,623 | 0,478 | 0,756 |
| Mapa da nota antiga | 0,623 | | |

As três hipóteses registradas, com correção para três testes.

1. Medidas à mão mais posição vencem só a posição. Melhor em 17 de 27, ganho mediano 0,015, p = 0,015. Confirmada, ganho pequeno.
2. Redes A e C mais posição vencem a rede C sozinha. Melhor em 23 de 27, ganho 0,023, p = 0,0005. Confirmada. Sozinha ela não separa o efeito da posição do efeito da segunda rede.
3. Juntar as medidas à mão ao M4 ajuda. Melhor em 15 de 27, p = 0,71. Não confirmada. As medidas à mão saem do mapa.

Quatro perguntas feitas depois de ver o resultado. São indício, sem correção, e não valem como prova.

- A posição ajuda as duas redes? M4 contra as duas redes sem posição, melhor em 20 de 27, ganho 0,024, p = 0,0007. É esta comparação que isola a posição.
- O M4 vence só a posição? Melhor em 23 de 27, ganho 0,041, p = 0,000007. É a regra de entrada da gaveta A. O M4 passa nesta comparação exploratória, que ainda pede confirmação em páginas novas.
- Duas redes vencem uma? 18 de 27, p = 0,11. Não dá para dizer.
- A rede C vence só a posição? 17 de 27, p = 0,13. Não dá para dizer.

O mapa da gaveta A passa a ser o M4. Os pesos gravados em `modelo-m4.json`, ajustados nas 27 páginas: posição 0,42, rede A 0,24, rede C 0,21. As redes juntas pesam o mesmo que a posição.

O que isso muda no trabalho. Somar a posição às duas redes rendeu 0,024 de acerto na mediana, em comparação exploratória. E cada medida de contraste, cor ou borda sozinha (de 0,597 a 0,666) perde para a posição sozinha (0,710) na mediana.

Limites.
- As 27 páginas são de computador, vistas por 7 segundos sem tarefa, em laboratório. São as marcadas como teste pelos autores do UEyes. As outras 468 páginas web do conjunto são de treino, segundo a tabela image_types.csv do depósito, que o baixador deste repositório confere por hash. Essas 468 foram usadas depois, na seção 3.1.
- Nestas 27 páginas, tela de celular não foi testada. O teste de celular veio depois e está na seção 3.1. Comprador com objetivo continua sem teste.
- Não há teto. Ninguém mediu aqui quanto uma pessoa prevê a outra.
- Modelos treinados em telas publicam 0,83 a 0,85 no próprio UEyes, em outro recorte de teste (LIDO, SUM 2025). O nosso é o que roda neste PC, não o melhor que existe.
- Vinte e seis das 27 páginas se repetem em cada rodada. Peso parecido entre rodadas não prova que o peso é firme.

## 3.1 Confirmação em páginas que ninguém tinha visto

Os dois testes abaixo tiveram as regras publicadas no git antes de qualquer dado novo ser baixado. A ordem está nos commits `3692d16`, `85ca9aa` e `b8f6414`.

**Computador, 468 páginas web novas, modelo congelado.** MEDIDO em `prova/confirmacao-v4.json`. Todas as 468 baixaram e abriram, nenhuma foi excluída.

| Mapa | Acerto mediano (AUC) |
|---|---|
| M4 congelado | 0,738, intervalo de 95% da mediana de 0,732 a 0,744 |
| Rede C sozinha | 0,721 |
| Mapa de posição do M4 sozinho | 0,691 |
| Centro da tela | 0,623 |

- C1, o M4 vence o seu mapa de posição. Melhor em 420 de 468, ganho mediano 0,044 (de 0,038 a 0,049), p abaixo de 0,000001. Confirmada. O M4 fica na gaveta A.
- C2, o M4 vence a rede C sozinha. Melhor em 314 de 468, ganho mediano 0,013 (de 0,009 a 0,016), p abaixo de 0,000001. Confirmada, e o ganho é pequeno.

**O número que vale passa a ser 0,738, não 0,770.** Como as regras mandavam, o número das 27 páginas é trocado pelo das 468. Ele caiu 0,03. A rede sozinha e a posição também caíram perto de 0,02 nessas páginas, sem nada ter sido ajustado nelas. Então parte da queda vem de as páginas novas serem mais difíceis (59 das 468 são em pé), e não só de sair das páginas do ajuste.

**Celular, 27 telas de teste, modelo ajustado em 468 telas de treino.** MEDIDO em `prova/celular-v5.json`.

| Mapa | Acerto mediano (AUC) |
|---|---|
| Modelo de celular | 0,753 |
| Modelo de computador congelado, sem ajuste | 0,750 |
| Posição média de celular sozinha | 0,729 |
| Rede C sozinha | 0,720 |
| Centro da tela | 0,590 |

- T1, o modelo de celular vence a posição sozinha. Melhor em 20 de 27, ganho mediano 0,031, p = 0,0003. Confirmada.
- T2, vence o centro. Melhor em 26 de 27, ganho 0,166, p abaixo de 0,000001. Confirmada.

O que esse resultado não deixa dizer. O modelo de computador, sem ajuste nenhum, fez 0,750 nas mesmas telas. Essa linha era só descritiva nas regras. Olhando depois, em comparação exploratória e sem correção, o modelo de celular foi melhor em 20 das 27 telas, com ganho mediano de 0,013 e p = 0,016. É indício fraco, não prova de que o modelo próprio de celular seja melhor que o de computador. E a posição sozinha já faz 0,729, a rede acrescenta 0,03.

Limite dos dois. Mesmo laboratório e mesmo protocolo do UEyes, observação livre de 7 segundos, sem tarefa. As telas de celular são de aplicativo, mostradas em monitor. Não é celular na mão, não é site de loja em celular e não é compra.

Desvios em relação às regras, nenhum deles muda a regra de decisão.
- O script do teste de computador entrou no git 3 minutos depois de o download começar e foi editado durante o download para guardar exclusões e descrever o intervalo e o teste de sinais.
- A pausa entre pedidos ao servidor foi reduzida de 1,0 para 0,4 segundo, e um download foi retomado depois de bater no limite de tempo. Todos os 936 e 990 arquivos abriram sem erro.
- As 27 telas de teste de celular ficaram no disco perto de uma hora antes de o modelo ser ajustado. Não foram abertas nem usadas no ajuste.
- No ajuste de celular, a posição de cada tela de treino exclui a própria tela. Isso não estava escrito nas regras.
- O hash do adendo não ficou gravado no arquivo de resultado. O adendo está no commit `b8f6414`.
- Os horários dos commits são do relógio deste PC. A prova externa da ordem é só o horário do envio ao GitHub.
**Fragilidade achada por outra sessão na hipótese 1 das 27 páginas.** Ela passa no teste registrado (p = 0,015), mas o intervalo de 95% da diferença mediana vai de −0,005 a +0,045 e o teste de sinais dá p = 0,25. Fica como frágil. A hipótese 2 se sustenta nos dois critérios (intervalo de +0,008 a +0,036, sinais p = 0,0003).

## 4. Gaveta B, medidas com a suposição ao lado

`medir.py` devolve isto para cada tela, sempre em pixels de CSS, para a densidade de bordas não depender da escala da captura. O contraste estimado da letra ainda varia com a captura (5,99 e 5,47 no mesmo layout). Nenhuma linha aprova ou reprova, com uma exceção, o contraste da letra, que tem norma.

| Medida | Unidade | De onde vem | O que não diz |
|---|---|---|---|
| Contraste da letra contra o fundo do botão | razão do WCAG 2.2, em luz linear | Norma do W3C. Mínimo 4,5 para texto normal e 3 para texto grande | Atenção ou venda. Pelo pixel é estimativa, o exato sai do CSS |
| Contraste do botão contra a vizinhança | mesma razão | mesma conta | Que o olho vai lá |
| Diferença de cor do botão para a vizinhança | distância em OKLab | Ottosson 2020 | Preferência |
| Tamanho do botão | milímetros e graus, SUPOSIÇÃO | Celular a 35 cm com 160 px de CSS por polegada. Monitor a 60 cm com 96 | Facilidade de toque. Em 12 pessoas, alvo redondo de 2,4 mm errou 66% dos toques, de 4,8 mm 25% e de 7,2 mm 7% (LIDO, Bi, Li e Zhai 2013) |
| Posto do botão no mapa M4, só em computador | de 0 a 100. Percentual dos pixels com previsão menor que a do botão. 50 é a mediana dos pixels, não o centro | Gaveta A | Olhar medido nessa tela |
| Densidade de bordas | % de pixels de borda (Canny 60 e 150) | Descritor de poluição visual | Para onde o olho vai |
| Colorido | índice de Hasler e Süsstrunk | Acompanha o colorido percebido em sites com r = 0,71 (LIDO, Reinecke 2013) | Destaque do botão |

MEDIDO hoje nas 10 telas privadas. Em todas, a caixa do botão foi achada pela cor laranja, sem conferência. O certo é passar a caixa medida no navegador.

- No perfil de celular o botão laranja tem 47 px de CSS de altura e de 145 a 185 de largura. Pela suposição de tela, isso dá 7,5 mm por 23 a 29 mm. O contraste estimado da letra fica entre 5,5 e 6,2.
- Duas capturas do mesmo layout, uma simples e uma de 3 vezes, deram 8,84% e 8,82% de bordas. Antes de medir tudo em pixels de CSS davam 8,84% e 4,16%.
- No computador de 1024, o botão principal fica no posto 57 a 60 do mapa M4 em três das quatro telas. Na quarta o localizador por cor pegou outra mancha laranja e o número não vale.
- Quando estas 10 telas foram medidas, o posto em celular ainda não era calculado. Depois do teste da seção 3.1 a ferramenta passou a calcular, com o limite escrito ao lado. As telas da loja em celular não foram remedidas.

O achado do computador é o único que o modelo sustenta. Em 1024 o botão principal está pouco acima da mediana da tela no mapa. É indício para teste com gente, não prova de que ninguém olha.

## 5. Gaveta C, a matemática do cérebro no lugar certo

A base é uma nota interna de outra sessão, que trata recompensa como passo cumprido por tempo. Três acréscimos conferidos hoje.

**O erro de previsão.** Schultz, Dayan e Montague 1997 escrevem

erro(t) = recompensa(t) + desconto × valor(t+1) − valor(t)

"Recebido menos esperado" é a versão curta. Em 2020 mostrou-se em camundongos que os neurônios não carregam um número só, uns são otimistas e outros pessimistas (Dabney e colegas, Nature). Em 2022 um grupo contestou a leitura de erro de previsão e em 2025 outro respondeu. Quem estuda isso ainda discute o que o sinal calcula. Nenhuma conta nossa leva o nome dele.

**Querer não é gostar.** Dopamina acompanha o querer. O gostar depende de pontos pequenos com opioides (LIDO, Berridge e Kringelbach 2015). Chamar botão bonito de "dopamina" troca a substância e troca o fenômeno.

**O que dá para medir na loja.** Cada linha é uma conta de comportamento, com unidade e com o registro que ela exige. Todas são SUPOSIÇÃO até haver dado.

| Ideia do cérebro | Conta que dá para fazer | O que precisa existir |
|---|---|---|
| Promessa quebrada derruba o sinal | quebras = passos em que a tela prometeu e não entregou, dividido pelos passos | Registro de busca vazia, clique sem efeito, erro de quantidade |
| Taxa média de recompensa dá pressa | taxa = passos concluídos ÷ tempo | Horário de cada passo |
| Atraso desvaloriza | tempo do toque até a resposta aparecer, em milissegundos | Medido em uso real. Bom até 200 ms e ruim acima de 500 no percentil 75 (LIDO, web.dev) |
| Curiosidade | quem viu o nome da categoria abre mais a categoria? | Teste A e B com gente |
| Primeira impressão | nota de beleza depois de ver a tela por meio segundo | Avaliadores. Em sites, o que mais pesou em estudo controlado foi parecer com o que se espera daquele tipo de site e ter pouca complexidade (LIDO pelo resumo, Tuch 2012) |

## 6. Como uma mudança de design é aprovada

1. A medida que vai julgar é escrita antes, com data.
2. Quem otimiza a tela não usa a mesma medida para julgar. Otimizar em cima da régua faz a régua mentir.
3. A decisão entre duas versões é de gente. Mostra as duas, a pessoa escolhe.
4. Tamanho do teste. CALCULADO hoje com binomial exata, 5% de erro e 80% de força. Preferência de 60 contra 40 pede 210 escolhas independentes por par. De 55 contra 45 pede 820. De 70 contra 30 pede 54.
5. Venda não se prova em loja de pouco tráfego. CALCULADO com a regra de Kohavi 2009 (n = 16 × variância ÷ diferença²). Com 2% de conversão, provar ganho de 20% pede perto de 19.600 visitas por versão.
6. Com 27 páginas, só uma correlação verdadeira perto de 0,52 ou maior seria achada com 80% de chance (CALCULADO pelo verificador). Diferença pequena entre duas telas não é resultado.

## 7. O que não foi feito

- Nenhuma pessoa foi medida hoje.
- O mapa não foi testado em tarefa de compra, nem em celular na mão, nem em site de loja em celular.
- O contraste da letra saiu dos pixels. Falta ligar nas cores do CSS e nas caixas medidas no navegador.
- Os modelos de visibilidade mais novos (castleCSF 2024) e os de poluição visual de Rosenholtz não foram rodados. Ficam como candidatos, com a regra de entrada da gaveta A.
- Das 42 citações conferidas nos três documentos antigos, 6 foram confirmadas, 27 estavam em parte erradas, 5 foram derrubadas e 4 ficaram sem prova.

## 8. Arquivos

- `medir.py`, a ferramenta nova. A nota antiga fica só como registro do que foi reprovado.
- `prova_v3.py` e `prova-v3-20261221.json`, as três provas contra a versão antiga.
- `prova_v3_d.py`, `PREREGISTRO-V3.md` e `prova-v3-d-20261221.json`, o teste dos pesos aprendidos.
- `modelo-m4.json`, os três pesos e o mapa de posição, derivados do UEyes (CC BY 4.0).
- `fontes.json`, o veredito dos verificadores para cada afirmação das 7 frentes de pesquisa, com a correção e o endereço da fonte.
