"""Сборка: series.json + facets_fixed.json -> index.html (для GitHub Pages) и artifact.html (фрагмент для публикации).
Запуск: python -I build.py series.json facets_fixed.json [выходная папка]"""
import json, sys, pathlib

here = pathlib.Path(__file__).parent
src, facets = sys.argv[1], sys.argv[2]
out_dir = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else here

data = json.load(open(src, encoding="utf-8"))
fx = json.load(open(facets, encoding="utf-8"))
about = []
for v in data["volumes"]:
    keep = []
    for s in v["sections"]:
        if s["title"].strip() == "Об авторе":
            about.append({"volume": v["id"], "text_md": s["text_md"]})
            continue
        for w in s["works"]:
            w["facets"] = fx[w["id"]]
            w.pop("facets_auto", None)
        keep.append(s)
    v["sections"] = keep
data["about_author"] = about  # текст убран из томов, на сайте пока не показывается

blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
tpl = (here / "src" / "app.html").read_text(encoding="utf-8")
css = (here / "src" / "style.css").read_text(encoding="utf-8")
frag = tpl.replace("/*STYLE*/", css).replace("/*DATA*/", blob)
(out_dir / "artifact.html").write_text(frag, encoding="utf-8")
page = ('<!doctype html>\n<html lang="ru">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n</head>\n<body>\n'
        + frag + "\n</body>\n</html>\n")
(out_dir / "index.html").write_text(page, encoding="utf-8")
print("ok", len(frag) // 1024, "KB; about_author:", len(about))
