"""Gets the live works for the build (GitHub Actions; not for a laptop):   python scripts/fetch_live.py <live folder> <works.json>

works.json of the site, the search.json of each work, and every page that a search.json names. A page that cannot be read after
some tries stops the run."""
import concurrent.futures, gzip, json, pathlib, sys, time, urllib.request

SITE = "https://openseforim.org"


def get(path, to):
    for i in range(5):
        try:
            q = urllib.request.Request(f"{SITE}/{path}", headers={"Accept-Encoding": "gzip", "User-Agent": "openseforim-data (daily build)"})
            with urllib.request.urlopen(q, timeout=60) as r:
                b = r.read()
                b = gzip.decompress(b) if r.headers.get("Content-Encoding") == "gzip" else b
            to.parent.mkdir(parents=True, exist_ok=True)
            to.write_bytes(b)
            return len(b)
        except Exception as e:  # noqa: BLE001
            print(f"{path}: {type(e).__name__} {e} (try {i + 1})", flush=True)
            if i == 4:
                raise
            time.sleep(3 * (i + 1))


def all_of(paths, live, t0):
    size = 0
    with concurrent.futures.ThreadPoolExecutor(16) as pool:
        jobs = [pool.submit(get, p, live / p) for p in paths]
        for n, j in enumerate(concurrent.futures.as_completed(jobs), 1):
            size += j.result()
            if n % 500 == 0 or n == len(jobs):
                print(f"{n}/{len(jobs)} files, {size / 1e6:.0f} MB, {time.time() - t0:.0f} s", flush=True)


t0, live, works = time.time(), pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
get("works.json", works)
slugs = [w["slug"] for w in json.loads(works.read_text(encoding="utf-8")) if w.get("kind") != "catalogue"]      # Defus: scans, no passages
all_of([f"{s}/search.json" for s in slugs], live, t0)
all_of([f"{s}/{p}" for s in slugs for p, _ in json.loads((live / s / "search.json").read_text(encoding="utf-8"))["ch"]], live, t0)
