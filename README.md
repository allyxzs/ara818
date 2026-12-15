# ARA 818 — Mundos Virtuais

![Demonstração do Mundos Virtuais](assets/demo.gif)

<img src="assets/logo.svg" width="96" align="left" alt="Logo do ARA 818">

**Um mundo inteiro numa caixa de vidro — e a mesma semente monta sempre
a mesma maquete.**

O Mundos Virtuais gera **cenários exploráveis e lore de mundos
fictícios** de forma procedural e determinística, 100% na sua máquina:
ruído de valor próprio (value noise + fBm) desenha elevação e umidade,
12 biomas colorem o mapa, lugares ganham nome por um gerador silábico,
facções disputam o território e uma cronologia de eras conta a história
— tudo exportável como gazetteer em Markdown/JSON e mapa SVG com
legenda e marcadores. Serve para mestres de RPG, escritores e
curiosos: invente uma semente, explore o mundo, guarde o gazetteer.

> **Local e privado.** Nenhuma dependência, nenhuma nuvem, nenhum CDN:
> só a biblioteca padrão do Python. A interface web escuta apenas em
> `127.0.0.1:8180`. Não é IA gerando texto — é algoritmo determinístico:
> a semente 818 produz **Laugramath** hoje, amanhã e no CI, byte a byte.

![Interface do Mundos Virtuais](assets/print.png)

## Como o mundo nasce

1. **Elevação e umidade** — duas camadas de fBm (5 e 4 oitavas) sobre
   ruído de valor com hash splitmix64, com queda radial para o
   continente nascer cercado de oceano.
2. **Biomas** — cada célula da grade 72×44 vira oceano profundo, mar,
   praia, deserto, savana, pradaria, floresta, selva, brejo, tundra,
   montanha ou neve eterna, conforme elevação, umidade e temperatura
   (latitude menos altitude).
3. **Lugares** — 12 pontos habitáveis espalhados (costa e bioma pesam,
   diversidade é premiada), com tipo pelo terreno (capital, porto,
   fortaleza, templo, oásis, ruína antiga…) e nome silábico único.
4. **Facções** — 4 casas/ordens/ligas/clãs com sede, ofício e lema;
   cada lugar pertence à facção mais próxima.
5. **Cronologia** — 5 eras, 14 eventos datados citando lugares e
   facções reais daquele mundo; e cada lugar ganha seu parágrafo de
   lore no gazetteer.

## Exemplos reais (demo offline, valores conferidos)

A demo usa a semente **818** e roda sem rede:

- Mundo: **Laugramath**, grade 72×44, **41,8% de terra firme**;
  ponto mais alto **0,808** em (29, 31).
- Biomas: Oceano profundo 1511 · Floresta 451 · Mar 334 · Savana 268 ·
  Montanha 205 · Deserto 173 · Selva 104 · Praia 80 · Brejo 37 ·
  Neve eterna 5 células.
- Lugares: 1. **Druvinmir** (capital, floresta, 34,17) ·
  2. Thernaria (aldeia, savana) · 3. Naeholm (porto, praia) ·
  4. Modrasath (torre de vigia, brejo) · 5. Vergiamia (templo, selva) ·
  6. Grarfakau (aldeia, savana) · 7. Demdundor (aldeia, floresta) ·
  8. Mamliamia (ruína antiga, deserto) · 9. Kogriaath (porto, praia) ·
  10. Bikumir (palafita, brejo) · 11. Rialunterra (fortaleza, montanha) ·
  12. Boldomstad (mercado livre, floresta).
- Facções: **Casa Kunmos** (sede Druvinmir — “A noite também tem
  dono.”), Clã Grugrau, Clã Rilru e Casa Rante.
- Cronologia: 5 eras, 14 eventos, do ano **−1253** ao **736**.

![Mapa de biomas de Laugramath](assets/grafico.svg)

## Como rodar

Só Python 3.10+ da biblioteca padrão — nenhuma dependência.

```bash
./bin/ara818 demo                              # Laugramath, offline
./bin/ara818 gerar --semente 42                # outro mundo, resumo+lugares
./bin/ara818 gerar --semente 42 --formato markdown > gazetteer.md
./bin/ara818 gerar --semente 42 --formato json     # gazetteer em JSON
./bin/ara818 gerar --semente 42 --formato svg > mapa.svg
./bin/ara818 lore --semente 818                # facções e cronologia
./bin/ara818 grafico                           # regrava assets/grafico.svg
./bin/ara818 serve                             # http://127.0.0.1:8180
```

Em `exemplo/laugramath-gazetteer.md` está o gazetteer completo da demo,
gerado pelo próprio comando acima.

## Interface web

Em `http://127.0.0.1:8180` (só localhost) fica o **Museu dos Mundos
Possíveis, Sala 818**: o mundo é um diorama em caixa de vidro sobre
pedestal de madeira, com reflexos no vidro, lupa encostada, montanhas
em relevo e placa de latão com o nome do mundo. Os lugares são
alfinetes numerados — **clicar num alfinete** mostra a lore daquele
lugar no cartaz de parede ao lado, junto das facções e da cronologia.
Na placa, troque a semente (ou sorteie uma) para montar outra maquete,
e baixe o gazetteer (.md/.json) ou o mapa (.svg) do mundo em exibição.

## API JSON

| Rota | O que faz |
|---|---|
| `GET /api/health` | saúde do agente |
| `GET /api/demo` | demo offline determinística (semente 818) |
| `GET /api/mundo?semente=N&largura=&altura=` | mundo completo, com grades de bioma/elevação |
| `GET /api/lore?semente=N` | lugares, facções e cronologia |
| `GET /api/gazetteer?semente=N&formato=md\|json` | gazetteer exportável |
| `GET /api/mapa.svg?semente=N` | mapa SVG com legenda e marcadores |
| `POST /api/gerar` `{"semente": N}` | gera um mundo a partir do corpo JSON |

Respostas 200/400/404/405 conforme o caso.

## Testes

```bash
make test   # ou: python3 -m unittest discover -s tests -v
```

21 testes, todos offline: ruído determinístico e no intervalo, fBm,
classificação dos biomas, mesma semente = mesmo mundo (e semente
diferente = mundo diferente), lugares nomeados em terra e espalhados,
facções e atribuição, cronologia crescente, gazetteer Markdown/JSON,
mapa SVG byte a byte, valores conferidos da demo, CLI e o servidor
HTTP real (200/400/404 e POST). O CI roda em ubuntu-24.04 e confere o
`grafico.svg` byte a byte.

## Estrutura

```
bin/ara818              lançador
src/mundos/
  core.py               ruído/fBm, biomas, lugares, facções, cronologia,
                        gazetteer e mapa SVG
  server.py             HTTP só em 127.0.0.1:8180
  web.py                o diorama em caixa de vidro (HTML/CSS/JS à mão)
  cli.py                demo/gerar/lore/grafico/serve
exemplo/                gazetteer da demo gerado pela CLI
tests/                  testes offline
tools/make_assets.py    gera print.png e demo.gif da saída real
assets/                 logo, demo.gif, print.png, grafico.svg
```

## Limitações honestas

- É geração procedural determinística, não simulação: não há rios
  escavados, placas tectônicas nem clima de verdade — elevação,
  umidade e temperatura são campos de ruído combinados.
- A lore é montada de modelos com os nomes reais do mundo; ela dá o
  gancho, quem escreve a história é você.
- Grades aceitas: 16–200 × 12–140 células; o padrão 72×44 equilibra
  detalhe e leitura na maquete.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
