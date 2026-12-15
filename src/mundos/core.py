"""Núcleo do ARA 818 — Mundos Virtuais.

Geração procedural determinística de mundos fictícios exploráveis:
ruído de valor próprio (value noise + fBm), mapa de elevação/umidade,
biomas, lugares nomeados por gerador silábico, facções, cronologia de
eras/eventos, gazetteer exportável (Markdown/JSON) e mapa SVG com
legenda e marcadores. Só biblioteca padrão; nada sai da máquina.
"""
from __future__ import annotations

import json
import math
import random
from collections import Counter
from dataclasses import dataclass, field

SEMENTE_DEMO = 818
LARGURA_PADRAO = 72
ALTURA_PADRAO = 44
NIVEL_DO_MAR = 0.42

# código -> (nome, cor)
BIOMAS = {
    "D": ("Oceano profundo", "#173f63"),
    "O": ("Mar", "#2e6f9e"),
    "P": ("Praia", "#e4cf9a"),
    "E": ("Deserto", "#d9a95c"),
    "S": ("Savana", "#b5a558"),
    "G": ("Pradaria", "#7fae56"),
    "F": ("Floresta", "#3e7d46"),
    "J": ("Selva", "#1f6b4a"),
    "B": ("Brejo", "#5d7d5a"),
    "T": ("Tundra", "#a8b39a"),
    "M": ("Montanha", "#8a7a68"),
    "N": ("Neve eterna", "#eef2f2"),
}

_ONSETS = ["", "b", "br", "d", "dr", "f", "g", "gr", "k", "l", "m", "n",
           "r", "s", "t", "v", "z", "th", "sh", "v", "l", "r"]
_NUCLEOS = ["a", "e", "i", "o", "u", "a", "e", "o", "ia", "au"]
_CODAS = ["", "", "", "", "l", "n", "r", "s", "m"]
_SUFIXOS_LUGAR = ["", "", "", "ara", "ia", "or", "en", "ath", "mir", "dor",
                  "gard", "holm", "vik", "stad", "polis", "terra"]


def _hash2(semente: int, ix: int, iy: int) -> float:
    """Hash inteiro determinístico (splitmix64) -> float em [0, 1)."""
    x = (semente * 0x9E3779B97F4A7C15 + ix * 0xBF58476D1CE4E5B9
         + iy * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    x ^= x >> 30
    x = (x * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    x ^= x >> 27
    x = (x * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    x ^= x >> 31
    return x / 18446744073709551616.0


def _suave(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def ruido_de_valor(semente: int, x: float, y: float) -> float:
    """Value noise 2D com interpolação suave entre pontos da grade."""
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = _suave(x - ix), _suave(y - iy)
    a = _hash2(semente, ix, iy)
    b = _hash2(semente, ix + 1, iy)
    c = _hash2(semente, ix, iy + 1)
    d = _hash2(semente, ix + 1, iy + 1)
    return (a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy)


def fbm(semente: int, x: float, y: float, oitavas: int = 5) -> float:
    """Soma de oitavas de ruído (fBm), normalizada para ~[0, 1]."""
    total, amp, soma_amp, freq = 0.0, 1.0, 0.0, 1.0
    for o in range(oitavas):
        total += amp * ruido_de_valor(semente + o * 101, x * freq, y * freq)
        soma_amp += amp
        amp *= 0.5
        freq *= 2.03
    return total / soma_amp


def gerar_nome(rng: random.Random, silabas: int | None = None) -> str:
    n = silabas or rng.choice([2, 2, 3])
    nome = "".join(rng.choice(_ONSETS) + rng.choice(_NUCLEOS)
                   + rng.choice(_CODAS) for _ in range(n))
    nome = nome.replace("aa", "a").replace("ee", "e")
    return nome.capitalize()


def nome_de_lugar(rng: random.Random) -> str:
    for _ in range(40):
        base = gerar_nome(rng, rng.choice([2, 2, 3]))
        sufixo = rng.choice(_SUFIXOS_LUGAR)
        if sufixo and not base.lower().endswith(sufixo):
            base += sufixo
        if 4 <= len(base) <= 11:
            return base
    return base[:11]


def classificar_bioma(elev: float, umidade: float, temp: float) -> str:
    if elev < NIVEL_DO_MAR - 0.09:
        return "D"
    if elev < NIVEL_DO_MAR:
        return "O"
    if elev < NIVEL_DO_MAR + 0.018:
        return "P"
    if elev > 0.80:
        return "N"
    if elev > 0.68:
        return "M"
    if temp < 0.18:
        return "T"
    if umidade > 0.72 and elev < NIVEL_DO_MAR + 0.06 and temp > 0.45:
        return "B"
    if umidade < 0.30:
        return "E" if temp > 0.45 else "S"
    if umidade < 0.45:
        return "S" if temp > 0.55 else "G"
    if umidade < 0.62:
        return "G" if temp < 0.40 else "F"
    return "J" if temp > 0.62 else "F"


@dataclass
class Lugar:
    nome: str
    tipo: str
    x: int
    y: int
    bioma: str
    elevacao: float
    faccao: str = ""
    lore: str = ""

    def para_dict(self) -> dict:
        return {"nome": self.nome, "tipo": self.tipo, "x": self.x, "y": self.y,
                "bioma": BIOMAS[self.bioma][0], "codigo_bioma": self.bioma,
                "elevacao": round(self.elevacao, 3), "faccao": self.faccao,
                "lore": self.lore}


@dataclass
class Mundo:
    semente: int
    largura: int
    altura: int
    nome: str
    elevacao: list = field(default_factory=list)   # list[list[float]]
    umidade: list = field(default_factory=list)
    biomas: list = field(default_factory=list)     # list[str] por linha
    lugares: list = field(default_factory=list)
    faccoes: list = field(default_factory=list)
    cronologia: list = field(default_factory=list)

    @property
    def celulas(self) -> int:
        return self.largura * self.altura

    def contagem_biomas(self) -> Counter:
        return Counter("".join(self.biomas))

    def fracao_terra(self) -> float:
        c = self.contagem_biomas()
        return (self.celulas - c.get("D", 0) - c.get("O", 0)) / self.celulas

    def ponto_mais_alto(self) -> tuple:
        melhor = max(((self.elevacao[y][x], x, y)
                      for y in range(self.altura) for x in range(self.largura)))
        return melhor  # (elevacao, x, y)

    def resumo(self) -> dict:
        cont = self.contagem_biomas()
        elev, hx, hy = self.ponto_mais_alto()
        return {
            "nome": self.nome, "semente": self.semente,
            "largura": self.largura, "altura": self.altura,
            "fracao_terra": round(self.fracao_terra(), 4),
            "biomas": {BIOMAS[k][0]: cont.get(k, 0) for k in BIOMAS
                       if cont.get(k, 0)},
            "ponto_mais_alto": {"elevacao": round(elev, 3), "x": hx, "y": hy},
            "lugares": len(self.lugares), "faccoes": len(self.faccoes),
            "eventos": sum(len(e["eventos"]) for e in self.cronologia),
        }

    def para_dict(self, com_grade: bool = True) -> dict:
        d = {"resumo": self.resumo(),
             "lugares": [l.para_dict() for l in self.lugares],
             "faccoes": self.faccoes, "cronologia": self.cronologia}
        if com_grade:
            d["grade_biomas"] = self.biomas
            d["grade_elevacao"] = [
                "".join("0123456789abcdef"[min(15, int(v * 16))]
                        for v in linha) for linha in self.elevacao]
            d["cores_biomas"] = {k: {"nome": v[0], "cor": v[1]}
                                 for k, v in BIOMAS.items()}
        return d


_TIPOS_POR_BIOMA = {
    "P": "porto", "E": "oásis", "S": "aldeia", "G": "vila", "F": "aldeia",
    "J": "templo", "B": "palafita", "T": "posto avançado", "M": "fortaleza",
    "N": "santuário", "O": "ilha", "D": "ilha",
}
_TIPOS_ESPECIAIS = ["torre de vigia", "ruína antiga",
                    "mercado livre", "biblioteca", "mina"]

_LEMAS = ["O mapa mente; a estrada, não.", "Guardamos a maré e o nome.",
          "Quem planta pedra colhe muralha.", "A memória é o nosso porto.",
          "Nem todo caminho quer ser achado.", "O vento assina por nós.",
          "Ferro, sal e juramento.", "A noite também tem dono."]
_TRAITS = ["mercadores e cartógrafos", "guardiões de fronteira",
           "peregrinos e arquivistas", "ferreiros e mineradores",
           "navegadores e faroleiros", "pastores e batedores"]


def _lore_do_lugar(rng, lugar: Lugar, nome_mundo: str) -> str:
    modelos = [
        "{nome} nasceu onde {bioma} encontra o caminho dos viajantes de "
        "{mundo}; dizem que suas pedras guardam o nome de quem primeiro "
        "acendeu fogo ali.",
        "Quem chega a {nome} ({tipo} em terra de {bioma}) ouve primeiro o "
        "sino e só depois vê as casas. A lore local jura que o sino toca "
        "sozinho na véspera de tempestade.",
        "{nome} é {tipo} de {bioma} e ponto de pouso obrigatório: ali se "
        "trocam mapas, sal e histórias — e nenhuma história sai igual à "
        "que entrou.",
        "Os cronistas de {mundo} divergem sobre {nome}: metade diz que foi "
        "fundada por exilados, metade que os exilados é que foram fundados "
        "por ela. O {tipo} segue de pé, em {bioma}, sem se explicar.",
    ]
    return rng.choice(modelos).format(
        nome=lugar.nome, tipo=lugar.tipo, mundo=nome_mundo,
        bioma=BIOMAS[lugar.bioma][0].lower())


def gerar_mundo(semente: int = SEMENTE_DEMO, largura: int = LARGURA_PADRAO,
                altura: int = ALTURA_PADRAO) -> Mundo:
    if not (16 <= largura <= 200 and 12 <= altura <= 140):
        raise ValueError("dimensões fora do intervalo (16–200 x 12–140)")
    rng = random.Random(semente * 7919 + 13)
    nome = nome_de_lugar(rng)
    elevacao, umidade, biomas = [], [], []
    for y in range(altura):
        linha_e, linha_u, linha_b = [], [], []
        for x in range(largura):
            nx, ny = x / largura, y / altura
            # queda radial: continente cercado de oceano
            dx, dy = (nx - 0.5) * 2.0, (ny - 0.5) * 2.0
            queda = max(0.0, (dx * dx + dy * dy) - 0.25) * 0.55
            e = fbm(semente, nx * 4.2, ny * 4.2, 5) * 1.15 - queda + 0.02
            e = min(0.99, max(0.0, e))
            u = min(0.99, max(0.01, (fbm(semente + 99991, nx * 3.4 + 7.3, ny * 3.4 + 2.1, 4) - 0.5) * 1.7 + 0.5))
            temp = 1.0 - abs(ny - 0.5) * 1.5 - max(0.0, e - 0.55) * 1.1
            linha_e.append(round(e, 4))
            linha_u.append(round(u, 4))
            linha_b.append(classificar_bioma(e, u, temp))
        elevacao.append(linha_e)
        umidade.append(linha_u)
        biomas.append("".join(linha_b))

    mundo = Mundo(semente, largura, altura, nome, elevacao, umidade, biomas)
    mundo.lugares = _escolher_lugares(mundo, rng)
    mundo.faccoes = _gerar_faccoes(mundo, rng)
    _atribuir_faccoes(mundo)
    for i, lugar in enumerate(mundo.lugares):
        lugar.lore = _lore_do_lugar(random.Random(semente * 31 + i * 17),
                                    lugar, nome)
    mundo.cronologia = _gerar_cronologia(mundo, rng)
    return mundo


def _escolher_lugares(mundo: Mundo, rng: random.Random,
                      quantos: int = 12) -> list:
    candidatos = []
    for y in range(1, mundo.altura - 1):
        for x in range(1, mundo.largura - 1):
            b = mundo.biomas[y][x]
            if b in ("D", "O"):
                continue
            costa = any(mundo.biomas[y + dy][x + dx] in ("O", "D")
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            # pico local ou costa valem mais; ruído determinístico desempata
            pico = mundo.elevacao[y][x] >= max(
                mundo.elevacao[y + dy][x + dx]
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            bonus = {"P": 0.08, "G": 0.22, "F": 0.16, "S": 0.10, "J": 0.04,
                     "B": 0.0, "E": -0.05, "T": -0.12, "M": -0.10,
                     "N": -0.45}.get(b, 0)
            pontos = (bonus + (0.28 if costa else 0)
                      + (0.10 if pico and b in ("M", "N") else 0)
                      - abs(mundo.elevacao[y][x] - 0.55) * 0.5
                      + _hash2(mundo.semente + 555, x, y) * 0.35
                      - (abs(x / mundo.largura - 0.5) + abs(y / mundo.altura - 0.5)) * 0.25)
            candidatos.append((pontos, x, y))
    escolhidos, usados = [], set()
    distancia_min = max(6, mundo.largura // 8)
    while len(escolhidos) < quantos and candidatos:
        cont_bioma = Counter(l.bioma for l in escolhidos)
        def ajustado(c):
            _, cx, cy = c
            return c[0] - 0.22 * cont_bioma.get(mundo.biomas[cy][cx], 0)
        candidatos.sort(key=ajustado, reverse=True)
        _, x, y = candidatos.pop(0)
        if any(abs(x - l.x) + abs(y - l.y) < distancia_min
               for l in escolhidos):
            continue
        b = mundo.biomas[y][x]
        tipo = _TIPOS_POR_BIOMA[b]
        if len(escolhidos) == 0:
            tipo = "capital"
        elif len(escolhidos) % 4 == 3:
            tipo = _TIPOS_ESPECIAIS[len(escolhidos) // 4 % len(_TIPOS_ESPECIAIS)]
        nome = nome_de_lugar(rng)
        while nome in usados:
            nome = nome_de_lugar(rng)
        usados.add(nome)
        escolhidos.append(Lugar(nome, tipo, x, y, b, mundo.elevacao[y][x]))
    return escolhidos


def _gerar_faccoes(mundo: Mundo, rng: random.Random, quantas: int = 4) -> list:
    sedes = [mundo.lugares[0]]
    while len(sedes) < min(quantas, len(mundo.lugares)):
        sedes.append(max(
            (l for l in mundo.lugares if l not in sedes),
            key=lambda l: min(abs(l.x - s.x) + abs(l.y - s.y)
                              for s in sedes)))
    faccoes = []
    for sede in sedes:
        nome = rng.choice(["Casa", "Ordem", "Liga", "Clã", "Companhia"]) \
            + " " + gerar_nome(rng, 2)
        faccoes.append({"nome": nome, "sede": sede.nome,
                        "lema": rng.choice(_LEMAS),
                        "oficio": rng.choice(_TRAITS),
                        "x": sede.x, "y": sede.y})
    return faccoes


def _atribuir_faccoes(mundo: Mundo) -> None:
    for lugar in mundo.lugares:
        perto = min(mundo.faccoes,
                    key=lambda f: abs(f["x"] - lugar.x) + abs(f["y"] - lugar.y))
        lugar.faccao = perto["nome"]


_ERAS = ["Era da Chegada", "Era das Muralhas", "Era do Sal e do Ferro",
         "Era dos Mapas", "Era Presente"]
_EVENTOS = [
    "Fundação de {lugar} por {faccao}, registrada em tábuas de argila.",
    "A Grande Maré redesenha a costa perto de {lugar}; {faccao} ergue o farol.",
    "Tratado de {lugar}: {faccao} e vizinhos dividem estradas e poços.",
    "Incêndio e reconstrução de {lugar}; nasce o arquivo de mapas.",
    "Expedição de {faccao} cruza o interior e nomeia o caminho até {lugar}.",
    "Cerco breve de {lugar}, encerrado por casamento e fome, nessa ordem.",
    "Descoberta das ruínas sob {lugar}; {faccao} sela a entrada com cera e lei.",
    "A Feira dos Três Rios começa em {lugar} e não para mais.",
]


def _gerar_cronologia(mundo: Mundo, rng: random.Random) -> list:
    cronologia, ano = [], -1400
    for i, era in enumerate(_ERAS):
        eventos = []
        for _ in range(3 if i < len(_ERAS) - 1 else 2):
            ano += rng.randint(60, 220)
            lugar = rng.choice(mundo.lugares)
            faccao = rng.choice(mundo.faccoes)
            eventos.append({
                "ano": ano,
                "texto": rng.choice(_EVENTOS).format(
                    lugar=lugar.nome, faccao=faccao["nome"])})
        cronologia.append({"era": era, "eventos": eventos})
    return cronologia


def gazetteer_markdown(mundo: Mundo) -> str:
    r = mundo.resumo()
    linhas = [f"# Gazetteer de {mundo.nome}", "",
              f"Mundo gerado proceduralmente (semente {mundo.semente}, "
              f"grade {mundo.largura}×{mundo.altura}). Terra firme: "
              f"{r['fracao_terra'] * 100:.1f}% do mapa. Ponto mais alto: "
              f"{r['ponto_mais_alto']['elevacao']:.3f} em "
              f"({r['ponto_mais_alto']['x']}, {r['ponto_mais_alto']['y']}).",
              "", "## Biomas", ""]
    for nome_b, qtd in sorted(r["biomas"].items(), key=lambda kv: -kv[1]):
        linhas.append(f"- {nome_b}: {qtd} células "
                      f"({qtd / mundo.celulas * 100:.1f}%)")
    linhas += ["", "## Lugares", ""]
    for l in mundo.lugares:
        linhas.append(f"### {l.nome} — {l.tipo}")
        linhas.append(f"- Posição ({l.x}, {l.y}) · {BIOMAS[l.bioma][0]} · "
                      f"elevação {l.elevacao:.3f} · {l.faccao}")
        linhas.append(f"- {l.lore}")
        linhas.append("")
    linhas += ["## Facções", ""]
    for f in mundo.faccoes:
        linhas.append(f"- **{f['nome']}** (sede: {f['sede']}; {f['oficio']}) "
                      f"— “{f['lema']}”")
    linhas += ["", "## Cronologia", ""]
    for era in mundo.cronologia:
        linhas.append(f"### {era['era']}")
        for ev in era["eventos"]:
            linhas.append(f"- **{ev['ano']}** — {ev['texto']}")
        linhas.append("")
    return "\n".join(linhas).rstrip() + "\n"


def gazetteer_json(mundo: Mundo) -> str:
    return json.dumps(mundo.para_dict(com_grade=False),
                      ensure_ascii=False, indent=2) + "\n"


def mapa_svg(mundo: Mundo, largura_px: int = 864) -> str:
    """Mapa SVG do mundo: células de bioma (RLE por linha), legenda e
    marcadores numerados dos lugares. Determinístico byte a byte."""
    cel = largura_px // mundo.largura
    mapa_l, mapa_a = cel * mundo.largura, cel * mundo.altura
    legenda_a = 118
    total_a = mapa_a + legenda_a + 44
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{mapa_l}" '
         f'height="{total_a}" viewBox="0 0 {mapa_l} {total_a}" '
         f'font-family="Georgia, serif">',
         f'<rect width="{mapa_l}" height="{total_a}" fill="#f3ead6"/>',
         f'<text x="{mapa_l // 2}" y="28" text-anchor="middle" '
         f'font-size="22" fill="#3a2c18">{mundo.nome} — semente '
         f'{mundo.semente}</text>']
    topo = 40
    for y, linha in enumerate(mundo.biomas):
        x = 0
        while x < mundo.largura:
            x2 = x
            while x2 + 1 < mundo.largura and linha[x2 + 1] == linha[x]:
                x2 += 1
            p.append(f'<rect x="{x * cel}" y="{topo + y * cel}" '
                     f'width="{(x2 - x + 1) * cel}" height="{cel}" '
                     f'fill="{BIOMAS[linha[x]][1]}"/>')
            x = x2 + 1
    # sombreamento de elevação nas células altas
    for y in range(mundo.altura):
        for x in range(mundo.largura):
            if mundo.biomas[y][x] in ("M", "N"):
                cx, cy = x * cel + cel // 2, topo + y * cel + cel
                p.append(f'<path d="M{cx - cel // 2} {cy} L{cx} {cy - cel} '
                         f'L{cx + cel // 2} {cy} Z" fill="#00000022"/>')
    for i, l in enumerate(mundo.lugares, 1):
        cx, cy = l.x * cel + cel // 2, topo + l.y * cel + cel // 2
        p.append(f'<g><title>{i}. {l.nome} ({l.tipo})</title>'
                 f'<circle cx="{cx}" cy="{cy}" r="8" fill="#b8862f" '
                 f'stroke="#fff8e6" stroke-width="2"/>'
                 f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" '
                 f'font-size="10" fill="#fff8e6">{i}</text></g>')
    ly = topo + mapa_a + 24
    presentes = [k for k in BIOMAS if k in mundo.contagem_biomas()]
    por_linha = 4
    col_w = mapa_l // por_linha
    for i, k in enumerate(presentes):
        lx = (i % por_linha) * col_w + 12
        yy = ly + (i // por_linha) * 24
        p.append(f'<rect x="{lx}" y="{yy - 11}" width="14" height="14" '
                 f'fill="{BIOMAS[k][1]}" stroke="#3a2c1866"/>'
                 f'<text x="{lx + 20}" y="{yy + 1}" font-size="13" '
                 f'fill="#3a2c18">{BIOMAS[k][0]}</text>')
    p.append("</svg>")
    return "\n".join(p) + "\n"


def demo() -> dict:
    mundo = gerar_mundo()
    return {"mundo": mundo.resumo(),
            "lugares": [l.para_dict() for l in mundo.lugares],
            "faccoes": mundo.faccoes, "cronologia": mundo.cronologia}


def texto_demo() -> str:
    mundo = gerar_mundo()
    r = mundo.resumo()
    linhas = [f"ARA 818 — Mundos Virtuais · demo offline (semente "
              f"{SEMENTE_DEMO})",
              f"Mundo: {mundo.nome} · grade {mundo.largura}×{mundo.altura} · "
              f"terra firme {r['fracao_terra'] * 100:.1f}%",
              f"Ponto mais alto: {r['ponto_mais_alto']['elevacao']:.3f} em "
              f"({r['ponto_mais_alto']['x']}, {r['ponto_mais_alto']['y']})",
              "Biomas: " + ", ".join(
                  f"{k} {v}" for k, v in sorted(r["biomas"].items(),
                                                key=lambda kv: -kv[1])),
              f"Lugares ({len(mundo.lugares)}):"]
    for i, l in enumerate(mundo.lugares, 1):
        linhas.append(f"  {i:2d}. {l.nome} — {l.tipo}, "
                      f"{BIOMAS[l.bioma][0].lower()} ({l.x}, {l.y}), "
                      f"{l.faccao}")
    linhas.append(f"Facções ({len(mundo.faccoes)}):")
    for f in mundo.faccoes:
        linhas.append(f"  {f['nome']} (sede {f['sede']}) — “{f['lema']}”")
    linhas.append(f"Cronologia: {len(mundo.cronologia)} eras, "
                  f"{r['eventos']} eventos "
                  f"({mundo.cronologia[0]['eventos'][0]['ano']} a "
                  f"{mundo.cronologia[-1]['eventos'][-1]['ano']})")
    return "\n".join(linhas) + "\n"
