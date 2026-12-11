"""Build the aladore.fr website from the Markdown pages of this repo.

Usage: python .github/build/build.py [output-folder]   (default: _site)

- README.md becomes index.html. When a folder also has LISEZMOI.md, both are
  merged into that one index.html and a small script shows one language:
  ?lang=en / ?lang=fr in the address, else the visitor's last choice, else the
  browser's language.
- Other .md files become .html, everything else is copied as is.
"""
import os, re, shutil, sys, html
from markdown_it import MarkdownIt

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, '_site'))
HERE = os.path.dirname(os.path.abspath(__file__))
SKIP = {'.git', '.github', '_site'}
SKIP_FILES = {'.gitignore', '.gitattributes'}

md = MarkdownIt('commonmark', {'html': True}).enable('table').enable('strikethrough')

THEME_JS = """<script>
(function(){var t=null;try{t=localStorage.getItem('theme');}catch(e){}
if(t!=='light'&&t!=='dark'){t=(window.matchMedia&&matchMedia('(prefers-color-scheme: light)').matches)?'light':'dark';}
document.documentElement.className+=' js theme-'+t;})();
function aladoreTheme(){var d=document.documentElement,l=d.classList.contains('theme-light');
d.classList.toggle('theme-light',!l);d.classList.toggle('theme-dark',l);
try{localStorage.setItem('theme',l?'dark':'light');}catch(e){}}
</script>"""

THEME_BTN = ('<button class="theme-toggle" type="button" onclick="aladoreTheme()" aria-label="Light / dark" title="Light / dark">'
             '<svg class="sun" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><circle cx="12" cy="12" r="4.5" fill="currentColor"/>'
             '<g stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></g></svg>'
             '<svg class="moon" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M20.5 14.6A8.5 8.5 0 0 1 9.4 3.5a8.5 8.5 0 1 0 11.1 11.1z"/></svg>'
             '</button>')

LANG_JS = """<script>
(function(){var l=null;try{l=new URLSearchParams(location.search).get('lang');}catch(e){}
if(l!=='en'&&l!=='fr'){try{l=localStorage.getItem('lang');}catch(e){}}
else{try{localStorage.setItem('lang',l);}catch(e){}}
if(l!=='en'&&l!=='fr'){l=((navigator.languages&&navigator.languages[0])||navigator.language||'en').toLowerCase().indexOf('fr')===0?'fr':'en';}
var d=document.documentElement;d.className+=' js lang-'+l;d.lang=l;
var t=d.getAttribute('data-title-'+l);if(t)document.title=t;})();
</script>"""


def has(rel_dir, name):
    return os.path.isfile(os.path.join(ROOT, rel_dir, name))


def fix_link(u, page_dir, body_lang):
    """Rewrite a link found in a page located in page_dir (relative to ROOT)."""
    if u.startswith(('http:', 'https:', 'mailto:', '#')):
        return u
    u = u.replace('?raw=true', '')
    path, _, frag = u.partition('#')
    frag = '#' + frag if frag else ''
    if not path.endswith('.md'):
        return path + frag
    d, f = os.path.split(path)
    target_dir = os.path.normpath(os.path.join(page_dir, d))
    folder = (d + '/') if d else './'
    if f == 'LISEZMOI.md':
        return folder + '?lang=fr' + frag
    if f == 'README.md':
        # From a French text, a link to a page that also exists in French is a
        # switch back to English (the USA flag); other links keep the language.
        if body_lang == 'fr' and has(target_dir, 'LISEZMOI.md'):
            return folder + '?lang=en' + frag
        return folder + frag
    return os.path.join(d, f[:-3] + '.html') + frag


def render(rel, body_lang, src=None):
    if src is None:
        src = open(os.path.join(ROOT, rel), encoding='utf-8').read()
    src = re.sub(r'<!-- github-only -->.*?<!-- /github-only -->', '', src, flags=re.S)   # shown on GitHub only
    src = re.sub(r'<!-- website-only:(.*?)-->', r'\1', src, flags=re.S)                  # hidden on GitHub, shown here
    page_dir = os.path.dirname(rel)
    body = md.render(src)
    body = re.sub(r'(href|src)="([^"]+)"', lambda m: f'{m[1]}="{fix_link(m[2], page_dir, body_lang)}"', body)
    return src, topbar(youtube(body))


def youtube(body):
    """Website only: the GitHub 'Watch on YouTube' link + thumbnail becomes a real video player."""
    def embed(m):
        vid = m.group(1)
        return ('<p align="center" class="video"><iframe src="https://www.youtube-nocookie.com/embed/' + vid + '" '
                'title="YouTube" loading="lazy" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" '
                'allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"></iframe></p>')
    return re.sub(r'<p align="center"><a href="https://www\.youtube\.com/watch\?v=([\w-]+)">[^<]*</a><br>'
                  r'<a href="https://www\.youtube\.com/watch\?v=\1"><img [^>]*img\.youtube\.com[^>]*></a></p>', embed, body)


def topbar(body):
    """Website only: language flags move from the top heading to a bar on the right."""
    m = re.match(r'\s*(<h2[^>]*>)(.*?)<br><br>(.*?</h2>)', body, re.S)
    if not m or 'flags/' not in m.group(2):
        return f'<div class="topbar">{THEME_BTN}</div>\n' + body
    flags = m.group(2).strip()
    bar = f'<div class="topbar"><span class="flags">{flags}</span><span class="sep">|</span>{THEME_BTN}</div>\n'
    return bar + m.group(1) + m.group(3) + body[m.end():]


def lang_of(src):
    return 'fr' if 'headers/fr.png' in src.split('\n', 1)[0] else 'en'


def title_of(src):
    m = re.search(r'<h1[^>]*>(.*?)(<br><br>|<picture|</h1>)', src, re.S)
    t = re.sub(r'<[^>]+>', ' ', m.group(1)) if m else ''
    t = re.sub(r'\s+', ' ', t).strip()
    return f'{t} - Aladore' if t else 'Aladore'


def up_of(rel):
    up = os.path.relpath(ROOT, os.path.dirname(os.path.join(ROOT, rel))).replace(os.sep, '/')
    return '' if up == '.' else up + '/'


def write(dst_rel, doc):
    dst = os.path.join(OUT, dst_rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'w', encoding='utf-8').write(doc)


def head(lang, title, up, extra=''):
    return f'''<!DOCTYPE html>
<html lang="{lang}"{extra}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="icon" href="{up}assets/favicon/favicon.ico">
<link rel="stylesheet" href="{up}site.css">
''' + THEME_JS + '\n'


def build_single(rel, src=None):
    src, body = render(rel, None, src)
    lang = lang_of(src)
    src, body = render(rel, lang, src)
    d, f = os.path.split(rel)
    out = os.path.join(d, 'index.html' if f in ('README.md', 'LISEZMOI.md') else f[:-3] + '.html')
    write(out, head(lang, title_of(src), up_of(rel)) + f'</head>\n<body>\n<main>\n{body}</main>\n</body>\n</html>\n')


def build_pair(d):
    en_rel, fr_rel = os.path.join(d, 'README.md'), os.path.join(d, 'LISEZMOI.md')
    en_src, en_body = render(en_rel, 'en')
    fr_src, fr_body = render(fr_rel, 'fr')
    up = up_of(en_rel)
    te, tf = title_of(en_src), title_of(fr_src)
    extra = f' data-title-en="{html.escape(te)}" data-title-fr="{html.escape(tf)}"'
    doc = head('en', te, up, extra) + LANG_JS + f'''
<link rel="alternate" hreflang="en" href="./?lang=en">
<link rel="alternate" hreflang="fr" href="./?lang=fr">
</head>
<body>
<main>
<div class="only-en" lang="en">
{en_body}</div>
<div class="only-fr" lang="fr">
{fr_body}</div>
</main>
</body>
</html>
'''
    write(os.path.join(d, 'index.html'), doc)



def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    pages = 0
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [x for x in dns if x not in SKIP]
        d = os.path.relpath(dp, ROOT)
        d = '' if d == '.' else d
        paired = 'README.md' in fns and 'LISEZMOI.md' in fns
        if paired:
            build_pair(d); pages += 1
        for f in fns:
            rel = os.path.join(d, f)
            if f in SKIP_FILES:
                continue
            if f.endswith('.md'):
                if paired and f in ('README.md', 'LISEZMOI.md'):
                    continue
                build_single(rel); pages += 1
            else:
                dst = os.path.join(OUT, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(os.path.join(ROOT, rel), dst)
    shutil.copy2(os.path.join(HERE, 'site.css'), os.path.join(OUT, 'site.css'))
    ht = open(os.path.join(HERE, 'htaccess'), encoding='utf-8').read()
    open(os.path.join(OUT, '.htaccess'), 'w', encoding='utf-8').write(ht)
    print(f'built {pages} pages into {OUT}')


main()
