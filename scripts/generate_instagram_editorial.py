#!/usr/bin/env python3
"""Generate separate Instagram RSS and mobile-first link-in-bio page."""
import argparse
import copy
import html
import json
import re
import subprocess
import unicodedata
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit, urlencode
from xml.etree import ElementTree as ET

import generate_editorial_rss as editorial

BASE = editorial.BASE
NS = editorial.NS
BRAND = "A YOUP conecta estratégia empresarial, decisões de liderança e inteligência de carreira."
CTA = "Leia a matéria completa no portal YOUP. Link na bio: encontre a publicação pelo título."
MAX_CAPTION = 1200
BIO_LIMIT = 60
TOPICS = [
    (r"psicossocia|saude mental|burnout|assedio|nr-1|bem-estar",
     "O debate não termina na área de recursos humanos: envolve as decisões que organizam a rotina de trabalho, a gestão de riscos e a forma como as lideranças acompanham suas equipes.",
     "Que sinais de sobrecarga estão sendo observados? Quais decisões sobre processos, metas e condições de trabalho merecem revisão? Como acompanhar as ações preventivas sem expor informações pessoais dos profissionais?",
     "#GestãoDePessoas #SaúdeCorporativa #Liderança"),
    (r"inteligencia artificial|\bia\b|automacao|tecnologia|digital|dados|ciber",
     "O desafio para empresas e profissionais é conectar inovação a resultados, sem perder de vista a responsabilidade pelas decisões, a qualidade das entregas e o desenvolvimento de competências.",
     "Quais atividades devem ser redesenhadas? Que critérios ajudam a distinguir eficiência real de mera adoção de tecnologia? Que competências e mecanismos de acompanhamento precisam entrar no planejamento?",
     "#InteligênciaArtificial #Inovação #Estratégia"),
    (r"entrevista|curriculo|recolocacao|headhunter|linkedin|carreira|vaga|trainee|estagio",
     "A discussão interessa tanto a quem está construindo um próximo movimento profissional quanto às empresas que precisam avaliar competências, experiências e potencial de contribuição.",
     "Quais evidências sustentam seu posicionamento profissional? O que precisa ser ajustado para comunicar resultados com clareza? Como transformar a leitura em uma decisão concreta sobre desenvolvimento ou próximos passos de carreira?",
     "#Carreira #MercadoDeTrabalho #DesenvolvimentoProfissional"),
    (r"lideranca|lider|equipe|gestao de pessoas|cultura|feedback|talento|rh|sucessao",
     "O tema convida a olhar para as decisões cotidianas de gestão, para a relação entre liderança e equipes e para a coerência entre aquilo que a organização comunica e aquilo que efetivamente pratica.",
     "Quais comportamentos a liderança está incentivando? Que indicadores ajudam a avaliar os efeitos das decisões sobre as equipes? O que pode ser revisto nos processos de gestão e desenvolvimento de pessoas?",
     "#Liderança #GestãoDePessoas #CulturaOrganizacional"),
    (r"tribut|jurid|trabalhista|clt|compliance|governanca|regul|lei|reforma",
     "A pauta merece atenção de quem participa de decisões empresariais, sobretudo na avaliação das responsabilidades, dos processos internos e dos efeitos de possíveis mudanças sobre a operação.",
     "Que áreas precisam participar dessa discussão? Quais procedimentos devem ser revisados com os responsáveis técnicos? Como acompanhar as implicações para o planejamento sem confundir informação editorial com orientação individual?",
     "#Governança #GestãoEmpresarial #Mercado"),
    (r"financ|receita|custo|invest|credito|negocio|estrateg|mercado|empresa|operac",
     "A leitura permite relacionar o assunto com o planejamento empresarial, a priorização de recursos e as decisões que sustentam resultados no médio e no longo prazo.",
     "Quais impactos precisam ser acompanhados pela gestão? Que indicadores podem ajudar na avaliação de resultados? Que decisões merecem ser discutidas com as áreas responsáveis antes de transformar uma tendência em iniciativa?",
     "#EstratégiaEmpresarial #Negócios #Gestão")
]
FALLBACK = (
    "A pauta integra o acompanhamento editorial da YOUP sobre carreira, liderança e negócios. Vale relacionar o tema às decisões que profissionais e empresas precisam tomar no seu próprio contexto.",
    "Que aspectos dessa discussão se aplicam à sua realidade profissional? Quais perguntas ainda precisam ser respondidas antes de definir os próximos passos? Que informações adicionais ajudariam a transformar a leitura em ação?",
    "#Carreira #Liderança #MercadoDeTrabalho"
)

def plain(value):
    value = re.sub(r"https?://\S+|www\.\S+", "", value or "", flags=re.I)
    return re.sub(r"\s+", " ", value).strip()

def normalize(value):
    return "".join(c for c in unicodedata.normalize("NFKD", value.lower()) if not unicodedata.combining(c))

def fit(text, size):
    if len(text) <= size:
        return text
    return text[:max(1, size-1)].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"

def custom_caption(root, item):
    name = urlsplit(item.findtext("link")).path.lstrip("/")
    path = root / name
    parser = editorial.Metadata()
    parser.feed(path.read_text(encoding="utf-8-sig"))
    # Optional editorial text, explicitly supplied by the article author.
    return plain(parser.meta.get("youp:instagram-caption", ""))

def caption(root, item):
    title = plain(item.findtext("title"))
    desc = plain(item.findtext("description"))
    author = plain(item.findtext("dc:creator", namespaces=NS))
    subject = normalize(title+" "+desc)
    context, questions, tags = next(((c,q,t) for pattern,c,q,t in TOPICS if re.search(pattern, subject)), FALLBACK)
    custom = custom_caption(root, item)
    lead = "PORTAL YOUP | "+fit(title, 220)
    credit = "Por "+fit(author, 100) if author else ""
    ending = "\n\n".join(x for x in (CTA, BRAND, "#YOUPConsultoria "+tags) if x)
    tail = "\n\n"+ending
    intro = "\n\n".join(x for x in (lead, credit) if x)
    if custom:
        body = fit(custom, MAX_CAPTION-len(intro)-len(tail)-2)
    else:
        # Use the article's public editorial summary, not its full body.
        # The extra text is explicitly framed as editorial context and questions.
        fixed = "\n\n".join([context, questions])
        room = MAX_CAPTION-len(intro)-len(tail)-len(fixed)-4
        body = "\n\n".join(x for x in (fit(desc, max(80,room)),fixed) if x)
    result = intro+"\n\n"+body+tail
    assert len(result) <= MAX_CAPTION and not re.search(r"https?://|www\.", result)
    return result

def make_feed(root, source, preview=False):
    rss = copy.deepcopy(source.getroot())
    ch = rss.find("channel")
    ch.find("title").text = "YOUP Consultoria | Instagram Editorial"
    ch.find("description").text = "Legendas editoriais ampliadas para Instagram."
    ch.find("atom:link", NS).set("href", BASE+"rss-instagram.xml")
    for item in ch.findall("item"):
        item.find("description").text = caption(root,item)
    ET.indent(rss,space="  ")
    return ET.ElementTree(rss)

def bio_page(source):
    esc = lambda v: html.escape(v or "", quote=True)
    cards = []
    for item in source.findall("channel/item")[:BIO_LIMIT]:
        title, link = item.findtext("title"), item.findtext("link")
        image = item.find("media:content", NS).get("url")
        category = item.findtext("category")
        from email.utils import parsedate_to_datetime
        published = parsedate_to_datetime(item.findtext("pubDate")).astimezone(editorial.TZ).strftime("%d/%m/%Y")
        tracked = link+"?"+urlencode({"utm_source":"instagram","utm_medium":"bio","utm_campaign":"portal_youp"})
        cards.append('<a class="card" href="'+esc(tracked)+'"><img src="'+esc(image)+'" alt="" loading="lazy" width="320" height="180"><div><span class="category">'+esc(category)+' · '+esc(published)+'</span><h2>'+esc(title)+'</h2><span class="read">Ler matéria completa &rarr;</span></div></a>')
    empty = '<p class="empty">As próximas publicações serão exibidas aqui.</p>'
    return '''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Portal YOUP | Links do Instagram</title><meta name="description" content="Artigos, matérias e colunas do Portal YOUP. Encontre o conteúdo visto no Instagram.">
<link rel="canonical" href="https://www.youpconsultoria.com/instagram.html">
<link rel="icon" type="image/jpeg" href="/FAVICON.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;600;700;800;900&amp;display=swap" rel="stylesheet">
<style>
:root{color-scheme:light;--ink:#151515;--paper:#F8F5EF;--gold:#C5A059;--muted:#514D46;--line:#D8D0C2;--gold-ink:#75561E}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:400 16px/1.65 'Montserrat',Arial,sans-serif}
header,main,footer{max-width:1080px;margin:auto;padding:28px 20px}
header{text-align:center;padding-top:42px;padding-bottom:32px;border-bottom:1px solid var(--gold)}
.wordmark{display:inline-block;color:var(--ink);font-size:clamp(19px,4.2vw,30px);font-weight:800;letter-spacing:0;line-height:1.2;text-transform:uppercase}
.wordmark span{color:var(--gold)}
h1{font-size:clamp(25px,4.5vw,40px);font-weight:800;letter-spacing:-.045em;line-height:1.2;margin:0 auto 14px;max-width:750px}
header p{max-width:580px;margin:0 auto 22px;color:var(--muted);font-size:14px}
header .brand-tagline{margin:16px auto 28px;color:var(--ink);font-size:16px;font-weight:400}
.home{display:inline-block;background:var(--ink);color:var(--paper);border:1px solid var(--ink);text-decoration:none;border-radius:4px;padding:12px 22px;font-weight:700;font-size:12px;letter-spacing:.045em;text-transform:uppercase}
.home:hover{background:var(--gold);color:var(--ink);border-color:var(--gold)}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
.card{display:block;overflow:hidden;border:1px solid var(--line);border-radius:5px;background:#fff;color:inherit;text-decoration:none;box-shadow:0 2px 8px #15151508}
.card:hover{border-color:var(--gold)}
.card img{width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;display:block;background:var(--paper)}
.card div{padding:18px;border-top:2px solid var(--gold)}
.category{font-size:10px;color:var(--gold-ink);font-weight:800;text-transform:uppercase;letter-spacing:.06em}
h2{font-size:16px;font-weight:700;line-height:1.45;margin:8px 0 14px;overflow-wrap:anywhere}
.read{font-size:11px;font-weight:800;color:var(--gold-ink);text-transform:uppercase;letter-spacing:.04em}
a:focus-visible{outline:3px solid var(--gold-ink);outline-offset:4px}a:hover h2{text-decoration:underline}
footer{text-align:center;border-top:1px solid var(--gold);color:var(--muted);font-size:12px;font-weight:600}.empty{text-align:center}
@media(max-width:780px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:480px){.grid{grid-template-columns:1fr;gap:12px}header,main,footer{padding:22px 16px}.card{display:grid;grid-template-columns:112px minmax(0,1fr)}.card img{width:112px;height:100%;min-height:126px;aspect-ratio:auto}.card div{padding:12px;border-top:0;border-left:2px solid var(--gold)}h2{font-size:14px}.read{font-size:10px}}
</style></head><body><header><div class="wordmark" aria-label="YOUP Consultoria">YOUP <span>CONSULTORIA</span></div><p class="brand-tagline">Carreira, liderança e negócios.</p><h1>Encontre a matéria que você viu no Instagram</h1><p>Notícias, artigos e colunas sobre carreira, liderança e negócios. Selecione uma publicação para ler o conteúdo completo.</p><a class="home" href="https://www.youpconsultoria.com/">Acessar o portal YOUP</a></header><main><div class="grid">'''+("".join(cards) or empty)+'''</div></main><footer>'''+esc(BRAND)+'''</footer></body></html>'''

# Fixed onboarding set: never rotate or import the entire historical archive.
INITIAL_ARTICLES = (
    "materia-atualizacao-da-nr-1-impoe-controle-corporativo-de-riscos-psicossociais-diante-da-alta-de-afastamentos.html",
    "coluna-rogerio-pires-um-hacker-pode-parar-sua-empresa-e-a-conta-pode-ser-bilionaria.html",
    "coluna-fernanda-santarini-falar-do-seu-trabalho-nao-te-torna-arrogante.html",
)

def add_initial_articles(source, all_items, filenames=INITIAL_ARTICLES):
    from email.utils import parsedate_to_datetime
    result = copy.deepcopy(source)
    channel = result.find("channel")
    entries = {item.findtext("link"): item for item in channel.findall("item")}
    wanted = {BASE + name for name in filenames}
    for item in all_items.findall("channel/item"):
        link = item.findtext("link")
        if link in wanted and link not in entries:
            entries[link] = copy.deepcopy(item)
    for item in channel.findall("item"):
        channel.remove(item)
    for item in sorted(entries.values(), key=lambda x: (parsedate_to_datetime(x.findtext("pubDate")), x.findtext("link")), reverse=True):
        channel.append(item)
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,default=Path("."))
    p.add_argument("--output-dir",type=Path,required=True)
    p.add_argument("--baseline-ref",required=True)
    p.add_argument("--cutoff",type=date.fromisoformat,required=True)
    p.add_argument("--now")
    p.add_argument("--preview-existing",action="store_true",help="Only for private CI artifact, never production")
    a=p.parse_args()
    now=editorial.as_date(a.now) if a.now else datetime.now(editorial.TZ)
    if now is None: p.error("invalid --now")
    baseline=set(subprocess.check_output(["git","-C",str(a.root),"ls-tree","-z","--name-only",a.baseline_ref],text=True).split("\0"))
    all_items,_=editorial.build(a.root,now,set(),date(1900,1,1))
    source,stats=editorial.build(a.root,now,baseline,a.cutoff)
    source = add_initial_articles(source, all_items)
    if a.preview_existing:
        source=copy.deepcopy(all_items)
        ch=source.find("channel")
        for item in ch.findall("item")[3:]: ch.remove(item)
    a.output_dir.mkdir(parents=True,exist_ok=True)
    feed=make_feed(a.root,source)
    dest=a.output_dir/"rss-instagram.xml"
    feed.write(dest,encoding="utf-8",xml_declaration=True)
    ET.parse(dest)
    (a.output_dir/"instagram.html").write_text(bio_page(all_items),encoding="utf-8")
    sizes=[len(i.findtext("description")) for i in feed.findall("channel/item")]
    print(json.dumps({"preview":a.preview_existing,"feed_items":len(sizes),"caption_lengths":sizes,"bio_items":min(BIO_LIMIT,len(all_items.findall("channel/item"))),"eligibility":stats},ensure_ascii=False))
if __name__=="__main__":
    main()
