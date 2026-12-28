"""The library of Open Seforim as data: Markdown copies, JSONL and SQLite, from the live works.

    py -3.13 -I scripts/build_data.py <folder live> <works.json> <out folder> <release folder>

live/<slug>/search.json   the passages of a work (chapter, ID, English, source text), as in the library search
live/<slug>/<page>.html   the page: the place of the note marks and page marks in the text, the language, the printed page, and the notes
                          that stand in a list at the end of the page

The text of each passage is read from both and compared letter by letter. When they differ, the text of search.json is taken, without
marks. In the text, [^n3] is a mark of the note n3 of the same page, and [p. 12] the beginning of a printed page.

out/works.json            the works, with their numbers and the addresses of their files
out/<slug>.jsonl          one passage a line (the fields: record())
out/<slug>/index.md       the work and its chapters
out/<slug>/<page>.md      one chapter: the same name as the page, .md for .html
release/openseforim.jsonl.gz, release/openseforim.sqlite.gz   the whole library

The build stops when passages of search.json are not on their page, or have another text there (more than LOST of a work): a half-read
site must not become data."""
import collections, concurrent.futures, gzip, json, os, pathlib, re, shutil, sqlite3, sys, time, unicodedata
from lxml import html as LH

SITE = "https://openseforim.org"
LOST = 0.01
NOTE_LI = re.compile(r"(?:[ne]\d[\w-]*|(?:tn|note)-[\w-]+|ad-\d+)$")
LANGS = {"he", "la", "de", "syr", "ar"}
DROP = {"ptool", "anchor", "scanlink", "fix", "scanimg", "ln", "sn", "n", "fnback", "fnup"}       # the tools of a page, as in oskit.export (JUNK)
DROP_A = {"self", "sefaria", "sef-entry"}
NOTE_DROP = {"tn-lbl", "adto"}
BLOCKS = {"p", "div", "li", "h2", "h3", "h4", "tr"}
OUR = re.compile(r"\[\^[^\]\s]*\]|\[pp?\. [^\]]*\]")          # the marks that this script puts in a text
JK = "\ue000"
MARKS = re.compile("[\"'’‘ʼʾʿ`׳״“”]")


def cls(e):
    return set((e.get("class") or "").split())


def src_lang(e):
    v = (e.get("lang") or "").split("-")[0]
    c = cls(e)
    return v if v in LANGS or v == "yi" else "he" if c & {"he", "heb"} else "syr" if "syr" in c else "de" if "de" in c else None


def is_en(e):
    return "en" in cls(e) or e.get("lang") == "en"


def text(e, more=frozenset()):
    """(the text of an element with our marks, its letters as search.json has them). Letters = without spaces and marks."""
    out, letters = [], []

    def say(s):
        out.append(s)
        letters.append(s)

    def label(x):
        return " ".join(x.text_content().split())

    def walk(x):
        c = cls(x)
        if x.tag in ("button", "script", "style") or c & (DROP | more) or x.tag == "a" and c & DROP_A:
            out.append(JK)
        elif x.tag == "sup" or "warn" in c or x.tag == "a" and "fn" in c:
            a = x if x.tag == "a" else next(x.iter("a"), None)
            to = (a.get("href") or "") if a is not None else ""
            lab = "" if "warn" in c or a is not None and "warn" in cls(a) else label(x)
            if to[:1] == "#":
                out.append(f"\ue001[^{to[1:]}]")
                letters.append(lab)
            else:
                say(lab)
        elif x.tag == "a" and "pg" in c:
            lab = label(x)
            letters.append(lab)
            lab = lab.strip("[]")
            out.append(f"[{lab if re.match('pp?[.]', lab) else 'p. ' + lab}]")
        else:
            inner(x)
            if x.tag in BLOCKS or x.tag == "br":
                out.append(" ")

    def inner(x):
        say(x.text or "")
        for k in x:
            if isinstance(k.tag, str):
                walk(k)
            say(k.tail or "")
    inner(e)
    t = re.sub(f"[ \\xa0\\n]*{JK}(?=[{JK}\\s,.;:!?)\\]»”’]|$)", "", "".join(out)).replace(JK, "")
    return " ".join(re.sub("\\s*\ue001", "", t).split()), squeeze("".join(letters))


def squeeze(s):
    return re.sub(r"\s+", "", s)


def read_page(path):
    """What the page knows of its passages: ({id: {lang, note, page, notes}}, [notes in a list])."""
    doc = LH.fromstring(path.read_bytes().decode("utf-8"))
    rows, lists, inside, page = {}, [], {}, ""
    calls = collections.defaultdict(list)
    for e in doc.iter("*"):
        kids = [k for k in e if isinstance(k.tag, str)]
        if e.tag == "li" and NOTE_LI.match(e.get("id") or ""):
            back = next((a.get("href")[1:] for a in e.iter("a") if (a.get("href") or "")[:1] == "#"), "")
            head = ""
            q = e.getparent()
            while q is not None and not head:            # the heading over the list: whose notes these are
                p = q.getprevious()
                while p is not None and not head:
                    if isinstance(p.tag, str) and re.fullmatch("h[2-4]|summary", p.tag):
                        head = " ".join(p.text_content().split())
                    p = p.getprevious()
                q = q.getparent()
            first = next(iter(kids), None)
            if first is not None and first.tag == "a" and (first.get("href") or "")[:1] == "#" and not (e.text or "").strip() and len(first.text_content()) < 14:
                first.set("class", "fnup")              # its number
            lists.append({"id": e.get("id"), "back": back, "section": head, "text": text(e, NOTE_DROP)[0]})
            continue
        if len(kids) < 2 or "cols-head" in cls(e):
            continue
        srcs = [k for k in kids if src_lang(k) and not is_en(k)]
        if not srcs or not any(is_en(k) for k in kids):
            continue
        src = next((k for k in srcs if src_lang(k) == "syr"), srcs[0])
        uid = e.get("id") or ""
        if not uid:
            sec = next((a for a in e.iterancestors("section") if a.get("id")), None)
            uid = sec.get("id") if sec is not None and "page" in cls(sec) else ""
        m = re.search(r"\b(pp?\. [^,()]+?)\s*(?:[,)]|$)", e.get("data-label") or "")
        if m:
            page = m[1].strip()
        else:
            a = next((a for a in e.iter("a") if cls(a) & {"scanlink", "pg"}), None)
            if a is not None and (t := " ".join(a.text_content().split()).strip("[]")):
                page = f"p. {t}" if t[0].isdigit() else t
        par = e.getparent()
        r = {"lang": src_lang(src), "page": page, "src": text(src), "en": text(next(k for k in kids if is_en(k))),
             "note": bool(cls(e) & {"fnrow", "note"} or e.tag == "tr" and any(k.tag == "th" and k.text_content().strip() == "note" for k in kids) or re.fullmatch(r"fn-?\w+", uid) or par is not None and "fns" in cls(par))}
        while uid in rows and uid:                       # two passages with one ID (Even Boḥan, note 166): the second waits its turn
            uid += "\0"
        rows[uid or len(rows)] = r
        for x in e.iter("*"):
            if x.get("id"):
                inside[x.get("id")] = uid
            if x.tag == "a" and (x.get("href") or "")[:1] == "#":
                calls[uid].append(x.get("href")[1:])
    known = {n["id"] for n in lists} | {k for k, r in rows.items() if r["note"]}
    for uid, r in rows.items():
        r["notes"] = [t for t in dict.fromkeys(t if t in known else inside.get(t, "") for t in calls.get(uid, ())) if t in known and t != uid]
        for k in ("src", "en"):                          # a mark that leads to a place inside a note: the ID of the note
            r[k] = (re.sub(r"\[\^([^\]\s]*)\]", lambda m: f"[^{m[1] if m[1] in known else inside.get(m[1]) or m[1]}]", r[k][0]), r[k][1])
    for n in lists:
        n["on"] = inside.get(n["back"], "")
        if n["on"] in rows and n["id"] not in rows[n["on"]]["notes"]:
            rows[n["on"]]["notes"].append(n["id"])
        if not n["on"]:
            n["on"] = next((u for u, r in rows.items() if n["id"] in r["notes"] and isinstance(u, str)), "")
    return rows, lists


def true_lang(lang, src, w):
    """Hebrew letters or not; Yiddish in a Yiddish work (the kit's rule, oskit.export.set_langs)."""
    if lang == "he":
        if len(re.findall("[A-Za-zÀ-ž]", src)) > 2 * len(re.findall("[\u05d0-\u05ea]", src)):
            return "de"
        if w.get("source_lang") == "yi":
            return "yi"
    return lang


def record(w, page, title, n, uid, kind, section, lang, src, en, printed, notes, on):
    """One passage. `n`: its place in the chapter; `on`: the passage that a note belongs to; `notes`: the notes of a passage."""
    return {"id": f"{w['slug']}/{page[:-5]}" + (f"#{uid}" if uid else ""), "work": w["slug"], "work_title": plain(w["title"]), "page": page, "chapter": title,
            "n": n, "anchor": uid, "url": f"{SITE}/{w['slug']}/{page}" + (f"#{uid}" if uid else ""), "kind": kind, "section": section, "lang": lang,
            "source": src, "english": en, "printed_page": printed, "notes": notes, "on": on}


def plain(s):
    return (s or "").replace("*", "")


def one_work(job):
    live, w = job
    d, slug = json.loads((live / w["slug"] / "search.json").read_text(encoding="utf-8")), w["slug"]
    by = collections.defaultdict(list)
    for u in d["u"]:
        by[u[0]].append(u)
    recs, lost, other = [], [], []
    for i, (page, title) in enumerate(d["ch"]):
        rows, lists = read_page(live / slug / page)
        order = [r for k, r in rows.items()]
        on = {t: k for k, r in rows.items() if isinstance(k, str) for t in r["notes"]}
        seen = collections.Counter()
        for ci, uid, en, src, n in by[i]:
            r = rows.get(uid + "\0" * seen[uid]) if uid else None
            seen[uid] += 1
            if uid and r is None:
                lost.append(f"{page}#{uid}")
            if r:
                if r["src"][1] == squeeze(src) and r["en"][1] == squeeze(en):
                    src, en = r["src"][0], r["en"][0]
                else:
                    other.append(f"{page}#{uid}")
            r = r or {"lang": (order[0]["lang"] if order else None), "page": "", "note": not uid, "notes": []}
            recs.append(record(w, page, title, n, uid or "", "note" if r["note"] else "text", "", true_lang(r["lang"], src, w) if src else None,
                               src, en, r["page"], r["notes"], on.get(uid, "") if r["note"] else ""))
        n = max((u[4] for u in by[i]), default=0)
        for k, x in enumerate(lists, 1):
            recs.append(record(w, page, title, n + k, x["id"], "note", x["section"], None, "", x["text"], "", [], x["on"]))
    return slug, d["ch"], recs, lost, other


def md_head(w, extra):
    lic = w.get("licence") or {}
    v = {"work": plain(w["title"]), "author": w.get("author", ""), **extra, "licence": f"{lic.get('name', '')} {lic.get('url', '')}".strip(),
         "doi": f"https://doi.org/{w['doi']}" if w.get("doi") else ""}
    return "---\n" + "".join(f"{k}: {json.dumps(x, ensure_ascii=False)}\n" for k, x in v.items() if x) + "---\n\n"


def md_chapter(w, page, title, recs):
    url = f"{SITE}/{w['slug']}/{page}"
    out = [md_head(w, {"chapter": title, "page": url, "cite": f"{plain(w.get('cite') or w['title'])}. {title}, ID. {url}#ID"}), f"# {title}\n\n",
           f"Address of a passage: {url}#ID, where ID is the word after ### (for example {recs[0]['url']}).\n"]
    sec = None
    for r in recs:
        s = r["section"] or ("Notes of the source text" if r["kind"] == "note" else "Text")
        if s != sec:
            out.append(f"\n## {s}\n")
            sec = s
        bits = [r["anchor"] or f"(no ID, place {r['n']})", r["printed_page"], f"note on {r['on']}" if r["on"] else "", f"notes: {', '.join(r['notes'])}" if r["notes"] else ""]
        out.append("\n### " + " · ".join(b for b in bits if b) + "\n")
        if r["source"]:
            out.append(f"\n{r['lang']}: {r['source']}\n")
        if r["english"]:
            out.append(f"\nen: {r['english']}\n")
    return "".join(out)


def md_index(w, chapters, info):
    s = f"{SITE}/data/{w['slug']}"
    out = [md_head(w, {"page": w["url"]}), f"# {plain(w['title'])}\n\n"]
    be = w.get("base_edition") or {}
    for k, v in (("Title in the original", w.get("title_he")), ("Author", w.get("author")), ("Status", w.get("status_label")), ("About", w.get("summary")),
                 ("Source edition", " ".join(x for x in (be.get("label"), be.get("scan_url")) if x)), ("Method", w.get("method")), ("Cite as", w.get("cite")),
                 ("Passages", f"{info['text']} of the text, {info['notes']} notes"), ("All passages in one file", f"{s}.jsonl ({info['jsonl_bytes'] / 1e6:.1f} MB)"),
                 ("Guide", f"{SITE}/data/guide.md")):
        if v:
            out.append(f"- {k}: {plain(v)}\n")
    out.append("\n## Chapters\n\n")
    for page, title, size in chapters:
        out.append(f"- [{title.replace('[', '(').replace(']', ')')}]({s}/{page[:-5]}.md) ({max(1, round(size / 1000))} KB)\n")
    return "".join(out)


def bare(t):
    """The words as the text index has them: no points, accents, quotation marks or apostrophes; maqaf and hyphen are spaces."""
    t = unicodedata.normalize("NFD", OUR.sub("", t)).replace("\u05be", " ").replace("-", " ")
    return MARKS.sub("", "".join(c for c in t if unicodedata.category(c) != "Mn")).lower()


def main(live, works_json, out, rel):
    t0 = time.time()
    live, out, rel = map(pathlib.Path, (live, out, rel))
    ws = json.loads(pathlib.Path(works_json).read_text(encoding="utf-8"))
    ws = [w for w in ws if (live / w["slug"] / "search.json").is_file()]
    out.mkdir(parents=True, exist_ok=True)
    rel.mkdir(parents=True, exist_ok=True)
    dbf = rel / "openseforim.sqlite"
    dbf.unlink(missing_ok=True)
    db = sqlite3.connect(dbf)
    db.executescript("""
        create table works(slug text primary key, title text, title_he text, author text, status text, url text, licence text, doi text, cite text);
        create table passages(rowid integer primary key, id text, work text, page text, chapter text, n integer, anchor text, url text, kind text, section text,
                              lang text, source text, english text, printed_page text, notes text, on_passage text);
        create virtual table words using fts5(source, english, content='', tokenize='unicode61 remove_diacritics 2');""")
    infos, bad, total = [], [], 0
    with gzip.open(rel / "openseforim.jsonl.gz", "wt", encoding="utf-8", compresslevel=6) as whole, \
         concurrent.futures.ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        for w, (slug, chs, recs, lost, other) in zip(ws, pool.map(one_work, [(live, w) for w in ws])):
            shutil.rmtree(out / slug, ignore_errors=True)
            lines = "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in recs)
            (out / f"{slug}.jsonl").write_text(lines, encoding="utf-8", newline="\n")
            whole.write(lines)
            by = collections.defaultdict(list)
            for r in recs:
                by[r["page"]].append(r)
            chapters = []
            for page, title in chs:
                if by[page]:
                    f = out / slug / (page[:-5] + ".md")
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_text(md_chapter(w, page, title, by[page]), encoding="utf-8", newline="\n")
                    chapters.append((page, title, f.stat().st_size))
            k = collections.Counter(r["kind"] for r in recs)
            info = {"slug": slug, "title": plain(w["title"]), "title_he": w.get("title_he", ""), "author": w.get("author", ""), "status": plain(w.get("status_label")), "url": w["url"],
                    "source_languages": sorted({r["lang"] for r in recs if r["lang"]}), "chapters": len(chapters), "text": k["text"], "notes": k["note"],
                    "markdown": f"{SITE}/data/{slug}/index.md", "jsonl": f"{SITE}/data/{slug}.jsonl", "jsonl_bytes": len(lines.encode("utf-8")),
                    "licence": w.get("licence"), "doi": w.get("doi"), "cite": plain(w.get("cite"))}
            infos.append(info)
            (out / slug / "index.md").write_text(md_index(w, chapters, info), encoding="utf-8", newline="\n")
            db.execute("insert into works values(?,?,?,?,?,?,?,?,?)", (slug, info["title"], info["title_he"], info["author"], info["status"], w["url"],
                                                                     (w.get("licence") or {}).get("name"), w.get("doi"), info["cite"]))
            for r in recs:
                total += 1
                db.execute("insert into passages values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (total, r["id"], r["work"], r["page"], r["chapter"], r["n"], r["anchor"], r["url"], r["kind"], r["section"],
                           r["lang"], r["source"], r["english"], r["printed_page"], " ".join(r["notes"]), r["on"]))
                db.execute("insert into words(rowid, source, english) values(?,?,?)", (total, bare(r["source"]), bare(r["english"])))
            linked = sum(1 for r in recs if r["on"])
            print(f"{slug}: {len(chapters)} chapters, {k['text']} passages, {k['note']} notes ({linked} with their passage), {len(lost)} not on the page {lost[:3] or ''}, "
                  f"{len(other)} with another text there {other[:3] or ''}", flush=True)
            if len(lost) + len(other) > LOST * len(recs):
                bad.append(slug)
    db.executescript("create unique index p_row on passages(work, page, n); create index p_id on passages(id); insert into words(words) values('optimize');")
    db.commit()
    db.execute("vacuum")
    db.close()
    with open(dbf, "rb") as a, gzip.open(str(dbf) + ".gz", "wb", compresslevel=6) as b:
        shutil.copyfileobj(a, b, 1 << 20)
    built = time.strftime("%Y-%m-%d", time.gmtime())
    (out / "works.json").write_text(json.dumps({"built": built, "passages": total, "works": infos}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    md = [f for f in out.rglob("*.md")]
    print(f"{len(ws)} works, {total} passages; Markdown {len(md)} files {sum(f.stat().st_size for f in md) / 1e6:.0f} MB; JSONL by work "
          f"{sum(f.stat().st_size for f in out.glob('*.jsonl')) / 1e6:.0f} MB; " + ", ".join(f"{f.name} {f.stat().st_size / 1e6:.0f} MB" for f in rel.iterdir())
          + f"; {time.time() - t0:.0f} s", flush=True)
    if bad:
        sys.exit("STOP: too many passages that are not on their page as they are in search.json: " + ", ".join(bad))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:5])
