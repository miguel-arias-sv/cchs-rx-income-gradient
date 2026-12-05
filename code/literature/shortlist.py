import pandas as pd, json, urllib.request, urllib.parse, time
a = pd.read_csv("candidates.csv").fillna(""); a["round"] = 1
b = pd.read_csv("candidates_round2.csv").fillna("")
allc = pd.concat([a, b[~b.id.isin(a.id)]], ignore_index=True)
allc.to_csv("candidates_all.csv", index=False)
SHORT = {
 # A. CRNA prevalence and predictors
 "W2079816402":"A","W2163543234":"A","W2578741190":"A","W2583329548":"A","W2786640388":"A","W2976746867":"A",
 "W2951975515":"A","W3158260224":"A","W4280605119":"A","W4388414408":"A","W4385694332":"A","W4404666900":"A",
 "W7140097136":"A","W3047321073":"A","W2997237996":"A",
 # R. reviews
 "W2890247510":"R","W3119130356":"R","W2062366392":"R","W4214927287":"R",
 # B. income and drug coverage
 "W2153771220":"B","W2993074502":"B","W2979632678":"B","W2997345989":"B","W1420408076":"B","W2125800701":"B",
 # C. policy evidence: cost sharing and coverage changes
 "W2612773610":"C","W2929187787":"C","W3161987134":"C","W3026957398":"C","W4407625081":"C","W2762053570":"C",
 "W4376133417":"C","W2159084658":"C","W2953021733":"C",
 # E. economics anchors
 "W1598242848":"E","W2077268598":"E","W2096694350":"E",
}
s = allc[allc.id.isin(SHORT)].copy()
s["theme"] = s.id.map(SHORT)
missing = set(SHORT) - set(s.id)
print("missing ids:", missing)
# fill missing abstracts from Europe PMC by DOI
for i, r in s[s.abstract == ""].iterrows():
    if not r.doi: continue
    doi = r.doi.replace("https://doi.org/", "")
    u = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=" + urllib.parse.quote(f'DOI:"{doi}"') + "&format=json&resultType=core"
    try:
        j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "lit-review-script"}), timeout=60))
        res = j["resultList"]["result"]
        if res and res[0].get("abstractText"):
            s.at[i, "abstract"] = res[0]["abstractText"]
    except Exception as e:
        print("fail", doi, e)
    time.sleep(0.3)
print("still no abstract:", list(s[s.abstract == ""].first_author + " " + s[s.abstract == ""].year.astype(str)))
s.sort_values(["theme", "year"]).to_csv("shortlist.csv", index=False)
print(len(s), s.theme.value_counts().to_dict())
