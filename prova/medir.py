#!/usr/bin/env python3
"""
medir.py. Mede uma captura de tela e devolve cada medida na sua propria unidade. Nao da nota e nao aprova tela.

Uso:
  python medir.py --treinar                      ajusta o mapa M4 nas 27 paginas UEyes e grava modelo-m4.json
  python medir.py tela.png --perfil celular --dpr 1 [--botao x,y,l,a]

O que cada medida e, de onde vem e o que ela NAO diz esta em MATEMATICA-V3.md.
Nenhuma medida daqui e olhar medido, prazer, dopamina ou venda.
"""
import argparse
import io
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prova_v3_d as D  # noqa: E402

# Geometria declarada. Suposicao de uso, nao medida. Trocar aqui muda graus e milimetros.
PERFIS = {
    "celular": {"distancia_cm": 35.0, "css_px_por_polegada": 160.0, "nota": "celular na mao, 35 cm, 160 px de CSS por polegada"},
    "computador": {"distancia_cm": 60.0, "css_px_por_polegada": 96.0, "nota": "monitor a 60 cm, 96 px de CSS por polegada"},
}


def treinar():
    from sklearn.linear_model import LogisticRegression
    pag = D.carregar()
    rng = np.random.default_rng(20261221)
    cols = D.REDE + ["posicao"]
    Xs, ys = [], []
    for i, q in enumerate(pag):
        Xi = D.X_de(q, D.posicao(pag, {i}, q["size"]), cols)
        yi = q["alvo"].ravel()
        idx = rng.choice(yi.size, min(6000, yi.size), replace=False)
        Xs.append(Xi[idx]); ys.append(yi[idx])
    clf = LogisticRegression(C=1.0, max_iter=400).fit(np.concatenate(Xs), np.concatenate(ys))
    from scipy.ndimage import gaussian_filter
    pos = gaussian_filter(np.mean([p["rel"] for p in pag], axis=0), 1.0)  # mesma suavizacao usada na validacao
    out = {"colunas": cols, "coef": clf.coef_[0].tolist(), "intercepto": float(clf.intercept_[0]),
           "posicao_64x40": np.round(pos, 5).tolist(), "treino": "27 paginas web de teste do UEyes, observacao livre de 7 s em monitor",
           "validacao": "prova-v3-d-20261221.json (uma pagina de fora por vez)",
           "credito": "Mapa de posicao e pesos derivados do UEyes (Jiang et al., CHI 2023, doi 10.5281/zenodo.8010312, CC BY 4.0). Adaptacao nossa."}
    (HERE / "modelo-m4.json").write_text(json.dumps(out), encoding="utf-8")
    print("modelo-m4.json gravado", dict(zip(cols, np.round(clf.coef_[0], 3))))


def mm_de(css_px, perfil):
    return css_px / PERFIS[perfil]["css_px_por_polegada"] * 25.4


def graus_de(css_px, perfil):
    return math.degrees(2 * math.atan(mm_de(css_px, perfil) / 20 / PERFIS[perfil]["distancia_cm"]))


def wcag(y1, y2):
    a, b = max(y1, y2), min(y1, y2)
    return (a + 0.05) / (b + 0.05)


def dois_tons(y):
    """Separa os pixels da caixa em dois grupos de luminancia (fundo e letra) por limiar de Otsu."""
    v = np.clip(y.ravel() * 255, 0, 255).astype(np.uint8)
    t, _ = cv2.threshold(v, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    lo, hi = y.ravel()[v <= t], y.ravel()[v > t]
    if lo.size < 5 or hi.size < 5:
        return None
    # A letra e o grupo menor. A borda suavizada puxa a mediana dela para o fundo, entao a letra
    # e lida no extremo do proprio grupo (10% mais escuro ou 10% mais claro) e o fundo na mediana.
    if lo.size <= hi.size:
        return float(np.percentile(lo, 10)), float(np.median(hi)), float(lo.size / v.size)
    return float(np.median(lo)), float(np.percentile(hi, 90)), float(hi.size / v.size)


def achar_laranja(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    m = ((r > 200) & (g > 65) & (g < 175) & (b < 115) & ((r - b) > 105)).astype(np.uint8)
    n, _, st, _ = cv2.connectedComponentsWithStats(m, 8)
    if n < 2:
        return None
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    x, y, w, h, a = st[i]
    return (int(x), int(y), int(w), int(h)) if a > 200 else None


def medir(path, perfil, dpr, botao, dpr_origem="informado"):
    im = Image.open(path).convert("RGB")
    if dpr != 1:  # tudo e medido em pixels de CSS, para a mesma tela dar o mesmo numero em 1x e 3x
        im = im.resize((max(1, round(im.width / dpr)), max(1, round(im.height / dpr))), Image.Resampling.LANCZOS)
    rgb = np.asarray(im, np.float64)
    lin = D.linear(rgb)
    Y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    lab = D.oklab(lin)
    H, W = Y.shape
    out = {"arquivo": Path(path).name, "pixels_css": [W, H], "dpr_usado": dpr, "dpr_origem": dpr_origem, "perfil": perfil,
           "geometria_SUPOSTA": PERFIS[perfil]["nota"] + ". Milimetros e graus dependem disso e nao foram medidos."}

    # Tela inteira: tres descritores publicados, cada um com o nome do que mede.
    cinza = np.asarray(im.convert("L"))
    rg = rgb[..., 0] - rgb[..., 1]; yb = 0.5 * (rgb[..., 0] + rgb[..., 1]) - rgb[..., 2]
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True)
    out["tela"] = {
        "densidade_de_bordas_canny_pct": round(100 * float((cv2.Canny(cinza, 60, 150) > 0).mean()), 2),
        "colorido_hasler_susstrunk_m3": round(float(math.hypot(rg.std(), yb.std()) + 0.3 * math.hypot(rg.mean(), yb.mean())), 1),
        "bytes_png_por_pixel": round(buf.tell() / (W * H), 3),
        "luminancia_linear_mediana": round(float(np.median(Y)), 4),
    }

    origem = "informada em pixels de CSS" if botao else "ACHADA PELA COR LARANJA, heuristica sem conferencia. Passe --botao com a caixa medida no navegador."
    box = botao or achar_laranja(rgb)
    if not box:
        out["botao"] = None
        return out
    x, y, w, h = box
    px = PERFIS[perfil]
    css_w, css_h = float(w), float(h)
    mm = lambda c: mm_de(c, perfil)
    grau = lambda c: graus_de(c, perfil)
    caixa_Y = Y[y:y + h, x:x + w]
    tons = dois_tons(caixa_Y)
    m = max(8, round(0.5 * h))
    y0, y1, x0, x1 = max(0, y - m), min(H, y + h + m), max(0, x - m), min(W, x + w + m)
    anel = np.ones((y1 - y0, x1 - x0), bool); anel[y - y0:y - y0 + h, x - x0:x - x0 + w] = False
    viz_Y = Y[y0:y1, x0:x1][anel]; viz_lab = lab[y0:y1, x0:x1][anel]
    if caixa_Y.size == 0 or viz_Y.size == 0:  # caixa fora da tela ou cobrindo a tela inteira: nao ha vizinhanca para comparar
        out["botao"] = {"caixa_px": [x, y, w, h], "origem_da_caixa": origem, "erro": "caixa vazia ou sem vizinhanca dentro da tela; nada foi medido"}
        return out
    fundo_botao = float(np.median(caixa_Y)); fundo_viz = float(np.median(viz_Y))
    b = {"caixa_px": [x, y, w, h], "origem_da_caixa": origem,
         "tamanho_css_px": [round(css_w, 1), round(css_h, 1)],
         "tamanho_mm_SUPOSTO": [round(mm(css_w), 1), round(mm(css_h), 1)],
         "tamanho_graus_SUPOSTO": [round(grau(css_w), 2), round(grau(css_h), 2)],
         "area_pct_da_tela": round(100 * w * h / (W * H), 2),
         "contraste_botao_x_vizinhanca_wcag": round(wcag(fundo_botao, fundo_viz), 2),
         "diferenca_de_cor_oklab_x_vizinhanca": round(float(np.linalg.norm(np.median(lab[y:y + h, x:x + w].reshape(-1, 3), 0) - np.median(viz_lab, 0))), 3)}
    if tons:
        b["contraste_letra_x_fundo_wcag_estimado"] = round(wcag(tons[0], tons[1]), 2)
        b["aviso_contraste"] = "estimado pelos pixels, inclui borda suavizada e brilho; o valor exato sai das cores do CSS. Limite WCAG 2.2 AA: 4,5 para texto normal, 3 para texto grande."
    out["botao"] = b

    mp = HERE / "modelo-m4.json"
    mc = HERE / "modelo-m4-celular.json"
    if perfil != "computador":
        try:
            if not mc.exists():
                raise FileNotFoundError(mc)
            import celular_v5 as C5
            modc = json.loads(mc.read_text(encoding="utf-8"))
            redes = D.sessoes()
            size = (256, max(1, round(256 * H / W)))
            f = {k: C5.rede_prop(im, s_, size) for k, s_ in redes.items()}
            cols = {"fastsal_a": f["fastsal_a"], "fastsal_c": f["fastsal_c"], "posicao": C5.mapa_pos(np.asarray(modc["posicao_40x64"], np.float32), size)}
            z = sum(c * D.padroniza(cols[k]) for k, c in zip(modc["colunas"], modc["coef"]))
            s = 256 / W
            gx, gy, gw, gh = int(x * s), int(y * s), max(1, round(w * s)), max(1, round(h * s))
            v = float(z[gy:gy + gh, gx:gx + gw].mean())
            out["mapa_previsto"] = {
                "posto_do_botao_m4_pct": round(100 * float((z < v).mean()), 1), "modelo": "celular",
                "leitura": "percentual dos pixels da tela com previsao menor que a media dentro do botao. 50 = mediana dos pixels, nao o centro da tela.",
                "limite": "modelo ajustado em 468 telas de APLICATIVO de celular mostradas em monitor, observacao livre de 7 s, sem tarefa. Medido em 27 telas novas: AUC mediana 0,753, contra 0,729 da posicao sozinha (celular-v5.json). Nao foi medido em celular na mao nem em site de loja. Usar em pagina web na largura de celular e extrapolacao a partir de telas de aplicativo.",
            }
        except (FileNotFoundError, OSError):
            out["mapa_previsto"] = {"posto_do_botao_m4_pct": None, "motivo": "modelo de celular ou pesos das redes nao encontrados. Rode: python prova/baixar_dados.py fastsal"}
    elif mp.exists():
        mod = json.loads(mp.read_text(encoding="utf-8"))
        size = (256, max(1, round(256 * H / W)))
        try:
            redes = D.sessoes()
        except (FileNotFoundError, OSError):
            out["mapa_previsto"] = {"posto_do_botao_m4_pct": None, "motivo": "pesos das redes nao encontrados. Rode: python prova/baixar_dados.py fastsal"}
            return out
        f = {k: D.fastsal(im, s, size) for k, s in redes.items()}
        pos = cv2.resize(np.asarray(mod["posicao_64x40"], np.float32), size, interpolation=cv2.INTER_LINEAR)
        cols = {"fastsal_a": f["fastsal_a"], "fastsal_c": f["fastsal_c"], "posicao": pos}
        z = sum(c * D.padroniza(cols[k]) for k, c in zip(mod["colunas"], mod["coef"]))
        s = 256 / W
        gx, gy, gw, gh = int(x * s), int(y * s), max(1, round(w * s)), max(1, round(h * s))
        def posto(mapa):
            v = float(mapa[gy:gy + gh, gx:gx + gw].mean())
            return round(100 * float((mapa < v).mean()), 1)
        out["mapa_previsto"] = {
            "posto_do_botao_m4_pct": posto(z), "posto_do_botao_so_rede_c_pct": posto(f["fastsal_c"]),
            "leitura": "percentual dos pixels da tela com previsao menor que a media dentro do botao. 50 = mediana dos pixels, nao o centro da tela.",
            "limite": "modelo ajustado em 27 paginas de computador, observacao livre, sem tarefa. Em compra com objetivo nao foi testado. AUC mediana 0,738 em 468 paginas novas (confirmacao-v4.json).",
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("telas", nargs="*")
    ap.add_argument("--treinar", action="store_true")
    ap.add_argument("--perfil", choices=list(PERFIS), default=None)
    ap.add_argument("--dpr", type=float, default=None)
    ap.add_argument("--botao")
    ap.add_argument("--json-out")
    a = ap.parse_args()
    if a.treinar:
        treinar()
    res = []
    for t in a.telas:
        D.parar()
        with Image.open(t) as im:
            w, h = im.size
        perfil = a.perfil or ("celular" if w / h < 0.85 else "computador")
        dpr = a.dpr or (round(w / 390) if perfil == "celular" and w > 600 else 1.0)
        dpr_origem = "informado" if a.dpr else ("ADIVINHADO pela largura (celular de 390 px de CSS)" if perfil == "celular" else "SUPOSTO 1, nao informado")
        botao = tuple(int(v) for v in a.botao.split(",")) if a.botao else None
        res.append(medir(t, perfil, dpr, botao, dpr_origem))
    if a.json_out:
        Path(a.json_out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in res:
        b, mp = r.get("botao") or {}, r.get("mapa_previsto") or {}
        print(f"{r['arquivo']:18s} {r['perfil']:10s} bordas={r['tela']['densidade_de_bordas_canny_pct']}% colorido={r['tela']['colorido_hasler_susstrunk_m3']} "
              f"| botao css={b.get('tamanho_css_px')} mm_suposto={b.get('tamanho_mm_SUPOSTO')} letra/fundo={b.get('contraste_letra_x_fundo_wcag_estimado')} "
              f"botao/viz={b.get('contraste_botao_x_vizinhanca_wcag')} dE={b.get('diferenca_de_cor_oklab_x_vizinhanca')} | posto M4={mp.get('posto_do_botao_m4_pct')} rede={mp.get('posto_do_botao_so_rede_c_pct')}")


if __name__ == "__main__":
    main()
