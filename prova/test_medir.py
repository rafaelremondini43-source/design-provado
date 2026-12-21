#!/usr/bin/env python3
"""
Testes de resposta conhecida da ferramenta de medidas. Rodar: python prova/test_medir.py
Cada medida tem um caso com resposta certa calculada a mao e um caso que tem de reprovar.
Nao usa dados de terceiros nem os pesos das redes.
"""
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import medir as M  # noqa: E402
import prova_v3_d as D  # noqa: E402

FALHAS = []


def confere(nome, cond, detalhe=""):
    print(("ok   " if cond else "FALHA"), nome, detalhe)
    if not cond:
        FALHAS.append(nome)


def lum(rgb):
    lin = D.linear(np.array(rgb, float))
    return float(0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2])


def tela(fundo, botao, letra, escala=1):
    """Tela 400x300 com um botao 200x48 e, dentro dele, um bloco chapado de 'letra' de 80x20."""
    a = np.zeros((300, 400, 3), np.uint8); a[:] = fundo
    a[120:168, 100:300] = botao
    a[134:154, 160:240] = letra
    im = Image.fromarray(a)
    return im.resize((400 * escala, 300 * escala), Image.NEAREST) if escala > 1 else im


# 1. Luz linear e razao do WCAG, valores da propria norma
confere("linear(0)=0 e linear(255)=1", abs(D.linear(np.array([0.0]))[0]) < 1e-12 and abs(D.linear(np.array([255.0]))[0] - 1) < 1e-12)
confere("branco sobre preto = 21", abs(M.wcag(lum((255, 255, 255)), lum((0, 0, 0))) - 21) < 1e-9)
r767 = M.wcag(lum((255, 255, 255)), lum((0x76, 0x76, 0x76)))
r777 = M.wcag(lum((255, 255, 255)), lum((0x77, 0x77, 0x77)))
confere("#767676 no branco passa em 4,5", 4.5 <= r767 < 4.6, f"{r767:.3f}")
confere("#777777 no branco TEM de reprovar em 4,5", r777 < 4.5, f"{r777:.3f}")

# 2. Tamanho: 96 px de CSS em monitor de 96 px por polegada e 1 polegada
confere("96 px = 25,4 mm no perfil computador", abs(M.mm_de(96, "computador") - 25.4) < 1e-9)
esperado = math.degrees(2 * math.atan(12.7 / 600))
confere("25,4 mm a 60 cm = 2,425 graus", abs(M.graus_de(96, "computador") - esperado) < 1e-9, f"{esperado:.3f}")
confere("o mesmo botao e maior em mm no computador que no celular (suposicao declarada)", M.mm_de(47, "computador") > M.mm_de(47, "celular"))

# 3. Medida completa numa tela sintetica com resposta exata
FUNDO, BOTAO, LETRA = (8, 14, 30), (234, 88, 12), (20, 10, 5)
exato_letra = M.wcag(lum(BOTAO), lum(LETRA))
exato_viz = M.wcag(lum(BOTAO), lum(FUNDO))
with tempfile.TemporaryDirectory() as td:
    p1 = Path(td) / "t1.png"; tela(FUNDO, BOTAO, LETRA).save(p1)
    p3 = Path(td) / "t3.png"; tela(FUNDO, BOTAO, LETRA, 3).save(p3)
    pc = Path(td) / "cinza.png"; tela((40, 40, 40), (70, 70, 70), (90, 90, 90)).save(pc)
    a = M.medir(p1, "celular", 1.0, (100, 120, 200, 48))
    b = M.medir(p3, "celular", 3.0, (100, 120, 200, 48))
    c = M.medir(pc, "celular", 1.0, (100, 120, 200, 48))
    sem = M.medir(pc, "celular", 1.0, None)
ba, bb = a["botao"], b["botao"]
confere("contraste da letra bate com a conta exata (2%)", abs(ba["contraste_letra_x_fundo_wcag_estimado"] / exato_letra - 1) < 0.02, f"{ba['contraste_letra_x_fundo_wcag_estimado']} x {exato_letra:.2f}")
confere("contraste do botao com a vizinhanca bate (2%)", abs(ba["contraste_botao_x_vizinhanca_wcag"] / exato_viz - 1) < 0.02, f"{ba['contraste_botao_x_vizinhanca_wcag']} x {exato_viz:.2f}")
confere("tamanho em px de CSS igual ao informado", ba["tamanho_css_px"] == [200.0, 48.0])
confere("captura de 3 vezes da o mesmo tamanho", bb["tamanho_css_px"] == ba["tamanho_css_px"] and b["pixels_css"] == a["pixels_css"])
confere("captura de 3 vezes da a mesma densidade de bordas (0,3 ponto)", abs(b["tela"]["densidade_de_bordas_canny_pct"] - a["tela"]["densidade_de_bordas_canny_pct"]) < 0.3,
        f"{a['tela']['densidade_de_bordas_canny_pct']} x {b['tela']['densidade_de_bordas_canny_pct']}")
confere("captura de 3 vezes da o mesmo contraste de letra (3%)", abs(bb["contraste_letra_x_fundo_wcag_estimado"] / ba["contraste_letra_x_fundo_wcag_estimado"] - 1) < 0.03)
confere("letra cinza sobre cinza TEM de ficar abaixo de 4,5", c["botao"]["contraste_letra_x_fundo_wcag_estimado"] < 4.5, str(c["botao"]["contraste_letra_x_fundo_wcag_estimado"]))
confere("tela sem laranja e sem caixa informada NAO inventa botao", sem["botao"] is None)
mp = a.get("mapa_previsto") or {}
confere("posto em celular vem com o limite escrito, ou vazio com o motivo", ("aplicativo" in mp.get("limite", "").lower()) if mp.get("posto_do_botao_m4_pct") is not None else bool(mp.get("motivo")))
confere("milimetros saem marcados como suposicao", "tamanho_mm_SUPOSTO" in ba and "SUPOSTA" in "".join(a.keys()))

print(f"\n{'TUDO CERTO' if not FALHAS else 'FALHOU: ' + ', '.join(FALHAS)}")
sys.exit(1 if FALHAS else 0)
