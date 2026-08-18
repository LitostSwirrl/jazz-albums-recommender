import json
import re
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
ARTISTS = ROOT / "src/sites/funk/data/artists.json"
OUT = ROOT / "scripts/out/fatback/artist_images.json"

UA = {"User-Agent": "SmackCatsFatback/1.0 (verblasst@icloud.com)"}


def mb_get(path, params):
    for attempt in range(4):
        r = requests.get(
            f"https://musicbrainz.org/ws/2{path}",
            params={**params, "fmt": "json"},
            headers=UA,
            timeout=30,
        )
        if r.status_code == 503:
            time.sleep(3 * (attempt + 1))
            continue
        r.raise_for_status()
        time.sleep(1.1)
        return r.json()
    raise RuntimeError(f"503 retries exhausted for {path}")


def norm(s):
    s = s.lower()
    s = re.sub(r"[‘’]", "'", s)
    s = re.sub(r"[&]", "and", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return s.strip()


def match_artist(name):
    j = mb_get("/artist", {"query": name, "limit": 8})
    cands = j.get("artists", [])
    for c in cands:
        names = [c["name"]] + [a.get("name", "") for a in c.get("aliases", [])]
        if any(norm(n) == norm(name) for n in names):
            return c
    return cands[0] if cands and cands[0].get("score", 0) >= 95 else None


def wikidata_id(mbid):
    j = mb_get(f"/artist/{mbid}", {"inc": "url-rels"})
    for rel in j.get("relations", []):
        url = rel.get("url", {}).get("resource", "")
        m = re.search(r"wikidata\.org/wiki/(Q\d+)", url)
        if m:
            return m.group(1)
    return None


def wd_entity(qid):
    r = requests.get(
        f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json",
        headers=UA,
        timeout=30,
    )
    r.raise_for_status()
    time.sleep(0.3)
    return r.json()["entities"][qid]


def p18_url(entity):
    claims = entity.get("claims", {})
    if "P18" not in claims:
        return None
    fname = claims["P18"][0]["mainsnak"].get("datavalue", {}).get("value")
    if not fname:
        return None
    url = f"https://commons.wikimedia.org/wiki/Special:FilePath/{requests.utils.quote(fname)}?width=800"
    r = requests.get(url, headers=UA, timeout=60, allow_redirects=True, stream=True)
    final = r.url if r.status_code == 200 else None
    r.close()
    time.sleep(0.3)
    return final


def wiki_summary_image(entity):
    title = entity.get("sitelinks", {}).get("enwiki", {}).get("title")
    if not title:
        return None
    r = requests.get(
        f"https://en.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(title)}",
        headers=UA,
        timeout=30,
    )
    time.sleep(0.3)
    if r.status_code != 200:
        return None
    j = r.json()
    img = j.get("originalimage", {}).get("source") or j.get("thumbnail", {}).get(
        "source"
    )
    return img


def main():
    artists = json.loads(ARTISTS.read_text())
    results = {}
    misses = []
    for i, a in enumerate(artists):
        name = a["name"]
        try:
            cand = match_artist(name)
            if not cand:
                misses.append({"id": a["id"], "name": name, "reason": "no MB match"})
                print(f"[{i + 1}/{len(artists)}] {a['id']}: NO MB MATCH", flush=True)
                continue
            qid = wikidata_id(cand["id"])
            if not qid:
                misses.append(
                    {
                        "id": a["id"],
                        "name": name,
                        "reason": "no wikidata",
                        "mb": cand["id"],
                        "mbName": cand["name"],
                    }
                )
                print(
                    f"[{i + 1}/{len(artists)}] {a['id']}: no wikidata ({cand['name']})",
                    flush=True,
                )
                continue
            entity = wd_entity(qid)
            url = p18_url(entity)
            source = "wikidata-p18"
            if not url:
                url = wiki_summary_image(entity)
                source = "wikipedia-summary"
            if not url:
                misses.append(
                    {
                        "id": a["id"],
                        "name": name,
                        "reason": "no image",
                        "mb": cand["id"],
                        "mbName": cand["name"],
                        "qid": qid,
                    }
                )
                print(
                    f"[{i + 1}/{len(artists)}] {a['id']}: no image (Q={qid})",
                    flush=True,
                )
                continue
            results[a["id"]] = {
                "url": url,
                "source": source,
                "qid": qid,
                "mbName": cand["name"],
                "mbDisambig": cand.get("disambiguation", ""),
                "mbType": cand.get("type", ""),
                "mbBegin": cand.get("life-span", {}).get("begin", ""),
            }
            print(
                f"[{i + 1}/{len(artists)}] {a['id']}: {source} ({cand['name']} | {cand.get('disambiguation', '')})",
                flush=True,
            )
        except Exception as e:  # noqa: BLE001
            misses.append({"id": a["id"], "name": name, "reason": f"error: {e}"})
            print(f"[{i + 1}/{len(artists)}] {a['id']}: ERROR {e}", flush=True)
    OUT.write_text(
        json.dumps({"images": results, "misses": misses}, indent=1, ensure_ascii=False)
    )
    print(f"done: {len(results)} resolved, {len(misses)} missing")


if __name__ == "__main__":
    main()
