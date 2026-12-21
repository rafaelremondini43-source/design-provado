#!/usr/bin/env python3
"""
Auditor Visual de Triagem Local v2.2 (Unidades Fisicas Observaveis + Testes Negativos)

LIMITES E HONESTIDADE METODOLOGICA:
- Este script mede APENAS propriedades fisicas de imagem (luminancia, contraste,
  bordas, diferenca R-B em texto branco, distribuicao espacial e degrau de luminancia).
- NAO mede dopamina, cortisol, acetilcolina, tempo de olhar, felicidade ou conversao.
- O indice composto e os tetos sao uma ESCOLHA HEURISTICA LOCAL DE TRIAGEM,
  sem calibracao biologica nem validacao humana.
- O resultado depende da tarefa do usuario (ex.: busca no cabecalho vs exploracao da capa).
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def to_luminance(rgb: np.ndarray) -> np.ndarray:
    r = rgb[:, :, 0] / 255.0
    g = rgb[:, :, 1] / 255.0
    b = rgb[:, :, 2] / 255.0
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def sobel_magnitude(gray: np.ndarray) -> np.ndarray:
    p = np.pad(gray, 1, mode="edge")
    gx = (
        -p[:-2, :-2] + p[:-2, 2:]
        - 2.0 * p[1:-1, :-2] + 2.0 * p[1:-1, 2:]
        - p[2:, :-2] + p[2:, 2:]
    )
    gy = (
        -p[:-2, :-2] - 2.0 * p[:-2, 1:-1] - p[:-2, 2:]
        + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]
    )
    return np.hypot(gx, gy)


def detect_hero_bounds(lum: np.ndarray) -> Dict[str, int]:
    h, _ = lum.shape
    row_means = lum.mean(axis=1)
    hero_start = int(h * 0.14)
    for y in range(int(h * 0.05), int(h * 0.30)):
        if row_means[y] < 0.35:
            hero_start = y
            break
    hero_end = h
    for y in range(hero_start + int(h * 0.25), h):
        if row_means[y] > 0.70:
            hero_end = y
            break
    return {"hero_start": hero_start, "hero_end": hero_end}


def compute_local_salience(rgb: np.ndarray, lum: np.ndarray) -> np.ndarray:
    """Mapa computacional simples de contraste local de luminancia, croma e borda (nao e mapa ocular)."""
    r = rgb[:, :, 0] / 255.0
    g = rgb[:, :, 1] / 255.0
    b = rgb[:, :, 2] / 255.0
    h, w = lum.shape
    sw, sh = max(8, w // 14), max(8, h // 14)
    lum_bg = (
        np.asarray(
            Image.fromarray((lum * 255).astype(np.uint8))
            .resize((sw, sh), Image.BILINEAR)
            .resize((w, h), Image.BILINEAR),
            dtype=np.float32,
        )
        / 255.0
    )
    lum_c = np.abs(lum - lum_bg)
    rg = np.abs(r - g)
    by = np.abs(b - 0.5 * (r + g))
    chroma = np.maximum(rg, by)
    edges = sobel_magnitude(lum)
    sal = (
        0.38 * np.clip(lum_c / (np.percentile(lum_c, 99) + 1e-6), 0, 1)
        + 0.37 * np.clip(chroma / (np.percentile(chroma, 99) + 1e-6), 0, 1)
        + 0.25 * np.clip(edges / (np.percentile(edges, 99) + 1e-6), 0, 1)
    )
    return np.clip(sal, 0.0, 1.0)


def detect_text_rb_fringe(rgb: np.ndarray, lum: np.ndarray, hs: int, he: int, is_desktop: bool) -> float:
    """Fracao escalada de pixels de borda na faixa de texto branco com diferenca R - B > 38 niveis."""
    h, w = lum.shape
    hero_h = max(1, he - hs)
    if is_desktop:
        y0, y1 = hs + int(hero_h * 0.14), hs + int(hero_h * 0.56)
        x0, x1 = int(w * 0.02), int(w * 0.44)
    else:
        y0, y1 = hs + int(hero_h * 0.08), hs + int(hero_h * 0.34)
        x0, x1 = int(w * 0.02), int(w * 0.96)

    sub_rgb = rgb[y0:y1, x0:x1, :]
    sub_lum = lum[y0:y1, x0:x1]
    edges = sobel_magnitude(sub_lum)
    if edges.size < 50:
        return 0.0
    edge_mask = (edges > np.percentile(edges, 90)) & (sub_lum > 0.20)
    r, g, b = sub_rgb[:, :, 0], sub_rgb[:, :, 1], sub_rgb[:, :, 2]
    not_orange = ~((r > 180) & ((r - b) > 85) & (g < 160))
    mask = edge_mask & not_orange
    if mask.sum() < 20:
        return 0.0
    red_fringe_frac = float(np.mean((r[mask] - b[mask]) > 38.0))
    return float(np.clip(red_fringe_frac * 4.5, 0.0, 1.0))


def detect_orange_cta_mask(rgb: np.ndarray) -> np.ndarray:
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    return (r > 200) & (g > 65) & (g < 175) & (b < 115) & ((r - b) > 105)


def shannon_entropy(gray: np.ndarray, bins: int = 32) -> float:
    hist, _ = np.histogram(gray, bins=bins, range=(0.0, 1.0))
    p = hist.astype(np.float64)
    tot = p.sum()
    if tot <= 0:
        return 0.0
    p = p[p > 0] / tot
    return float(-np.sum(p * np.log2(p)) / math.log2(bins))


def analyze_image_physical(path: Path) -> Dict[str, Any]:
    img = Image.open(path).convert("RGB")
    orig_w, orig_h = img.size
    aspect = orig_w / float(max(1, orig_h))
    is_desktop = aspect >= 0.85

    rgb_full = np.asarray(img, dtype=np.float32)
    lum_full = to_luminance(rgb_full)
    b_full = detect_hero_bounds(lum_full)
    text_rb_fringe = detect_text_rb_fringe(rgb_full, lum_full, b_full["hero_start"], b_full["hero_end"], is_desktop)

    target_w = 780 if is_desktop else 390
    if orig_w != target_w:
        sc = target_w / float(orig_w)
        img_w = img.resize((target_w, max(1, int(orig_h * sc))), Image.LANCZOS)
    else:
        img_w = img
    rgb = np.asarray(img_w, dtype=np.float32)
    lum = to_luminance(rgb)
    h, w = lum.shape
    bounds = detect_hero_bounds(lum)
    hs, he = bounds["hero_start"], bounds["hero_end"]
    hero_h = max(1, he - hs)

    sal = compute_local_salience(rgb, lum)
    hero_rgb = rgb[hs:he, :, :]
    hero_lum = lum[hs:he, :]
    hero_sal = sal[hs:he, :]
    header_lum = lum[0:hs, :]
    header_sal = sal[0:hs, :]

    orange_mask = detect_orange_cta_mask(hero_rgb)
    orange_pixels = int(orange_mask.sum())
    orange_area_pct = (orange_pixels / float(hero_h * w)) * 100.0

    if is_desktop:
        product_sal = hero_sal[:, int(w * 0.46):]
        cta_box_sal = hero_sal[int(hero_h * 0.50):int(hero_h * 0.88), 0:int(w * 0.46)]
        dead_void_lum = hero_lum[int(hero_h * 0.78):, 0:int(w * 0.42)]
    else:
        product_sal = hero_sal[int(hero_h * 0.48):int(hero_h * 0.88), :]
        cta_box_sal = hero_sal[int(hero_h * 0.30):int(hero_h * 0.50), :]
        dead_void_lum = hero_lum[int(hero_h * 0.45):int(hero_h * 0.53), :]

    # Unidades fisicas observaveis
    header_bright_pct = float(np.mean(header_lum > 0.82)) * 100.0 if hs > 5 else 0.0
    header_sal_mean = float(header_sal.mean()) if hs > 5 else 0.0
    hero_sal_mean = float(hero_sal.mean()) + 1e-6
    hero_top5 = float(np.percentile(hero_sal, 95))

    hero_edges = sobel_magnitude(hero_lum)
    edge_snr_ratio = float(np.percentile(hero_edges, 96)) / (float(np.median(hero_edges)) + 0.025)

    prod_energy = float(product_sal.mean()) + 1e-6
    cta_energy = float(cta_box_sal.mean()) + 1e-6
    orange_sal = float(hero_sal[orange_mask].mean()) if orange_pixels > 50 else 0.0
    dead_dark_pct = float(np.mean(dead_void_lum < 0.07)) * 100.0 if dead_void_lum.size else 0.0

    if orange_pixels > 50:
        ys, xs = np.where(orange_mask)
        y_min, y_max = int(ys.min()), int(ys.max())
        x_min, x_max = int(xs.min()), int(xs.max())
        cta_patch_lum = hero_lum[y_min:y_max + 1, x_min:x_max + 1]
        cta_text_contrast = (float(np.percentile(cta_patch_lum, 92)) + 0.05) / (float(np.percentile(cta_patch_lum, 8)) + 0.05)
        sy0, sy1 = max(0, y_min - 12), min(hero_h, y_max + 12)
        sx0, sx1 = max(0, x_min - 12), min(w, x_max + 12)
        sur_lum = float(np.percentile(hero_lum[sy0:sy1, sx0:sx1], 15))
        cta_surround_ratio = (float(np.median(cta_patch_lum)) + 0.05) / (sur_lum + 0.05)
    else:
        cta_text_contrast, cta_surround_ratio = 1.0, 1.0

    ent = shannon_entropy(hero_lum)
    cliff_jump = 0.0
    if he < h - 4:
        cliff_jump = abs(float(lum[he:min(h, he + 6), :].mean()) - float(lum[max(0, he - 6):he, :].mean()))

    gh, gw = 6, 6
    ch, cw = max(1, hero_h // gh), max(1, w // gw)
    grid = np.zeros((gh, gw), dtype=np.float32)
    for ri in range(gh):
        for ci in range(gw):
            patch = hero_sal[ri * ch:(ri + 1) * ch, ci * cw:(ci + 1) * cw]
            grid[ri, ci] = float(np.percentile(patch, 90)) if patch.size else 0.0
    hot_cells = int(np.sum(grid >= float(grid.max()) * 0.78))

    # Sub-indicadores heuristicos locais (0-100) — escolha local sem validacao humana, para perfil T_exploracao_capa
    idx_concentracao_hero = float(
        np.clip((hero_top5 / (hero_sal_mean + 0.08)) * 28.0 - (header_bright_pct / 100.0) * 24.0 - max(0.0, (header_sal_mean / hero_sal_mean - 0.85) * 18.0), 5.0, 100.0)
    )
    idx_borda_texto = float(np.clip(min(edge_snr_ratio * 6.2, 96.0) - text_rb_fringe * 42.0, 5.0, 100.0))
    bridge_fit = 1.0 - min(abs((cta_energy / prod_energy) - 1.05) / 1.05, 1.0)
    idx_distribuicao_cta_produto = float(
        np.clip(bridge_fit * 46.0 + min(orange_sal / 0.65, 1.0) * 44.0 + 10.0 - max(0.0, (dead_dark_pct / 100.0) - 0.55) * 50.0, 5.0, 100.0)
    )
    size_fit = 1.0 if (1.4 <= orange_area_pct <= 7.0) else max(0.3, 1.0 - abs(orange_area_pct - 3.0) * 0.15)
    idx_contraste_cta = float(
        np.clip(min(cta_text_contrast / 7.5, 1.0) * 42.0 + min(cta_surround_ratio / 4.5, 1.0) * 38.0 + size_fit * 20.0, 5.0, 100.0)
    )
    ent_fit = 1.0 - min(abs(ent - 0.62) / 0.42, 1.0)
    idx_equilibrio_luminancia = float(np.clip(ent_fit * 55.0 + (1.0 - text_rb_fringe) * 45.0 - max(0.0, cliff_jump - 0.55) * 38.0, 5.0, 100.0))
    idx_baixa_dispersao = float(np.clip(100.0 - max(0, hot_cells - 8) * 5.0 - (header_bright_pct / 100.0) * 22.0, 5.0, 100.0))

    # Heuristica de composicao geometrica local (sem calibracao biologica)
    geom_local = 100.0 * (
        ((idx_concentracao_hero / 100.0) ** 0.22)
        * ((idx_borda_texto / 100.0) ** 0.18)
        * ((idx_distribuicao_cta_produto / 100.0) ** 0.22)
        * ((idx_contraste_cta / 100.0) ** 0.18)
        * ((idx_equilibrio_luminancia / 100.0) ** 0.10)
        * ((idx_baixa_dispersao / 100.0) ** 0.10)
    )

    gates = [
        {"gate": "G1_CONCENTRACAO_HERO_VS_TOPO", "min": 72.0, "val": round(idx_concentracao_hero, 1), "pass": idx_concentracao_hero >= 72.0},
        {"gate": "G2_BORDA_TEXTO_SEM_FRANJA_RB", "min": 75.0, "val": round(idx_borda_texto, 1), "pass": (idx_borda_texto >= 75.0 and text_rb_fringe <= 0.20)},
        {"gate": "G3_DISTRIBUICAO_CTA_PRODUTO", "min": 72.0, "val": round(idx_distribuicao_cta_produto, 1), "pass": idx_distribuicao_cta_produto >= 72.0},
        {"gate": "G4_CONTRASTE_E_AREA_CTA", "min": 75.0, "val": round(idx_contraste_cta, 1), "pass": (idx_contraste_cta >= 75.0 and cta_text_contrast >= 4.5)},
        {"gate": "G5_EQUILIBRIO_E_DEGRAU_LUM", "min": 70.0, "val": round(idx_equilibrio_luminancia, 1), "pass": idx_equilibrio_luminancia >= 70.0},
        {"gate": "G6_BAIXA_DISPERSAO_PICOS", "min": 72.0, "val": round(idx_baixa_dispersao, 1), "pass": idx_baixa_dispersao >= 72.0},
    ]
    failed = [g for g in gates if not g["pass"]]
    if len(failed) >= 3:
        final_score = min(geom_local, 59.9)
        status_triagem = "FALHA_LOCAL_CRITICA"
    elif len(failed) == 2:
        final_score = min(geom_local, 69.9)
        status_triagem = "FALHA_LOCAL"
    elif len(failed) == 1:
        final_score = min(geom_local, 79.9)
        status_triagem = "REVISAO_LOCAL"
    else:
        final_score = geom_local
        status_triagem = "PASSA_TRIAGEM_LOCAL"

    return {
        "arquivo": str(path),
        "nome": path.name,
        "sha256_16": sha256_file(path),
        "dimensoes": f"{orig_w}x{orig_h}",
        "layout": "desktop" if is_desktop else "mobile",
        "perfil_tarefa": "exploracao_capa (nao valida tarefa de busca no cabecalho)",
        "escolha_local_sem_validacao_humana": True,
        "status_triagem_local": status_triagem,
        "indice_heuristico_local": round(final_score, 1),
        "geom_bruto_local": round(geom_local, 1),
        "gates_falhos": len(failed),
        "unidades_fisicas": {
            "pixels_claros_cabecalho_pct": round(header_bright_pct, 1),
            "franja_rb_texto_branco": round(text_rb_fringe, 3),
            "area_cta_laranja_pct_hero": round(orange_area_pct, 2),
            "razao_contraste_texto_cta": round(cta_text_contrast, 2),
            "razao_luminancia_cta_entorno": round(cta_surround_ratio, 2),
            "pixels_escuros_abaixo_cta_pct": round(dead_dark_pct, 1),
            "degrau_luminancia_base_hero": round(cliff_jump, 2),
            "entropia_luminancia_hero": round(ent, 3),
            "celulas_pico_contraste_de_36": hot_cells,
        },
        "subindices_heuristicos_locais": {
            "concentracao_hero": round(idx_concentracao_hero, 1),
            "borda_texto": round(idx_borda_texto, 1),
            "distribuicao_cta_produto": round(idx_distribuicao_cta_produto, 1),
            "contraste_cta": round(idx_contraste_cta, 1),
            "equilibrio_luminancia": round(idx_equilibrio_luminancia, 1),
            "baixa_dispersao": round(idx_baixa_dispersao, 1),
        },
        "falhas_triagem": [f"{g['gate']}={g['val']}<{g['min']}" for g in failed],
    }


def run_negative_self_tests() -> bool:
    """Testes negativos: prova que imagens patologicas nunca superam o teto rigido (<= 59.9)."""
    import tempfile
    rng = np.random.default_rng(42)
    cases = {
        "neg_preto_chapado.png": np.zeros((844, 390, 3), dtype=np.uint8),
        "neg_ruido_puro.png": rng.integers(0, 256, size=(844, 390, 3), dtype=np.uint8),
        "neg_branco_chapado.png": np.full((844, 390, 3), 255, dtype=np.uint8),
        "neg_desktop_sem_cta.png": np.full((900, 1024, 3), 12, dtype=np.uint8),
    }
    cases["neg_desktop_sem_cta.png"][0:120, :, :] = 255
    cases["neg_desktop_sem_cta.png"][600:, :, :] = 255

    all_ok = True
    print("=== TESTES NEGATIVOS DE TRIAGEM LOCAL (PROVA DE TETO RIGIDO) ===")
    with tempfile.TemporaryDirectory() as td:
        for name, arr in cases.items():
            p = Path(td) / name
            Image.fromarray(arr).save(p)
            r = analyze_image_physical(p)
            cap = 59.9 if r["gates_falhos"] >= 3 else (69.9 if r["gates_falhos"] == 2 else (79.9 if r["gates_falhos"] == 1 else 100.0))
            ok = (r["gates_falhos"] >= 3) and (r["indice_heuristico_local"] <= cap) and (r["status_triagem_local"] == "FALHA_LOCAL_CRITICA")
            if not ok:
                all_ok = False
            print(f"  [{'PASS' if ok else 'FAIL'}] {name}: indice={r['indice_heuristico_local']} (teto {cap}), falhas={r['gates_falhos']}, status={r['status_triagem_local']}")
    return all_ok


def main() -> int:
    ap = argparse.ArgumentParser(description="Auditor Visual de Triagem Local v2.2 (Unidades Fisicas)")
    ap.add_argument("targets", nargs="*")
    ap.add_argument("--json-out")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        ok = run_negative_self_tests()
        if not args.targets:
            return 0 if ok else 2
        if not ok:
            return 2

    files = [Path(t) for t in args.targets if Path(t).is_file()]
    if not files:
        print("Nenhum arquivo valido informado.", file=sys.stderr)
        return 1

    results = [analyze_image_physical(f) for f in files]
    results.sort(key=lambda r: r["indice_heuristico_local"], reverse=True)

    summary = {
        "versao": "Triagem Visual Local v2.2 (unidades fisicas observaveis)",
        "ressalva_obrigatoria": (
            "Formula, pesos e tetos sao escolha heuristica local sem validacao humana. "
            "NAO mede dopamina, cortisol, olhar humano, felicidade ou conversao. "
            "Valido apenas como triagem fisica para perfil exploracao_capa."
        ),
        "total_telas": len(results),
        "passa_triagem": sum(1 for r in results if r["gates_falhos"] == 0),
        "media_heuristica_local": round(sum(r["indice_heuristico_local"] for r in results) / max(1, len(results)), 1),
        "resultados": results,
    }
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"=== TRIAGEM VISUAL LOCAL v2.2 ({len(results)} telas | Passam: {summary['passa_triagem']}/{len(results)} | Media local: {summary['media_heuristica_local']}/100) ===")
    for r in results:
        u = r["unidades_fisicas"]
        print(
            f"[{r['status_triagem_local']}] {r['nome']} ({r['dimensoes']} {r['layout']}) -> {r['indice_heuristico_local']}/100 | "
            f"TopoClaro={u['pixels_claros_cabecalho_pct']}% | FranjaRB={u['franja_rb_texto_branco']} | "
            f"EscuroAbaixoCTA={u['pixels_escuros_abaixo_cta_pct']}% | DegrauBase={u['degrau_luminancia_base_hero']} | "
            f"CTA={u['razao_contraste_texto_cta']}:1 ({u['razao_luminancia_cta_entorno']}x) | Picos={u['celulas_pico_contraste_de_36']}/36"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
