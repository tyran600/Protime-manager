"""Extrait du fichier national FINESS (data.gouv.fr) les hôpitaux, cliniques,
EHPAD et résidences autonomie situés à moins de RAYON_KM de Tours."""
import csv, io, json, math, re, sys, urllib.request

RAYON_KM = 30
TOURS = (47.3941, 0.6848)  # centre de Tours (lat, lon)

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "ProTimeManager"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()

ds = json.loads(get("https://www.data.gouv.fr/api/1/datasets/finess-extraction-du-fichier-des-etablissements/"))
res = ds["resources"]
for r in res:
    print("ressource :", r.get("title"), "|", r.get("url"))
cand = [r for r in res if "geoloc" in (r.get("title", "") + r.get("url", "")).lower().replace("é", "e")
        and r.get("url", "").lower().endswith(".csv")]
if not cand:
    cand = [r for r in res if r.get("url", "").lower().endswith(".csv")]
url = cand[0]["url"]
print("fichier utilisé :", url)
raw = get(url)
txt = raw.decode("utf-8", errors="ignore") if raw[:3] == b"\xef\xbb\xbf" or b"\xc3" in raw[:200000] else raw.decode("latin-1")

etabs, geo = {}, {}
for row in csv.reader(io.StringIO(txt), delimiter=";"):
    if not row:
        continue
    if row[0] == "structureet" and len(row) > 20:
        etabs[row[1]] = row
    elif row[0] == "geolocalisation" and len(row) > 3:
        try:
            geo[row[1]] = (float(row[2]), float(row[3]))
        except ValueError:
            pass
print(len(etabs), "établissements,", len(geo), "positions")

# Lambert 93 -> WGS84 (formules IGN)
def l93_to_wgs84(x, y):
    n = 0.7256077650532670; C = 11754255.4261; xs = 700000.0; ys = 12655612.0499
    e = 0.0818191910428158; lon0 = math.radians(3)
    R = math.hypot(x - xs, y - ys); g = math.atan((x - xs) / (ys - y))
    lon = lon0 + g / n
    L = -1 / n * math.log(abs(R / C))
    lat = 2 * math.atan(math.exp(L)) - math.pi / 2
    for _ in range(10):
        lat = 2 * math.atan(((1 + e * math.sin(lat)) / (1 - e * math.sin(lat))) ** (e / 2) * math.exp(L)) - math.pi / 2
    return math.degrees(lat), math.degrees(lon)

def dist_km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))

VOIES = {"R": "rue", "AV": "avenue", "BD": "boulevard", "PL": "place", "CHE": "chemin", "RTE": "route", "ALL": "allée",
         "IMP": "impasse", "QUA": "quai", "SQ": "square", "CRS": "cours", "LD": "lieu-dit", "PROM": "promenade",
         "RPT": "rond-point", "VC": "voie communale", "CHEM": "chemin", "FG": "faubourg", "PASS": "passage", "SEN": "sentier",
         "ZA": "ZA", "ZI": "ZI", "ZAC": "ZAC", "HAM": "hameau", "MAIL": "mail", "CITE": "cité", "RES": "résidence", "PARC": "parc"}

def categorie(r):
    cat, lib, nom = r[18], (r[19] or "").upper(), (r[4] or r[3] or "").upper()
    if cat == "500":
        return "ehpad"
    if cat == "202":
        return "residence"
    if cat in ("101", "106", "355", "292", "114", "362") or "HOSPITALIER" in lib or "CHU" in nom.split():
        return "hopital"
    if cat in ("128", "129", "365", "109", "122", "161", "131", "156") or "CLINIQUE" in nom or "SOINS" in lib and "PRIV" in lib:
        return "clinique"
    return None

def propre(t):
    t = re.sub(r"\s+", " ", t or "").strip()
    return t

out = []
for nof, r in etabs.items():
    if r[13] not in ("37", "41", "49", "72", "86", "36"):
        continue
    c = categorie(r)
    if not c or nof not in geo:
        continue
    lat, lon = l93_to_wgs84(*geo[nof])
    d = dist_km(TOURS, (lat, lon))
    if d > RAYON_KM:
        continue
    voie = " ".join(x for x in [propre(r[7]), VOIES.get(propre(r[8]).upper(), propre(r[8]).lower()), propre(r[9]).title()] if x)
    lieu = propre(r[11]).title()
    ach = re.sub(r"\s*CEDEX.*$", "", propre(r[15]), flags=re.I)
    m = re.match(r"(\d{5})\s+(.*)", ach)
    ville = (m.group(1) + " " + m.group(2).title()) if m else ach.title()
    adresse = ", ".join(x for x in [voie, lieu, ville] if x)
    nom = propre(r[4] or r[3])
    out.append({"finess": nof, "cat": c, "nom": nom, "adresse": adresse, "tel": propre(r[16]),
                "lat": round(lat, 6), "lon": round(lon, 6), "km": round(d, 1)})

out.sort(key=lambda x: (x["cat"], x["km"]))
json.dump(out, open("lieux_tours.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
from collections import Counter
print("lieux retenus :", len(out), Counter(x["cat"] for x in out))
for x in out[:15]:
    print(x)
