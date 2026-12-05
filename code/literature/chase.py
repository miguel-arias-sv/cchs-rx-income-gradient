"""Backward + forward citation chase via the OpenAlex API. Writes candidates.csv (one row per paper, with abstract)."""
import json
import sys
import time
import urllib.parse
import urllib.request

import pandas as pd

UA = {"User-Agent": "lit-review-script"}
SEEDS = {
    "Martinez-Vega 2026": "10.1503/cmaj.250447",
    "Rebic 2024": "10.1503/cmaj.241024",
    "Zhang & Laporte 2023": "10.1371/journal.pone.0289776",
    "Law 2012": "10.1503/cmaj.111270",
}
FIELDS = "id,doi,title,publication_year,cited_by_count,primary_location,authorships,abstract_inverted_index,type,referenced_works"


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(url)


def abstract(inv):
    if not inv:
        return ""
    pos = {}
    for w, idx in inv.items():
        for i in idx:
            pos[i] = w
    return " ".join(pos[i] for i in sorted(pos))


def row(w):
    loc = (w.get("primary_location") or {}).get("source") or {}
    auth = [a["author"]["display_name"] for a in w.get("authorships", [])]
    first = auth[0].split()[-1] if auth else ""
    return dict(id=w["id"].rsplit("/", 1)[-1], doi=w.get("doi"), year=w.get("publication_year"), first_author=first,
                n_authors=len(auth), authors="; ".join(auth[:8]), title=w.get("title"), venue=loc.get("display_name"),
                type=w.get("type"), cited_by=w.get("cited_by_count"),
                abstract=abstract(w.get("abstract_inverted_index")))


def fetch_ids(ids):
    out = []
    for i in range(0, len(ids), 50):
        chunk = "|".join(x.rsplit("/", 1)[-1] for x in ids[i:i + 50])
        j = get(f"https://api.openalex.org/works?filter=openalex:{chunk}&per-page=50&select={FIELDS}")
        out += j["results"]
    return out


def citing(wid):
    out, page = [], 1  # page= paging (cursor paging needs an API key; not used)
    while True:
        j = get(f"https://api.openalex.org/works?filter=cites:{wid}&per-page=200&page={page}&select={FIELDS}")
        out += j["results"]
        if len(out) >= j["meta"]["count"] or not j["results"]:
            return out
        page += 1


def main(outdir):
    rows = {}
    seeds_meta = []
    for name, doi in SEEDS.items():
        s = get(f"https://api.openalex.org/works/https://doi.org/{doi}?select={FIELDS}")
        sid = s["id"].rsplit("/", 1)[-1]
        seeds_meta.append(dict(seed=name, id=sid, refs=len(s["referenced_works"]), cited_by=s["cited_by_count"]))
        for w in fetch_ids(s["referenced_works"]):
            r = rows.setdefault(w["id"], row(w) | {"backward_from": set(), "forward_from": set()})
            r["backward_from"].add(name)
        for w in citing(sid):
            r = rows.setdefault(w["id"], row(w) | {"backward_from": set(), "forward_from": set()})
            r["forward_from"].add(name)
        print(name, sid, "refs", len(s["referenced_works"]), "cited_by", s["cited_by_count"], flush=True)
    df = pd.DataFrame(rows.values())
    for c in ("backward_from", "forward_from"):
        df[c] = df[c].apply(lambda s: "; ".join(sorted(s)))
    df.to_csv(f"{outdir}/candidates.csv", index=False)
    pd.DataFrame(seeds_meta).to_csv(f"{outdir}/seeds.csv", index=False)
    print("unique candidates:", len(df), "backward:", (df.backward_from != "").sum(), "forward:", (df.forward_from != "").sum())


if __name__ == "__main__":
    main(sys.argv[1])
