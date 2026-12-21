#!/usr/bin/env python3
"""
Parte D. Pesos aprendidos com fixacoes humanas e testados em pagina nunca vista (regras em PREREGISTRO-V3.md).
Um processo, CPU, sem rede. Le as 27 paginas UEyes ja baixadas e os pesos FastSal ja conferidos pelo acervo.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import cv2  # noqa: E402
import numpy as np  # noqa: E402
import onnxruntime as ort  # noqa: E402
from PIL import Image  # noqa: E402
from scipy.ndimage import gaussian_filter  # noqa: E402
from scipy.special import expit  # noqa: E402
from scipy.stats import rankdata, wilcoxon  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402

cv2.setNumThreads(1)
HERE = Path(__file__).resolve().parent
PROVAS = Path(os.environ.get("PROVAS", HERE.parent / "dados" / "acervo"))
EXT = Path(os.environ.get("UEYES", HERE.parent / "dados" / "ueyes"))
PESOS = Path(os.environ.get("FASTSAL", HERE.parent / "dados" / "fastsal"))
MAO = ["contraste_fino", "contraste_largo", "cor_oklab", "bordas_canny", "traco_fino"]
REDE = ["fastsal_a", "fastsal_c"]


def parar():
    for d in (HERE, PROVAS, EXT):
        if (d / "STOP").exists() or (d / "PARAR").exists():
            raise SystemExit("Parado por arquivo STOP/PARAR")


def linear(srgb255):
    c = srgb255 / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def oklab(lin):
    """Bjorn Ottosson, 2020. Entrada em sRGB linear."""
    r, g, b = lin[..., 0], lin[..., 1], lin[..., 2]
    l = np.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = np.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = np.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return np.stack([0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
                     1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
                     0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s], -1)


def rms_local(y, sigma):
    """Contraste RMS local em luz linear: desvio local dividido pela media local."""
    mu = gaussian_filter(y, sigma)
    var = np.maximum(gaussian_filter(y * y, sigma) - mu * mu, 0)
    return np.sqrt(var) / (mu + 0.01)


def mapas_de_imagem(im, size):
    rgb = np.asarray(im, np.float64)
    lin = linear(rgb)
    y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    lab = oklab(lin)
    esc = im.width / 256.0
    red = lambda a: cv2.resize(a.astype(np.float32), size, interpolation=cv2.INTER_AREA)
    cor = np.sqrt(sum((lab[..., k] - gaussian_filter(lab[..., k], 6 * esc)) ** 2 for k in range(3)))
    cinza = np.asarray(im.convert("L"))
    canny = cv2.Canny(cinza, 60, 150).astype(np.float32) / 255.0
    lap = np.abs(cv2.Laplacian(cinza.astype(np.float32), cv2.CV_32F, ksize=3))
    return {
        "contraste_fino": red(rms_local(y, 2 * esc)),
        "contraste_largo": red(rms_local(y, 6 * esc)),
        "cor_oklab": red(cor),
        "bordas_canny": gaussian_filter(red(canny), 3),
        "traco_fino": gaussian_filter(red(lap), 3),
    }


def fastsal(im, sess, size):
    W, H = 256, 192
    pix = np.asarray(im.resize((W, H), Image.Resampling.LANCZOS), np.float32) / 255
    data = ((pix - np.float32([.485, .456, .406])) / np.float32([.229, .224, .225])).transpose(2, 0, 1)[None]
    z = sess.run(None, {sess.get_inputs()[0].name: data})[0].squeeze()
    return cv2.resize(expit(z).astype(np.float32), size, interpolation=cv2.INTER_LINEAR)


def padroniza(a):
    a = np.asarray(a, np.float64)
    s = a.std()
    return (a - a.mean()) / (s if s > 0 else 1.0)


def auc(pred, mask):
    a, b = np.asarray(pred, np.float64).ravel(), np.asarray(mask, bool).ravel()
    n = int(b.sum()); m = b.size - n
    return float((rankdata(a)[b].sum() - n * (n + 1) / 2) / (n * m))


def zmed(pred, mask):
    return float(padroniza(pred)[np.asarray(mask, bool)].mean())


def sessoes():
    meta = json.loads((PROVAS / "metodos/modelos.json").read_text(encoding="utf-8-sig"))
    out = {}
    for nome, m in meta.items():
        p = PESOS / nome
        if hashlib.sha256(p.read_bytes()).hexdigest() != m["sha256"]:
            raise SystemExit(f"Peso diferente do registrado: {p}")
        o = ort.SessionOptions(); o.intra_op_num_threads = o.inter_op_num_threads = 1; o.log_severity_level = 3
        out["fastsal_" + p.stem[-1].lower()] = ort.InferenceSession(str(p), o, providers=["CPUExecutionProvider"])
    return out


def carregar():
    pares = json.loads((PROVAS / "estudos/dados-web/pares.json").read_text(encoding="utf-8-sig"))
    redes = sessoes()
    pag = []
    R = (64, 40)  # grade relativa para a posicao media
    for row in pares:
        parar()
        nome = row["arquivo"]
        im = Image.open(EXT / "images" / nome).convert("RGB")
        size = (256, max(1, round(256 * im.height / im.width)))
        with Image.open(EXT / "fixmaps_7s" / nome) as mk:
            full = (np.asarray(mk.convert("L")) > 0).astype(np.uint8)
        alvo = cv2.resize(full, size, interpolation=cv2.INTER_NEAREST).astype(bool)
        im2 = im if im.width <= 768 else im.resize((768, round(768 * im.height / im.width)), Image.Resampling.LANCZOS)
        f = mapas_de_imagem(im2, size)
        for k, s in redes.items():
            f[k] = fastsal(im, s, size)
        H, W = alvo.shape
        yy, xx = np.mgrid[0:H, 0:W]
        centro = np.exp(-0.5 * (((xx + .5 - W / 2) / (.25 * W)) ** 2 + ((yy + .5 - H / 2) / (.25 * H)) ** 2))
        pag.append({"nome": nome, "size": size, "alvo": alvo, "f": f, "centro": centro,
                    "rel": cv2.resize(full.astype(np.float32), R, interpolation=cv2.INTER_AREA)})
    return pag


def posicao(pag, fora, size):
    m = np.mean([p["rel"] for i, p in enumerate(pag) if i not in fora], axis=0)
    return cv2.resize(gaussian_filter(m, 1.0), size, interpolation=cv2.INTER_LINEAR)


def X_de(p, pos, cols):
    return np.stack([padroniza(pos if c == "posicao" else p["f"][c]).ravel() for c in cols], 1)


def main():
    pag = carregar()
    n = len(pag)
    conjuntos = {"M3_mao_mais_posicao": MAO + ["posicao"], "M4_rede_mais_posicao": REDE + ["posicao"], "M5_tudo": MAO + REDE + ["posicao"], "X1_redes_sem_posicao": REDE}
    linhas = [dict(tela=p["nome"]) for p in pag]
    coef = {k: [] for k in conjuntos}
    rng = np.random.default_rng(20261221)
    for t in range(n):
        parar()
        p = pag[t]
        pos_t = posicao(pag, {t}, p["size"])
        base = {"M0_centro": p["centro"], "M1_posicao": pos_t, "M2_fastsal_c": p["f"]["fastsal_c"], "ref_fastsal_a": p["f"]["fastsal_a"]}
        for k in MAO:
            base["so_" + k] = p["f"][k]
        for nome_m, cols in conjuntos.items():
            Xs, ys = [], []
            for i in range(n):
                if i == t:
                    continue
                q = pag[i]
                Xi = X_de(q, posicao(pag, {t, i}, q["size"]), cols)
                yi = q["alvo"].ravel()
                idx = rng.choice(yi.size, min(6000, yi.size), replace=False)
                Xs.append(Xi[idx]); ys.append(yi[idx])
            clf = LogisticRegression(C=1.0, max_iter=400).fit(np.concatenate(Xs), np.concatenate(ys))
            coef[nome_m].append(clf.coef_[0].tolist())
            base[nome_m] = clf.decision_function(X_de(p, pos_t, cols)).reshape(p["alvo"].shape)
        for k, m in base.items():
            linhas[t][k] = {"auc": auc(m, p["alvo"]), "z": zmed(m, p["alvo"])}
        print(t + 1, n, p["nome"], {k: round(v["auc"], 3) for k, v in linhas[t].items() if k.startswith("M")}, flush=True)

    chaves = [k for k in linhas[0] if k != "tela"]
    resumo = {k: {"auc_mediana": float(np.median([l[k]["auc"] for l in linhas])),
                  "auc_min": float(min(l[k]["auc"] for l in linhas)), "auc_max": float(max(l[k]["auc"] for l in linhas)),
                  "z_mediana": float(np.median([l[k]["z"] for l in linhas]))} for k in chaves}
    testes = []
    for h, a, b in (("H1", "M3_mao_mais_posicao", "M1_posicao"), ("H2", "M4_rede_mais_posicao", "M2_fastsal_c"), ("H3", "M5_tudo", "M4_rede_mais_posicao")):
        d = np.array([l[a]["auc"] - l[b]["auc"] for l in linhas])
        testes.append({"hipotese": h, "a": a, "b": b, "dif_mediana": float(np.median(d)), "a_melhor_em": int((d > 0).sum()), "n": n, "p": float(wilcoxon(d).pvalue)})
    explor = []
    for rot, a, b in (("posicao ajuda as duas redes", "M4_rede_mais_posicao", "X1_redes_sem_posicao"), ("M4 vence so a posicao", "M4_rede_mais_posicao", "M1_posicao"),
                      ("duas redes vencem a rede C", "X1_redes_sem_posicao", "M2_fastsal_c"), ("rede C vence so a posicao", "M2_fastsal_c", "M1_posicao")):
        d = np.array([l[a]["auc"] - l[b]["auc"] for l in linhas])
        explor.append({"pergunta": rot, "a": a, "b": b, "dif_mediana": float(np.median(d)), "a_melhor_em": int((d > 0).sum()), "n": n, "p_sem_correcao": float(wilcoxon(d).pvalue)})
    ordem = sorted(range(3), key=lambda i: testes[i]["p"])
    maior = 0.0
    for pos_, i in enumerate(ordem):
        maior = max(maior, min(1.0, testes[i]["p"] * (3 - pos_)))
        testes[i]["p_holm"] = maior
        testes[i]["vence"] = bool(maior < 0.05 and testes[i]["dif_mediana"] > 0)
    pesos = {k: {c: {"media": float(np.mean([v[j] for v in vs])), "dp": float(np.std([v[j] for v in vs], ddof=1)),
                     "sinal_igual_em": int(sum(np.sign(v[j]) == np.sign(np.mean([w[j] for w in vs])) for v in vs))}
                 for j, c in enumerate(conjuntos[k])} for k, vs in coef.items()}
    out = {"regras": "PREREGISTRO-V3.md", "n_paginas": n, "resumo": resumo, "testes": testes, "exploratorio_decidido_depois_de_ver_o_resultado": explor, "sha256_das_regras": hashlib.sha256((HERE / "PREREGISTRO-V3.md").read_bytes()).hexdigest(), "pesos_aprendidos": pesos, "telas": linhas}
    (HERE / "prova-v3-d-20261221.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nRESUMO (AUC mediana | min | max | z mediano)")
    for k, v in sorted(resumo.items(), key=lambda kv: -kv[1]["auc_mediana"]):
        print(f"  {k:24s} {v['auc_mediana']:.3f} | {v['auc_min']:.3f} | {v['auc_max']:.3f} | {v['z_mediana']:+.2f}")
    for t in testes + explor:
        print(" ", t)
    for k, v in pesos.items():
        print(" ", k, {c: (round(x["media"], 2), round(x["dp"], 2), x["sinal_igual_em"]) for c, x in v.items()})


if __name__ == "__main__":
    main()
