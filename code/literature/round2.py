import pandas as pd, warnings, sys
warnings.simplefilter("ignore")
sys.path.insert(0, ".")
from chase import citing, row
R2 = {"Holbrook 2021 review": "W3119130356", "Law 2018": "W2786640388", "Bolatova 2019": "W2979632678",
      "Gupta 2018 review": "W2890247510", "Lee 2017": "W2578741190", "Morgan 2017 older adults": "W2583329548"}
old = pd.read_csv("candidates.csv").fillna("")
seen = set(old.id)
rows = {}
for name, wid in R2.items():
    ws = citing(wid)
    print(name, len(ws), flush=True)
    for w in ws:
        r = rows.setdefault(w["id"], row(w) | {"backward_from": "", "forward_from": set()})
        r["forward_from"].add(name)
new = pd.DataFrame(rows.values())
new["forward_from"] = new["forward_from"].apply(lambda s: "; ".join(sorted(s)))
new["round"] = 2
print("round-2 citing papers:", len(new), "not seen in round 1:", (~new.id.isin(seen)).sum())
new.to_csv("candidates_round2.csv", index=False)
n = new[~new.id.isin(seen)].fillna("")
txt = (n.title + " " + n.abstract).str.lower()
core = txt.str.contains(r"cost[- ]related|nonadherence|non-adherence|underuse|afford|out[- ]of[- ]pocket|pharmacare|drug (?:insurance|coverage)|prescription (?:drug )?(?:insurance|coverage)|copay|co-pay|cost[- ]sharing|deductible")
ca = txt.str.contains(r"canad|ontario|quebec|british columbia|alberta|manitoba|saskatchewan|nova scotia|cchs|pharmacare")
print("new keyword hits:", core.sum(), "Canadian:", (core & ca).sum())
for _, r in n[core & ca].sort_values("year", ascending=False).iterrows():
    print(f"{r.id}|{r.year}|{r.first_author}|{r.title[:110]}|{(r.venue or '')[:22]}|{r.cited_by}|{r.forward_from}")
