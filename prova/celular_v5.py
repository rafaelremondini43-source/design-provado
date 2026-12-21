#!/usr/bin/env python3
"""
Teste em telas de celular. Regras em PREREGISTRO-V5-CELULAR.md.
Ajusta so nas telas de treino, grava o modelo com hash e so entao mede nas 27 de teste.
Uma tela por vez na memoria. Um processo, CPU.

  python prova/baixar_dados.py ueyes-mobile-treino
  python prova/baixar_dados.py ueyes-mobile-teste
  python prova/celular_v5.py
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from scipy.ndimage import gaussian_filter  # noqa: E402
from scipy.special import expit  # noqa: E402
from scipy.stats import wilcoxon  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402

import prova_v3_d as D  # noqa: E402

DADOS = HERE.parent / "dados"
TREINO, TESTE = DADOS / "ueyes-treino-mobile", DADOS / "ueyes-mobile"
REL = (40, 64)  # largura, altura da grade relativa de posicao
COLS = ["fastsal_a", "fastsal_c", "posicao"]
MODELO = HERE / "modelo-m4-celular.json"


def rede_prop(im, sess, size):
    """FastSal com a imagem encaixada sem deformar em 256x192; a saida volta para a area da imagem."""
    W, H = 256, 192
    f = min(W / im.width, H / im.height)
    w, h = max(1, round(im.width * f)), max(1, round(im.height * f))
    x, y = (W - w) // 2, (H - h) // 2
    data = np.zeros((1, 3, H, W), np.float32)
    pix = np.asarray(im.resize((w, h), Image.Resampling.LANCZOS), np.float32) / 255
    data[0, :, y:y + h, x:x + w] = ((pix - np.float32([.485, .456, .406])) / np.float32([.229, .224, .225])).transpose(2, 0, 1)
    z = sess.run(None, {sess.get_inputs()[0].name: data})[0].squeeze()
    return cv2.resize(expit(z[y:y + h, x:x + w]).astype(np.float32), size, interpolation=cv2.INTER_LINEAR)


def ler(base, nome, redes):
    im = Image.open(base / "images" / nome).convert("RGB")
    size = (256, max(1, round(256 * im.height / im.width)))
    with Image.open(base / "fixmaps_7s" / nome) as mk:
        full = (np.asarray(mk.convert("L")) > 127).astype(np.uint8)  # mascara pode vir em JPEG: corte no meio, ver adendo
    alvo = cv2.resize(full, size, interpolation=cv2.INTER_NEAREST).astype(bool)
    rel = cv2.resize(full.astype(np.float32), REL, interpolation=cv2.INTER_AREA)
    f = {k: rede_prop(im, s, size) for k, s in redes.items()}
    return im, size, alvo, rel, f


def nomes_de(base):
    return sorted(p.name for p in (base / "images").iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg") and (base / "fixmaps_7s" / p.name).exists())


def mapa_pos(rel_medio, size):
    return cv2.resize(gaussian_filter(rel_medio, 1.0), size, interpolation=cv2.INTER_LINEAR)


def treinar(redes):
    rng = np.random.default_rng(20261221)
    guard, rels = [], []
    nomes = nomes_de(TREINO)
    for t, nome in enumerate(nomes, 1):
        D.parar()
        _, size, alvo, rel, f = ler(TREINO, nome, redes)
        if alvo.all() or not alvo.any():
            continue
        idx = rng.choice(alvo.size, min(2000, alvo.size), replace=False)
        guard.append((size, idx, D.padroniza(f["fastsal_a"]).ravel()[idx], D.padroniza(f["fastsal_c"]).ravel()[idx], alvo.ravel()[idx]))
        rels.append(rel)
        if t % 50 == 0:
            print("treino", t, len(nomes), flush=True)
    soma = np.sum(rels, axis=0); n = len(rels)
    Xs, ys = [], []
    for (size, idx, a, c, y), rel in zip(guard, rels):
        pos = D.padroniza(mapa_pos((soma - rel) / (n - 1), size)).ravel()[idx]  # posicao sem a propria tela
        Xs.append(np.stack([a, c, pos], 1)); ys.append(y)
    clf = LogisticRegression(C=1.0, max_iter=400).fit(np.concatenate(Xs), np.concatenate(ys))
    mod = {"colunas": COLS, "coef": clf.coef_[0].tolist(), "intercepto": float(clf.intercept_[0]),
           "posicao_40x64": np.round(soma / n, 5).tolist(), "entrada_da_rede": "proporcional", "n_telas_de_treino": n,
           "credito": "Derivado do UEyes, categoria mobile, particao Train (Jiang et al., CHI 2023, doi 10.5281/zenodo.8010312, CC BY 4.0). Adaptacao nossa."}
    MODELO.write_text(json.dumps(mod), encoding="utf-8")
    return mod


def main():
    redes = D.sessoes()
    saida = HERE / "celular-v5.json"
    if MODELO.exists():
        mod = json.loads(MODELO.read_text(encoding="utf-8"))
        print("modelo de celular ja ajustado, nao reajusto")
    else:
        mod = treinar(redes)
    sha = hashlib.sha256(MODELO.read_bytes()).hexdigest()
    web = json.loads((HERE / "modelo-m4.json").read_text(encoding="utf-8"))
    linhas = []
    for nome in nomes_de(TESTE):
        D.parar()
        im, size, alvo, _, f = ler(TESTE, nome, redes)
        if alvo.all() or not alvo.any():
            continue
        pos = mapa_pos(np.asarray(mod["posicao_40x64"], np.float32), size)
        cols = {"fastsal_a": f["fastsal_a"], "fastsal_c": f["fastsal_c"], "posicao": pos}
        m = sum(c * D.padroniza(cols[k]) for k, c in zip(mod["colunas"], mod["coef"]))
        H, W = alvo.shape
        yy, xx = np.mgrid[0:H, 0:W]
        centro = np.exp(-0.5 * (((xx + .5 - W / 2) / (.25 * W)) ** 2 + ((yy + .5 - H / 2) / (.25 * H)) ** 2))
        pw = cv2.resize(np.asarray(web["posicao_64x40"], np.float32), size, interpolation=cv2.INTER_LINEAR)
        cw = {"fastsal_a": D.fastsal(im, redes["fastsal_a"], size), "fastsal_c": D.fastsal(im, redes["fastsal_c"], size), "posicao": pw}
        mweb = sum(c * D.padroniza(cw[k]) for k, c in zip(web["colunas"], web["coef"]))
        linhas.append({"tela": nome, "modelo_celular": D.auc(m, alvo), "posicao": D.auc(pos, alvo), "centro": D.auc(centro, alvo),
                       "rede_c": D.auc(f["fastsal_c"], alvo), "modelo_de_computador_congelado": D.auc(mweb, alvo)})
    n = len(linhas)
    testes = []
    for h, a, b in (("T1", "modelo_celular", "posicao"), ("T2", "modelo_celular", "centro")):
        d = np.array([l[a] - l[b] for l in linhas])
        testes.append({"hipotese": h, "a": a, "b": b, "dif_mediana": float(np.median(d)), "a_melhor_em": int((d > 0).sum()), "n": n, "p": float(wilcoxon(d).pvalue)})
    ordem = sorted(range(2), key=lambda i: testes[i]["p"])
    maior = 0.0
    for pos_, i in enumerate(ordem):
        maior = max(maior, min(1.0, testes[i]["p"] * (2 - pos_)))
        testes[i]["p_holm"] = maior
        testes[i]["vence"] = bool(maior < 0.05 and testes[i]["dif_mediana"] > 0)
    out = {"regras": "PREREGISTRO-V5-CELULAR.md", "sha256_das_regras": hashlib.sha256((HERE / "PREREGISTRO-V5-CELULAR.md").read_bytes()).hexdigest(),
           "sha256_do_modelo_de_celular": sha, "pesos": dict(zip(mod["colunas"], mod["coef"])), "n_treino": mod["n_telas_de_treino"], "n_teste": n,
           "auc_mediana": {k: float(np.median([l[k] for l in linhas])) for k in linhas[0] if k != "tela"}, "testes": testes, "telas": linhas}
    saida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: round(v, 4) for k, v in out["auc_mediana"].items()}, "treino", out["n_treino"], "teste", n)
    print({k: round(v, 3) for k, v in out["pesos"].items()})
    for t in testes:
        print(t)


if __name__ == "__main__":
    main()
