/* YOUP Consultoria · Colunas 1.0.1. Só apresentação. Reutiliza o índice já lido pelo site. */
(() => {
  'use strict';
  const artigo = document.querySelector('main.article-main > article#conteudo-artigo');
  if (!artigo || !document.querySelector('.author-box') ||
      !/^Coluna/i.test(document.querySelector('.editorial-badge')?.textContent.trim() || '')) return;
  const origem = 'https://www.youpconsultoria.com/';
  const normalizar = s => (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g,'')
    .toLowerCase().replace(/[^a-z0-9]+/g,'');
  const filhos = Array.from(artigo.children);
  const blocos = filhos.filter(e => e.matches('p,h2,h3,h4,ul,ol,blockquote') && e.textContent.trim());
  if (blocos.length < 3) return;
  const peso = blocos.map(e => e.textContent.trim().length);
  const total = peso.reduce((a,b) => a+b,0);
  const pausas = filhos.filter(e => !e.matches('.inline-related-grid') &&
    (e.matches('.article-middle-img,figure,picture,img,[data-youp-leitura]') || e.querySelector('img'))).map(e => blocos.filter(b => filhos.indexOf(b)<filhos.indexOf(e)).length);
  const enumerado = e => /^(?:[•▪–—*-]|\(?\d{1,2}[.)º°-]?|[a-z]\))\s+/i.test(e.textContent.trim());
  function pontoDeLeitura(alvo, distancia, noticia, limite=0.18) {
    const candidatos = [];
    let acumulado = 0;
    for (let i=1;i<blocos.length;i++) {
      acumulado += peso[i-1];
      const antes=blocos[i-1], depois=blocos[i], fim=antes.textContent.trim();
      if (antes.matches('h2,h3,h4') || /[:：]$/.test(fim) || (enumerado(depois) && !depois.matches('h2,h3,h4')) ||
          /^([,.;:!?)]|[a-záéíóúãõç])/.test(depois.textContent.trim()) ||
          (!noticia && /\?$/.test(fim)) || /^(?:fonte|referências?|créditos?)\s*:/i.test(depois.textContent.trim())) continue;
      const fracao=acumulado/total;
      const folga=Math.min(i,blocos.length-i);
      if (pausas.some(n => Math.abs(n-i)<distancia) || folga<Math.min(2,Math.floor(blocos.length/3))) continue;
      if (noticia ? Math.abs(fracao-alvo)>limite : fracao<0.24 || fracao>0.76) continue;
      if (noticia && distancia===1 && pausas.some(n=>Math.abs(n-i)===1 && peso[Math.min(n,i)]<total*0.09)) continue;
      let custo = Math.abs(fracao-alvo);
      if (depois.matches('h2,h3,h4')) custo-=noticia ? 0.055 : 0.11;
      if (/\?$/.test(fim)) custo+=0.15;
      if (noticia && /\?$/.test(depois.textContent.trim())) custo-=0.065;
      if (noticia && fracao<0.5) custo+=0.018;
      if (noticia && antes.textContent.trim().length<38) custo+=0.04;
      if (/^[^.!?]{1,60}:/.test(depois.textContent.trim()) && /^[^.!?]{1,60}:/.test(fim)) continue;
      if (!/[.!?…”’]$/.test(fim)) custo+=0.04;
      candidatos.push({i,antes,custo});
    }
    return candidatos.sort((a,b) => a.custo-b.custo)[0];
  }
  function repetirCapa() {
    const fotos=Array.from(artigo.querySelectorAll('img,picture,figure,video')).filter(e =>
      !e.closest('.inline-related-grid,.inline-card,.more-columns'));
    if (fotos.length || artigo.querySelector('[data-youp-leitura="foto"]')) return;
    const hero=document.querySelector('.article-hero');
    if (!hero) return;
    // A capa efetivamente exibida prevalece sobre a miniatura das redes sociais.
    const fontes=Array.from(getComputedStyle(hero).backgroundImage.matchAll(/url\(["']?([^"')]+)["']?\)/g));
    if (fontes.length!==1) return;
    const src=fontes[0][1];
    if (!/^https:\/\/res\.cloudinary\.com\/zjtawxeg\/image\/upload\/[a-zA-Z0-9_,./%-]+$/.test(src)) return;
    const ponto=pontoDeLeitura(0.41,3,false) || pontoDeLeitura(0.41,1,false);
    if (!ponto) return;
    const img=document.createElement('img');
    img.dataset.youpLeitura='foto';
    img.className='article-middle-img';
    img.alt='Capa da coluna de '+(document.querySelector('.author-info h4')?.textContent.trim() || 'YOUP');
    img.decoding='async';
    img.loading='lazy';
    img.style.cssText='width:auto;max-width:100%;height:auto;max-height:72vh;object-fit:contain;margin:clamp(26px,5vw,48px) auto';
    img.addEventListener('error',()=>img.remove(),{once:true});
    img.src=src;
    ponto.antes.after(img);
    pausas.push(ponto.i);
  }
  function dataBrasil() {
    const p=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Sao_Paulo',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
    const porTipo=Object.fromEntries(p.map(x=>[x.type,x.value]));
    return [porTipo.year,porTipo.month,porTipo.day].join('-');
  }
  function selecionarRecomendados(doc,anterior) {
    const hoje=dataBrasil(), links=new Set(), titulos=new Set();
    const nome=url=>{try{return new URL(url,origem).pathname.split('/').pop()}catch{return ''}};
    const propria=nome(location.href);
    const canonical=nome(document.querySelector('link[rel="canonical"]')?.href);
    const chave=s=>normalizar(s);
    links.add(propria); links.add(canonical); titulos.add(chave(document.querySelector('h1')?.textContent));
    for (const link of document.querySelectorAll('main a[href]')) {
      if (link.closest('.inline-related-grid,.related-articles-section')) continue;
      links.add(nome(link.getAttribute('href')));
      titulos.add(chave(link.querySelector('h4')?.textContent || link.textContent));
    }
    const todos=Array.from(doc.querySelectorAll('#sourceArticles a[data-type][data-publish-date]'));
    const indice=new Map(todos.map(a=>[a.getAttribute('href'),a]));
    const recentes=[], extras=[];
    function adicionar(destino,card,legado=false) {
      const url=card.getAttribute('href') || '';
      if (!/^(materia|artigo|coluna)-[a-z0-9-]+\.html$/.test(url) || links.has(url)) return;
      const fonte=indice.get(url);
      if (!fonte && !legado) return;
      const dia=fonte?.dataset.publishDate;
      if (fonte) {
        if (!/^\d{4}-\d{2}-\d{2}$/.test(dia) || dia>hoje) return;
        const dt=new Date(dia+'T12:00:00Z');
        if (isNaN(dt.getTime()) || dt.toISOString().slice(0,10)!==dia) return;
      }
      const titulo=card.querySelector('.title,h3,h4')?.textContent.trim().replace(/\s+/g,' ');
      const id=chave(titulo);
      if (!id || titulo.length>300 || titulos.has(id)) return;
      const img=card.querySelector('img')?.getAttribute('src') || '';
      const foto=/^https:\/\/(?:res\.cloudinary\.com\/zjtawxeg\/image\/upload|images\.unsplash\.com|github\.com|famart\.edu\.br)\/[^\s"'<>]+$/i.test(img)?img:'';
      const tag=fonte?.querySelector('.tag')?.textContent.trim().slice(0,60) ||
        (url.startsWith('coluna-')?'Coluna':'YOUP');
      titulos.add(id); links.add(url);
      destino.push({titulo,tag,foto,href:origem+url});
    }
    // Mesma origem da seção das matérias. Reservar a abertura para notícias já publicadas.
    for (const item of todos.slice().sort((a,b)=>b.dataset.publishDate.localeCompare(a.dataset.publishDate))) {
      if (item.dataset.type==='materia' && /^materia-/.test(item.getAttribute('href')||'')) adicionar(recentes,item);
      if (recentes.length===3) break;
    }
    if (anterior?.matches('.inline-related-grid')) {
      for (const card of anterior.querySelectorAll('a.inline-card')) {
        // Matérias precisam constar no índice vigente. Algumas colunas antigas só existem no acervo.
        if (!indice.has(card.getAttribute('href')) && !/^coluna-/.test(card.getAttribute('href')||'')) continue;
        adicionar(extras,card,true);
      }
    } else if (anterior) {
      for (const card of todos) {
        adicionar(extras,card);
        if (extras.length===3) break;
      }
    }
    return {recentes,extras};
  }
  function exibirRecomendados(doc) {
    if (!doc?.querySelectorAll || artigo.querySelector('[data-youp-leitura="recomendados"]')) return;
    const anterior=artigo.querySelector('.inline-related-grid') ||
      document.getElementById('relatedArticlesGrid')?.closest('.related-articles-section');
    const {recentes,extras}=selecionarRecomendados(doc,anterior);
    if (!recentes.length) return;
    const folga=Math.max(3,Math.round(blocos.length*0.14));
    const ponto=pontoDeLeitura(0.50,folga,true) || pontoDeLeitura(0.50,2,true) ||
      pontoDeLeitura(0.50,1,true) || pontoDeLeitura(0.50,2,true,0.24) || pontoDeLeitura(0.50,1,true,0.24) || pontoDeLeitura(0.50,1,true,0.38);
    if (!ponto) return;
    // O bloco segue o desenho das matérias e não entra no innerText do áudio.
    const area=document.createElement('aside');
    area.dataset.youpLeitura='recomendados';
    area.setAttribute('aria-label','Recomendados para você');
    const sombra=area.attachShadow({mode:'open'});
    function criar(tag,classe,conteudo) {
      const el=document.createElement(tag);
      if (classe) el.className=classe;
      if (conteudo) el.textContent=conteudo;
      return el;
    }
    const css=criar('style','',`
      :host{display:block;margin:clamp(30px,5vw,46px) 0!important;color:#151515;font-family:inherit;
        line-height:1.4;text-align:left;break-inside:avoid}
      *{box-sizing:border-box}
      .related-articles-section{border-top:2px solid #C5A05A;padding-top:18px}
      header{display:flex;align-items:center;justify-content:space-between;gap:10px;
        margin-bottom:18px;flex-wrap:wrap}
      .section-title{font-weight:800;font-size:clamp(18px,2vw,22px);line-height:1.22;
        letter-spacing:-.02em;margin:0}
      .ultimas-colunas-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(173px,100%),1fr));gap:16px}
      .coluna-news-card{background:#F8F5EF;border-radius:8px;text-decoration:none;color:inherit;
        display:flex;flex-direction:column;overflow:hidden;min-width:0;transition:transform .18s ease}
      .coluna-news-img{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover}
      .coluna-news-body{padding:16px;display:flex;flex:1;flex-direction:column;min-width:0}
      .coluna-news-tag{font-size:10px;font-weight:800;letter-spacing:.07em;text-transform:uppercase;
        margin-bottom:8px;display:flex;align-items:center;gap:7px;overflow-wrap:anywhere}
      .coluna-news-tag:before{content:"";display:block;height:3px;width:16px;background:#C5A05A;flex:none}
      .coluna-news-title{font-weight:700;font-size:15px;line-height:1.38;margin:0;overflow-wrap:anywhere}
      button{color:#151515;background:transparent;border:none;border-bottom:2px solid #C5A05A;
        font:inherit;font-size:12px;font-weight:700;cursor:pointer;padding:6px 0}
      a:hover .coluna-news-title,button:hover{text-decoration:underline;text-decoration-color:#C5A05A;text-underline-offset:3px}
      a:focus-visible,button:focus-visible{outline:2px solid #151515;outline-offset:3px}
      @media(hover:hover) and (prefers-reduced-motion:no-preference){a:hover{transform:translateY(-3px)}}
      @media(max-width:850px){
        .ultimas-colunas-grid{grid-template-columns:1fr;gap:12px}
        .coluna-news-card{flex-direction:row;align-items:center}
        .coluna-news-img{width:29%;max-width:160px;flex:none;aspect-ratio:4/3}
        .coluna-news-body{padding:12px}.coluna-news-title{font-size:14px}.coluna-news-tag{font-size:9px;margin-bottom:5px}}
      @media(max-width:370px){.coluna-news-body{padding:10px}.coluna-news-img{width:24%}.coluna-news-title{font-size:13px}}
      @media print{:host{display:none}}
    `);
    const secao=criar('section','related-articles-section'), header=criar('header');
    const grade=criar('div','ultimas-colunas-grid');
    grade.setAttribute('aria-live','polite');
    header.append(criar('h3','section-title','Recomendados para você'));
    function mostrar(itens) {
      const cards=itens.map(item=>{
        const a=criar('a','coluna-news-card'),corpo=criar('div','coluna-news-body');
        a.href=item.href; a.target='_blank'; a.rel='noopener noreferrer';
        a.title='Abrir em nova aba';
        if (item.foto) {
          const img=criar('img','coluna-news-img');
          img.alt=''; img.decoding='async'; img.loading='lazy';
          img.addEventListener('error',()=>img.remove(),{once:true});
          img.src=item.foto; a.append(img);
        }
        corpo.append(criar('span','coluna-news-tag',item.tag),criar('h4','coluna-news-title',item.titulo));
        a.append(corpo);
        return a;
      });
      grade.replaceChildren(...cards);
    }
    if (extras.length) {
      const mudar=criar('button','','Mais sugestões');
      mudar.type='button';
      let adicionais=false;
      mudar.addEventListener('click',()=>{
        adicionais=!adicionais;
        mostrar(adicionais?extras:recentes);
        mudar.textContent=adicionais?'Mais recentes':'Mais sugestões';
      });
      header.append(mudar);
    }
    mostrar(recentes);
    secao.append(header,grade);sombra.append(css,secao);
    ponto.antes.after(area);
    if (anterior) anterior.style.setProperty('display','none','important');
  }
  document.addEventListener('youp:indice-colunas',evento=>{
    try { exibirRecomendados(evento.detail); } catch { /* Preservar as sugestões anteriores se o índice falhar. */ }
  });
  try { repetirCapa(); } catch { /* A ausência da foto não bloqueia a coluna. */ }
})();
