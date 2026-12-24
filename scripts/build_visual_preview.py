"""Build a visual-only preview. Never use this output for production."""
from pathlib import Path
import shutil, re
src=Path("frontend")
dst=Path("preview-output")
if dst.exists(): shutil.rmtree(dst)
shutil.copytree(src,dst,ignore=shutil.ignore_patterns("admin","*.js","*.map"))
for p in dst.rglob("*.html"):
    s=p.read_text(encoding="utf-8")
    s=re.sub(r"<script\b[^>]*>[\s\S]*?</script\s*>","",s,flags=re.I)
    s=re.sub(r"<form\b[^>]*>","<div>",s,flags=re.I)
    s=re.sub(r"</form\s*>","</div>",s,flags=re.I)
    s=re.sub(r'<link\b[^>]*rel=["\']canonical["\'][^>]*>',"",s,flags=re.I)
    meta='<meta name="robots" content="noindex,nofollow"><meta http-equiv="Content-Security-Policy" content="default-src \'self\'; script-src \'none\'; connect-src \'none\'; form-action \'none\'; object-src \'none\'; frame-src \'none\'; img-src \'self\' data:; style-src \'self\' \'unsafe-inline\' https://fonts.googleapis.com; font-src \'self\' https://fonts.gstatic.com; base-uri \'none\'">'
    s=re.sub(r"<head\s*>",lambda m:m.group()+meta,s,count=1,flags=re.I)
    s=re.sub(r"<body\b[^>]*>",lambda m:m.group()+'<div style="background:#ffe08a;color:#111;padding:12px;text-align:center;font-weight:bold">DEVELOPMENT PREVIEW — visual review only. Do not enter personal information. Interactive services disabled.</div>',s,count=1,flags=re.I)
    p.write_text(s,encoding="utf-8")
(dst/"robots.txt").write_text("User-agent: *\nDisallow: /\n")
(dst/"sitemap.xml").unlink(missing_ok=True)
