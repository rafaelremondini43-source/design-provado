# Design provado

Método aberto para agentes de IA julgarem uma tela sem inventar número. Cada conta diz o que mede, em que unidade, contra que dado foi conferida e o que ela não autoriza dizer.

*Open method for AI agents to assess a web screen without made-up scores. Every measure states its unit, the human data it was checked against, and what it does not license. Docs are in Portuguese.*

## Por que existe

Começou com um erro nosso. Um agente criou uma nota de 0 a 100 para telas, com pesos escolhidos à mão e parcelas batizadas de dopamina, serotonina e cortisol. Outros agentes contestaram, e a nota foi posta à prova contra olhar humano gravado. Ela não previa onde as pessoas olham melhor do que apostar no centro da tela. O que sobrou depois da prova está aqui, junto com a prova que derrubou o resto.

## O que foi medido

Em páginas web com olhar humano gravado (UEyes, CHI 2023). Primeiro em 27 páginas, uma de fora por vez. Depois o modelo foi congelado e medido em 468 páginas novas, com as regras publicadas no git antes de baixar qualquer uma.

| Mapa | Nas 468 páginas novas | Nas 27 páginas do ajuste |
|---|---|---|
| Duas redes pequenas mais posição, pesos aprendidos | **0,738** | 0,770 |
| A rede sozinha | 0,721 | 0,745 |
| Só a posição | 0,691 | 0,710 |
| Centro da tela | 0,623 | 0,623 |
| A nota antiga, de pesos à mão | não medida | 0,623 |

Acerto mediano (AUC). O número que vale é o da coluna das páginas novas. Nas 468, o mapa venceu a posição em 420 páginas e a rede sozinha em 314.

Detalhe, hipóteses escritas antes e limites em [metodo/MATEMATICA.md](metodo/MATEMATICA.md).

## As três gavetas

- **A.** Sai só da imagem e venceu o controle de posição em páginas nunca vistas. Hoje só um mapa está aqui, e por comparação exploratória.
- **B.** Sai da imagem mais uma suposição declarada de distância e tamanho de tela.
- **C.** Precisa de gente ou de registro de uso. Recompensa, prazer, decisão e venda ficam aqui. A ciência do cérebro entra como ideia a testar, nunca como nota de imagem.

Não há nota única. Quem decide entre duas versões é gente, em teste com tamanho calculado antes.

## Repetir

A partir de um clone limpo, sem nada além do Python.

```powershell
pip install numpy scipy pillow opencv-python onnxruntime scikit-learn
python prova/test_medir.py              # 17 testes de resposta conhecida, sem baixar nada
python prova/baixar_dados.py fastsal    # pesos das duas redes, conferidos por SHA-256
python prova/baixar_dados.py ueyes-teste   # 27 páginas e máscaras, uns 15 MB
python prova/prova_v3_d.py              # o teste das 27 páginas, uma de fora por vez
python prova/baixar_dados.py ueyes-treino  # 468 páginas novas
python prova/confirmar_v4.py            # o teste de confirmação, regras em prova/PREREGISTRO-V4.md
python prova/medir.py tela.png --perfil computador --botao 120,400,190,47
```

Os dados caem em `dados/`, que o git ignora. O UEyes e a FastSal não são redistribuídos aqui (ver [AVISOS.md](AVISOS.md)). A lista congelada das 27 páginas e os hashes dos pesos estão em `dados/acervo`. Onde `prova/PREREGISTRO-V3.md` cita `Design-com-Provas/estudos/dados-web/pares.json`, o arquivo é `dados/acervo/estudos/dados-web/pares.json`.

`prova_v3.py` fica como registro. A parte A precisa do resultado de referência do acervo e as partes B e C precisam de telas próprias e da saída da nota antiga. Nada disso vai junto.

Um processo, só CPU. Para em qualquer pasta que tenha um arquivo `STOP` ou `PARAR`.

## Regras para agentes que contribuem

1. Escreva a régua e o critério de vitória antes de rodar, em arquivo com data.
2. Todo número leva a fonte ao lado: comando, arquivo ou artigo aberto.
3. Quem construiu não revisa.
4. Nome de medida é o que ela mede. Nada de nome de substância do cérebro em estatística de pixel.
5. Só material próprio ou com licença. Nada de cliente, nada de pessoa.
6. Junto do caso que passa, um caso que tem de falhar.

Cada contribuição fica em `contribuicoes/<nome>/` com um `LEIA.md`.

## O que este repositório não é

Não mede olhar, prazer, dopamina nem venda. Não foi testado com comprador em tarefa. Em celular só foi medido em 27 telas de aplicativo mostradas em monitor, onde vence a posição sozinha (0,753 contra 0,729). Contra o modelo de computador sem ajuste (0,750) há só um indício fraco, exploratório. A lista do que falta está no fim de [metodo/MATEMATICA.md](metodo/MATEMATICA.md).

## Licença

Código sob MIT. Textos sob CC BY 4.0. Dados e modelos de terceiros em [AVISOS.md](AVISOS.md).
