#!/usr/bin/env python3
"""
Matriz de confusão e métricas a partir das fotos de teste.

Cada subpasta de `rasp/measure` contém fotos de um único objeto, nomeadas por
`takepic.py` no formato:

    "<item previsto> | <categoria prevista> | <probabilidade>%<data>.jpg"

O nome da pasta diz o que o objeto realmente é (ver `GABARITO`).

Uso:
    python3 measure.py                 # matriz por categoria
    python3 measure.py --itens         # também a matriz por item
    python3 measure.py --limiar 0.7    # simula um limiar de confiança maior
    python3 measure.py --pasta outra/  # outra pasta de medições

Só usa a biblioteca padrão.
"""

import argparse
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

# = Gabarito ===================================================================

# pasta -> (item real, categoria esperada)
# O prato vazio deve dar "incerto": nada deve ser despejado.
GABARITO = {
    "banana": ("casca de banana", "orgânico"),
    "maca": ("resto de maçã", "orgânico"),
    "papel_amassado": ("papel amassado", "reciclável"),
    "fita_adesiva": ("fita adesiva", "reciclável"),
    "sacola_plastica_branca": ("sacola plástica", "reciclável"),
    "pcb": ("placa de circuito", "eletrônico"),
    "cabos": ("cabo", "eletrônico"),
    "componentes": ("componente eletrônico", "eletrônico"),
    "prato_vazio": ("prato vazio", "incerto"),
}

CATEGORIAS = ["orgânico", "reciclável", "eletrônico", "incerto"]
REJEICAO = "incerto"

PADRAO = re.compile(r"^(?P<item>.+?) \| (?P<cat>.+?) \| (?P<prob>\d+)%")

# = Leitura ====================================================================


def nfc(texto):
    return unicodedata.normalize("NFC", texto)


def ler_amostras(pasta):
    """Devolve lista de (pasta, item_real, cat_real, item_prev, cat_prev, prob)."""
    amostras = []
    for sub in sorted(p for p in pasta.iterdir() if p.is_dir()):
        nome = nfc(sub.name)
        if nome not in GABARITO:
            print(f"aviso: pasta '{nome}' fora do GABARITO, ignorada",
                  file=sys.stderr)
            continue
        item_real, cat_real = GABARITO[nome]
        for foto in sorted(sub.glob("*.jpg")):
            m = PADRAO.match(nfc(foto.name))
            if not m:
                print(f"aviso: nome fora do formato: {foto.name}",
                      file=sys.stderr)
                continue
            amostras.append((
                nome,
                item_real,
                cat_real,
                m["item"],
                m["cat"],
                int(m["prob"]) / 100,
            ))
    return amostras


def aplicar_limiar(amostras, limiar):
    """
    Rebaixa para "incerto" as previsões abaixo do limiar. Só funciona para
    limiares acima do usado na captura: as fotos já marcadas "incerto" não
    guardam qual item foi previsto.
    """
    saida = []
    for a in amostras:
        pasta, item_r, cat_r, item_p, cat_p, prob = a
        if prob < limiar:
            item_p, cat_p = "incerto", REJEICAO
        saida.append((pasta, item_r, cat_r, item_p, cat_p, prob))
    return saida


# = Métricas ===================================================================


def matriz(pares, linhas, colunas):
    m = {l: Counter() for l in linhas}
    for real, prev in pares:
        m[real][prev] += 1
    return m


def imprimir_matriz(m, linhas, colunas, titulo):
    larg0 = max(len("real \\ previsto"), *(len(l) for l in linhas))
    largs = [max(len(c), 4) for c in colunas]
    print(f"\n## {titulo}\n")
    cab = "real \\ previsto".ljust(larg0) + " | " + " | ".join(
        c.rjust(w) for c, w in zip(colunas, largs)) + " | total"
    print(cab)
    print("-" * len(cab))
    for l in linhas:
        total = sum(m[l].values())
        if total == 0:
            continue
        print(l.ljust(larg0) + " | " + " | ".join(
            str(m[l][c]).rjust(w) for c, w in zip(colunas, largs))
            + f" | {total:5d}")


def div(a, b):
    return a / b if b else float("nan")


def pct(x):
    return "   - " if x != x else f"{x:5.0%}"


def metricas_por_classe(m, classes):
    """Precisão, recall e F1 de cada classe (one-vs-rest)."""
    res = {}
    for c in classes:
        vp = m[c][c] if c in m else 0
        suporte = sum(m[c].values()) if c in m else 0
        previstos = sum(m[l][c] for l in m)
        p = div(vp, previstos)
        r = div(vp, suporte)
        f1 = div(2 * p * r, p + r) if p == p and r == r else float("nan")
        res[c] = (p, r, f1, suporte, previstos)
    return res


def imprimir_metricas(res):
    w = max(12, *(len(c) for c in res))
    print("\n" + "classe".ljust(w) + " | precisão | recall |   F1  | suporte | previstos")
    print("-" * w + "-+----------+--------+-------+---------+----------")
    for c, (p, r, f1, sup, prev) in res.items():
        print(f"{c:<{w}} |   {pct(p)}  |  {pct(r)} | {pct(f1)} |"
              f" {sup:7d} | {prev:9d}")
    validas = [v for v in res.values() if v[3] > 0]
    for nome, i in (("precisão", 0), ("recall", 1), ("F1", 2)):
        vals = [v[i] for v in validas if v[i] == v[i]]
        if vals:
            print(f"macro {nome}: {sum(vals) / len(vals):.1%}", end="   ")
    print()


def resumo_lixeira(amostras):
    """Erros com custos diferentes: compartimento errado x rejeição."""
    reais = [a for a in amostras if a[2] != REJEICAO]
    vazios = [a for a in amostras if a[2] == REJEICAO]

    certo = sum(1 for a in reais if a[4] == a[2])
    rejeitado = sum(1 for a in reais if a[4] == REJEICAO)
    errado = len(reais) - certo - rejeitado
    disparo_falso = sum(1 for a in vazios if a[4] != REJEICAO)

    total = len(amostras)
    acertos = sum(1 for a in amostras if a[4] == a[2])

    print("\n## Resumo para a lixeira\n")
    print(f"acurácia geral (por foto):  {acertos}/{total} = {div(acertos, total):.1%}")
    if reais:
        n = len(reais)
        print(f"itens reais: {n} fotos")
        print(f"  compartimento certo:      {certo:4d} = {div(certo, n):.1%}")
        print(f"  rejeição (incerto):       {rejeitado:4d} = {div(rejeitado, n):.1%}")
        print(f"  COMPARTIMENTO ERRADO:     {errado:4d} = {div(errado, n):.1%}")
        acionados = certo + errado
        if acionados:
            print(f"  acerto quando aciona:     {div(certo, acionados):.1%}"
                  "  (descartando as rejeições)")
    if vazios:
        n = len(vazios)
        print(f"prato vazio: {n} fotos")
        print(f"  DISPARO FALSO:            {disparo_falso:4d} = {div(disparo_falso, n):.1%}")


def resumo_item_vs_categoria(amostras):
    """
    O CLIP só escolhe entre os prompts (itens); o mapeamento item -> categoria
    é uma tabela estática. Mostra quantos erros do CLIP essa tabela absorve:
    item errado, mas da mesma categoria do item real.
    """
    total = len(amostras)
    ok_item = sum(1 for a in amostras if a[3] == a[1])
    ok_cat = sum(1 for a in amostras if a[4] == a[2])
    absorvidos = [a for a in amostras if a[3] != a[1] and a[4] == a[2]]

    print("\n## Item (CLIP) x categoria (mapeamento estático)\n")
    print(f"acurácia por item (CLIP):      {ok_item}/{total} = {div(ok_item, total):.1%}")
    print(f"acurácia por categoria:        {ok_cat}/{total} = {div(ok_cat, total):.1%}")
    print(f"erros do CLIP absorvidos:      {len(absorvidos)}"
          f" de {total - ok_item} = {div(len(absorvidos), total - ok_item):.1%}")
    trocas = Counter((a[1], a[3]) for a in absorvidos).most_common()
    for (real, prev), n in trocas:
        print(f"  {real} -> {prev}: {n}")


def resumo_por_pasta(amostras):
    print("\n## Por objeto\n")
    grupos = defaultdict(list)
    for a in amostras:
        grupos[a[0]].append(a)
    print("objeto                 | categoria  | acerto | previsões")
    print("-----------------------+------------+--------+----------")
    for pasta, grupo in grupos.items():
        cat = grupo[0][2]
        ok = sum(1 for a in grupo if a[4] == cat)
        prev = Counter(a[3] for a in grupo).most_common()
        texto = ", ".join(f"{k} {v}" for k, v in prev)
        print(f"{pasta:<22} | {cat:<10} | {ok:2d}/{len(grupo):<3d} | {texto}")


# = Main =======================================================================


class Tee:
    """Escreve em vários arquivos ao mesmo tempo (stdout + log)."""

    def __init__(self, *arquivos):
        self.arquivos = arquivos

    def write(self, texto):
        for a in self.arquivos:
            a.write(texto)

    def flush(self):
        for a in self.arquivos:
            a.flush()


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pasta", type=Path,
                    default=Path(__file__).resolve().parent)
    ap.add_argument("--itens", action="store_true",
                    help="mostra também a matriz e as métricas por item")
    ap.add_argument("--limiar", type=float, default=None,
                    help="limiar de confiança simulado (0 a 1)")
    args = ap.parse_args()

    # Tudo que vai para o stdout também vai para o arquivo `log` da pasta.
    log = open(args.pasta / "log", "w", encoding="utf-8")
    sys.stdout = Tee(sys.stdout, log)

    amostras = ler_amostras(args.pasta)
    if not amostras:
        sys.exit("nenhuma foto encontrada")
    if args.limiar is not None:
        amostras = aplicar_limiar(amostras, args.limiar)
        print(f"(limiar simulado: {args.limiar:.0%})")

    # -- Por categoria --------------------------------------------------------
    cats_extra = sorted({a[4] for a in amostras} - set(CATEGORIAS))
    colunas = CATEGORIAS + cats_extra
    m = matriz([(a[2], a[4]) for a in amostras], colunas, colunas)
    imprimir_matriz(m, colunas, colunas, "Matriz de confusão por categoria")
    imprimir_metricas(metricas_por_classe(m, [c for c in colunas if c != REJEICAO]))

    resumo_lixeira(amostras)
    resumo_item_vs_categoria(amostras)
    resumo_por_pasta(amostras)

    # -- Por item -------------------------------------------------------------
    if args.itens:
        linhas = list(dict.fromkeys(a[1] for a in amostras))
        colunas_i = linhas + sorted({a[3] for a in amostras} - set(linhas))
        mi = matriz([(a[1], a[3]) for a in amostras], colunas_i, colunas_i)
        imprimir_matriz(mi, linhas, colunas_i, "Matriz de confusão por item")
        imprimir_metricas(metricas_por_classe(
            mi, [c for c in colunas_i if c in linhas or c != "incerto"]))

    print("\nObs.: só os itens testados têm linha. A precisão considera apenas"
          " eles;\nprompts não testados podem reduzi-la na prática.")


if __name__ == "__main__":
    main()
