#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) com PIL.

Desenha o mesmo objeto da UI — diorama em caixa de vidro de museu —
com os dados reais da demo (semente 818): mapa de biomas projetado na
maquete, alfinetes numerados, placa de latão e cartaz com a lore da
capital. No GIF, a lupa passeia pelos alfinetes.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from mundos.core import BIOMAS, gerar_mundo  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
L, A = 820, 460


def fonte(tamanho, negrito=False):
    nomes = ["DejaVuSerif-Bold.ttf" if negrito else "DejaVuSerif.ttf",
             "DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"]
    for nome in nomes:
        for base in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/"):
            try:
                return ImageFont.truetype(base + nome, tamanho)
            except OSError:
                continue
    return ImageFont.load_default()


def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


# cantos da maquete (trapézio em perspectiva)
CANTOS = [(120, 118), (548, 118), (600, 332), (68, 332)]


def projetar(u, v):
    """Bilinear nos cantos da maquete: u,v em [0,1]."""
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = CANTOS
    topo = (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u)
    base = (x3 + (x2 - x3) * u, y3 + (y2 - y3) * u)
    return (topo[0] + (base[0] - topo[0]) * v,
            topo[1] + (base[1] - topo[1]) * v)


def quadro(mundo, passo):
    img = Image.new("RGB", (L, A), (28, 38, 32))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(A):  # parede com vinheta de foco de museu
        t = y / A
        d.line([(0, y), (L, y)],
               fill=(int(52 - 26 * t), int(68 - 32 * t), int(56 - 26 * t)))
    d.polygon([(300, 0), (520, 0), (640, 360), (40, 360)],
              fill=(255, 238, 180, 26))
    d.text((L // 2, 26), "MUSEU DOS MUNDOS POSSÍVEIS · SALA 818",
           font=fonte(15), fill=(205, 191, 154), anchor="mm")
    # caixa de madeira e vidro
    d.rounded_rectangle([44, 92, 624, 402], 8, fill=(52, 38, 22),
                        outline=(107, 84, 51), width=3)
    d.rectangle([58, 104, 610, 348], fill=(16, 29, 36), outline=(138, 106, 51),
                width=3)
    # maquete: células de bioma projetadas
    larg, alt = mundo.largura, mundo.altura
    for y in range(alt):
        for x in range(larg):
            cor = hex_rgb(BIOMAS[mundo.biomas[y][x]][1])
            pts = [projetar(x / larg, y / alt), projetar((x + 1) / larg, y / alt),
                   projetar((x + 1) / larg, (y + 1) / alt),
                   projetar(x / larg, (y + 1) / alt)]
            d.polygon(pts, fill=cor)
    for y in range(alt):  # montanhas em relevo
        for x in range(larg):
            if mundo.biomas[y][x] in ("M", "N"):
                cx, cy = projetar((x + 0.5) / larg, (y + 1) / alt)
                h = 7 + mundo.elevacao[y][x] * 8
                d.polygon([(cx - 5, cy), (cx, cy - h), (cx + 5, cy)],
                          fill=(0, 0, 0, 70))
    # alfinetes numerados
    for i, lugar in enumerate(mundo.lugares, 1):
        cx, cy = projetar((lugar.x + 0.5) / larg, (lugar.y + 0.5) / alt)
        ativo = (passo % len(mundo.lugares)) == i - 1
        if ativo:
            r = 13 + (passo % 3) * 3
            d.ellipse([cx - r, cy - r, cx + r, cy + r],
                      outline=(214, 69, 51), width=3)
        d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8],
                  fill=(214, 69, 51) if ativo else (184, 134, 47),
                  outline=(255, 248, 230), width=2)
        d.text((cx, cy), str(i), font=fonte(10, True), fill=(255, 248, 230),
               anchor="mm")
    # reflexos do vidro
    d.polygon([(150, 104), (260, 104), (150, 348), (80, 348)],
              fill=(255, 255, 255, 26))
    d.polygon([(470, 104), (520, 104), (430, 348), (400, 348)],
              fill=(255, 255, 255, 16))
    # lupa passeando pelo alfinete ativo
    lugar = mundo.lugares[passo % len(mundo.lugares)]
    cx, cy = projetar((lugar.x + 0.5) / larg, (lugar.y + 0.5) / alt)
    lx, ly = cx + 34, cy - 34
    d.line([(lx + 26, ly + 26), (lx + 62, ly + 62)], fill=(76, 55, 23), width=11)
    d.ellipse([lx - 38, ly - 38, lx + 38, ly + 38],
              fill=(210, 235, 240, 40), outline=(138, 106, 51), width=7)
    # pedestal e placa de latão
    d.rectangle([44, 356, 624, 402], fill=(66, 48, 26))
    d.line([(44, 356), (624, 356)], fill=(138, 106, 51), width=3)
    d.rounded_rectangle([164, 362, 504, 396], 4, fill=(200, 164, 82),
                        outline=(122, 95, 36), width=2)
    r = mundo.resumo()
    d.text((334, 373), mundo.nome, font=fonte(17, True), fill=(51, 38, 14),
           anchor="mm")
    d.text((334, 390),
           f"semente {mundo.semente} · terra firme "
           f"{r['fracao_terra'] * 100:.1f}% · {r['lugares']} lugares",
           font=fonte(11), fill=(51, 38, 14), anchor="mm")
    # cartaz de parede com a lore do lugar ativo
    d.rounded_rectangle([642, 92, 798, 402], 4, fill=(246, 239, 219))
    d.rectangle([642, 92, 798, 104], fill=(138, 106, 51))
    d.text((656, 118), "CARTAZ DA PEÇA", font=fonte(10), fill=(138, 106, 51))
    d.text((656, 140), f"{passo % len(mundo.lugares) + 1}. {lugar.nome}",
           font=fonte(19, True), fill=(58, 44, 24))
    d.text((656, 162), f"{lugar.tipo} · {BIOMAS[lugar.bioma][0].lower()}",
           font=fonte(12), fill=(107, 84, 51))
    d.text((656, 180), lugar.faccao, font=fonte(12), fill=(107, 84, 51))
    palavras, linhas, atual = lugar.lore.split(), [], ""
    for palavra in palavras:
        if d.textlength(atual + " " + palavra, font=fonte(12.5)) > 128 and atual:
            linhas.append(atual)
            atual = palavra
        else:
            atual = (atual + " " + palavra).strip()
    if atual:
        linhas.append(atual)
    for i, linha in enumerate(linhas[:11]):
        d.text((656, 206 + i * 17), linha, font=fonte(12.5), fill=(58, 44, 24))
    d.text((L // 2, 432), "ARA 818 — Mundos Virtuais · geração procedural local",
           font=fonte(13), fill=(160, 176, 160), anchor="mm")
    return img


def main():
    mundo = gerar_mundo()
    assets = RAIZ / "assets"
    assets.mkdir(exist_ok=True)
    quadro(mundo, 0).save(assets / "print.png")
    quadros = [quadro(mundo, i) for i in range(12)]
    quadros[0].save(assets / "demo.gif", save_all=True,
                    append_images=quadros[1:], duration=650, loop=0)
    print("assets/print.png e assets/demo.gif gerados (820x460, 12 quadros)")


if __name__ == "__main__":
    main()
