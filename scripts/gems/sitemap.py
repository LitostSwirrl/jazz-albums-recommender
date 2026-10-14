"""Fatback gems: regenerate the funk sitemap from the pages the site serves.

Consumes src/sites/funk/data/albums.json and paths.json.
Produces src/sites/funk/public/sitemap.xml.
Run: python3 -m scripts.gems.sitemap
"""

from scripts.recs import common

SITE = "https://fatback-funk.web.app"
PACK = common.ROOT / "src" / "sites" / "funk"


def entry(path: str, changefreq: str, priority: str) -> str:
    return (
        "  <url>\n"
        f"    <loc>{SITE}/{path}</loc>\n"
        f"    <changefreq>{changefreq}</changefreq>\n"
        f"    <priority>{priority}</priority>\n"
        "  </url>"
    )


def main() -> None:
    albums = common.load_json(PACK / "data" / "albums.json")
    paths = common.load_json(PACK / "data" / "paths.json")["paths"]
    urls = [
        entry("", "weekly", "1.0"),
        entry("#/albums", "weekly", "0.9"),
        entry("#/paths", "monthly", "0.8"),
        *(entry(f"#/path/{p['id']}", "monthly", "0.7") for p in paths),
        *(
            entry(f"#/album/{a['id']}", "monthly", "0.6")
            for a in albums
            if a["tier"] == "pick"
        ),
        *(
            entry(f"#/album/{a['id']}", "monthly", "0.4")
            for a in albums
            if a["tier"] == "anchor"
        ),
    ]
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    (PACK / "public" / "sitemap.xml").write_text(xml)
    print(f"{len(urls)} urls")


if __name__ == "__main__":
    main()
