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
IG = 'https://www.instagram.com/moood.agency'
IG_NAME = '@moood.agency'

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
# ID Google Analytics и Microsoft Clarity берём из assets/site.js: политика cookie описывает то, что реально подключено
_JS = open(os.path.join(ROOT, 'assets', 'site.js'), encoding='utf-8').read()
GA_ID = re.search(r"var GA_ID='([^']*)'", _JS).group(1)
CLARITY_ID = re.search(r"CLARITY_ID='([^']*)'", _JS).group(1)
BASE = 'https://primeson-web.github.io/primeson-site/'
SITE_ID = BASE + '#service'
ME_ID = BASE + '#me'
OG = BASE + 'media/og.jpg?v=20261222'
LOGO = BASE + 'assets/icon-512.png'
SV = {s['slug']: s for s in SERVICES}
MONTHS = ['січня', 'лютого', 'березня', 'квітня', 'травня', 'червня', 'липня', 'серпня', 'вересня', 'жовтня', 'листопада', 'грудня']
e = lambda s: html.escape(s, quote=True)


def udate(d):
    y, m, dd = d.split('-')
    return f'{int(dd)} {MONTHS[int(m) - 1]} {y}'


def words(post):
    n = 0
    for kind, v in post['body']:
        n += len((' '.join(x if isinstance(x, str) else ' '.join(x) for x in v) if isinstance(v, list) else v).split())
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
<meta property="og:site_name" content="MOOD">
<meta property="og:locale" content="uk_UA">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{OG}">
<meta name="twitter:card" content="summary_large_image">
<!-- Markdown-версия этой страницы для ИИ-ассистентов и агентов -->
<link rel="alternate" type="text/markdown" href="{url}index.md" title="Markdown">
<link rel="icon" href="{up}assets/icon.svg" type="image/svg+xml">
<link rel="icon" href="{up}assets/icon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="{up}assets/icon-192.png">
<link rel="preload" as="font" type="font/woff2" href="{up}assets/fonts/unbounded-cyrillic.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="{up}assets/fonts/manrope-cyrillic.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="{up}assets/fonts/manrope-latin.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="{up}assets/fonts/unbounded-latin.woff2" crossorigin>
<link rel="stylesheet" href="{up}assets/fonts.css">
<link rel="stylesheet" href="{up}assets/pages.css">
<link rel="stylesheet" href="{up}assets/site.css">
<script src="{up}assets/site.js"></script>
<script src="{up}assets/transition.js"></script>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
'''


# Общая шапка и подвал: одни и те же на всех страницах (и на двух ручных: index.html, poslugy/rozrobka-saitiv/ — вставляются между маркерами)
NAV = [('poslugy/', 'Послуги'), ('poslugy/rozrobka-saitiv/', 'Сайти'), ('blog/', 'Блог'), ('kontakty/', 'Контакти')]
SVG_SUN = '<svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
SVG_MOON = '<svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>'
SVG_TG = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21.9 4.3 18.7 19.4c-.2 1-.9 1.3-1.7.8l-4.8-3.6-2.3 2.2c-.3.3-.5.5-1 .5l.3-4.9 8.9-8c.4-.3-.1-.5-.6-.2L6.5 13.1 1.8 11.6c-1-.3-1-1 .2-1.5L20.5 3c.9-.3 1.6.2 1.4 1.3z"/></svg>'
SVG_IG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/></svg>'


def top_html(path, bc=None):
    up = '../' * path.count('/')
    cur = max((k for k, _ in NAV if path.startswith(k)), key=len, default=None)
    cu = ' aria-current="page"'
    nav = ''.join(f'<a href="{up}{k}"{cu if k == cur else ""}>{n}</a>' for k, n in NAV)
    return f'''<header class="top">
 <a class="logo" href="{up or './'}" aria-label="MOOD, на головну">MO<span class="g">OD</span></a>
 {crumbs_html(path, bc) if bc else ''}
 <nav id="menu" aria-label="Головне меню">{nav}</nav>
 <a class="ico d3" href="{up}lab/" aria-label="3D-сцени MOOD" title="3D-сцени">3D</a>
 <button class="ico theme" type="button" data-theme-toggle aria-label="Увімкнути світлу тему">{SVG_SUN}{SVG_MOON}</button>
 <button class="ico burger" type="button" aria-controls="menu" aria-expanded="false" aria-label="Меню"><svg class="m" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 8h16M4 16h16"/></svg><svg class="x" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>
 <a class="tg" href="{TG}" target="_blank" rel="noopener">Написати</a>
</header>'''


def foot_html(path):
    up = '../' * path.count('/')
    import datetime
    order = sorted(SERVICES, key=lambda x: x['num'])
    return f'''<footer class="foot">
 <div class="f-brand"><a class="logo" href="{up or './'}" aria-label="MOOD, на головну">MO<span class="g">OD</span></a>
  <p>Digital-агенція: маркетинг і просування, SMM, розробка сайтів, брендинг.</p>
  <div class="f-soc"><a href="{TG}" target="_blank" rel="noopener">{SVG_TG}Telegram</a><a href="{IG}" target="_blank" rel="noopener">{SVG_IG}Instagram</a></div></div>
 <nav aria-label="Послуги"><h2>Послуги</h2>{''.join(f'<a href="{up}poslugy/{x["slug"]}/">{e(x["card"])}</a>' for x in order)}</nav>
 <nav aria-label="MOOD"><h2>MOOD</h2><a href="{up or './'}">Головна</a><a href="{up}poslugy/rozrobka-saitiv/#maker">Конструктор сайту</a><a href="{up}kontakty/">Контакти</a><a href="{up}litsenzii/">Ліцензії</a></nav>
 <div class="f-word" aria-hidden="true">MOOD</div>
 <div class="f-bot"><span>© {datetime.date.today().year} MOOD digital agency</span><span><a href="{up}kontakty/">Контакти</a><a href="{up}cookies/">Політика cookie</a><button type="button" data-consent-open>Налаштування cookie</button><a href="{up}litsenzii/">Ліцензії</a></span></div>
</footer>'''


def chrome(path, body, bc=None):
    return (f'<a class="skip" href="#main">До змісту</a>\n<span id="top-of-page"></span>{top_html(path, bc)}\n<main id="main">\n' + body + '</main>\n' + foot_html(path) + '\n')


def inject(path, rel, bc=None):
    """вставляет общую шапку и подвал в ручную страницу между маркерами"""
    p = os.path.join(ROOT, rel)
    s = open(p, encoding='utf-8').read()
    s, a = re.subn(r'<!-- top:start -->.*?<!-- top:end -->', lambda m: '<!-- top:start -->' + top_html(path, bc) + '<!-- top:end -->', s, flags=re.S)
    s, b = re.subn(r'<!-- foot:start -->.*?<!-- foot:end -->', lambda m: '<!-- foot:start -->' + foot_html(path) + '<!-- foot:end -->', s, flags=re.S)
    assert a == 1 and b == 1, rel
    open(p, 'w', encoding='utf-8').write(s)


def crumbs(items):
    """items: [(name, path or None)] — html и schema BreadcrumbList"""
    ld = {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': BASE + p} for i, (n, p) in enumerate(items)]}
    return ld


SVG_HOME = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 11.5 12 4l9 7.5"/><path d="M5.5 10v9.5h13V10"/></svg>'
SVG_SEP = '<svg class="sep" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>'


def crumbs_html(path, items):
    up = '../' * path.count('/')
    parts = []
    for i, (n, p) in enumerate(items):
        if i == len(items) - 1:
            parts.append(f'<span aria-current="page">{e(n)}</span>')
        else:
            parts.append(f'<a href="{(up + p) or "./"}">{SVG_HOME if i == 0 else ""}{e(n)}</a>')
    return '<nav class="crumbs" aria-label="Ви тут">' + SVG_SEP.join(parts) + '</nav>'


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
         'provider': {'@type': 'ProfessionalService', '@id': SITE_ID, 'name': 'MOOD', 'url': BASE}},
        {'@type': 'WebPage', '@id': BASE + path, 'url': BASE + path, 'name': s['title'], 'description': s['desc'], 'inLanguage': 'uk',
         'isPartOf': {'@id': BASE + '#site'}, 'about': {'@id': BASE + path + '#service'}},
        {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]},
        crumbs(bc)]}
    calc = f' <a class="btn ghost" href="{up}#maker">Порахувати в конструкторі</a>' if s['slug'] == 'rozrobka-saitiv' else ''
    body = f'''<article class="page">
 <header class="hero"><span class="eyebrow">{s["num"]} · Послуга</span><h1>{e(s["h1"])}</h1><p class="lead">{e(s["lead"])}</p>
  <div class="acts"><a class="btn" href="{TG}" target="_blank" rel="noopener">Обговорити проєкт</a>{calc}</div></header>
 <section aria-labelledby="inc"><h2 id="inc">Що входить</h2><ul class="grid">{''.join(f'<li><h3>{e(a)}</h3><p>{e(b)}</p></li>' for a, b in s['includes'])}</ul></section>
 <section aria-labelledby="how"><h2 id="how">Як працюємо</h2><ol class="steps">{''.join(f'<li>{e(x)}</li>' for x in s['steps'])}</ol></section>
 <section aria-labelledby="price" class="price"><h2 id="price">Скільки коштує</h2><p>{e(s["price"])}</p></section>
 <section aria-labelledby="faq"><h2 id="faq">Часті питання</h2>{faq_html(faq)}</section>
 {f'<section aria-labelledby="rd"><h2 id="rd">Статті на тему</h2><ul class="links">' + ''.join(f'<li><a href="{up}blog/{p["slug"]}/">{e(p["title"])}</a></li>' for p in posts) + '</ul></section>' if posts else ''}
 <section aria-labelledby="rel"><h2 id="rel">Разом із цим замовляють</h2><ul class="grid small">{''.join(f'<li><a href="{up}poslugy/{r}/"><h3>{e(SV[r]["card"])}</h3><p>{e(SV[r]["lead"][:110].rsplit(" ",1)[0])}…</p></a></li>' for r in s['related'])}</ul></section>
 <aside class="final"><h2>Обговоримо ваш проєкт?</h2><p>Напишіть, чим займаєтесь і що потрібно. Ми відповімо й підкажемо, з чого почати.</p><a class="btn" href="{TG}" target="_blank" rel="noopener">Написати нам</a></aside>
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
    write(path, head(path, s['title'], s['desc'], ld) + chrome(path, body, bc), md)


def services_hub():
    path = 'poslugy/'
    title = 'Послуги digital-агенції: сайти, SMM, реклама, SEO | MOOD'
    desc = 'Усі послуги MOOD: маркетинг і просування, SMM, таргетована реклама, Google Ads, SEO, розробка сайтів, брендинг.'
    bc = [('Головна', ''), ('Послуги', path)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', '@id': BASE + path, 'url': BASE + path, 'name': title, 'description': desc, 'inLanguage': 'uk', 'isPartOf': {'@id': BASE + '#site'},
         'mainEntity': {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'url': BASE + f'poslugy/{s["slug"]}/', 'name': s['card']} for i, s in enumerate(SERVICES)]}},
        crumbs(bc)]}
    order = sorted(SERVICES, key=lambda s: s['num'])
    body = f'''<article class="page">
 <header class="hero"><span class="eyebrow">Послуги</span><h1>Маркетинг, сайти й брендинг в одній команді</h1>
  <p class="lead">Оберіть, що потрібно вашому бізнесу: одну послугу чи комплексне просування. Стратегію, дизайн і рекламу веде одна команда.</p></header>
 <ul class="grid svc">{''.join(f'<li><a href="{s["slug"]}/"><b>{s["num"]}</b><h2>{e(s["card"])}</h2><p>{e(s["desc"])}</p><span class="more">Детальніше</span></a></li>' for s in order)}</ul>
 <aside class="final"><h2>Не знаєте, з чого почати?</h2><p>Напишіть, чим займаєтесь, і ми підкажемо, що дасть найбільший результат саме вам.</p><a class="btn" href="{TG}" target="_blank" rel="noopener">Написати нам</a></aside>
</article>
'''
    md = '# Послуги MOOD\n\n> ' + desc + '\n\n' + '\n'.join(f'- [{s["card"]}]({BASE}poslugy/{s["slug"]}/): {s["desc"]}' for s in order) + f'\n\nЗамовити: Telegram {TG}\n'
    MD[path] = md
    write(path, head(path, title, desc, ld) + chrome(path, body, bc), md)


def contacts_page():
    path = 'kontakty/'
    title = 'Контакти MOOD: Telegram і Instagram'
    desc = 'Як зв’язатися з MOOD: Telegram для заявок і питань щодо проєкту, Instagram агенції. Що написати в першому повідомленні, щоб швидше отримати відповідь і ціну.'
    bc = [('Головна', ''), ('Контакти', path)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'ContactPage', '@id': BASE + path, 'url': BASE + path, 'name': title, 'description': desc, 'inLanguage': 'uk', 'isPartOf': {'@id': BASE + '#site'},
         'about': {'@type': 'Organization', '@id': SITE_ID, 'name': 'MOOD', 'url': BASE, 'sameAs': [IG, TG],
                   'contactPoint': {'@type': 'ContactPoint', 'contactType': 'customer service', 'url': TG, 'availableLanguage': ['uk', 'ru']}}},
        crumbs(bc)]}
    body = f'''<article class="page">
 <header class="hero"><span class="eyebrow">Контакти</span><h1>Напишіть нам</h1>
  <p class="lead">Розкажіть, чим займаєтесь і що потрібно: сайт, соцмережі, реклама чи все разом. Відповімо й підкажемо, з чого почати.</p></header>
 <ul class="ct">
  <li><span class="ic">{SVG_TG}</span><h2>Telegram</h2><p class="h">@yaroslav_primeson</p><p>Найшвидший спосіб: заявки, питання щодо проєкту й ціни. Сюди ж приходять заявки з конструктора сайту.</p><a class="btn" href="{TG}" target="_blank" rel="noopener">Написати в Telegram</a></li>
  <li><span class="ic">{SVG_IG}</span><h2>Instagram</h2><p class="h">{IG_NAME}</p><p>Instagram агенції MOOD. Можна написати в Direct.</p><a class="btn ghost" href="{IG}" target="_blank" rel="noopener">Відкрити Instagram</a></li>
 </ul>
 <section aria-labelledby="first"><h2 id="first">Що написати в першому повідомленні</h2><ol class="steps">
  <li>Чим займається ваш бізнес і в якому місті чи країні працюєте.</li>
  <li>Що потрібно: сайт, SMM, реклама, SEO, брендинг чи все разом.</li>
  <li>Посилання на ваш сайт або соцмережі, якщо вони вже є.</li>
  <li>Бажані терміни й орієнтовний бюджет, якщо вже думали про нього.</li></ol></section>
 <aside class="final"><h2>Хочете порахувати сайт самостійно?</h2><p>Оберіть сферу, колір і функції в конструкторі: ціна порахується одразу, а свій вибір можна надіслати нам однією кнопкою.</p><a class="btn" href="../poslugy/rozrobka-saitiv/#maker">Відкрити конструктор</a></aside>
</article>
'''
    md = f'''# Контакти MOOD

> {desc}

- Telegram: {TG} (заявки, питання щодо проєкту й ціни)
- Instagram: {IG} ({IG_NAME})

## Що написати в першому повідомленні
1. Чим займається ваш бізнес і в якому місті чи країні працюєте.
2. Що потрібно: сайт, SMM, реклама, SEO, брендинг чи все разом.
3. Посилання на ваш сайт або соцмережі, якщо вони вже є.
4. Бажані терміни й орієнтовний бюджет.
'''
    MD[path] = md
    write(path, head(path, title, desc, ld) + chrome(path, body, bc), md)


def licenses_page():
    path = 'litsenzii/'
    title = 'Ліцензії та авторство | MOOD'
    desc = 'Сторонні матеріали на сайті MOOD: 3D-модель авто, шрифти й бібліотеки, їхні автори та ліцензії.'
    bc = [('Головна', ''), ('Ліцензії', path)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': BASE + path, 'url': BASE + path, 'name': title, 'description': desc, 'inLanguage': 'uk', 'isPartOf': {'@id': BASE + '#site'}}, crumbs(bc)]}
    body = f'''<article class="page post">
 <header class="hero"><span class="eyebrow">Ліцензії</span><h1>Ліцензії та авторство</h1><p class="lead">{e(desc)}</p></header>
 <div class="prose">
<h2>3D-модель авто</h2>
<p>«<a href="https://sketchfab.com/3d-models/mersedes-benz-g63-amg-e5e2a1d2238048a1a494b3df983c16bb" target="_blank" rel="noopener">Mersedes-Benz G63 AMG</a>», автор BlackSnow02, ліцензія <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a>. Використовується в порівнянні й конструкторі на сторінці «Сайти» (сфера «Авто»). Зміни: прибрано двигун і дублікати деталей, модель стиснено для швидкого завантаження.</p>
<h2>Шрифти</h2>
<p>Unbounded і Manrope (розміщені на сервері сайту), ліцензія <a href="https://openfontlicense.org/" target="_blank" rel="noopener">SIL Open Font License 1.1</a>.</p>
<h2>Бібліотеки</h2>
<p><a href="https://threejs.org/" target="_blank" rel="noopener">three.js</a> для 3D-сцен, ліцензія MIT.</p>
 </div>
</article>
'''
    md = f'''# Ліцензії та авторство

> {desc}

- 3D-модель авто: «Mersedes-Benz G63 AMG», BlackSnow02, https://sketchfab.com/3d-models/mersedes-benz-g63-amg-e5e2a1d2238048a1a494b3df983c16bb, ліцензія CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Зміни: прибрано двигун і дублікати деталей, модель стиснено.
- Шрифти Unbounded і Manrope: SIL Open Font License 1.1.
- three.js: MIT.
'''
    write(path, head(path, title, desc, ld) + chrome(path, body, bc), md)


def cookies_page():
    path = 'cookies/'
    title = 'Політика cookie | MOOD'
    desc = 'Які дані сайт MOOD зберігає у вашому браузері, навіщо, як довго, які сторонні сервіси бачать ваш запит і як змінити свій вибір.'
    bc = [('Головна', ''), ('Політика cookie', path)]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': BASE + path, 'url': BASE + path, 'name': title, 'description': desc, 'inLanguage': 'uk', 'isPartOf': {'@id': BASE + '#site'}, 'dateModified': '2026-12-21'}, crumbs(bc)]}
    rows = [  # хранилище браузера
            ('mood-theme', 'Сховище браузера (localStorage)', 'Необхідні', 'Запам’ятовує світлу чи темну тему.', 'Доки ви не очистите дані сайту'),
            ('sound', 'Сховище браузера (localStorage)', 'Необхідні', 'Запам’ятовує, чи увімкнений звук тестової заявки на головній.', 'Доки ви не очистите дані сайту'),
            ('pt-cover', 'Сховище сесії (sessionStorage)', 'Необхідні', 'Плавний перехід між сторінками: позначка на кілька секунд під час переходу.', 'До закриття вкладки'),
            ('mood-consent', 'Сховище браузера (localStorage)', 'Необхідні', 'Ваш вибір щодо cookie, щоб не питати щоразу.', '12 місяців, потім спитаємо знову')]
    if GA_ID:
        rows += [('mood-internal', 'Сховище браузера (localStorage)', 'Лише пристрої команди MOOD', 'Позначає наші власні візити, щоб не рахувати їх у статистиці. У відвідувачів не створюється.', 'Доки не знімемо позначку'),
                 ('_ga', 'Cookie', 'Аналітика (лише за згодою)', 'Google Analytics: розрізняє відвідувачів за випадковим ідентифікатором, без імені.', '2 роки'),
                 (f'_ga_{GA_ID[2:]}', 'Cookie', 'Аналітика (лише за згодою)', 'Google Analytics: зберігає стан сеансу.', '2 роки')]
    if CLARITY_ID:
        rows += [('_clck', 'Cookie', 'Аналітика (лише за згодою)', 'Microsoft Clarity: розрізняє відвідувачів за випадковим ідентифікатором.', '1 рік'),
                 ('_clsk', 'Cookie', 'Аналітика (лише за згодою)', 'Microsoft Clarity: об’єднує перегляди сторінок в один запис візиту.', '1 день')]
    table = '<div class="tbl"><table><thead><tr><th>Назва</th><th>Де зберігається</th><th>Категорія</th><th>Навіщо</th><th>Строк</th></tr></thead><tbody>' + ''.join(
        f'<tr><td><code>{a}</code></td><td>{e(b)}</td><td>{e(c)}</td><td>{e(d)}</td><td>{e(f)}</td></tr>' for a, b, c, d, f in rows) + '</tbody></table></div>'
    if GA_ID:
        SHORT = f'<p>Необхідні налаштування (тема, звук, ваш вибір щодо cookie) зберігаються у вашому браузері завжди. Google Analytics {"і Microsoft Clarity вмикаються " if CLARITY_ID else "вмикається "}лише після вашої згоди на «Аналітику». Рекламних пікселів немає.</p>'
        ANALYTICS = ('<p><b>Google Analytics 4</b> (Google Ireland Limited). Допомагає зрозуміти, що на сайті зручно, а що ні. Після вашої згоди збираємо:</p>'
                     '<ul><li>які сторінки й блоки переглядають, скільки часу і до якого місця гортають;</li>'
                     '<li>натискання: меню, кнопки, запитання, перехід у Telegram та Instagram, вибір у конструкторі сайту;</li>'
                     '<li>технічне: тип пристрою, приблизне місто, звідки прийшли, швидкість завантаження, помилки сторінки.</li></ul>'
                     '<p>Імен, телефонів, введеного чи скопійованого тексту не збираємо. Відвідувача позначає випадковий ідентифікатор у cookie _ga. '
                     'Скрипт завантажується з googletagmanager.com лише після вашої згоди; без неї Google Analytics нічого не отримує. Якщо згоду відкликати, відправку вимкнемо, а cookie _ga видалимо. '
                     'Дані можуть оброблятися на серверах Google за межами ЄС відповідно до <a href="https://policies.google.com/privacy" target="_blank" rel="noopener">політики Google</a>.</p>'
                     + ('<p><b>Microsoft Clarity</b> (Microsoft Corporation). Після вашої згоди записує візит: рухи курсора, натискання й прокрутку, і будує карти кліків. Введений у поля текст приховується. '
                        'Clarity також може встановлювати cookie Microsoft на своїх доменах (clarity.ms, bing.com). Якщо згоду відкликати, запис зупинимо, а cookie _clck і _clsk видалимо. '
                        'Дані обробляє Microsoft відповідно до <a href="https://privacy.microsoft.com/privacystatement" target="_blank" rel="noopener">своєї політики</a>.</p>' if CLARITY_ID else '')
                     + '<p>Рекламні пікселі (Meta, Google Ads) не підключені; якщо з’являться, теж лише за згодою.</p>')
        GA_LI = '<li>Google Analytics (googletagmanager.com, google-analytics.com): лише після згоди на «Аналітику».</li>' + ('<li>Microsoft Clarity (clarity.ms): лише після згоди на «Аналітику».</li>' if CLARITY_ID else '')
    else:
        SHORT = '<p>Сайт не використовує рекламних чи аналітичних cookie. Ми зберігаємо у вашому браузері лише кілька необхідних налаштувань. Вони не передаються нам і не використовуються, щоб вас відстежувати.</p>'
        ANALYTICS = '<p>Зараз не підключені. Якщо ми додамо статистику відвідувань або рекламні пікселі (наприклад, Meta чи Google Ads), вони завантажуватимуться лише після вашої згоди в налаштуваннях cookie, а цю сторінку буде оновлено зі списком сервісів.</p>'
        GA_LI = ''
    body = f'''<article class="page post">
 <header class="hero"><span class="eyebrow">Cookie</span><h1>Політика cookie</h1><p class="lead">{e(desc)}</p><p class="meta">Оновлено: 21 грудня 2026</p></header>
 <div class="prose">
<h2>Коротко</h2>
{SHORT}
<h2>Що зберігається у вашому браузері</h2>
{table}
<h2>Аналітика й реклама</h2>
{ANALYTICS}
<h2>Сторонні сервіси, що завантажуються зі сторінками</h2>
<p>Шрифти розміщені на нашому сервері, тож Google ваш запит не бачить.</p>
<ul><li>jsDelivr (cdn.jsdelivr.net): бібліотека three.js для 3D-сцен.</li>{GA_LI}
<li>Посилання на Telegram та Instagram відкривають ці сервіси лише після вашого натискання; далі діють їхні правила.</li></ul>
<h2>Як змінити вибір</h2>
<p>Натисніть «Налаштування cookie» в підвалі будь-якої сторінки або кнопку нижче. Також можна очистити дані сайту в налаштуваннях браузера.</p>
<p><button type="button" class="btn" data-consent-open>Налаштування cookie</button></p>
<h2>Питання</h2>
<p>Напишіть нам у <a href="{TG}" target="_blank" rel="noopener">Telegram</a> або перегляньте сторінку <a href="../kontakty/">Контакти</a>.</p>
 </div>
</article>
'''
    md = f'''# Політика cookie MOOD

> {desc}

Оновлено: 2026-12-21. {'Google Analytics 4 — лише після згоди на аналітику; рекламних пікселів немає' if GA_ID else 'Рекламних і аналітичних cookie немає'}. Що зберігається в браузері:
{chr(10).join(f"- `{a}` ({b}, {c}): {d} Строк: {f}." for a, b, c, d, f in rows)}

{'Google Analytics завантажується з googletagmanager.com лише після згоди; згоду можна відкликати, тоді cookie _ga видаляються.' if GA_ID else 'Аналітика й реклама зараз не підключені; якщо з’являться, завантажуватимуться лише після згоди.'}
Шрифти розміщені на сервері сайту. Сторонні сервіси: jsDelivr (three.js). Telegram та Instagram відкриваються лише за натисканням.
'''
    MD[path] = md
    write(path, head(path, title, desc, ld) + chrome(path, body, bc), md)


def render_body(blocks):
    out = []
    for kind, v in blocks:
        if kind == 'p': out.append(f'<p>{e(v)}</p>')
        elif kind == 'h2': out.append(f'<h2>{e(v)}</h2>')
        elif kind == 'table':
            out.append('<div class="tbl"><table class="tprice"><thead><tr>' + ''.join(f'<th scope="col">{e(x)}</th>' for x in v[0]) + '</tr></thead><tbody>' +
                       ''.join('<tr>' + ''.join(f'<td>{e(x)}</td>' for x in r) + '</tr>' for r in v[1:]) + '</tbody></table></div>')
        elif kind == 'ul': out.append('<ul>' + ''.join(f'<li>{e(x)}</li>' for x in v) + '</ul>')
    return '\n'.join(out)


def md_body(blocks):
    out = []
    for kind, v in blocks:
        if kind == 'p': out.append(v + '\n')
        elif kind == 'h2': out.append(f'## {v}\n')
        elif kind == 'table':
            out.append('\n'.join('| ' + ' | '.join(r) + ' |' for r in [v[0], ['---'] * len(v[0])] + v[1:]) + '\n')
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
         'publisher': {'@type': 'Organization', '@id': SITE_ID, 'name': 'MOOD', 'url': BASE, 'logo': LOGO},
         'isPartOf': {'@type': 'Blog', '@id': BASE + 'blog/'}},
        crumbs(bc)]}
    others = [q for q in POSTS if q is not p]
    body = f'''<article class="page post">
 <header class="hero"><span class="eyebrow">{' · '.join(e(t) for t in p["tags"])}</span><h1>{e(p["title"])}</h1>
  <p class="meta">Ярослав Семенов · <time datetime="{p["date"]}">{udate(p["date"])}</time> · {mins} хв читання</p></header>
 <div class="prose">
{render_body(p["body"])}
 </div>
 <aside class="final"><h2>Потрібна допомога з цим?</h2><p>Пов’язані послуги: {', '.join(f'<a href="{up}poslugy/{s}/">{e(SV[s]["card"])}</a>' for s in p["services"])}.</p><a class="btn" href="{TG}" target="_blank" rel="noopener">Написати нам</a></aside>
 {f'<section aria-labelledby="more"><h2 id="more">Ще статті</h2><ul class="links">' + ''.join(f'<li><a href="{up}blog/{q["slug"]}/">{e(q["title"])}</a></li>' for q in others) + '</ul></section>' if others else ''}
</article>
'''
    md = f'''# {p["title"]}

> {p["desc"]}

Автор: Ярослав Семенов, MOOD. Опубліковано: {p["date"]}. Сторінка: {BASE + path}

{md_body(p["body"])}
Пов’язані послуги: {', '.join(f"[{SV[s]['card']}]({BASE}poslugy/{s}/)" for s in p["services"])}
'''
    MD[path] = md
    write(path, head(path, p['title'] + ' | Блог MOOD', p['desc'], ld, 'article') + chrome(path, body, bc), md)


def blog_index():
    path = 'blog/'
    title = 'Блог MOOD: сайти, заявки, реклама і SEO для бізнесу'
    desc = 'Практичні статті про сайти, рекламу, SEO і підготовку сайту до ШІ-асистентів.'
    bc = [('Головна', ''), ('Блог', path)]
    ps = sorted(POSTS, key=lambda p: p['date'], reverse=True)
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Blog', '@id': BASE + path, 'url': BASE + path, 'name': title, 'description': desc, 'inLanguage': 'uk',
         'publisher': {'@id': SITE_ID}, 'blogPost': [{'@type': 'BlogPosting', 'headline': p['title'], 'url': BASE + f'blog/{p["slug"]}/', 'datePublished': p['date']} for p in ps]},
        crumbs(bc)]}
    body = f'''<article class="page">
 <header class="hero"><span class="eyebrow">Блог</span><h1>Блог про сайти, заявки і просування</h1><p class="lead">{e(desc)}</p></header>
 <ul class="cards">{''.join(f'<li><a href="{p["slug"]}/"><span class="eyebrow">{" · ".join(e(t) for t in p["tags"])}</span><h2>{e(p["title"])}</h2><p>{e(p["desc"])}</p><time datetime="{p["date"]}">{udate(p["date"])}</time></a></li>' for p in ps)}</ul>
</article>
'''
    md = '# Блог MOOD\n\n> ' + desc + '\n\n' + '\n'.join(f'- [{p["title"]}]({BASE}blog/{p["slug"]}/) ({p["date"]}): {p["desc"]}' for p in ps) + '\n'
    MD[path] = md
    write(path, head(path, title, desc, ld) + chrome(path, body, bc), md)


def not_found_page():
    # GitHub Pages отдаёт 404.html на любом несуществующем адресе и любой глубине: пути только абсолютные
    path = '404/'
    root = '/' + BASE.split('/', 3)[3]
    title = 'Сторінку не знайдено | MOOD'
    desc = 'Такої сторінки на сайті MOOD немає. Перейдіть на головну або напишіть нам.'
    h = head(path, title, desc, {})
    h = re.sub(r'<link rel="canonical".*?>\n|<meta property="og:url".*?>\n|<!-- Markdown-версия.*?-->\n<link rel="alternate".*?>\n|<script type="application/ld\+json">.*?</script>\n', '', h)
    h = h.replace('content="index,follow,max-image-preview:large"', 'content="noindex,follow"').replace('<html lang="uk">', '<html lang="uk" data-page="404">')
    h += """<style>
.nf{text-align:center}.nf .hero{max-width:none}
.nf-n{display:flex;justify-content:center;align-items:center;gap:.04em;margin:clamp(8px,3vh,32px) 0 32px;font:800 clamp(120px,min(30vw,34vh),260px)/.8 var(--display);letter-spacing:-.04em;color:var(--ink);user-select:none}
.nf-o{position:relative;flex:none;width:.74em;height:.74em;border-radius:50%;background:radial-gradient(circle at calc(34% + var(--x,0)*14%) calc(28% + var(--y,0)*14%),#fff 0,#ffd9c8 7%,#ffa683 24%,#e678b5 54%,#a45fd0 82%,#6d3fa0 100%);
 box-shadow:0 .06em .3em -.06em rgba(230,120,181,.6),inset -.03em -.05em .12em rgba(50,10,70,.45);transform:translate(calc(var(--x,0)*.05em),calc(var(--y,0)*.05em));transition:transform .5s cubic-bezier(.16,1,.3,1);animation:nf-in 1s cubic-bezier(.16,1,.3,1) both}
@keyframes nf-in{from{translate:0 -.7em;scale:.7;opacity:0}}
.nf h1{margin:0 auto}.nf .lead{margin:16px auto 0;max-width:46ch}.nf .acts{justify-content:center}
.nf .grid{text-align:left;margin-top:48px}
@media (min-width:1000px){.nf .grid{grid-template-columns:repeat(4,minmax(0,1fr))}}
@media (prefers-reduced-motion:reduce){.nf-o{animation:none;transition:none;transform:none}}
</style>
"""
    links = [('poslugy/', 'Послуги', 'Сайти, SMM, реклама, SEO, брендинг.'), ('poslugy/rozrobka-saitiv/#maker', 'Конструктор сайту', 'Зберіть свій сайт і побачте орієнтовну ціну.'),
             ('blog/', 'Блог', 'Статті про сайти, заявки й просування.'), ('kontakty/', 'Контакти', 'Telegram та Instagram агенції.')]
    body = f"""<article class="page nf">
 <header class="hero"><div class="nf-n" aria-hidden="true">4<span class="nf-o"></span>4</div>
  <h1>Такої сторінки немає</h1><p class="lead">Можливо, її перенесли або в адресі помилка. Почніть із головної чи оберіть розділ нижче.</p>
  <div class="acts"><a class="btn" href="../">На головну</a><a class="btn ghost" href="{TG}" target="_blank" rel="noopener">Написати нам</a></div></header>
 <section id="sections" aria-label="Розділи сайту"><ul class="grid small">{''.join(f'<li><a href="../{p}"><h3>{e(n)}</h3><p>{e(t)}</p></a></li>' for p, n, t in links)}</ul></section>
</article>
<script>
// шар у «404» стежить за курсором
if(matchMedia('(hover:hover) and (prefers-reduced-motion:no-preference)').matches){{var o=document.querySelector('.nf-o');addEventListener('pointermove',function(e){{o.style.setProperty('--x',e.clientX/innerWidth*2-1);o.style.setProperty('--y',e.clientY/innerHeight*2-1)}},{{passive:true}})}}
</script>
"""
    out = (h + chrome(path, body)).replace('"../', '"' + root)
    assert '../' not in out
    open(os.path.join(ROOT, '404.html'), 'w', encoding='utf-8').write(out)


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
    urls = [('', today)] + [('poslugy/', today)] + [(f'poslugy/{s["slug"]}/', today) for s in SERVICES] + [('blog/', today), ('kontakty/', today)] + [(f'blog/{p["slug"]}/', p.get('updated', p['date'])) for p in POSTS]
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
    full = '# MOOD — повний текст сторінок послуг і блогу\n\n' + '\n\n---\n\n'.join(MD[k] for k in MD)
    open(os.path.join(ROOT, 'llms-full.txt'), 'w', encoding='utf-8').write(full)


if __name__ == '__main__':
    import datetime
    for s in SERVICES: service_page(s)
    services_hub()
    for p in POSTS: post_page(p)
    blog_index()
    contacts_page()
    licenses_page()
    cookies_page()
    not_found_page()
    home_blog()
    inject('', 'index.html')
    inject('poslugy/rozrobka-saitiv/', 'poslugy/rozrobka-saitiv/index.html', [('Головна', ''), ('Послуги', 'poslugy/'), ('Сайти', 'poslugy/rozrobka-saitiv/')])
    sitemap(datetime.date.today().isoformat())
    llms()
    print('pages:', len(MD))
