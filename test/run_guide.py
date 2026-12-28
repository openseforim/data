"""Runs every example of the guide against the live files, in order, in an empty folder:  python test/run_guide.py <guide.md>
An example that fails, or prints nothing (but for the download), fails the run. For GitHub Actions."""
import pathlib, re, subprocess, sys, tempfile

t = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
bad = 0
with tempfile.TemporaryDirectory() as d:
    for i, (lang, code) in enumerate(re.findall(r"```(sh|python|js)\n(.*?)```", t, re.S)):
        f = pathlib.Path(d) / f"example{i}.{'mjs' if lang == 'js' else lang}"
        f.write_text(("set -o pipefail\n" if lang == "sh" else "") + code, encoding="utf-8")
        r = subprocess.run([{"sh": "bash", "js": "node"}.get(lang, sys.executable), f.name], cwd=d, capture_output=True, text=True, encoding="utf-8", timeout=300)
        ok = r.returncode == 0 and (r.stdout.strip() not in ("", "False") or " > " in code)
        bad += not ok
        print(f"--- {'ok' if ok else 'FAILED'} ({lang}): {code.splitlines()[0][:90]}\n{r.stdout[:900]}{r.stderr[-600:]}", flush=True)
sys.exit(bad)
