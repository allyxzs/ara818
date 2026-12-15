import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from mundos.cli import main as cli_main
from mundos.core import (BIOMAS, classificar_bioma, demo, fbm,
                         gazetteer_json, gazetteer_markdown, gerar_mundo,
                         gerar_nome, mapa_svg, ruido_de_valor, texto_demo)
from mundos.server import Handler


class TestRuidoEBiomas(unittest.TestCase):
    def test_ruido_deterministico_e_no_intervalo(self):
        for x, y in [(0.0, 0.0), (1.5, 2.25), (10.7, 3.1)]:
            v = ruido_de_valor(818, x, y)
            self.assertEqual(v, ruido_de_valor(818, x, y))
            self.assertTrue(0.0 <= v < 1.0)

    def test_ruido_muda_com_a_semente(self):
        self.assertNotEqual(ruido_de_valor(1, 2.5, 2.5),
                            ruido_de_valor(2, 2.5, 2.5))

    def test_fbm_no_intervalo(self):
        for i in range(20):
            self.assertTrue(0.0 <= fbm(7, i * 0.37, i * 0.19) <= 1.0)

    def test_classificacao_de_biomas(self):
        self.assertEqual(classificar_bioma(0.10, 0.5, 0.5), "D")
        self.assertEqual(classificar_bioma(0.38, 0.5, 0.5), "O")
        self.assertEqual(classificar_bioma(0.43, 0.5, 0.5), "P")
        self.assertEqual(classificar_bioma(0.90, 0.5, 0.5), "N")
        self.assertEqual(classificar_bioma(0.75, 0.5, 0.5), "M")
        self.assertEqual(classificar_bioma(0.55, 0.10, 0.80), "E")
        self.assertEqual(classificar_bioma(0.55, 0.90, 0.80), "J")
        self.assertEqual(classificar_bioma(0.55, 0.55, 0.10), "T")


class TestMundo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mundo = gerar_mundo(818)

    def test_mesma_semente_mesmo_mundo(self):
        outro = gerar_mundo(818)
        self.assertEqual(self.mundo.nome, outro.nome)
        self.assertEqual(self.mundo.biomas, outro.biomas)
        self.assertEqual([l.nome for l in self.mundo.lugares],
                         [l.nome for l in outro.lugares])

    def test_semente_diferente_mundo_diferente(self):
        self.assertNotEqual(self.mundo.biomas, gerar_mundo(42).biomas)

    def test_dimensoes_invalidas(self):
        with self.assertRaises(ValueError):
            gerar_mundo(1, largura=4)
        with self.assertRaises(ValueError):
            gerar_mundo(1, altura=500)

    def test_terra_firme_plausivel(self):
        self.assertTrue(0.15 < self.mundo.fracao_terra() < 0.75)
        cont = self.mundo.contagem_biomas()
        self.assertEqual(sum(cont.values()), 72 * 44)

    def test_lugares_nomeados_em_terra_e_espalhados(self):
        lugares = self.mundo.lugares
        self.assertEqual(len(lugares), 12)
        self.assertEqual(len({l.nome for l in lugares}), 12)
        self.assertEqual(lugares[0].tipo, "capital")
        for l in lugares:
            self.assertNotIn(self.mundo.biomas[l.y][l.x], ("D", "O"))
            self.assertTrue(l.lore)
        for i, a in enumerate(lugares):
            for b in lugares[i + 1:]:
                self.assertGreaterEqual(abs(a.x - b.x) + abs(a.y - b.y), 6)

    def test_faccoes_e_atribuicao(self):
        self.assertEqual(len(self.mundo.faccoes), 4)
        nomes = {f["nome"] for f in self.mundo.faccoes}
        for l in self.mundo.lugares:
            self.assertIn(l.faccao, nomes)
        for f in self.mundo.faccoes:
            self.assertTrue(f["lema"] and f["sede"])

    def test_cronologia_crescente(self):
        self.assertEqual(len(self.mundo.cronologia), 5)
        anos = [ev["ano"] for era in self.mundo.cronologia
                for ev in era["eventos"]]
        self.assertEqual(len(anos), 14)
        self.assertEqual(anos, sorted(anos))

    def test_nomes_silabicos(self):
        import random
        rng = random.Random(1)
        for _ in range(50):
            nome = gerar_nome(rng)
            self.assertTrue(nome[0].isupper() and len(nome) >= 3)


class TestExportacaoEDemo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mundo = gerar_mundo(818)

    def test_gazetteer_markdown(self):
        md = gazetteer_markdown(self.mundo)
        self.assertIn(f"# Gazetteer de {self.mundo.nome}", md)
        self.assertIn("## Lugares", md)
        self.assertIn("## Cronologia", md)
        for l in self.mundo.lugares:
            self.assertIn(l.nome, md)

    def test_gazetteer_json(self):
        dados = json.loads(gazetteer_json(self.mundo))
        self.assertEqual(dados["resumo"]["nome"], self.mundo.nome)
        self.assertEqual(len(dados["lugares"]), 12)
        self.assertNotIn("grade_biomas", dados)

    def test_mapa_svg_com_legenda_e_marcadores(self):
        svg = mapa_svg(self.mundo)
        self.assertEqual(svg, mapa_svg(gerar_mundo(818)))  # byte a byte
        self.assertIn(self.mundo.nome, svg)
        self.assertIn("Oceano profundo", svg)  # legenda
        for i, l in enumerate(self.mundo.lugares, 1):
            self.assertIn(f"{i}. {l.nome}", svg)

    def test_demo_valores_conferidos(self):
        d = demo()
        self.assertEqual(d["mundo"]["nome"], "Laugramath")
        self.assertEqual(d["mundo"]["fracao_terra"], 0.4176)
        self.assertEqual(d["mundo"]["lugares"], 12)
        self.assertEqual(d["mundo"]["faccoes"], 4)
        self.assertEqual(d["mundo"]["eventos"], 14)
        self.assertEqual(d["lugares"][0]["nome"], "Druvinmir")
        self.assertEqual(d["lugares"][0]["tipo"], "capital")
        self.assertIn("Laugramath", texto_demo())

    def test_cli_demo_gerar_lore_e_grafico(self):
        import io
        import tempfile
        from contextlib import redirect_stdout
        for argv in (["demo"], ["gerar", "--semente", "42"],
                     ["gerar", "--formato", "markdown"],
                     ["lore", "--semente", "42"]):
            saida = io.StringIO()
            with redirect_stdout(saida):
                self.assertEqual(cli_main(argv), 0)
            self.assertTrue(saida.getvalue().strip())
        with tempfile.TemporaryDirectory() as tmp:
            destino = str(Path(tmp) / "mapa.svg")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cli_main(["grafico", destino]), 0)
            self.assertEqual(Path(destino).read_text(encoding="utf-8"),
                             mapa_svg(gerar_mundo(818)))


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.porta = cls.servidor.server_address[1]
        cls.thread = threading.Thread(target=cls.servidor.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def _get(self, caminho):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.porta}{caminho}", timeout=10) as r:
            return r.status, r.read().decode("utf-8")

    def test_health_e_ui(self):
        status, corpo = self._get("/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(corpo)["ok"])
        status, corpo = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("Museu dos Mundos Possíveis", corpo)

    def test_mundo_e_lore(self):
        status, corpo = self._get("/api/mundo?semente=818")
        dados = json.loads(corpo)
        self.assertEqual(status, 200)
        self.assertEqual(dados["resumo"]["nome"], "Laugramath")
        self.assertEqual(len(dados["grade_biomas"]), 44)
        status, corpo = self._get("/api/lore?semente=818")
        self.assertEqual(len(json.loads(corpo)["cronologia"]), 5)

    def test_gazetteer_e_mapa(self):
        status, corpo = self._get("/api/gazetteer?semente=818&formato=md")
        self.assertIn("# Gazetteer de Laugramath", corpo)
        status, corpo = self._get("/api/mapa.svg?semente=818")
        self.assertTrue(corpo.startswith("<svg"))

    def test_post_gerar_e_erros(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/gerar",
            data=json.dumps({"semente": 42}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:
            self.assertEqual(json.loads(r.read())["resumo"]["semente"], 42)
        for caminho, esperado in (("/nada", 404),
                                  ("/api/mundo?semente=abc", 400),
                                  ("/api/gazetteer?formato=xml", 400)):
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                self._get(caminho)
            self.assertEqual(ctx.exception.code, esperado)


if __name__ == "__main__":
    unittest.main()
