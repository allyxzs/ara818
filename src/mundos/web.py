"""Interface web do ARA 818: diorama em caixa de vidro de museu.

A maquete do mundo fica sob vidro (com reflexos diagonais), sobre
pedestal de madeira com placa de latão; os marcadores são alfinetes
numerados clicáveis e a lore aparece no cartaz de parede ao lado.
HTML/CSS/JS à mão, sem CDN e sem fonte externa.
"""

HTML = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 818 — Mundos Virtuais · Diorama</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:Georgia,'Times New Roman',serif;color:#e8dfc8;
background:radial-gradient(900px 500px at 50% -60px,#4a5a4c 0,#2c3a30 45%,#1c2620 100%);
min-height:100vh}
.sala{max-width:1180px;margin:0 auto;padding:26px 20px 60px}
.foco{text-align:center;margin-bottom:6px}
.foco .lampada{display:inline-block;width:130px;height:10px;border-radius:50%;
background:#0f150f;box-shadow:0 26px 44px 22px rgba(255,238,180,.20)}
h1{font-size:15px;letter-spacing:.34em;text-transform:uppercase;color:#cdbf9a;
font-weight:normal;margin:14px 0 2px}
.sub{text-align:center;color:#9fb0a0;font-style:italic;margin:0 0 22px;font-size:14px}
.vitrine{display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:26px;align-items:start}
@media(max-width:900px){.vitrine{grid-template-columns:1fr}}
.caixa{position:relative;background:linear-gradient(160deg,#3d2c1c,#241a10);
padding:16px 16px 0;border-radius:6px;box-shadow:0 30px 50px rgba(0,0,0,.55),
inset 0 0 0 2px #5a4326}
.vidro{position:relative;background:#101d24;border:3px solid #6b5433;border-radius:3px;
overflow:hidden;box-shadow:inset 0 0 40px rgba(0,0,0,.6)}
.maquete{transform:perspective(1100px) rotateX(7deg);transform-origin:50% 100%}
.maquete svg{display:block;width:100%;height:auto}
.reflexo{position:absolute;inset:0;pointer-events:none;
background:linear-gradient(115deg,transparent 30%,rgba(255,255,255,.13) 42%,
rgba(255,255,255,.03) 50%,transparent 62%),
linear-gradient(115deg,transparent 68%,rgba(255,255,255,.08) 78%,transparent 88%)}
.lupa{position:absolute;right:26px;top:18px;width:92px;height:92px;border-radius:50%;
border:7px solid #8a6a33;background:rgba(210,235,240,.10);pointer-events:none;
box-shadow:inset 0 0 18px rgba(255,255,255,.25),0 8px 16px rgba(0,0,0,.4)}
.lupa:after{content:"";position:absolute;right:-38px;bottom:-30px;width:52px;height:13px;
border-radius:7px;background:linear-gradient(#7a5a2c,#4c3717);transform:rotate(42deg)}
.marcador{cursor:pointer}
.marcador circle{fill:#b8862f;stroke:#fff8e6;stroke-width:2}
.marcador text{fill:#fff8e6;font-size:10px;text-anchor:middle;pointer-events:none}
.marcador:hover circle,.marcador.ativo circle{fill:#d64533}
.pedestal{background:linear-gradient(#4c3717,#33240f);margin:0 -16px;
padding:14px 18px 16px;border-top:4px solid #6b5433;text-align:center}
.placa{display:inline-block;background:linear-gradient(160deg,#d9b96a,#a8823c 60%,#c8a452);
color:#33260e;border-radius:4px;padding:10px 22px;box-shadow:inset 0 0 0 2px #7a5f24,
0 3px 8px rgba(0,0,0,.5);min-width:min(520px,92%)}
.placa .nome{font-size:24px;letter-spacing:.06em}
.placa .dados{font-size:13px;font-style:italic}
.controles{margin-top:14px;display:flex;gap:8px;justify-content:center;flex-wrap:wrap}
.controles label{font-size:13px;color:#cdbf9a;align-self:center}
.controles input{width:110px;padding:7px 9px;border-radius:3px;border:1px solid #6b5433;
background:#f3ead6;color:#33260e;font-family:inherit;font-size:15px}
.controles button,.controles a{padding:7px 14px;border-radius:3px;border:1px solid #8a6a33;
background:linear-gradient(#5a4326,#3d2c1c);color:#e8dfc8;font-family:inherit;
font-size:14px;cursor:pointer;text-decoration:none}
.controles button:hover,.controles a:hover{background:linear-gradient(#6b5433,#4c3717)}
.legenda{display:flex;flex-wrap:wrap;gap:6px 14px;justify-content:center;margin-top:14px;
font-size:12.5px;color:#cdbf9a}
.legenda i{display:inline-block;width:12px;height:12px;margin-right:5px;
border:1px solid rgba(255,248,230,.4);vertical-align:-1px}
.cartaz{background:linear-gradient(#f6efdb,#eadfc2);color:#3a2c18;border-radius:3px;
padding:20px 22px;box-shadow:0 18px 34px rgba(0,0,0,.5);border-top:10px solid #8a6a33}
.cartaz .rotulo{font-size:11px;letter-spacing:.3em;text-transform:uppercase;color:#8a6a33}
.cartaz h2{margin:4px 0 2px;font-size:27px}
.cartaz .meta{font-style:italic;color:#6b5433;margin-bottom:10px;font-size:14px}
.cartaz p{line-height:1.55;margin:0 0 12px}
.cartaz h3{font-size:13px;letter-spacing:.22em;text-transform:uppercase;color:#8a6a33;
border-bottom:1px solid #c8b586;padding-bottom:4px;margin:18px 0 8px}
.cartaz ul{margin:0;padding-left:18px;line-height:1.5;font-size:14px}
.cartaz .era{font-weight:bold;margin-top:8px}
.cartaz .ano{color:#8a6a33;font-variant-numeric:tabular-nums}
.rodape{text-align:center;color:#7d8f80;font-size:12.5px;margin-top:26px;font-style:italic}
</style></head><body>
<div class="sala">
  <div class="foco"><span class="lampada"></span></div>
  <h1>Museu dos Mundos Possíveis · Sala 818</h1>
  <p class="sub">diorama interativo — toque num alfinete da maquete para ler a lore do lugar</p>
  <div class="vitrine">
    <div>
      <div class="caixa">
        <div class="vidro">
          <div class="maquete" id="maquete"></div>
          <div class="reflexo"></div><div class="lupa"></div>
        </div>
        <div class="pedestal">
          <div class="placa">
            <div class="nome" id="nome-mundo">…</div>
            <div class="dados" id="dados-mundo">montando a maquete…</div>
          </div>
          <div class="controles">
            <label for="semente">Semente</label>
            <input id="semente" type="number" value="818">
            <button id="montar">Montar nova maquete</button>
            <button id="acaso">Semente ao acaso</button>
            <a id="link-md" href="/api/gazetteer?semente=818&amp;formato=md">Gazetteer .md</a>
            <a id="link-json" href="/api/gazetteer?semente=818&amp;formato=json">.json</a>
            <a id="link-svg" href="/api/mapa.svg?semente=818">Mapa .svg</a>
          </div>
          <div class="legenda" id="legenda"></div>
        </div>
      </div>
    </div>
    <aside class="cartaz" id="cartaz">
      <div class="rotulo">Cartaz da peça</div>
      <h2 id="lugar-nome">—</h2>
      <div class="meta" id="lugar-meta"></div>
      <p id="lugar-lore"></p>
      <h3>Facções</h3><ul id="faccoes"></ul>
      <h3>Cronologia</h3><div id="cronologia"></div>
    </aside>
  </div>
  <p class="rodape">ARA 818 — Mundos Virtuais · geração procedural local e determinística ·
  a mesma semente monta sempre a mesma maquete · nada sai desta máquina</p>
</div>
<script>
const $=id=>document.getElementById(id);
let mundo=null;
function desenhar(d){
  mundo=d;
  const g=d.grade_biomas, cores=d.cores_biomas, cel=10;
  const L=g[0].length, A=g.length;
  let s='<svg viewBox="0 0 '+(L*cel)+' '+(A*cel)+'" role="img" aria-label="Mapa do mundo">';
  for(let y=0;y<A;y++){let x=0;while(x<L){let x2=x;
    while(x2+1<L&&g[y][x2+1]===g[y][x])x2++;
    s+='<rect x="'+(x*cel)+'" y="'+(y*cel)+'" width="'+((x2-x+1)*cel)+
       '" height="'+cel+'" fill="'+cores[g[y][x]].cor+'"/>';
    x=x2+1;}}
  for(let y=0;y<A;y++)for(let x=0;x<L;x++){
    if(g[y][x]==='M'||g[y][x]==='N'){
      const cx=x*cel+cel/2, cy=(y+1)*cel;
      s+='<path d="M'+(cx-cel/2)+' '+cy+' L'+cx+' '+(cy-cel)+' L'+(cx+cel/2)+' '+cy+
         ' Z" fill="rgba(0,0,0,.18)"/>';}}
  d.lugares.forEach((l,i)=>{
    s+='<g class="marcador" data-i="'+i+'"><title>'+(i+1)+'. '+l.nome+
       ' ('+l.tipo+')</title><circle cx="'+(l.x*cel+cel/2)+'" cy="'+(l.y*cel+cel/2)+
       '" r="8"/><text x="'+(l.x*cel+cel/2)+'" y="'+(l.y*cel+cel/2+3.5)+'">'+(i+1)+
       '</text></g>';});
  s+='</svg>';
  $('maquete').innerHTML=s;
  document.querySelectorAll('.marcador').forEach(m=>{
    m.addEventListener('click',()=>mostrar(+m.dataset.i));});
  const r=d.resumo;
  $('nome-mundo').textContent=r.nome;
  $('dados-mundo').textContent='semente '+r.semente+' · terra firme '+
    (r.fracao_terra*100).toFixed(1).replace('.',',')+'% · '+r.lugares+
    ' lugares · '+r.faccoes+' facções · '+r.eventos+' eventos';
  const presentes=[...new Set(g.join(''))];
  $('legenda').innerHTML=presentes.map(k=>'<span><i style="background:'+
    cores[k].cor+'"></i>'+cores[k].nome+'</span>').join('');
  $('faccoes').innerHTML=d.faccoes.map(f=>'<li><strong>'+f.nome+'</strong> (sede: '+
    f.sede+') — “'+f.lema+'”</li>').join('');
  $('cronologia').innerHTML=d.cronologia.map(e=>'<div class="era">'+e.era+'</div><ul>'+
    e.eventos.map(ev=>'<li><span class="ano">'+ev.ano+'</span> — '+ev.texto+'</li>').join('')+
    '</ul>').join('');
  const sem=r.semente;
  $('link-md').href='/api/gazetteer?semente='+sem+'&formato=md';
  $('link-json').href='/api/gazetteer?semente='+sem+'&formato=json';
  $('link-svg').href='/api/mapa.svg?semente='+sem;
  mostrar(0);
}
function mostrar(i){
  const l=mundo.lugares[i];
  document.querySelectorAll('.marcador').forEach((m,j)=>
    m.classList.toggle('ativo',j===i));
  $('lugar-nome').textContent=(i+1)+'. '+l.nome;
  $('lugar-meta').textContent=l.tipo+' · '+l.bioma.toLowerCase()+
    ' · posição ('+l.x+', '+l.y+') · '+l.faccao;
  $('lugar-lore').textContent=l.lore;
}
async function montar(sem){
  const resp=await fetch('/api/mundo?semente='+encodeURIComponent(sem));
  if(!resp.ok){$('dados-mundo').textContent='semente inválida';return;}
  desenhar(await resp.json());
}
$('montar').addEventListener('click',()=>montar($('semente').value));
$('acaso').addEventListener('click',()=>{
  const sem=Math.floor(Math.random()*100000);
  $('semente').value=sem; montar(sem);});
montar(818);
</script></body></html>
"""
