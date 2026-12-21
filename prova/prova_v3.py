#!/usr/bin/env python3
"""
Prova do auditor v2.2 contra dados (21/12/2026). Somente leitura das fontes, um processo, CPU.

A. O mapa de contraste do auditor ordena as regioes olhadas nas 27 paginas UEyes?
   Mesmo protocolo de Design-com-Provas/metodos/como-medir.md (grade de largura 256, AUC por postos,
   diferenca pareada contra o controle de centro).
B. O ranking de 10 telas privadas de uma loja muda quando os pesos escolhidos a mao mudam um pouco?
C. A nota muda mais por ruido de captura do que entre telas?

Nada aqui mede olhar, dopamina ou conversao. A e uma comparacao com mascaras de fixacao de outro estudo.
"""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.stats import kendalltau, rankdata, wilcoxon

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nfx7_auditor as A  # noqa: E402

import os
PROVAS = Path(os.environ.get("PROVAS", HERE.parent / "dados" / "acervo"))
EXT = Path(os.environ.get("UEYES", HERE.parent / "dados" / "ueyes"))
RNG = np.random.default_rng(20261221)


def parar():
    for d in (HERE, PROVAS, EXT):
        if (d / "STOP").exists() or (d / "PARAR").exists():
            raise SystemExit("Parado por arquivo STOP/PARAR")


def auc(pred, mask):
    a = np.asarray(pred, np.float64).ravel()
    b = np.asarray(mask, bool).ravel()
    n = int(b.sum())
    m = b.size - n
    r = rankdata(a, method="average")
    return float((r[b].sum() - n * (n + 1) / 2) / (n * m))


def resize(arr, size, nearest=False):
    im = Image.fromarray(np.asarray(arr, np.float32), mode="F")
    return np.asarray(im.resize(size, Image.NEAREST if nearest else Image.BILINEAR), np.float32)


def componentes(rgb, lum):
    """Mesmas tres parcelas de compute_local_salience, separadas para ablacao."""
    r, g, b = rgb[:, :, 0] / 255.0, rgb[:, :, 1] / 255.0, rgb[:, :, 2] / 255.0
    h, w = lum.shape
    sw, sh = max(8, w // 14), max(8, h // 14)
    bg = np.asarray(Image.fromarray((lum * 255).astype(np.uint8)).resize((sw, sh), Image.BILINEAR).resize((w, h), Image.BILINEAR), np.float32) / 255.0
    lum_c = np.abs(lum - bg)
    chroma = np.maximum(np.abs(r - g), np.abs(b - 0.5 * (r + g)))
    edges = A.sobel_magnitude(lum)
    n = lambda x: np.clip(x / (np.percentile(x, 99) + 1e-6), 0, 1)
    return n(lum_c), n(chroma), n(edges)


def parte_a():
    pares = json.loads((PROVAS / "estudos/dados-web/pares.json").read_text(encoding="utf-8-sig"))
    base = json.loads((PROVAS / "estudos/ueyes-resultados.json").read_text(encoding="utf-8-sig"))
    ref = {t["tela"]: t["modelos"] for t in base["telas"]}
    linhas = []
    for row in pares:
        parar()
        nome = row["arquivo"]
        im = Image.open(EXT / "images" / nome).convert("RGB")
        if im.width > 640:
            im = im.resize((640, max(1, round(640 * im.height / im.width))), Image.LANCZOS)
        rgb = np.asarray(im, np.float32)
        lum = A.to_luminance(rgb)
        size = (256, max(1, round(256 * im.height / im.width)))
        with Image.open(EXT / "fixmaps_7s" / nome) as mk:
            alvo = np.asarray(mk.convert("L").resize(size, Image.NEAREST)) > 0
        W, H = size
        y, x = np.mgrid[0:H, 0:W]
        centro = np.exp(-0.5 * (((x + 0.5 - W / 2) / (0.25 * W)) ** 2 + ((y + 0.5 - H / 2) / (0.25 * H)) ** 2))
        sal = resize(A.compute_local_salience(rgb, lum), size)
        lc, ch, ed = (resize(c, size) for c in componentes(rgb, lum))
        lum_s = resize(lum, size)
        mapas = {
            "centro": centro,
            "auditor_v22": sal,
            "auditor_v22_desfocado": gaussian_filter(sal, 8),
            "auditor_v22_x_centro": gaussian_filter(sal, 8) * centro,
            "so_luminancia_local": gaussian_filter(lc, 8),
            "so_croma": gaussian_filter(ch, 8),
            "so_borda": gaussian_filter(ed, 8),
            "controle_pixel_claro": lum_s,
            "controle_pixel_escuro": 1 - lum_s,
        }
        linha = {"tela": nome, "fracao_marcada": float(alvo.mean())}
        for k, m in mapas.items():
            linha[k] = auc(m, alvo)
        for k in ("centro", "espectral", "C-direto", "A-direto"):
            linha["ref_" + k] = ref[nome][k]["auc"]
        linhas.append(linha)
        del rgb, lum, sal
    resumo = {}
    chaves = [k for k in linhas[0] if k not in ("tela", "fracao_marcada")]
    for k in chaves:
        v = np.array([l[k] for l in linhas])
        d_c = v - np.array([l["centro"] for l in linhas])
        d_f = v - np.array([l["ref_C-direto"] for l in linhas])
        item = {"auc_mediana": float(np.median(v)), "auc_min": float(v.min()), "auc_max": float(v.max()),
                "dif_centro_mediana": float(np.median(d_c)), "vence_centro": int((d_c > 0).sum()),
                "dif_fastsal_c_mediana": float(np.median(d_f)), "vence_fastsal_c": int((d_f > 0).sum()), "n": len(v)}
        if np.any(d_c != 0):
            item["p_wilcoxon_vs_centro"] = float(wilcoxon(d_c).pvalue)
        resumo[k] = item
    conf = max(abs(linhas[i]["centro"] - linhas[i]["ref_centro"]) for i in range(len(linhas)))
    return {"conferencia_centro_max_dif_vs_registro": conf, "resumo": resumo, "telas": linhas}


W0 = np.array([0.22, 0.18, 0.22, 0.18, 0.10, 0.10])
SUB = ["concentracao_hero", "borda_texto", "distribuicao_cta_produto", "contraste_cta", "equilibrio_luminancia", "baixa_dispersao"]
MIN = np.array([72.0, 75.0, 72.0, 75.0, 70.0, 72.0])


def geom(S, w):
    return 100.0 * np.exp((np.log(S / 100.0) * w).sum(axis=1))


def tetos(g, falhas):
    cap = np.where(falhas >= 3, 59.9, np.where(falhas == 2, 69.9, np.where(falhas == 1, 79.9, 100.0)))
    return np.minimum(g, cap)


def parte_b():
    aud = json.loads((HERE / "auditoria-rigida-v2-20261221.json").read_text(encoding="utf-8"))
    res = aud["resultados"]
    nomes = [r["nome"] for r in res]
    S = np.array([[r["subindices_heuristicos_locais"][k] for k in SUB] for r in res])
    falhas0 = np.array([r["gates_falhos"] for r in res])
    g0 = geom(S, W0)
    f0 = tetos(g0, falhas0)
    out = {"telas": nomes, "geom_base": g0.round(2).tolist(), "final_base": f0.round(2).tolist(),
           "amplitude_final": float(f0.max() - f0.min()), "dp_final": float(f0.std(ddof=1)),
           "telas_presas_no_teto_59_9": int((np.abs(f0 - 59.9) < 1e-9).sum()),
           "tau_geom_vs_final_com_teto": float(kendalltau(g0, f0).statistic),
           "tau_geometrica_vs_aritmetica": float(kendalltau(g0, S @ W0).statistic)}
    cen = {}
    for rotulo, alpha in (("pesos_perto_k200", W0 * 200), ("pesos_medio_k50", W0 * 50), ("pesos_largo_k10", W0 * 10), ("pesos_qualquer", np.ones(6))):
        Wm = RNG.dirichlet(alpha, 4000)
        taus, top, base_ = [], 0, 0
        for w in Wm:
            g = geom(S, w)
            taus.append(kendalltau(g0, g).statistic)
            top += int(np.argmax(g) == np.argmax(g0))
            base_ += int(np.argmin(g) == np.argmin(g0))
        taus = np.array(taus)
        cen[rotulo] = {"dp_medio_dos_pesos": float(Wm.std(axis=0).mean()), "tau_mediana": float(np.median(taus)),
                       "tau_p05": float(np.percentile(taus, 5)), "melhor_tela_igual_pct": 100 * top / len(Wm),
                       "pior_tela_igual_pct": 100 * base_ / len(Wm),
                       "pares_trocados_medio_de_45": float(((1 - taus) / 2 * 45).mean())}
    out["perturbacao_pesos"] = cen
    # limites dos portoes: deslocar todos os minimos em +-5 pontos
    lim = {}
    for d in (-10, -5, 0, 5, 10):
        fl = (S < (MIN + d)).sum(axis=1)
        lim[str(d)] = {"falhas_por_tela": fl.tolist(), "telas_sem_falha": int((fl == 0).sum()), "telas_criticas_3mais": int((fl >= 3).sum())}
    out["deslocar_minimos_dos_portoes"] = lim
    out["subindice_que_mais_separa_telas_dp"] = dict(zip(SUB, S.std(axis=0, ddof=1).round(2).tolist()))
    return out


def parte_c():
    aud = json.loads((HERE / "auditoria-rigida-v2-20261221.json").read_text(encoding="utf-8"))
    linhas = []
    with tempfile.TemporaryDirectory() as td:
        for r in aud["resultados"]:
            parar()
            p = Path(r["arquivo"])
            if not p.is_file():
                continue
            im = Image.open(p).convert("RGB")
            w, h = im.size
            arr = np.asarray(im, np.int16)
            ruido = np.clip(arr + RNG.normal(0, 1.5, arr.shape), 0, 255).astype(np.uint8)
            var = {
                "escala_097": im.resize((round(w * 0.97), round(h * 0.97)), Image.LANCZOS),
                "escala_103": im.resize((round(w * 1.03), round(h * 1.03)), Image.LANCZOS),
                "corte_topo_1pct": im.crop((0, round(h * 0.01), w, h)),
                "corte_base_3pct": im.crop((0, 0, w, round(h * 0.97))),
                "ruido_dp_1_5_niveis": Image.fromarray(ruido),
            }
            base = A.analyze_image_physical(p)
            linha = {"tela": p.name, "base": base["indice_heuristico_local"], "geom": base["geom_bruto_local"], "falhas": base["gates_falhos"]}
            for k, v in var.items():
                q = Path(td) / f"{k}-{p.name}"
                v.save(q)
                x = A.analyze_image_physical(q)
                linha[k] = {"geom": x["geom_bruto_local"], "falhas": x["gates_falhos"], "delta_geom": round(x["geom_bruto_local"] - base["geom_bruto_local"], 2)}
                q.unlink()
            linha["maior_delta_abs"] = max(abs(linha[k]["delta_geom"]) for k in var)
            linhas.append(linha)
            del arr, ruido, im
    g = np.array([l["geom"] for l in linhas])
    d = np.array([l["maior_delta_abs"] for l in linhas])
    return {"dp_entre_telas_geom": float(g.std(ddof=1)), "amplitude_entre_telas_geom": float(g.max() - g.min()),
            "maior_delta_por_perturbacao_mediana": float(np.median(d)), "maior_delta_por_perturbacao_max": float(d.max()),
            "telas_em_que_portoes_mudaram": int(sum(any(l[k]["falhas"] != l["falhas"] for k in l if isinstance(l[k], dict)) for l in linhas)),
            "telas": linhas}


def main():
    partes = sys.argv[1:] or ["a", "b", "c"]
    saida = HERE / "prova-v3-20261221.json"
    out = json.loads(saida.read_text(encoding="utf-8")) if saida.exists() else {}
    for p in partes:
        parar()
        out[p] = {"a": parte_a, "b": parte_b, "c": parte_c}[p]()
        saida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    if "a" in out:
        print("A. AUC nas 27 paginas UEyes (mediana | dif vs centro | vence centro | vence FastSal C)")
        for k, v in out["a"]["resumo"].items():
            print(f"  {k:26s} {v['auc_mediana']:.3f} | {v['dif_centro_mediana']:+.3f} | {v['vence_centro']:2d}/27 | {v['vence_fastsal_c']:2d}/27 | p={v.get('p_wilcoxon_vs_centro', float('nan')):.4f}")
        print("  conferencia do centro vs registro:", out["a"]["conferencia_centro_max_dif_vs_registro"])
    if "b" in out:
        b = out["b"]
        print("B.", {k: b[k] for k in ("amplitude_final", "dp_final", "telas_presas_no_teto_59_9", "tau_geom_vs_final_com_teto", "tau_geometrica_vs_aritmetica")})
        for k, v in b["perturbacao_pesos"].items():
            print("  ", k, {a: round(x, 3) for a, x in v.items()})
        print("   portoes:", b["deslocar_minimos_dos_portoes"])
        print("   dp por subindice:", b["subindice_que_mais_separa_telas_dp"])
    if "c" in out:
        c = out["c"]
        print("C.", {k: round(v, 2) for k, v in c.items() if k != "telas"})
        for l in c["telas"]:
            print("  ", l["tela"], l["geom"], {k: l[k]["delta_geom"] for k in l if isinstance(l[k], dict)}, "falhas", l["falhas"], [l[k]["falhas"] for k in l if isinstance(l[k], dict)])


if __name__ == "__main__":
    main()
