"""Servidor HTTP local do ARA 818 (só 127.0.0.1:8180)."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import __version__
from .core import (SEMENTE_DEMO, demo, gazetteer_json, gazetteer_markdown,
                   gerar_mundo, mapa_svg)
from .web import HTML

PORTA = 8180


def _inteiro(params: dict, nome: str, padrao: int) -> int:
    bruto = params.get(nome, [None])[0]
    if bruto is None:
        return padrao
    return int(bruto)  # ValueError vira 400 no handler


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # silêncio no terminal
        pass

    def _enviar(self, status: int, corpo: bytes, tipo: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _json(self, status: int, dados) -> None:
        self._enviar(status, json.dumps(dados, ensure_ascii=False).encode(),
                     "application/json; charset=utf-8")

    def _mundo_dos_params(self, params):
        return gerar_mundo(_inteiro(params, "semente", SEMENTE_DEMO),
                           _inteiro(params, "largura", 72),
                           _inteiro(params, "altura", 44))

    def do_GET(self):
        url = urlparse(self.path)
        params = parse_qs(url.query)
        try:
            if url.path == "/":
                self._enviar(200, HTML.encode(), "text/html; charset=utf-8")
            elif url.path == "/api/health":
                self._json(200, {"ok": True, "agente": "ara818",
                                 "versao": __version__})
            elif url.path == "/api/demo":
                self._json(200, demo())
            elif url.path == "/api/mundo":
                self._json(200, self._mundo_dos_params(params).para_dict())
            elif url.path == "/api/lore":
                mundo = self._mundo_dos_params(params)
                self._json(200, {"nome": mundo.nome,
                                 "faccoes": mundo.faccoes,
                                 "cronologia": mundo.cronologia,
                                 "lugares": [l.para_dict()
                                             for l in mundo.lugares]})
            elif url.path == "/api/gazetteer":
                mundo = self._mundo_dos_params(params)
                formato = params.get("formato", ["md"])[0]
                if formato == "json":
                    self._enviar(200, gazetteer_json(mundo).encode(),
                                 "application/json; charset=utf-8")
                elif formato == "md":
                    self._enviar(200, gazetteer_markdown(mundo).encode(),
                                 "text/markdown; charset=utf-8")
                else:
                    self._json(400, {"erro": "formato deve ser md ou json"})
            elif url.path == "/api/mapa.svg":
                mundo = self._mundo_dos_params(params)
                self._enviar(200, mapa_svg(mundo).encode(),
                             "image/svg+xml; charset=utf-8")
            else:
                self._json(404, {"erro": "rota não encontrada"})
        except ValueError as exc:
            self._json(400, {"erro": str(exc)})

    def do_POST(self):
        url = urlparse(self.path)
        if url.path != "/api/gerar":
            self._json(404, {"erro": "rota não encontrada"})
            return
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
            corpo = json.loads(self.rfile.read(tamanho) or b"{}")
            mundo = gerar_mundo(int(corpo.get("semente", SEMENTE_DEMO)),
                                int(corpo.get("largura", 72)),
                                int(corpo.get("altura", 44)))
            self._json(200, mundo.para_dict())
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self._json(400, {"erro": str(exc)})

    def do_PUT(self):
        self._json(405, {"erro": "método não permitido"})

    do_DELETE = do_PUT
    do_PATCH = do_PUT


def serve(porta: int = PORTA) -> None:
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Handler)
    print(f"ARA 818 — Mundos Virtuais em http://127.0.0.1:{porta} "
          f"(só localhost; Ctrl+C para sair)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
