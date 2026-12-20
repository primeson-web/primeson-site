#!/usr/bin/env python3
"""Генерирует статические страницы услуг и блога из tools/pages/content.py.

Запуск из корня сайта:  python3 tools/pages/build.py
Пишет: poslugy/, blog/ (index.html + index.md рядом — Markdown-версия для ИИ-агентов),
sitemap.xml, llms-full.txt и блок ссылок в llms.txt между маркерами.
После покупки домена поменять BASE здесь (и адрес в index.html, robots.txt).
"""
import html, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from content import SERVICES, POSTS, COMMON_FAQ, TG

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
BASE = 'https://primeson-web.github.io/primeson-site/'
SITE_ID = BASE + '#service'
ME_ID = BASE + '#me'
OG = BASE + 'media/og.jpg'
SV = {s['slug']: s for s in SERVICES}
MONTHS = ['січня', 'лютого', 'березня', 'квітня', 'травня', 'червня', 'липня', 'серпня', 'вересня', 'жовтня', 'листопада', 'грудня']
e = lambda s: html.escape(s, quote=True)


def udate(d):
    y, m, dd = d.split('-')
    return f'{int(dd)} {MONTHS[int(m) - 1]} {y}'


def words(post):
    n = 0
    for kind, v in post['body']:
        n += len((' '.join(v) if isinstance(v, list) else v).split())
    return n


def head(path, title, desc, ld, og_type='website'):
    url = BASE + path
    up = '../' * path.count('/')
    return f'''<!doctype html>
<html lang="uk">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="author" content="Ярослав Семенов">
<meta name="theme-color" content="#0a0b0f">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Primeson">
<meta property="og:locale" content="uk_UA">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{OG}">
<meta name="twitter:card" content="summary_large_image">
<!-- Markdown-версия этой страницы для ИИ-ассистентов и агентов -->
<link rel="alternate" type="text/markdown" href="{url}index.md" title="Markdown">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%230a0b0f'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%23e678b5'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Unbounded:wght@600;800&family=Manrope:wght@400;600;800&display=swap">
<link rel="stylesheet" href="{up}assets/pages.css">
<script src="{up}assets/transition.js"></script>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
'''


def chrome(path, body):
    up = '../' * path.count('/')
    nav = f'''<a class="skip" href="#main">До змісту</a>
<header class="top"><a class="logo" href="{up}" aria-label="Primeson, на головну"><i></i>Primeson</a>
 <nav aria-label="Головне меню"><a href="{up}poslugy/"{' aria-current="page"' if path.startswith('poslugy') else ''}>Послуги</a><a href="{up}blog/"{' aria-current="page"' if path.startswith('blog') else ''}>Блог</a><a href="{up}#maker">Конструктор</a></nav>
 <a class="btn sm" href="{TG}" target="_blank" rel="noopener">Написати</a></header>
<main id="main">
'''
    foot = f'''</main>
<footer class="foot">
 <div><a class="logo" href="{up}"><i></i>Primeson</a><p>Сайти, соцмережі й реклама в одних руках. Заявки одразу в Telegram і CRM.</p>
  <p><a href="{TG}" target="_blank" rel="noopener">Telegram: @yaroslav_primeson</a></p></div>
 <nav aria-label="Послуги"><b>Послуги</b>{''.join(f'<a href="{up}poslugy/{s["slug"]}/">{e(s["card"])}</a>' for s in SERVICES)}</nav>
 <nav aria-label="Блог"><b>Блог</b>{''.join(f'<a href="{up}blog/{p["slug"]}/">{e(p["title"])}</a>' for p in POSTS)}<a href="{up}blog/">Усі статті</a></nav>
</footer>
'''
    return nav + body + foot


def crumbs(items):
    """items: [(name, path or None)] — html и schema BreadcrumbList"""
    ld = {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': BASE + p} for i, (n, p) in enumerate(items)]}
    return ld


def crumbs_html(path, items):
    up = '../' * path.count('/')
    parts = []
    for i, (n, p) in enumerate(items):
        parts.append(f'<span aria-current="page">{e(n)}</span>' if i == len(items) - 1 else f'<a href="{up}{p}">{e(n)}</a>')
    return '<nav class="crumbs" aria-label="Навігація">' + ' <span aria-hidden="true">/</span> '.join(parts) + '</nav>'


def faq_html(faq):
    return ''.join(f'<details class="qa"><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in faq)


# Страницы, у которых index.html ведётся вручную (генерируется только Markdown-версия):
# poslugy/rozrobka-saitiv/ — продающая страница сайтов (бывшая главная: сборка, конструктор, сравнение, FAQ)
HANDMADE = {'poslugy/rozrobka-saitiv/'}


def write(path, html_text, md):
    d = os.path.join(ROOT, path)
    os.makedirs(d, exist_ok=True)
    if path not in HANDMADE:
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(html_text)
    open(os.path.join(d, 'index.md'), 'w', encoding='utf-8').write(md)


MD = {}  # path -> markdown, для llms-full.txt


def service_page(s):
    path = f'poslugy/{s["slug"]}/'
    up = '../../'
    faq = s['faq'] + COMMON_FAQ
    bc = [('Головна', ''), ('Послуги', 'poslugy/'), (s['card'], path)]
    posts = [p for p in POSTS if s['slug'] in p['services']]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Service', '@id': BASE + path + '#service', 'name': s['h1'], 'serviceType': s['service_type'], 'description': s['desc'],
         'url': BASE + path, 'inLanguage': 'uk', 'areaServed': ['Україна', 'Європа'], 'availableChannel': {'@type': 'ServiceChannel', 'serviceUrl': TG},
         'provider': {'@type': 'ProfessionalService', '@id': SITE_ID, 'name': 'Primeson', 'url': BASE}},
        {'@type': 'WebPage', '@id': BASE + path, 'url': BASE + path, 'name': s['title'], 'description': s['desc'], 'inLanguage': 'uk',
         'isPartOf': {'@id': BASE + '#site'}, 'about': {'@id': BASE + path + '#service'}},
        {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]},
        crumbs(bc)]}
    calc = f' <a class="btn ghost" href="{up}#maker">Порахувати в конструкторі</a>' if s['slug'] in ('rozrobka-saitiv', 'telegram-boty-crm-avtomatyzatsiia') else ''
    body = f'''{crumbs_html(path, bc)}
<article class="page">
 <header class="hero"><span class="eyebrow">{s["num"]} · Послуга</span><h1>{e(s["h1"])}</h1><p class="lead">{e(s["lead"])}</p>
  <div class="acts"><a class="btn" href="{TG}" target="_blank" rel="noopener">Обговорити в Telegram</a>{calc}</div></header>
 <section aria-labelledby="inc"><h2 id="inc">Що входить</h2><ul class="grid">{''.join(f'<li><h3>{e(a)}</h3><p>{e(b)}</p></li>' for a, b in s['includes'])}</ul></section>
 <section aria-labelledby="how"><h2 id="how">Як працюємо</h2><ol class="steps">{''.join(f'<li>{e(x)}</li>' for x in s['steps'])}</ol></section>
 <section aria-labelledby="price" class="price"><h2 id="price">Скільки коштує</h2><p>{e(s["price"])}</p></section>
 <section aria-labelledby="faq"><h2 id="faq">Часті питання</h2>{faq_html(faq)}</section>
 {f'<section aria-labelledby="rd"><h2 id="rd">Статті на тему</h2><ul class="links">' + ''.join(f'<li><a href="{up}blog/{p["slug"]}/">{e(p["title"])}</a></li>' for p in posts) + '</ul></section>' if posts else ''}
 <section aria-labelledby="rel"><h2 id="rel">Разом із цим замовляють</h2><ul class="grid small">{''.join(f'<li><a href="{up}poslugy/{r}/"><h3>{e(SV[r]["card"])}</h3><p>{e(SV[r]["lead"][:110].rsplit(" ",1)[0])}…</p></a></li>' for r in s['related'])}</ul></section>
 <aside class="final"><h2>Обговоримо ваш проєкт?</h2><p>Напишіть, чим займаєтесь і що потрібно. Відповім і підкажу, з чого почати.</p><a class="btn" href="{TG}" target="_blank" rel="noopener">Написати в Telegram</a></aside>
</article>
'''
    md = f'''# {s["h1"]}

> {s["lead"]}

Сторінка: {BASE + path}
Замовити: Telegram {TG}

## Що входить
{chr(10).join(f"- **{a}.** {b}" for a, b in s["includes"])}

## Як працюємо
{chr(10).join(f"{i + 1}. {x}" for i, x in enumerate(s["steps"]))}

## Скільки коштує
{s["price"]}

## Часті питання
{chr(10).join(f"### {q}{chr(10)}{a}{chr(10)}" for q, a in faq)}
## Разом із цим замовляють
{chr(10).join(f"- [{SV[r]['card']}]({BASE}poslugy/{r}/)" for r in s["related"])}
'''
    MD[path] = md
    write(path, head(path, s['title'], s['desc'], ld) + chrome(path, body), md)


def services_hub():
    path = 'poslugy/'
    title = 'Послуги Primeson: сайти, SMM, реклама, SEO, брендинг, боти і CRM'
    desc = 'Усі послуги Primeson: сайти із заявками в Telegram і CRM, SMM, таргетована реклама, Google Ads, реклама в ChatGPT, SEO, брендинг, Telegram-боти й автоматизація.'
    bc = [('Головна', ''), ('Послуги', path)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', '@id': BASE + path, 'url': BASE + path, 'name': title, 'description': desc, 'inLanguage': 'uk', 'isPartOf': {'@id': BASE + '#site'},
         'mainEntity': {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'url': BASE + f'poslugy/{s["slug"]}/', 'name': s['card']} for i, s in enumerate(SERVICES)]}},
        crumbs(bc)]}
    order = sorted(SERVICES, key=lambda s: s['num'])
    body = f'''{crumbs_html(path, bc)}
<article class="page">
 <header class="hero"><span class="eyebrow">Послуги</span><h1>Сайти, соцмережі й реклама в одних руках</h1>
  <p class="lead">Оберіть, що потрібно вашому бізнесу. Усі заявки з сайту, реклами і соцмереж приходять в одне місце: у Telegram і CRM.</p></header>
 <ul class="grid svc">{''.join(f'<li><a href="{s["slug"]}/"><b>{s["num"]}</b><h2>{e(s["card"])}</h2><p>{e(s["desc"])}</p><span class="more">Детальніше</span></a></li>' for s in order)}</ul>
 <aside class="final"><h2>Не знаєте, з чого почати?</h2><p>Напишіть, чим займаєтесь, і я підкажу, що дасть найбільше заявок саме вам.</p><a class="btn" href="{TG}" target="_blank" rel="noopener">Написати в Telegram</a></aside>
</article>
'''
    md = '# Послуги Primeson\n\n> ' + desc + '\n\n' + '\n'.join(f'- [{s["card"]}]({BASE}poslugy/{s["slug"]}/): {s["desc"]}' for s in order) + f'\n\nЗамовити: Telegram {TG}\n'
    MD[path] = md
    write(path, head(path, title, desc, ld) + chrome(path, body), md)


def render_body(blocks):
    out = []
    for kind, v in blocks:
        if kind == 'p': out.append(f'<p>{e(v)}</p>')
        elif kind == 'h2': out.append(f'<h2>{e(v)}</h2>')
        elif kind == 'ul': out.append('<ul>' + ''.join(f'<li>{e(x)}</li>' for x in v) + '</ul>')
    return '\n'.join(out)


def md_body(blocks):
    out = []
    for kind, v in blocks:
        if kind == 'p': out.append(v + '\n')
        elif kind == 'h2': out.append(f'## {v}\n')
        elif kind == 'ul': out.append('\n'.join(f'- {x}' for x in v) + '\n')
    return '\n'.join(out)


def post_page(p):
    path = f'blog/{p["slug"]}/'
    up = '../../'
    mins = max(2, round(words(p) / 180))
    bc = [('Головна', ''), ('Блог', 'blog/'), (p['title'], path)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'BlogPosting', '@id': BASE + path + '#post', 'headline': p['title'], 'description': p['desc'], 'url': BASE + path, 'mainEntityOfPage': BASE + path,
         'datePublished': p['date'], 'dateModified': p.get('updated', p['date']), 'inLanguage': 'uk', 'image': OG, 'keywords': p['tags'], 'wordCount': words(p),
         'author': {'@type': 'Person', '@id': ME_ID, 'name': 'Ярослав Семенов', 'url': BASE},
         'publisher': {'@type': 'Organization', '@id': SITE_ID, 'name': 'Primeson', 'url': BASE},
         'isPartOf': {'@type': 'Blog', '@id': BASE + 'blog/'}},
        crumbs(bc)]}
    others = [q for q in POSTS if q is not p]
    body = f'''{crumbs_html(path, bc)}
<article class="page post">
 <header class="hero"><span class="eyebrow">{' · '.join(e(t) for t in p["tags"])}</span><h1>{e(p["title"])}</h1>
  <p class="meta">Ярослав Семенов · <time datetime="{p["date"]}">{udate(p["date"])}</time> · {mins} хв читання</p></header>
 <div class="prose">
{render_body(p["body"])}
 </div>
 <aside class="final"><h2>Потрібна допомога з цим?</h2><p>Пов’язані послуги: {', '.join(f'<a href="{up}poslugy/{s}/">{e(SV[s]["card"])}</a>' for s in p["services"])}.</p><a class="btn" href="{TG}" target="_blank" rel="noopener">Написати в Telegram</a></aside>
 {f'<section aria-labelledby="more"><h2 id="more">Ще статті</h2><ul class="links">' + ''.join(f'<li><a href="{up}blog/{q["slug"]}/">{e(q["title"])}</a></li>' for q in others) + '</ul></section>' if others else ''}
</article>
'''
    md = f'''# {p["title"]}

> {p["desc"]}

Автор: Ярослав Семенов, Primeson. Опубліковано: {p["date"]}. Сторінка: {BASE + path}

{md_body(p["body"])}
Пов’язані послуги: {', '.join(f"[{SV[s]['card']}]({BASE}poslugy/{s}/)" for s in p["services"])}
'''
    MD[path] = md
    write(path, head(path, p['title'] + ' | Блог Primeson', p['desc'], ld, 'article') + chrome(path, body), md)


def blog_index():
    path = 'blog/'
    title = 'Блог Primeson: сайти, заявки, реклама і SEO для бізнесу'
    desc = 'Практичні статті про сайти, які приводять заявки, автоматизацію в Telegram і CRM, рекламу, SEO і підготовку сайту до ІІ-асистентів.'
    bc = [('Головна', ''), ('Блог', path)]
    ps = sorted(POSTS, key=lambda p: p['date'], reverse=True)
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Blog', '@id': BASE + path, 'url': BASE + path, 'name': title, 'description': desc, 'inLanguage': 'uk',
         'publisher': {'@id': SITE_ID}, 'blogPost': [{'@type': 'BlogPosting', 'headline': p['title'], 'url': BASE + f'blog/{p["slug"]}/', 'datePublished': p['date']} for p in ps]},
        crumbs(bc)]}
    body = f'''{crumbs_html(path, bc)}
<article class="page">
 <header class="hero"><span class="eyebrow">Блог</span><h1>Блог про сайти, заявки і просування</h1><p class="lead">{e(desc)}</p></header>
 <ul class="cards">{''.join(f'<li><a href="{p["slug"]}/"><span class="eyebrow">{" · ".join(e(t) for t in p["tags"])}</span><h2>{e(p["title"])}</h2><p>{e(p["desc"])}</p><time datetime="{p["date"]}">{udate(p["date"])}</time></a></li>' for p in ps)}</ul>
</article>
'''
    md = '# Блог Primeson\n\n> ' + desc + '\n\n' + '\n'.join(f'- [{p["title"]}]({BASE}blog/{p["slug"]}/) ({p["date"]}): {p["desc"]}' for p in ps) + '\n'
    MD[path] = md
    write(path, head(path, title, desc, ld) + chrome(path, body), md)


def home_blog():
    # карточки последних статей на главной, между <!-- blog:start --> и <!-- blog:end -->
    p = os.path.join(ROOT, 'index.html')
    s = open(p, encoding='utf-8').read()
    ps = sorted(POSTS, key=lambda p: p['date'], reverse=True)[:3]
    cards = ('<!-- blog:start (генерирует tools/pages/build.py) -->\n  <ul class="bl-g">' +
             ''.join(f'<li><a href="blog/{x["slug"]}/"><span class="eyebrow">{" · ".join(e(t) for t in x["tags"])}</span><h3>{e(x["title"])}</h3><p>{e(x["desc"])}</p><time datetime="{x["date"]}">{udate(x["date"])}</time></a></li>' for x in ps) +
             '</ul>\n  <!-- blog:end -->')
    s, n = re.subn(r'<!-- blog:start.*?<!-- blog:end -->', cards, s, flags=re.S)
    if n: open(p, 'w', encoding='utf-8').write(s)


def sitemap(today):
    urls = [('', today)] + [('poslugy/', today)] + [(f'poslugy/{s["slug"]}/', today) for s in SERVICES] + [('blog/', today)] + [(f'blog/{p["slug"]}/', p.get('updated', p['date'])) for p in POSTS]
    x = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{BASE}{u}</loc><lastmod>{d}</lastmod></url>\n' for u, d in urls) + '</urlset>\n'
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(x)


def llms():
    p = os.path.join(ROOT, 'llms.txt')
    s = open(p, encoding='utf-8').read()
    block = ('<!-- pages:start (генерирует tools/pages/build.py) -->\n## Страницы услуг (украинский)\n' +
             '\n'.join(f'- [{x["card"]}]({BASE}poslugy/{x["slug"]}/): {x["desc"]}' for x in SERVICES) +
             '\n\n## Блог (украинский)\n' + '\n'.join(f'- [{x["title"]}]({BASE}blog/{x["slug"]}/)' for x in POSTS) +
             f'\n\nПолный текст всех страниц услуг и статей в Markdown: {BASE}llms-full.txt. У каждой страницы есть Markdown-версия: адрес страницы + index.md\n<!-- pages:end -->')
    if '<!-- pages:start' in s:
        s = re.sub(r'<!-- pages:start.*?<!-- pages:end -->', block, s, flags=re.S)
    else:
        s = s.replace('\n## In English', '\n' + block + '\n\n## In English', 1)
    open(p, 'w', encoding='utf-8').write(s)
    full = '# Primeson — повний текст сторінок послуг і блогу\n\n' + '\n\n---\n\n'.join(MD[k] for k in MD)
    open(os.path.join(ROOT, 'llms-full.txt'), 'w', encoding='utf-8').write(full)


if __name__ == '__main__':
    import datetime
    for s in SERVICES: service_page(s)
    services_hub()
    for p in POSTS: post_page(p)
    blog_index()
    home_blog()
    sitemap(datetime.date.today().isoformat())
    llms()
    print('pages:', len(MD))
