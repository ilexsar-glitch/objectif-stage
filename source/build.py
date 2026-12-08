"""Construit le site publié (dossier site/) à partir de la source.
Usage : python3 source/build.py
- source/template.html + logos + vendor/qrcode.js (MIT) -> site/index.html
- data/base-structures.json     -> site/structures.json (version allégée, sans notes ni sources)
"""
import base64, hashlib, io, json, os, re, shutil
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, DATA = os.path.join(ROOT, 'source'), os.path.join(ROOT, 'data')
# Dossier de sortie : le dépôt public du site (variable SITE_DIR), sinon site/ à côté des sources
SITE = os.environ.get('SITE_DIR') or os.path.join(ROOT, 'site')
os.makedirs(SITE, exist_ok=True)
CONF = json.load(open(os.path.join(SRC, 'config.json'), encoding='utf-8'))

def logo(name, fmt, h=200):
    """Logo recadré au plus près (marges transparentes ou blanches retirées), fond transparent conservé."""
    im = Image.open(os.path.join(SRC, 'logos', name))
    if fmt == 'PNG':
        im = im.convert('RGBA')
        box = im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
    else:
        im = im.convert('RGB')
        w, hh = im.size
        im = im.crop((4, 4, w - 4, hh - 4))          # retire le liseré gris du label
        from PIL import ImageOps
        box = ImageOps.invert(im.convert('L')).point(lambda v: 255 if v > 12 else 0).getbbox()
    if box:
        im = im.crop(box)
    w, hh = im.size
    im = im.resize((int(w * h / hh), h), Image.LANCZOS)
    buf = io.BytesIO()
    if fmt == 'JPEG':
        im.save(buf, 'JPEG', quality=90, optimize=True); mime = 'image/jpeg'
    else:
        im.save(buf, 'PNG', optimize=True); mime = 'image/png'
    return 'data:%s;base64,%s' % (mime, base64.b64encode(buf.getvalue()).decode())

html = open(os.path.join(SRC, 'template.html'), encoding='utf-8').read()
# Avatar : avatar.png (pose de base) et poses facultatives avatar-<pose>.png
# (coucou, question, choix, cherche, telephone, bravo, desole)
avatars = {}
for f in sorted(os.listdir(os.path.join(SRC, 'logos'))):
    base, ext = os.path.splitext(f)
    if not (base == 'avatar' or base.startswith('avatar-')) or ext.lower() not in ('.png', '.jpg', '.jpeg'):
        continue
    pose = 'default' if base == 'avatar' else base[len('avatar-'):]
    fmt = 'PNG' if ext.lower() == '.png' else 'JPEG'
    img = Image.open(os.path.join(SRC, 'logos', f)).convert('RGBA' if fmt == 'PNG' else 'RGB')
    img.thumbnail((320, 320))
    buf = io.BytesIO(); img.save(buf, fmt, optimize=True)
    avatars[pose] = 'data:image/' + fmt.lower() + ';base64,' + base64.b64encode(buf.getvalue()).decode()
html = (html.replace('{{AVATARS}}', json.dumps(avatars))
            .replace('{{QR_LIB}}', open(os.path.join(SRC, 'vendor', 'qrcode.js'), encoding='utf-8').read())
            .replace('{{LOGO_VILLE}}', logo('ville.png', 'PNG'))
            .replace('{{LOGO_PJ}}', logo('point-jeunes.png', 'PNG'))
            .replace('{{LOGO_IJ}}', logo('label-ij.jpg', 'JPEG')))
html = html.replace('{{SITE_URL}}', json.dumps(CONF['url']))
assert '—' not in html, 'Tiret cadratin interdit'
# Règle de sécurité (CSP) : seuls les deux scripts de la page, identifiés par leur empreinte,
# peuvent s'exécuter, et la page ne peut contacter que son propre site.
hashes = ["'sha256-%s'" % base64.b64encode(hashlib.sha256(m.encode('utf-8')).digest()).decode()
          for m in re.findall(r'<script>(.*?)</script>', html, re.S)]
assert len(hashes) == 2, 'Nombre de scripts inattendu'
csp = ("default-src 'none'; script-src 'self' %s; style-src 'unsafe-inline'; img-src 'self' data:; "
       "connect-src 'self'; manifest-src 'self'; worker-src 'self'; base-uri 'none'; form-action 'none'") % ' '.join(hashes)
html = html.replace('{{CSP}}', csp)
assert '{{' not in html, 'Balise non remplacée'
open(os.path.join(SITE, 'index.html'), 'w', encoding='utf-8').write(html)

base = json.load(open(os.path.join(DATA, 'base-structures.json'), encoding='utf-8'))['structures']
keep = ['id', 'nom', 'secteur', 'type', 'activite', 'adresse', 'commune', 'description', 'tel', 'email', 'site', 'visible']
ids = [s['id'] for s in base]
assert len(ids) == len(set(ids)), 'Identifiants en double'
# Les fiches masquées restent dans la base maître mais ne sont pas publiées
pub = [{k: s.get(k, '') for k in keep} for s in base if s.get('visible') is not False]
pub.sort(key=lambda s: s['nom'].lower())
maj = max((s.get('updatedAt', '') for s in base), default='')[:10]
json.dump({'miseAJour': maj, 'structures': pub}, open(os.path.join(SITE, 'structures.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# Fichiers fixes (service worker, manifeste, icônes) et adresse personnalisée
for f in os.listdir(os.path.join(SRC, 'static')):
    shutil.copy(os.path.join(SRC, 'static', f), os.path.join(SITE, f))
cname = os.path.join(SITE, 'CNAME')
if CONF.get('domaine'):
    open(cname, 'w').write(CONF['domaine'] + '\n')
elif os.path.exists(cname):
    os.remove(cname)
print('site/ construit :', len(pub), 'structures,', sum(1 for s in pub if s['visible'] is not False), 'visibles')
