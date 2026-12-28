/* A check of the live files, for the console of a browser on https://openseforim.org (it does not use the code of the build):
   for passages of every work, the text in the Markdown and in the JSONL is the text of the page, and the address opens an ID of the page.
     await check({ each: 4, seed: 1 })        ->  { works, passages, faults: [...] }
   Letters are compared, without spaces and without the marks [^n3] and [p. 12]. */
async function check({ each = 4, seed = 1, only = null } = {}) {
  let s = seed;
  const rnd = n => { s = (s * 48271) % 2147483647; return s % n; };
  const get = async u => { const r = await fetch(u, { cache: 'no-cache' }); if (!r.ok) throw Error(r.status + ' ' + u); return r.text(); };
  const letters = t => t.replace(/\s+/g, '');
  const bare = t => letters(t.replace(/\[\^[^\]\s]*\]|\[pp?\. [^\]]*\]/g, ''));
  const TOOLS = '.ptool,.anchor,a.self,.scanlink,a.sefaria,.fix,.scanimg,.ln,.sn,.warn,button,script,style,.n,.fnback,.fnup,a.sef-entry,a.pg,a.fn,.tn-lbl,.adto';
  const own = (el, note) => {
    const c = el.cloneNode(true);
    c.querySelectorAll('sup').forEach(x => { if (x.querySelector('a[href^="#"]')) x.remove(); });
    c.querySelectorAll(TOOLS).forEach(x => x.remove());
    if (note) { const a = c.querySelector('a'); if (a && c.firstElementChild === a && a.getAttribute('href')[0] === '#' && a.textContent.length < 14) a.remove(); }
    return bare(c.textContent);                           // Me'or Einayim prints its [p. 12] as words
  };
  const works = JSON.parse(await get('/data/works.json')).works.filter(w => !only || only.includes(w.slug)), faults = [];
  let passages = 0, inPage = 0;
  await Promise.all(works.map(async w => {
    try {
      const all = (await get(`/data/${w.slug}.jsonl`)).trim().split('\n').map(x => JSON.parse(x));
      if (all.length !== w.text + w.notes) faults.push(`${w.slug}: ${all.length} lines, works.json has ${w.text + w.notes}`);
      const texts = all.filter(p => p.kind === 'text'), notes = all.filter(p => p.kind === 'note');
      const pick = [];
      for (let i = 0; i < each; i++) pick.push(texts[rnd(texts.length)]);
      if (notes.length) pick.push(notes[rnd(notes.length)]);
      for (const p of pick) {
        passages++;
        const [address, id] = p.url.split('#');
        const doc = new DOMParser().parseFromString(await get(address), 'text/html'), md = await get(`/data/${p.work}/${p.page.replace(/\.html$/, '.md')}`);
        const el = id && doc.getElementById(id);
        if (!el) { faults.push(`${p.url}: no such ID on the page`); continue; }
        const cells = [el, ...el.querySelectorAll('*')].map(x => own(x, el.tagName === 'LI'));
        for (const k of ['source', 'english']) {
          if (!p[k]) continue;
          if (!cells.includes(bare(p[k]))) faults.push(`${p.url}: ${k} is not the text of the page: ${p[k].slice(0, 80)}`); else inPage++;
          const at = md.indexOf(`\n### ${id}`), part = md.slice(at, md.indexOf('\n### ', at + 5) < 0 ? undefined : md.indexOf('\n### ', at + 5));
          if (at < 0 || !part.includes(`\n${k === 'source' ? p.lang : 'en'}: ${p[k]}\n`)) faults.push(`${p.url}: ${k} is not in the Markdown`);
        }
      }
    } catch (e) { faults.push(`${w.slug}: ${e.message}`); }
  }));
  return { works: works.length, passages, texts_equal: inPage, faults };
}
