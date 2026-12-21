# Dados e modelos de terceiros

Nada disto está copiado neste repositório. Só números calculados a partir deles.

## UEyes

Yue Jiang, Luis A. Leiva, Hamed Rezazadegan Tavakoli, Paul R. B. Houssel, Julia Kylmälä e Antti Oulasvirta. "UEyes: Understanding Visual Saliency across User Interface Types", CHI 2023. https://doi.org/10.1145/3544548.3581096

Depósito: https://doi.org/10.5281/zenodo.8010312, licença CC BY 4.0, lida em 21/12/2026.
Usamos, com as máscaras de 7 segundos, as 27 páginas web marcadas como teste pelos autores, as 468 páginas web marcadas como treino, e as 495 telas da categoria mobile (468 de treino e 27 de teste). Os arquivos `modelo-m4.json` e `modelo-m4-celular.json` trazem mapas de posição derivados dessas máscaras. Os resultados em `prova/` são adaptação nossa. As capturas e os mapas não são redistribuídos.

## FastSal

Feiyan Hu e Kevin McGuinness. "FastSal: a Computationally Efficient Network for Visual Saliency Prediction", ICPR 2020. Código e pesos em https://github.com/feiyanhu/FastSal, commit ffba9a319edd9195ec006e86cae72562c7929d8f, licença Apache-2.0.
A rede foi treinada em fotos, não em telas. Os pesos são baixados pelo usuário e conferidos por SHA-256.

## OKLab

Björn Ottosson, 2020. https://bottosson.github.io/posts/oklab/

## Contraste

W3C, WCAG 2.2, definição de razão de contraste e luminância relativa. https://www.w3.org/TR/WCAG22/
