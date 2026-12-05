import json, urllib.request, pandas as pd
INC = ["W2079816402","W2163543234","W2578741190","W2583329548","W2786640388","W2976746867","W2951975515","W3047321073",
       "W3158260224","W4280605119","W4385694332","W4404666900","W7140097136",
       "W2062366392","W2890247510","W3119130356","W4214927287",
       "W2993074502","W2153771220","W2125800701","W1420408076","W2979632678","W2997345989",
       "W2159084658","W2612773610","W2929187787","W2953021733","W3026957398","W3161987134","W4376133417","W4407625081",
       "W2077268598","W1598242848","W2096694350"]
u = "https://api.openalex.org/works?filter=openalex:" + "|".join(INC) + "&per-page=50&select=id,doi,title,publication_year,authorships,primary_location,biblio"
j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "lit-review-script"}), timeout=60))
out = []
for w in j["results"]:
    loc = (w.get("primary_location") or {}).get("source") or {}
    out.append(dict(id=w["id"].rsplit("/",1)[-1], year=w["publication_year"], doi=w.get("doi"), title=w["title"],
                    authors=" | ".join(a["author"]["display_name"] for a in w["authorships"]), venue=loc.get("display_name"),
                    **{k: (w.get("biblio") or {}).get(k) for k in ("volume","issue","first_page","last_page")}))
df = pd.DataFrame(out); df["order"] = df.id.map({k:i for i,k in enumerate(INC)}); df = df.sort_values("order")
df.to_csv("included_biblio.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 70)
print(len(df)); print(df[["year","authors","venue","volume","issue","first_page","last_page"]].to_string())
