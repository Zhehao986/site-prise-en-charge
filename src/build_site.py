#!/usr/bin/env python3
"""Build the public site (../docs) from the working pages (pages/).

    python3 src/build_site.py

The four working pages in src/pages/ are complete, self-contained pages. This script copies them into
docs/ under their public file names, adds the shared menu, the draft stamp and the hosting notice,
writes the home page, and copies the fonts. GitHub Pages publishes the docs/ folder.

Edit the pages in src/pages/ (or the texts in this file), run the script, commit both src/ and docs/.
Never edit docs/ by hand: the next build overwrites it.
"""
import html as htmllib
import json
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_PAGES = os.path.join(HERE, 'pages')
SRC_FONTS = os.path.join(HERE, 'fonts')
OUT = os.path.join(os.path.dirname(HERE), 'docs')

# ---- settings ---------------------------------------------------------------------------------
DOMAIN = 'obesinfo.ch'     # written to docs/CNAME; '' while the site has no domain of its own
DRAFT = False              # True puts the draft stamp back on every page
INDEXABLE = False          # False asks search engines not to list the pages; set True when the site may be found
FORM = 'https://tally.so/r/e5EPZo'     # "report an error" form
LANGS = ('fr', 'de', 'it', 'en')       # French is the text written in the pages

# working page folder -> public file name, French description for search engines and link previews
PAGES = [
    ('calendrier', 'calendrier.html',
     "Calculez les dates de contr\u00f4le et le moment de demander le renouvellement de la garantie de prise en charge de votre traitement, selon les r\u00e8gles de l'assurance de base suisse."),
    ('stylo', 'stylo.html',
     "Retrouvez la notice officielle de votre stylo d'injection, approuv\u00e9e par Swissmedic, d'apr\u00e8s le nom et le dosage inscrits sur l'emballage."),
    ('prise-en-charge', 'prise-en-charge.html',
     "Ce que l'assurance obligatoire des soins rembourse en cas d'ob\u00e9sit\u00e9 chez l'adulte en Suisse, et \u00e0 quelles conditions."),
    ('obesite', 'obesite.html',
     "L'ob\u00e9sit\u00e9 expliqu\u00e9e avec des mots simples : ce qu'elle est, comment on la reconna\u00eet, ses causes, ses risques pour la sant\u00e9 et ses traitements, avec les sources."),
    ('a-propos', 'a-propos.html',
     "Qui est l'auteur de ce site, pourquoi il existe, ce qu'il fait et ne fait pas, et ce qu'il advient de vos donn\u00e9es."),
]
HOME_DESC = ("Site d'information pour les personnes trait\u00e9es pour l'ob\u00e9sit\u00e9 en Suisse : calendrier de renouvellement de la prise en charge, "
             "notice du stylo d'injection, r\u00e9sum\u00e9 de ce que l'assurance de base rembourse.")

# menu: file, then its label in each language (same order on every page)
MENU = [
    ('index.html',           {'fr': "Accueil",                'de': "Startseite",            'it': "Inizio",                 'en': "Home"}),
    ('calendrier.html',      {'fr': "Calendrier",             'de': "Kalender",              'it': "Calendario",             'en': "Calendar"}),
    ('stylo.html',           {'fr': "Mode d'emploi du stylo", 'de': "Pen-Anleitung",         'it': "Istruzioni della penna", 'en': "Pen instructions"}),
    ('prise-en-charge.html', {'fr': "Prise en charge",        'de': "Kosten\u00fcbernahme",  'it': "Copertura",              'en': "Coverage"}),
    ('obesite.html',         {'fr': "L'ob\u00e9sit\u00e9",           'de': "Adipositas",            'it': "L'obesit\u00e0",             'en': "Obesity"}),
    ('a-propos.html',        {'fr': "\u00c0 propos",          'de': "\u00dcber die Website", 'it': "Chi sono",               'en': "About"}),
]
MENU_NAME = {'fr': "Pages du site", 'de': "Seiten der Website", 'it': "Pagine del sito", 'en': "Site pages"}

# Who hosts the public site. Shown under "Vos donn\u00e9es" on the home page and the About page.
HOST = {
    'fr': "Ce site est h\u00e9berg\u00e9 par GitHub Pages, un service de GitHub (Microsoft, \u00c9tats-Unis). Comme tout h\u00e9bergeur, GitHub peut enregistrer des donn\u00e9es techniques de connexion, par exemple votre adresse IP.",
    'de': "Diese Website wird bei GitHub Pages gehostet, einem Dienst von GitHub (Microsoft, USA). Wie jeder Hosting-Anbieter kann GitHub technische Verbindungsdaten speichern, zum Beispiel Ihre IP-Adresse.",
    'it': "Questo sito \u00e8 ospitato da GitHub Pages, un servizio di GitHub (Microsoft, Stati Uniti). Come ogni fornitore di hosting, GitHub pu\u00f2 registrare dati tecnici di connessione, per esempio il suo indirizzo IP.",
    'en': "This site is hosted by GitHub Pages, a service of GitHub (Microsoft, United States). Like any host, GitHub may record technical connection data, such as your IP address.",
}

# Links from the obesity page to the coverage page. They exist only on the site: the working page marks their place.
LINKS = {
    'linkBmi': {'fr': "Calculer mon IMC sur la page \u00ab\u00a0Prise en charge\u00a0\u00bb", 'de': "Meinen BMI auf der Seite \u00abKosten\u00fcbernahme\u00bb berechnen",
                'it': "Calcolare il mio IMC nella pagina \u00abCopertura\u00bb", 'en': "Calculate my BMI on the Coverage page"},
    'linkCov': {'fr': "Voir ce que l'assurance de base prend en charge", 'de': "Was die Grundversicherung \u00fcbernimmt",
                'it': "Che cosa copre l'assicurazione di base", 'en': "See what basic insurance covers"},
}
LINK_MARKS = {'<!--site:link-bmi-->': 'linkBmi', '<!--site:link-cov-->': 'linkCov'}

# "report an error" line in the home page footer (the other pages carry their own copy)
FOOT = {
    'fr': ("Signaler une erreur", "Le formulaire s'ouvre sur un autre site, tally.so. N'y indiquez ni votre nom ni aucune donn\u00e9e de sant\u00e9."),
    'en': ("Report an error", "The form opens on another site, tally.so. Do not give your name or any health details there."),
    'de': ("Fehler melden", "Das Formular \u00f6ffnet sich auf einer anderen Website, tally.so. Geben Sie dort weder Ihren Namen noch Gesundheitsdaten an."),
    'it': ("Segnalare un errore", "Il modulo si apre su un altro sito, tally.so. Non vi indichi n\u00e9 il suo nome n\u00e9 dati sulla salute."),
}

# The draft stamp, used when DRAFT is True.
DRAFT_TEXT = {'fr': "Projet. \u00c0 relire avant diffusion.", 'de': "Entwurf. Vor der Ver\u00f6ffentlichung pr\u00fcfen.",
              'it': "Bozza. Da verificare prima della diffusione.", 'en': "Draft. To be reviewed before release."}

# Home page texts. kicker, dataTitle, data1, f1 and f2 are taken from the About page (see below).
HOME = {
    'fr': dict(
        h1="Traitement de l'ob\u00e9sit\u00e9\u00a0: renouveler \u00e0 temps sa prise en charge",
        intro="Ce site aide les personnes trait\u00e9es pour l'ob\u00e9sit\u00e9 \u00e0 comprendre ce que l'assurance de base rembourse, et \u00e0 ne pas laisser expirer leur garantie de prise en charge.",
        tlA="D\u00e9but du traitement", tlB="Demande de renouvellement", tlC="Fin de la garantie",
        toolsTitle="Sur ce site",
        t1="Calendrier de renouvellement", t1d="Calcule les dates de contr\u00f4le et le moment de prendre rendez-vous.",
        t2="Mode d'emploi du stylo d'injection", t2d="Pour retrouver la notice officielle de votre stylo.",
        t3="Ce que l'assurance de base prend en charge", t3d="Un r\u00e9sum\u00e9 de ce que l'assurance de base rembourse en cas d'ob\u00e9sit\u00e9, et \u00e0 quelles conditions.",
        t4="Comprendre l'ob\u00e9sit\u00e9", t4d="L'ob\u00e9sit\u00e9 expliqu\u00e9e simplement : ce qu'elle est, ses causes, ses risques et ses traitements, avec les sources.",
        whoTitle="Qui est derri\u00e8re ce site",
        who1="Zoe, pharmacien en formation postgrade FPH dans le canton de Vaud. Projet priv\u00e9, sans financement d'une entreprise pharmaceutique ou d'une assurance.",
        whoLink="En savoir plus sur ce site"),
    'de': dict(
        h1="Adipositas-Behandlung: die Kostengutsprache rechtzeitig erneuern",
        intro="Diese Website hilft Menschen, die wegen Adipositas behandelt werden, zu verstehen, was die Grundversicherung verg\u00fctet, und ihre Kostengutsprache nicht ablaufen zu lassen.",
        tlA="Beginn der Behandlung", tlB="Verl\u00e4ngerungsgesuch", tlC="Ende der Kostengutsprache",
        toolsTitle="Auf dieser Website",
        t1="Kalender f\u00fcr die Verl\u00e4ngerung", t1d="Berechnet die Kontrolldaten und den Zeitpunkt f\u00fcr den Termin.",
        t2="Gebrauchsanweisung f\u00fcr den Pen", t2d="Hier finden Sie die offizielle Patienteninformation zu Ihrem Pen.",
        t3="Was die Grundversicherung \u00fcbernimmt", t3d="Eine Zusammenfassung dessen, was die Grundversicherung bei Adipositas verg\u00fctet, und unter welchen Bedingungen.",
        t4="Adipositas verstehen", t4d="Adipositas einfach erkl\u00e4rt: was sie ist, ihre Ursachen, ihre Risiken und ihre Behandlung, mit Quellen.",
        whoTitle="Wer hinter dieser Website steht",
        who1="Zoe, Apotheker in FPH-Weiterbildung im Kanton Waadt. Privates Projekt, ohne Geld von Pharmaunternehmen oder Krankenkassen.",
        whoLink="Mehr \u00fcber diese Website"),
    'it': dict(
        h1="Trattamento dell'obesit\u00e0: rinnovare in tempo la garanzia di assunzione dei costi",
        intro="Questo sito aiuta le persone in cura per l'obesit\u00e0 a capire che cosa rimborsa l'assicurazione di base e a non lasciar scadere la garanzia di assunzione dei costi.",
        tlA="Inizio del trattamento", tlB="Richiesta di rinnovo", tlC="Scadenza della garanzia",
        toolsTitle="Su questo sito",
        t1="Calendario di rinnovo", t1d="Calcola le date dei controlli e il momento in cui prendere appuntamento.",
        t2="Istruzioni per l'uso della penna", t2d="Per trovare il foglietto illustrativo ufficiale della sua penna.",
        t3="Che cosa copre l'assicurazione di base", t3d="Un riassunto di ci\u00f2 che l'assicurazione di base rimborsa in caso di obesit\u00e0, e a quali condizioni.",
        t4="Capire l'obesit\u00e0", t4d="L'obesit\u00e0 spiegata in modo semplice: che cos'\u00e8, le cause, i rischi e le cure, con le fonti.",
        whoTitle="Chi c'\u00e8 dietro questo sito",
        who1="Zoe, farmacista in formazione postgraduata FPH nel Canton Vaud. Progetto privato, senza finanziamenti da aziende farmaceutiche o da assicurazioni.",
        whoLink="Saperne di pi\u00f9 su questo sito"),
    'en': dict(
        h1="Obesity treatment: renewing your cost approval in time",
        intro="This site helps people treated for obesity understand what basic health insurance reimburses, and keep their cost approval from running out.",
        tlA="Start of treatment", tlB="Renewal request", tlC="End of the approval",
        toolsTitle="On this site",
        t1="Renewal calendar", t1d="Works out the check dates and when to book the appointment.",
        t2="Instructions for the injection pen", t2d="Find the official leaflet for your pen.",
        t3="What basic insurance covers", t3d="A summary of what basic insurance reimburses for obesity, and under which conditions.",
        t4="Understanding obesity", t4d="Obesity explained simply: what it is, its causes, its risks and its treatments, with sources.",
        whoTitle="Who is behind this site",
        who1="Zoe, a pharmacist in postgraduate FPH training in the canton of Vaud. A private project, with no funding from any pharmaceutical company or insurer.",
        whoLink="More about this site"),
}
# Pictures of the home page: a time line under the headline and a line drawing beside each entry.
HOME_PIC_CSS = '''/* Pictures: line drawings in the page's ink. Thin strokes, no colour, nothing decorative inside. */
.pic{display:block;flex:none;max-width:100%;height:auto;color:var(--ink);fill:none;stroke:currentColor;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}
.pic .f{fill:currentColor;stroke:none}
.pic .p{fill:var(--paper)}
.pic .h{stroke:var(--grey);stroke-width:1}
.pic .b{stroke-width:4;stroke-linecap:butt}
.pic text{fill:currentColor;stroke:none;font:600 10px var(--display);text-anchor:middle}
@media (forced-colors:active){.pic .p{fill:Canvas}.pic .h{stroke:currentColor}}
/* From the start of treatment to the end of the approval: the thick stretch is when to ask for the renewal. */
.span{display:grid;grid-template-columns:minmax(0,1fr) auto 10%;column-gap:12px;row-gap:7px;max-width:34rem;margin-top:28px;font-size:.9375rem;line-height:1.3;hyphens:manual}
.span-line{grid-column:1/-1;grid-row:2;display:flex;align-items:center;height:26px}
.span-line i{height:2px;background:var(--ink)}
.span-line .a{flex:none;width:11px;height:11px;border-radius:50%}
.span-line .b{flex:1}
.span-line .c{flex:0 0 22%;height:10px}
.span-line .d{flex:none;width:2px;height:26px}
.span-line .e{flex:0 0 calc(10% + 12px);height:0;background:none;border-top:2px dashed var(--grey)}
.span .tA{grid-column:1;grid-row:3;max-width:7em}
.span .tB{grid-column:2;grid-row:3;justify-self:end;text-align:right;max-width:10.5em;font-weight:600}
.span .tC{grid-column:1/3;grid-row:1;justify-self:end;text-align:right}
@media (forced-colors:active){.span-line{forced-color-adjust:none;--ink:CanvasText;--grey:GrayText}}
.index li{display:grid;grid-template-columns:48px minmax(0,1fr);column-gap:18px}
.index li .pic{grid-row:1/3;margin-top:-2px}
.index li a{justify-self:start;padding:5px 0}
'''

HOME_SPAN_LINE = '<div class="span-line" aria-hidden="true"><i class="a"></i><i class="b"></i><i class="c"></i><i class="d"></i><i class="e"></i></div>'

HOME_PICTO = {
    'calendrier.html': '<svg class="pic" width="48" height="48" viewBox="0 0 48 48" aria-hidden="true" focusable="false"><rect x="7.5" y="10.5" width="33" height="30" rx="2"/><path d="M7.5 18.5h33M16 6.5v7M32 6.5v7"/><path class="h" d="M14 25.5h4M22 25.5h4M30 25.5h4M14 33.5h4M22 33.5h4"/><circle cx="32" cy="33.5" r="4.5"/></svg>',
    'stylo.html': '<svg class="pic" width="48" height="48" viewBox="0 0 48 48" aria-hidden="true" focusable="false"><g transform="rotate(-38 24 24)"><rect x="5" y="19" width="30" height="10" rx="2"/><path d="M13 19v10"/><rect class="h" x="18.5" y="22" width="10" height="4" rx="1"/><path d="M35 21.5h5v5h-5M40 24h5M5 21.5H2.5v5H5"/></g></svg>',
    'prise-en-charge.html': '<svg class="pic" width="48" height="48" viewBox="0 0 48 48" aria-hidden="true" focusable="false"><path d="M10.5 5.5h18l9 9v28h-27z"/><path d="M28.5 5.5v9h9"/><path class="h" d="M15.5 21.5h13M15.5 27.5h13M15.5 33.5h7"/><circle class="p" cx="33" cy="35" r="7.5"/><path d="M29.4 35.2l2.6 2.6 4.8-5.4"/></svg>',
    'obesite.html': '<svg class="pic" width="48" height="48" viewBox="0 0 48 48" aria-hidden="true" focusable="false"><rect x="4.5" y="22.5" width="39" height="13" rx="1.5"/><path d="M11 22.5v6M17.5 22.5v3.5M24 22.5v6M30.5 22.5v3.5M37 22.5v6"/><path class="f" d="M30.5 18.5l-4-7h8z"/></svg>',
}

SHARED_WITH_ABOUT = ('kicker', 'dataTitle', 'data1', 'f1', 'f2')

MENU_CSS = '''<style>
.draft{margin:6px 0}
.site{display:flex;flex-wrap:wrap;gap:0 22px;border-bottom:1px solid var(--hair)}
.site a{display:inline-flex;align-items:center;min-height:44px;font-size:.9375rem;text-decoration:none}
.site a:hover{text-decoration:underline}
.more{display:inline-flex;align-items:center;min-height:44px}
.site a[aria-current="page"]{color:var(--ink);font-weight:600;text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:5px}
</style>
'''


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('"', '&quot;').replace('\u00a0', '&nbsp;')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def write(path, text):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def about_strings(page):
    """The About page's texts per language: French from the page itself, the others from its TR table."""
    out = {'fr': {}}
    for key, text in re.findall(r'data-k="(\w+)"[^>]*>([^<]*)<', page):
        out['fr'][key] = htmllib.unescape(text)
    table = page[page.index('var TR={'):]
    table = table[:table.index('\n};')]
    for lang in ('en', 'de', 'it'):
        start = table.index('\n%s:{' % lang)
        end = table.find('\n},', start)
        block = table[start:end if end != -1 else len(table)]
        out[lang] = {k: json.loads(v) for k, v in re.findall(r'[\s,](\w+):("(?:[^"\\]|\\.)*")', block)}
    for lang in LANGS:
        missing = [k for k in SHARED_WITH_ABOUT if not out[lang].get(k)]
        assert not missing, 'About page: no %s text for %s' % (lang, missing)
    return out


def menu_html(current):
    items = []
    for f, lab in MENU:
        cur = ' aria-current="page"' if f == current else ''
        items.append('<a href="%s" data-file="%s"%s>%s</a>' % (f, f, cur, esc(lab['fr'])))
    return '  <nav class="site" aria-label="%s">\n    %s\n  </nav>\n' % (esc(MENU_NAME['fr']), '\n    '.join(items))


def site_js(about):
    """Runs after each page's own language code. When the page language changes it relabels the menu and the texts the
    site adds (draft stamp, hosting notice, links between pages), makes every link to another page carry the language,
    and sets the tab title."""
    return '''<script>
(function(){
var LABELS=%s, NAME=%s, TEXT=%s;
function sync(){
  var l=document.documentElement.lang; if(!NAME[l]) l='fr';
  var nav=document.querySelector('nav.site');
  if(nav){ nav.setAttribute('aria-label',NAME[l]); nav.querySelectorAll('a').forEach(function(a,i){ a.textContent=LABELS[l][i]; }); }
  document.querySelectorAll('[data-site]').forEach(function(n){ var t=TEXT[n.getAttribute('data-site')]; if(t) n.textContent=t[l]; });
  document.querySelectorAll('a[data-file]').forEach(function(a){ a.setAttribute('href',a.getAttribute('data-file')+'#'+l); });
  var h=document.querySelector('h1'); if(h&&h.textContent.trim()) document.title=h.textContent.trim();
}
new MutationObserver(sync).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
sync();
})();
</script>
''' % (json.dumps({l: [lab[l] for _, lab in MENU] for l in LANGS}, ensure_ascii=False),
       json.dumps(MENU_NAME, ensure_ascii=False),
       json.dumps(dict(LINKS, host=HOST, **({'draft': DRAFT_TEXT} if DRAFT else {})), ensure_ascii=False))


def head_meta(desc):
    robots = '' if INDEXABLE else '<meta name="robots" content="noindex">\n'
    return '<meta name="description" content="%s">\n%s<link rel="icon" href="data:,">' % (esc(desc), robots)


def one(s, pattern, repl, flags=0):
    out, n = re.subn(pattern, lambda m: repl, s, flags=flags)
    assert n == 1, (pattern[:50], n)
    return out


def host_p():
    return '  <p data-site="host">%s</p>\n' % esc(HOST['fr'])


def convert(name, fname, desc, about, js):
    s = read(os.path.join(SRC_PAGES, name, 'index.html'))
    s = one(s, r'<meta name="claude:search" content="[^"]*">', head_meta(desc))
    # this snippet restores typed values when the page is reloaded inside Claude; it does nothing on the site
    s, n = re.subn(r'<script type="module">const h=self\.claude\?\.hot.*?</script>\n', '', s, flags=re.S)
    assert n in (0, 1)
    assert 'claude' not in s.lower(), 'Claude-only code left in ' + name
    if DRAFT and 'class="draft"' not in s:
        k = s.index('<div class="kicker"'); k = s.index('</div>\n', k) + len('</div>\n')
        s = s[:k] + '    <div class="draft" data-site="draft">%s</div>\n' % esc(DRAFT_TEXT['fr']) + s[k:]
    if not DRAFT:
        s = re.sub(r'\s*<div class="draft"[^>]*>[^<]*</div>', '', s)
    if name == 'a-propos':      # the hosting notice goes at the end of "Vos donn\u00e9es"
        k = s.index('<p data-k="data2">'); k = s.index('</p>\n', k) + len('</p>\n')
        s = s[:k] + host_p() + s[k:]
    for mark, key in LINK_MARKS.items():
        s = s.replace(mark, '<p><a class="more" href="prise-en-charge.html" data-file="prise-en-charge.html" data-site="%s">%s</a></p>' % (key, esc(LINKS[key]['fr'])))
    assert '<!--site:' not in s, 'unknown site mark in ' + name
    i = s.index('<header>'); j = s.index('  <h1', i)
    s = s[:i] + MENU_CSS + s[i:j] + menu_html(fname) + s[j:]
    return one(s, r'</body>', js + '</body>')


def build_home(about, js):
    a = read(os.path.join(SRC_PAGES, 'a-propos', 'index.html'))
    head_css = a[a.index('<style>'):a.index('</style>') + len('</style>')]
    i = a.index('<main>'); top_css = a[a.index('<style>', i):a.index('</style>', i) + len('</style>')]
    i = a.index('\nfooter{border-top') + 1; foot_rule = a[i:a.index('\n', i)]
    i = a.index('/* Language: the #de'); lang_js = a[i:a.index('</script>', i)]
    texts = {l: dict(HOME[l], report=FOOT[l][0], reportNote=FOOT[l][1], **{k: about[l][k] for k in SHARED_WITH_ABOUT}) for l in LANGS}
    fr = {k: esc(v) for k, v in texts['fr'].items()}
    draft = '    <div class="draft" data-site="draft">%s</div>\n' % esc(DRAFT_TEXT['fr']) if DRAFT else ''
    return '''<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(h1)s</title>
%(meta)s
%(head_css)s
</head>
<body>
<main>

%(top_css)s
%(menu_css)s<header>
  <div class="top">
    <div class="kicker" data-k="kicker">%(kicker)s</div>
%(draft_div)s    <div class="lang" role="group" aria-label="Langue">
      <button type="button" id="lang-de" lang="de" aria-pressed="false">DE</button>
      <button type="button" id="lang-fr" lang="fr" aria-pressed="true">FR</button>
      <button type="button" id="lang-it" lang="it" aria-pressed="false">IT</button>
      <button type="button" id="lang-en" lang="en" aria-pressed="false">EN</button>
    </div>
  </div>
%(menu)s  <h1 data-k="h1">%(h1)s</h1>
  <p class="intro" data-k="intro">%(intro)s</p>
  <div class="span"><span class="tA" data-k="tlA">%(tlA)s</span><span class="tB" data-k="tlB">%(tlB)s</span><span class="tC" data-k="tlC">%(tlC)s</span>%(span_line)s</div>
</header>

<style>
/* The home page is an index of the site's documents: one row each, the title is the link. */
.index{list-style:none;margin:0;padding:0;display:flex;flex-direction:column}
.index li{padding:12px 0 16px;border-top:1px solid var(--hair)}
.index li:first-child{border-top:0;padding-top:0}
.index a{display:inline-flex;align-items:center;min-height:44px;font:600 1.375rem/1.15 var(--display)}
.index p,.card>p{max-width:60ch}
%(pic_css)s</style>
<section class="card" aria-labelledby="tools-title">
  <h2 id="tools-title" data-k="toolsTitle">%(toolsTitle)s</h2>
  <ul class="index">
    <li>%(pic_calendrier)s<a href="calendrier.html" data-file="calendrier.html" data-k="t1">%(t1)s</a><p data-k="t1d">%(t1d)s</p></li>
    <li>%(pic_stylo)s<a href="stylo.html" data-file="stylo.html" data-k="t2">%(t2)s</a><p data-k="t2d">%(t2d)s</p></li>
    <li>%(pic_prise_en_charge)s<a href="prise-en-charge.html" data-file="prise-en-charge.html" data-k="t3">%(t3)s</a><p data-k="t3d">%(t3d)s</p></li>
    <li>%(pic_obesite)s<a href="obesite.html" data-file="obesite.html" data-k="t4">%(t4)s</a><p data-k="t4d">%(t4d)s</p></li>
  </ul>
</section>

<section class="card" aria-labelledby="who-title">
  <h2 id="who-title" data-k="whoTitle">%(whoTitle)s</h2>
  <p data-k="who1">%(who1)s</p>
  <p><a class="more" href="a-propos.html" data-file="a-propos.html" data-k="whoLink">%(whoLink)s</a></p>
</section>

<section class="card" aria-labelledby="data-title">
  <h2 id="data-title" data-k="dataTitle">%(dataTitle)s</h2>
  <p data-k="data1">%(data1)s</p>
%(host_p)s</section>

<style>
%(foot_rule)s
footer a{display:inline-flex;align-items:center;min-height:44px}
</style>
<footer>
  <p data-k="f1">%(f1)s</p>
  <p><a href="%(form)s" data-k="report">%(report)s</a></p>
  <p data-k="reportNote">%(reportNote)s</p>
  <p data-k="f2">%(f2)s</p>
</footer>

</main>
<script>
(function(){
/* French is the text in the page; the other three languages are held here. */
var TR=%(tr)s;
var LANGS=['de','fr','it','en'];
%(lang_js)s</script>
%(site_js)s</body>
</html>
''' % dict(fr, meta=head_meta(HOME_DESC), head_css=head_css, top_css=top_css, menu_css=MENU_CSS, menu=menu_html('index.html'),
           draft_div=draft, host_p=host_p(), foot_rule=foot_rule, form=FORM, pic_css=HOME_PIC_CSS, span_line=HOME_SPAN_LINE,
           **{'pic_' + f.split('.')[0].replace('-', '_'): v for f, v in HOME_PICTO.items()},
           tr=json.dumps({l: texts[l] for l in ('en', 'de', 'it')}, ensure_ascii=False, indent=1), lang_js=lang_js, site_js=js)


def main():
    about = about_strings(read(os.path.join(SRC_PAGES, 'a-propos', 'index.html')))
    js = site_js(about)
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, 'fonts'))
    for f in sorted(os.listdir(SRC_FONTS)):
        shutil.copy(os.path.join(SRC_FONTS, f), os.path.join(OUT, 'fonts', f))
    for name, fname, desc in PAGES:
        write(os.path.join(OUT, fname), convert(name, fname, desc, about, js))
    write(os.path.join(OUT, 'index.html'), build_home(about, js))
    write(os.path.join(OUT, '.nojekyll'), '')          # plain files: GitHub must not run them through Jekyll
    if DOMAIN:
        write(os.path.join(OUT, 'CNAME'), DOMAIN + '\n')
    total = sum(os.path.getsize(os.path.join(b, f)) for b, _, fs in os.walk(OUT) for f in fs)
    print('built', OUT, '|', sorted(os.listdir(OUT)), '|', round(total / 1024), 'KB',
          '| draft stamp' if DRAFT else '| no stamp', '| listed by search engines' if INDEXABLE else '| not listed',
          '| domain:', DOMAIN or 'none')


if __name__ == '__main__':
    main()
