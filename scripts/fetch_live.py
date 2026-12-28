"""The list of what the workflow must get (GitHub Actions; not for a laptop):

    python scripts/fetch_live.py search works.json live   > list     the search.json of each work
    python scripts/fetch_live.py pages  works.json live   > list     every page that a search.json names (after the first step)"""
import json, pathlib, sys

what, works, live = sys.argv[1:4]
for w in json.loads(pathlib.Path(works).read_text(encoding="utf-8")):
    if w.get("kind") == "catalogue":                  # Defus: scans, no passages
        continue
    d = pathlib.Path(live) / w["slug"]
    names = ["search.json"] if what == "search" else [p for p, _ in json.loads((d / "search.json").read_text(encoding="utf-8"))["ch"]]
    for n in names:
        (d / n).parent.mkdir(parents=True, exist_ok=True)
        print(f'url = "https://openseforim.org/{w["slug"]}/{n}"\noutput = "{(d / n).as_posix()}"')
