# Data for developers and AI agents

Open Seforim (<https://openseforim.org/>) publishes Hebrew and Judaica texts, and older scholarship about them, with English translations. This page says how to read the texts by program, how to search them, and how to cite a passage. The files are made again each day from the live site.

## Where the text is

| File | Address |
|---|---|
| The works, with their status, numbers and files | <https://openseforim.org/data/works.json> |
| One work: its chapters | `https://openseforim.org/data/<work>/index.md` |
| One chapter in Markdown | the address of the page with `/data` before the work and `.md` for `.html` |
| A long chapter in parts | `.../<page>/1.md` and so on, at most about 45,000 characters each; the list is at the top of the chapter file |
| One work, one passage a line (JSONL) | `https://openseforim.org/data/<work>.jsonl` |
| The whole library, JSONL | <https://github.com/openseforim/data/releases/download/latest/openseforim.jsonl.gz> |
| The whole library, Parquet (DuckDB, pandas) | <https://github.com/openseforim/data/releases/download/latest/openseforim.parquet> |
| The whole library, SQLite with a text index | <https://github.com/openseforim/data/releases/download/latest/openseforim.sqlite.gz> |

`<work>` is the short name in the address of a work: `weiss` in <https://openseforim.org/weiss/>. So the page <https://openseforim.org/weiss/part-18.html> has the copy <https://openseforim.org/data/weiss/part-18.md>.

*Defus*, a catalogue of scans, has no text and is not in these files.

## The address of a passage

Each passage (a paragraph, a line of a poem, a note) has an ID on its page. Its address is

    https://openseforim.org/<work>/<page>.html#<ID>

for example <https://openseforim.org/weiss/part-18.html#u5>. The ID is lasting: it does not change when the text is corrected, and it is never given to another passage. The Markdown copy has the ID in the heading of each passage, and the JSONL and SQLite files have the whole address in `url`.

Cite the page (`https://openseforim.org/weiss/...`), not the copy under `/data/`.

## How to cite

Give the citation of the work, the chapter, the ID and the address. The citation of each work is `cite` in `works.json`, and the top of each Markdown chapter has it ready, with `ID` where the ID of the passage goes.

- **Check the quotation** in the chapter file before you give it. Do not quote from memory.
- **Say whose words they are.** The source text (`he`, `de` and so on) is that of the printed work. The English is a translation made with AI models and corrected by the editor, so call it the English translation of Open Seforim. Quote the source text too when the wording matters.
- **Leave the marks out of a quotation.** `[^n3]` or `[^fn-12]` in a text calls a note on the same page; `[p. 343]` is the beginning of a page of the printed book.
- **Notes have different authors.** Look at the heading over the note (`section` in the data). "Notes of the source text" are notes of the printed book. "Uncertain renderings" and "Translator's notes" are by Open Seforim, and often say that a reading or a translation is not certain: read them before you use the passage.
- **A work can be in progress.** Its `status` says how much of it is there. "Not found here" does not mean "not in the book".

## Licence

Texts and translations are under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) and code under MIT: copy, adapt and republish freely, with credit. The licence of each work is in `works.json`.

## The fields of a passage

One line of a JSONL file is one passage:

| Field | Content |
|---|---|
| `id` | `weiss/part-18#u5` |
| `work`, `work_title` | short name and title |
| `page`, `chapter` | the page (`part-18.html`) and its title |
| `n` | place in the chapter, from 1 |
| `anchor`, `url` | the ID and the whole address |
| `kind` | `text` or `note` |
| `section` | for a note in a list: the heading of the list |
| `lang` | the source text: `he` (Hebrew letters: Hebrew, Aramaic, Judeo-Arabic), `yi`, `de`, `la`, `syr`, `ar`; empty for a note that is only in English |
| `source`, `english` | the two texts |
| `printed_page` | page of the printed edition, where the site has it |
| `notes` | the IDs of the notes on this passage |
| `on` | for a note: the ID of its passage |

The SQLite file has the tables `works`, `passages` (the same fields; `on` is `on_passage`) and `words`, the text index.

## Search

**Search in both languages.** A translation can have another word than the one you think of ("the authors of the Talmud" for "the sages"), so try the Hebrew words too, and synonyms.

**In a browser:** <https://openseforim.org/search/?q=living+water> searches all the works, also with Hebrew prefixes and other spellings of a name. It needs JavaScript. The same search is a small module for programs: see the next section.

**With plain files:** read `works.json`, then the `index.md` of a work, then a chapter. A tool that shows only the beginning of a long file needs the parts of the chapter: read the list at its top. To look for a word, get the JSONL of the work and search its lines.

**With SQLite:** the index has the words without vowel points, accents, quotation marks and apostrophes (`רמב"ם` is `רמבם`, *Ma'agal* is *maagal*), and a maqaf or a hyphen is a space. Write the question in the same way. A Hebrew word with a prefix (`המים`, `ומים`) is another word there: ask for the forms with `OR`.

### Search all the works with JavaScript

The best search for Hebrew: it knows prefixes, full and short spelling, and names in several spellings. It reads only the pieces of the index that a question needs (about 0.4 MB). In a browser, also on another site:

```text
const { openLibrary } = await import('https://openseforim.org/search/library.js');
```

In Node, get the module first:

```sh
curl -s https://openseforim.org/search/library.js > library.mjs
```

```js
import { openLibrary } from './library.mjs';
const library = await openLibrary('https://openseforim.org/search/index/');
for (const question of ['מים חיים', 'grandmother wood and stone']) {
  const found = await library.search(question);            // or search(question, { work: 'weiss' })
  console.log(question, found.total);
  for (const p of await library.read(found.list.slice(0, 3)))
    console.log('https://openseforim.org' + p.href, '|', p.chapter, '|', p.en.slice(0, 80));
}
```

The texts in this index have the numbers of notes and pages loose among the words. Take a quotation from the Markdown or the JSONL.

### Get one chapter and find a passage

```sh
curl -s https://openseforim.org/data/weiss/part-18.md | grep -A 5 '^### u5 '
```

### Read one work

```python
import json, urllib.request
with urllib.request.urlopen("https://openseforim.org/data/maagal-tov.jsonl") as f:
    passages = [json.loads(line) for line in f]
for p in passages:
    if p["kind"] == "text" and "gondola" in p["english"]:
        print(p["url"], p["english"][:100])
```

### Search the whole library

```sh
curl -sL https://github.com/openseforim/data/releases/download/latest/openseforim.sqlite.gz | gunzip > openseforim.sqlite
```

```python
import sqlite3
db = sqlite3.connect("openseforim.sqlite")
q = """select p.url, w.title, p.english from words
       join passages p on p.rowid = words.rowid join works w on w.slug = p.work
       where words match ? order by words.rank limit 5"""
for question in ('english: "living water"', 'source: ("מים חיים" OR "המים החיים")'):
    for url, work, english in db.execute(q, (question,)):
        print(url, "|", work, "|", english[:80])
```

### Query the library without a download

[DuckDB](https://duckdb.org/) (`pip install duckdb`) reads from the Parquet file only the columns that the question needs.

```python
import duckdb
print(duckdb.sql("""
    select work, count(*) as passages, min(url) as first_address
    from 'https://github.com/openseforim/data/releases/download/latest/openseforim.parquet'
    where kind = 'text' and english ilike '%phoenix%'
    group by work order by passages desc limit 5"""))
```

### Check that a quotation is there

```python
import json, re, unicodedata, urllib.request

def plain(t):
    t = re.sub(r"\[\^[^\]\s]*\]|\[pp?\. [^\]]*\]", "", t)          # note marks and page marks
    t = unicodedata.normalize("NFD", t).replace("\u05be", " ").replace("-", " ")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")    # points and accents
    return " ".join(re.sub("[\"'’‘ʼʾʿ`׳״“”]", "", t).lower().split())

def is_there(url, words):
    work = url.removeprefix("https://openseforim.org/").split("/")[0]
    with urllib.request.urlopen(f"https://openseforim.org/data/{work}.jsonl") as f:
        for p in map(json.loads, f):
            if p["url"] == url:
                return plain(words) in plain(p["source"]) or plain(words) in plain(p["english"])
    return False

print(is_there("https://openseforim.org/maagal-tov/full-10.html#fr86-1", "I set out from Venice"))
```

## Questions and mistakes

[Open an issue](https://github.com/openseforim/openseforim.github.io/issues/new) on GitHub. How these files are made: [openseforim/data](https://github.com/openseforim/data).
