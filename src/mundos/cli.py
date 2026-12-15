"""CLI do ARA 818 — Mundos Virtuais."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .core import (SEMENTE_DEMO, gazetteer_json, gazetteer_markdown,
                   gerar_mundo, mapa_svg, texto_demo)
from .server import PORTA, serve


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="ara818",
        description="ARA 818 — Mundos Virtuais: cenários exploráveis e "
                    "lore de mundos fictícios, gerados localmente.")
    p.add_argument("--version", action="version",
                   version=f"ara818 {__version__}")
    sub = p.add_subparsers(dest="comando")
    sub.add_parser("demo", help="demonstração offline determinística")
    g = sub.add_parser("grafico", help="gera o mapa SVG (assets/grafico.svg)")
    g.add_argument("arquivo", nargs="?", default="assets/grafico.svg")
    g.add_argument("--semente", type=int, default=SEMENTE_DEMO)
    s = sub.add_parser("serve", help=f"sobe a UI em 127.0.0.1:{PORTA}")
    s.add_argument("--porta", type=int, default=PORTA)
    ger = sub.add_parser("gerar", help="gera um mundo a partir da semente")
    ger.add_argument("--semente", type=int, default=SEMENTE_DEMO)
    ger.add_argument("--largura", type=int, default=72)
    ger.add_argument("--altura", type=int, default=44)
    ger.add_argument("--formato", choices=["texto", "json", "markdown", "svg"],
                     default="texto")
    lo = sub.add_parser("lore", help="facções e cronologia do mundo")
    lo.add_argument("--semente", type=int, default=SEMENTE_DEMO)
    return p


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.comando in (None, "demo"):
            print(texto_demo(), end="")
        elif args.comando == "grafico":
            destino = Path(args.arquivo)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(mapa_svg(gerar_mundo(args.semente)),
                               encoding="utf-8")
            print(f"mapa gravado em {destino}")
        elif args.comando == "serve":
            serve(args.porta)
        elif args.comando == "gerar":
            mundo = gerar_mundo(args.semente, args.largura, args.altura)
            if args.formato == "json":
                print(gazetteer_json(mundo), end="")
            elif args.formato == "markdown":
                print(gazetteer_markdown(mundo), end="")
            elif args.formato == "svg":
                print(mapa_svg(mundo), end="")
            else:
                r = mundo.resumo()
                print(f"{mundo.nome} (semente {mundo.semente}) — terra firme "
                      f"{r['fracao_terra'] * 100:.1f}%, {r['lugares']} "
                      f"lugares, {r['faccoes']} facções, {r['eventos']} "
                      f"eventos")
                for i, lugar in enumerate(mundo.lugares, 1):
                    print(f"  {i:2d}. {lugar.nome} — {lugar.tipo} "
                          f"({lugar.x}, {lugar.y})")
        elif args.comando == "lore":
            mundo = gerar_mundo(args.semente)
            print(f"Lore de {mundo.nome} (semente {mundo.semente})")
            for f in mundo.faccoes:
                print(f"  {f['nome']} (sede {f['sede']}; {f['oficio']}) "
                      f"— “{f['lema']}”")
            for era in mundo.cronologia:
                print(era["era"])
                for ev in era["eventos"]:
                    print(f"  {ev['ano']:>5} — {ev['texto']}")
    except ValueError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
