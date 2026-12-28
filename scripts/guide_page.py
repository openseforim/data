"""site/index.html from site/guide.md:  python scripts/guide_page.py <guide.md> <index.html>   (needs the package markdown)"""
import json, pathlib, re, sys
import markdown

DESC = "How programs and AI agents read, search and cite the texts of Open Seforim: Markdown copies, JSONL, SQLite and Parquet, and a lasting address for each passage."
FILES = "https://github.com/openseforim/data/releases/download/latest/openseforim"
DATASET = {"@context": "https://schema.org", "@type": "Dataset", "name": "Open Seforim: Hebrew and Judaica texts with English translations", "description": DESC,
           "url": "https://openseforim.org/data/", "license": "https://creativecommons.org/licenses/by-sa/4.0/", "isAccessibleForFree": True, "inLanguage": ["he", "arc", "yi", "de", "la", "syr", "en"],
           "creator": {"@type": "Person", "name": "Ezra Brand", "url": "https://www.ezrabrand.com/"}, "publisher": {"@type": "Organization", "name": "Open Seforim", "url": "https://openseforim.org/"},
           "distribution": [{"@type": "DataDownload", "encodingFormat": f, "contentUrl": FILES + x} for f, x in
                            (("application/vnd.apache.parquet", ".parquet"), ("application/gzip", ".jsonl.gz"), ("application/gzip", ".sqlite.gz"))]}
src = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
title = re.match(r"# (.+)", src)[1]
body = markdown.markdown(src, extensions=["tables", "fenced_code", "toc"])
body = body.replace("<table>", '<div class="tw"><table>').replace("</table>", "</table></div>")
pathlib.Path(sys.argv[2]).write_text(f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Open Seforim</title>
<meta name="description" content="{DESC}">
<link rel="canonical" href="https://openseforim.org/data/">
<link rel="alternate" type="text/markdown" href="https://openseforim.org/data/guide.md">
<meta property="og:title" content="{title} · Open Seforim"><meta property="og:type" content="article"><meta property="og:url" content="https://openseforim.org/data/"><meta property="og:image" content="https://openseforim.org/assets/og.png">
<script type="application/ld+json">{json.dumps(DATASET, ensure_ascii=False)}</script>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<script>var osT=localStorage.getItem('os-theme');osT&&osT!='auto'&&document.documentElement.setAttribute('data-theme',osT)</script>
<link rel="stylesheet" href="/assets/os.css">
<script src="/assets/os.js" defer></script>
<style>.tw{{overflow-x:auto}}table{{border-collapse:collapse;margin:12px 0}}th,td{{text-align:start;vertical-align:top;padding:6px 14px 6px 0;border-bottom:1px solid #8884}}
pre{{overflow-x:auto;padding:12px 14px;border:1px solid #8884;border-radius:8px;font-size:.85rem;line-height:1.5}}td,p,li{{overflow-wrap:anywhere}}h3{{font-size:1.05rem;margin:20px 0 4px}}</style>
</head><body class="os-landing">
<main class="wrap prose">
{body}
</main>
<footer class="os-foot"><div class="os-foot-in"><div class="os-brand"><p>Open Seforim — open readers for Hebrew and Judaica texts, by Ezra Brand · <a href="/about/">About</a> · <a href="/help/">Help</a> · <a href="/">All works</a> · <a href="https://github.com/openseforim">GitHub</a></p></div></div></footer>
</body></html>
""", encoding="utf-8")
