#!/usr/bin/env python3
"""
Baixa so o necessario, sem abrir o ZIP de 12,9 GB do UEyes inteiro. So biblioteca padrao.

  python prova/baixar_dados.py fastsal        pesos das duas redes, conferidos por SHA-256
  python prova/baixar_dados.py ueyes-teste    27 paginas web de teste e mascaras de 7 s (uns 15 MB)
  python prova/baixar_dados.py ueyes-treino   468 paginas web de treino e mascaras
  python prova/baixar_dados.py ueyes-mobile-treino | ueyes-mobile-teste   telas de aplicativo de celular

Tudo cai em dados/, que o git ignora. Nada disso e redistribuido aqui (ver AVISOS.md).
Para em qualquer momento se existir um arquivo STOP ou PARAR na raiz do repositorio ou em dados/.
"""
import binascii
import csv
import hashlib
import io
import json
import re
import struct
import sys
import time
import urllib.request
import zlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "dados"
URL = "https://zenodo.org/records/8010312/files/UEyes_dataset.zip"
PAUSA = 0.4
PASTAS = {"images": "images", "fixmaps_7s": "saliency_maps/fixmaps_7s"}
SHA_TABELA = "fc22d679849862c0f0476b1d9c270a50383c62304c7635b87cb18a2559a25c68"
NOME_OK = re.compile(r"[0-9a-f]{6}\.(png|jpg|jpeg)")


def parar():
    for d in (RAIZ, DADOS):
        if (d / "STOP").exists() or (d / "PARAR").exists():
            raise SystemExit("Parado por arquivo STOP/PARAR")


def faixa(ini, fim):
    parar()
    req = urllib.request.Request(URL, headers={"Accept-Encoding": "identity", "Range": f"bytes={ini}-{fim}"})
    for tentativa in range(4):
        try:
            time.sleep(PAUSA)
            with urllib.request.urlopen(req, timeout=90) as r:
                if r.status != 206:
                    raise OSError(f"servidor respondeu {r.status}, sem faixa")
                total = int(r.headers["Content-Range"].split("/")[1])
                data = r.read()
            if len(data) != fim - ini + 1:
                raise OSError("faixa incompleta")
            return data, total
        except Exception as e:  # rede instavel: espera e tenta de novo, no maximo 4 vezes
            if tentativa == 3:
                raise
            time.sleep(5 * (tentativa + 1))
            print("  nova tentativa:", e, flush=True)


def indice():
    """Le o diretorio central do ZIP64 e devolve {caminho: [inicio, comprimido, aberto, crc, metodo]}."""
    cache = DADOS / "ueyes-indice.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    _, total = faixa(0, 0)
    cauda, _ = faixa(total - 65536, total - 1)
    p = cauda.rfind(b"PK\x06\x07")
    if p < 0:
        raise SystemExit("ZIP64 nao encontrado no fim do arquivo")
    pos64 = struct.unpack_from("<Q", cauda, p + 8)[0]
    reg, _ = faixa(pos64, pos64 + 55)
    if reg[:4] != b"PK\x06\x06":
        raise SystemExit("registro ZIP64 invalido")
    tam_cd, ini_cd = struct.unpack_from("<QQ", reg, 40)
    if tam_cd > 80_000_000:
        raise SystemExit("diretorio central maior que o esperado")
    cd, _ = faixa(ini_cd, ini_cd + tam_cd - 1)
    out, i = {}, 0
    while i < len(cd) and cd[i:i + 4] == b"PK\x01\x02":
        metodo = struct.unpack_from("<H", cd, i + 10)[0]
        crc, comp, aberto = struct.unpack_from("<III", cd, i + 16)
        n, e, c = struct.unpack_from("<HHH", cd, i + 28)
        ini = struct.unpack_from("<I", cd, i + 42)[0]
        nome = cd[i + 46:i + 46 + n].decode("utf-8")
        extra = cd[i + 46 + n:i + 46 + n + e]
        j = 0
        while j + 4 <= len(extra):
            ident, tam = struct.unpack_from("<HH", extra, j)
            if ident == 1:
                k = j + 4
                if aberto == 0xFFFFFFFF:
                    aberto = struct.unpack_from("<Q", extra, k)[0]; k += 8
                if comp == 0xFFFFFFFF:
                    comp = struct.unpack_from("<Q", extra, k)[0]; k += 8
                if ini == 0xFFFFFFFF:
                    ini = struct.unpack_from("<Q", extra, k)[0]
            j += 4 + tam
        out[nome] = [ini, comp, aberto, crc, metodo]
        i += 46 + n + e + c
    DADOS.mkdir(exist_ok=True)
    cache.write_text(json.dumps(out), encoding="utf-8")
    return out


def membro(caminho, m):
    ini, comp, aberto, crc, metodo = m
    nome = caminho.encode("utf-8")
    palpite = 30 + len(nome) + 32 + comp
    data, _ = faixa(ini, ini + palpite - 1)
    if data[:4] != b"PK\x03\x04":
        raise OSError("cabecalho local invalido")
    n, e = struct.unpack_from("<HH", data, 26)
    falta = 30 + n + e + comp - len(data)
    if falta > 0:
        mais, _ = faixa(ini + len(data), ini + len(data) + falta - 1)
        data += mais
    corpo = data[30 + n + e:30 + n + e + comp]
    raw = corpo if metodo == 0 else zlib.decompressobj(-15).decompress(corpo)
    if len(raw) != aberto or binascii.crc32(raw) != crc:
        raise OSError("CRC ou tamanho nao bate")
    return raw


def ueyes(parte, categoria="web"):
    idx = indice()
    pares = json.loads((DADOS / "acervo/estudos/dados-web/pares.json").read_text(encoding="utf-8-sig"))
    for row in pares:  # o leitor do indice tem de reproduzir os 27 enderecos ja congelados
        for k in PASTAS:
            if idx[row[k]["path"]] != row[k]["member"]:
                raise SystemExit(f"indice diferente do registro congelado em {row['arquivo']}")
    print("indice conferido contra os 27 pares congelados", flush=True)
    congelado = {row["arquivo"]: {k: row[k]["sha256"] for k in PASTAS} for row in pares}
    tab_p = DADOS / "ueyes-image_types.csv"
    if not tab_p.exists():
        tab_p.write_bytes(membro("UEyes_dataset/image_types.csv", idx["UEyes_dataset/image_types.csv"]))
    if hashlib.sha256(tab_p.read_bytes()).hexdigest() != SHA_TABELA:
        raise SystemExit("image_types.csv diferente do registrado")
    tab = list(csv.DictReader(io.StringIO(tab_p.read_text(encoding="utf-8")), delimiter=";"))
    alvo = "Test" if parte == "teste" else "Train"
    nomes = sorted(r["Image Name"] for r in tab if r["Category"] == categoria and r["Train/Test"] == alvo)
    ruins = [n for n in nomes if not NOME_OK.fullmatch(n)]  # nome vem de arquivo de fora: so aceita nome simples
    if ruins:
        raise SystemExit(f"nome de arquivo inesperado na tabela: {ruins[:3]}")
    sufixo = "" if categoria == "web" else "-" + categoria
    dest = DADOS / (("ueyes" if parte == "teste" else "ueyes-treino") + sufixo)
    falhas, feitos = [], 0
    for t, nome in enumerate(nomes, 1):
        try:
            for k, pasta in PASTAS.items():
                alvo_p = dest / k / nome
                if alvo_p.exists():
                    continue
                caminho = f"UEyes_dataset/{pasta}/{nome}"
                raw = membro(caminho, idx[caminho])
                if nome in congelado and hashlib.sha256(raw).hexdigest() != congelado[nome][k]:
                    raise OSError("SHA-256 diferente do registro congelado")
                alvo_p.parent.mkdir(parents=True, exist_ok=True)
                alvo_p.write_bytes(raw)
            feitos += 1
        except SystemExit:
            raise
        except Exception as e:
            falhas.append({"pagina": nome, "erro": str(e)})
        if t % 20 == 0 or t == len(nomes):
            print(f"{t}/{len(nomes)} paginas, {len(falhas)} falhas", flush=True)
    (dest / "coleta.json").write_text(json.dumps({"parte": parte, "pedidas": len(nomes), "completas": feitos, "falhas": falhas}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{feitos} de {len(nomes)} paginas completas em {dest}")


def fastsal():
    meta = json.loads((DADOS / "acervo/metodos/modelos.json").read_text(encoding="utf-8-sig"))
    dest = DADOS / "fastsal"
    dest.mkdir(parents=True, exist_ok=True)
    for nome, m in meta.items():
        p = dest / nome
        if not p.exists():
            parar()
            with urllib.request.urlopen(m["url"], timeout=120) as r:
                data = r.read(m["bytes"] + 1)
            if hashlib.sha256(data).hexdigest() != m["sha256"]:
                raise SystemExit(f"{nome}: SHA-256 diferente do registrado")
            p.write_bytes(data)
        elif hashlib.sha256(p.read_bytes()).hexdigest() != m["sha256"]:
            raise SystemExit(f"{nome}: arquivo local diferente do registrado")
        print(nome, "conferido")


if __name__ == "__main__":
    op = sys.argv[1] if len(sys.argv) > 1 else ""
    if op == "fastsal":
        fastsal()
    elif op in ("ueyes-teste", "ueyes-treino"):
        ueyes(op.split("-")[1])
    elif op in ("ueyes-mobile-teste", "ueyes-mobile-treino"):
        ueyes(op.split("-")[2], "mobile")
    else:
        print(__doc__)
