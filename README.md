# Open Seforim: the texts as data

Markdown, JSONL and SQLite copies of all the works of [Open Seforim](https://openseforim.org/), for programs and AI agents. The guide, with the addresses, the fields and examples: <https://openseforim.org/data/>.

- `scripts/fetch_live.py`, `scripts/build_data.py`: read the live pages and the `search.json` of each work (the same files as [the library search](https://github.com/openseforim/search)) and write the data. The head of `build_data.py` describes the files. Each passage is compared, letter by letter, between the page and `search.json`; the build stops when more than 1% of a work differs.
- `site/guide.md` is the guide; `scripts/guide_page.py` makes the HTML page from it. `test/run_guide.py` runs every example of the guide on the live files after each build, so an example that no longer works fails the run.
- `test/live.js` compares passages of every work, in the JSONL and the Markdown, with the live pages. It runs in the console of a browser on <https://openseforim.org/> and does not use the code of the build.
- `.github/workflows/build.yml` does all this each day and after a push. Nothing that it makes is in git.
- `https://openseforim.org/llms.txt`, the entry for agents, is made by the site's own build (`llms_txt` in `build.py` of [the site](https://github.com/openseforim/openseforim.github.io)).

**Long chapters.** The page readers of AI agents cut a long file: agentdocsspec.com asks for less than 50,000 characters a page, and names 100,000 as the limit of a common tool. So a longer chapter also has parts (`<page>/1.md`), each passage with its notes, and the address of each part is written out, because some tools open only addresses that they have seen.

**Where the files are, and why.** GitHub Pages allows 1 GB for a site, so the chapters and the JSONL of each work are there. The files of the whole library are assets of the release `latest`, because Pages has a limit for its traffic.

**Search engines.** The Markdown copies must not count as second pages of the same text. GitHub Pages cannot send a `Link: rel="canonical"` or `X-Robots-Tag` header, and Markdown has no place for a canonical link. So `robots.txt` closes `/data/*.md` and `/data/*.jsonl` to the search engines by name (Googlebot, Bingbot and others) and leaves them open to all other programs. The copies are not in the sitemap, and each names its page at the top.

The code: MIT. The texts and translations: CC BY-SA 4.0.
