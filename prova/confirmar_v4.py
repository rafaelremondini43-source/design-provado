#!/usr/bin/env python3
"""
Teste de confirmacao do M4 congelado em paginas novas. Regras em PREREGISTRO-V4.md.
Uma pagina por vez na memoria. Um processo, CPU. Nao reajusta nada.

  python prova/baixar_dados.py fastsal
  python prova/baixar_dados.py ueyes-treino
  python prova/confirmar_v4.py
"""
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("UEYES", str(HERE.parent / "dados" / "ueyes-treino"))
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from scipy.stats import binomtest, wilcoxon  # noqa: E402

import prova_v3_d as D  # noqa: E402

SHA_ESPERADO = "c9f9650a3e498e58623c7b6836e2333a3604b258a39a362e9a26abb4c244d3d6"


def main():
    bruto = (HERE / "modelo-m4.json").read_bytes()
    sha = hashlib.sha256(bruto).hexdigest()
    if sha != SHA_ESPERADO:
        raise SystemExit("modelo-m4.json nao e o arquivo congelado no pre-registro")
    mod = json.loads(bruto)
    redes = D.sessoes()
    base = Path(os.environ["UEYES"])
    nomes = sorted(p.name for p in (base / "images").glob("*.png") if (base / "fixmaps_7s" / p.name).exists())
    saida = HERE / "confirmacao-v4.json"
    antes = json.loads(saida.read_text(encoding="utf-8")) if saida.exists() else {}
    feito = antes.get("paginas", [])
    excl = antes.get("excluidas", [])  # retomada nao perde o que ja foi excluido
    vistos = {l["pagina"] for l in feito} | {e["pagina"] for e in excl}
    for t, nome in enumerate(nomes, 1):
        if nome in vistos:
            continue
        D.parar()
        im = Image.open(base / "images" / nome).convert("RGB")
        size = (256, max(1, round(256 * im.height / im.width)))
        with Image.open(base / "fixmaps_7s" / nome) as mk:
            alvo = cv2.resize((np.asarray(mk.convert("L")) > 0).astype(np.uint8), size, interpolation=cv2.INTER_NEAREST).astype(bool)
        if alvo.all() or not alvo.any():
            excl.append({"pagina": nome, "motivo": "mascara vazia ou cheia"})
            continue
        f = {k: D.fastsal(im, s, size) for k, s in redes.items()}
        pos = cv2.resize(np.asarray(mod["posicao_64x40"], np.float32), size, interpolation=cv2.INTER_LINEAR)
        cols = {"fastsal_a": f["fastsal_a"], "fastsal_c": f["fastsal_c"], "posicao": pos}
        m4 = sum(c * D.padroniza(cols[k]) for k, c in zip(mod["colunas"], mod["coef"]))
        H, W = alvo.shape
        yy, xx = np.mgrid[0:H, 0:W]
        centro = np.exp(-0.5 * (((xx + .5 - W / 2) / (.25 * W)) ** 2 + ((yy + .5 - H / 2) / (.25 * H)) ** 2))
        feito.append({"pagina": nome, "retrato": bool(im.height > im.width), "m4": D.auc(m4, alvo), "posicao": D.auc(pos, alvo),
                      "rede_c": D.auc(f["fastsal_c"], alvo), "centro": D.auc(centro, alvo)})
        if t % 25 == 0:
            saida.write_text(json.dumps({"paginas": feito, "excluidas": excl}, indent=1), encoding="utf-8")
            print(t, len(nomes), flush=True)
    n = len(feito)
    med = lambda k: float(np.median([l[k] for l in feito]))
    testes = []
    for h, a, b in (("C1", "m4", "posicao"), ("C2", "m4", "rede_c")):
        d = np.array([l[a] - l[b] for l in feito])
        rb = np.random.default_rng(20261221)
        bd = [float(np.median(rb.choice(d, n))) for _ in range(4000)]
        testes.append({"hipotese": h, "a": a, "b": b, "dif_mediana": float(np.median(d)), "a_melhor_em": int((d > 0).sum()), "n": n, "p": float(wilcoxon(d).pvalue),
                       "descritivo_ic95_da_dif_mediana": [float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))],
                       "descritivo_p_teste_de_sinais": float(binomtest(int((d > 0).sum()), int((d != 0).sum()), 0.5).pvalue)})
    ordem = sorted(range(2), key=lambda i: testes[i]["p"])
    maior = 0.0
    for pos_, i in enumerate(ordem):
        maior = max(maior, min(1.0, testes[i]["p"] * (2 - pos_)))
        testes[i]["p_holm"] = maior
        testes[i]["vence"] = bool(maior < 0.05 and testes[i]["dif_mediana"] > 0)
    rng = np.random.default_rng(20261221)
    v = np.array([l["m4"] for l in feito])
    boot = [float(np.median(rng.choice(v, n))) for _ in range(4000)]
    out = {"regras": "PREREGISTRO-V4.md", "sha256_das_regras": hashlib.sha256((HERE / "PREREGISTRO-V4.md").read_bytes()).hexdigest(),
           "sha256_do_modelo": sha, "n_paginas": n, "excluidas": excl, "paginas_em_retrato": int(sum(l["retrato"] for l in feito)),
           "auc_mediana": {k: med(k) for k in ("m4", "posicao", "rede_c", "centro")},
           "m4_ic95_da_mediana_por_reamostragem": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
           "testes": testes, "paginas": feito}
    saida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: round(x, 4) for k, x in out["auc_mediana"].items()}, "n =", n, "IC95 M4", [round(x, 4) for x in out["m4_ic95_da_mediana_por_reamostragem"]])
    for t in testes:
        print(t)


if __name__ == "__main__":
    main()
