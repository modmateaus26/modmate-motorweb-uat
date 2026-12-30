"""Read-only, isolated frontend QA for the staging pilot. No live API calls."""
from pathlib import Path
from urllib.parse import unquote

PREFIX = '/dyno-preview'
ROOT = Path(__file__).parent / 'frontend'
ROOT_FILES = frozenset((
    'index.html','styles.css','mod-links.css','workshops.css','theme.css','site-v2.css',
    'command-deck.css','catalog-page.css','dyno.css','favicon.svg','brand-lockup.svg',
    'brand-mark.svg','vehicle-catalogue.js','vehicle-generations.js','fitment.js',
    'fitment-config.js','affiliate-config.js','visual-garage.js','dyno.js','app.js',
    'part-card.js','catalog-data.js','catalog.js','holley-customiser-config.js',
    'holley-customiser.js','paywall.js','vehicle-entry.js','motorweb-lookup.js',
    'motorbike.js','catalog-page.js','example-catalogue.js','site-v2.js',
    'command-deck.js','workshops.json','motorbike-builders.json','workshop-build.webp',
))
MIMES = {'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8',
         '.css':'text/css; charset=utf-8','.json':'application/json',
         '.svg':'image/svg+xml','.webp':'image/webp','.png':'image/png',
         '.jpg':'image/jpeg','.jpeg':'image/jpeg'}
# The isolated preview intentionally renders the existing HTML with its inline
# startup script and styles. All network connections and forms stay bounded.
HEADERS = [
    ('Cache-Control','no-store'),('X-Robots-Tag','noindex, nofollow'),
    ('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer'),
    ('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'; object-src 'none'"),
]
OVERRIDES = {
    'analytics-config.js': "window.STB_GA4_ID = '';\n",
    'paywall-config.js': "window.PAYWALL_ENABLED = false; window.PAYWALL_API_BASE = '/dyno-preview/disabled';\n",
    'motorweb-config.js': "window.modmateMotorWebEndpoint = '/dyno-preview/disabled';\n",
}
BANNER = ('<div role="note" style="padding:12px 18px;background:#c6ff00;color:#111;'
          'font:700 14px system-ui;text-align:center">STAGING DYNO PREVIEW — '
          'use Make &amp; model only. No live lookups, checkout or submissions.</div>')


def is_preview_path(path):
    return path == PREFIX or isinstance(path,str) and path.startswith(PREFIX+'/')


def preview(env, start):
    """Only static GET/HEAD; never calls payment, lookup, customer or auth code."""
    path = env.get('PATH_INFO','')
    method = env.get('REQUEST_METHOD')
    def response(status, body, mime='text/plain; charset=utf-8', extra=()):
        start(status,[*HEADERS,('Content-Type',mime),('Content-Length',str(len(body))),*extra])
        return [] if method=='HEAD' else [body]
    if method not in ('GET','HEAD'):
        return response('405 Method Not Allowed',b'Read-only staging preview.',extra=[('Allow','GET, HEAD')])
    if path==PREFIX:
        return response('308 Permanent Redirect',b'',extra=[('Location',PREFIX+'/')])
    name = path[len(PREFIX)+1:] or 'index.html'
    # The WSGI path is already decoded; reject residual escaping, backslashes
    # and dot segments instead of normalizing possible traversal attempts.
    if unquote(name)!=name or '\\' in name or any(part in ('','.','..') or part.startswith('.') for part in name.split('/')):
        return response('404 Not Found',b'Not found')
    if name in OVERRIDES:
        return response('200 OK',OVERRIDES[name].encode(),MIMES['.js'])
    rel=Path(name)
    if name not in ROOT_FILES and not (len(rel.parts)>1 and rel.parts[0]=='catalog' and rel.suffix in ('.json','.svg','.webp','.png','.jpg','.jpeg')):
        return response('404 Not Found',b'Not found')
    try:
        target=(ROOT/rel).resolve()
        if not target.is_relative_to(ROOT.resolve()) or not target.is_file():
            return response('404 Not Found',b'Not found')
        data=target.read_bytes()
        if name=='index.html':
            data=data.decode().replace('<body class="command-deck-page">','<body class="command-deck-page">'+BANNER,1).encode()
        return response('200 OK',data,MIMES[rel.suffix])
    except (OSError,UnicodeError):
        return response('404 Not Found',b'Not found')
