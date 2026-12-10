#!/usr/bin/env python3
"""japan.geojsonを都道府県別ファイルと全国概観用（強簡略化）に分割する。"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import fetch_national as fn

BASE = Path(__file__).resolve().parent.parent / "app" / "data"
PREF_CODE = {name: f"{i+1:02d}" for i, name in enumerate(fn.PREFS)}
PREF_CODE["農林水産大臣（有明海）"] = "00"

def main():
    d = json.loads((BASE / "japan.geojson").read_text(encoding="utf-8"))
    by_pref = {}
    for f in d["features"]:
        by_pref.setdefault(f["properties"]["prefecture"], []).append(f)
    outdir = BASE / "pref"
    outdir.mkdir(exist_ok=True)
    index = []
    for pref, feats in sorted(by_pref.items(), key=lambda kv: PREF_CODE.get(kv[0], "99")):
        code = PREF_CODE.get(pref, "99")
        path = outdir / f"{code}.geojson"
        path.write_text(json.dumps({"type": "FeatureCollection", "features": feats},
                        ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        index.append({"prefecture": pref, "code": code, "count": len(feats),
                      "bytes": path.stat().st_size})
        print(pref, len(feats), path.stat().st_size)
    (BASE / "index.json").write_text(json.dumps(
        {"metadata": d["metadata"], "prefectures": index}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    # 全国概観: 強簡略化＋属性削減（表示専用、地点判定には使わない）
    fn.TOL = 0.004
    overview = []
    for f in d["features"]:
        p = f["properties"]
        overview.append({"type": "Feature", "geometry": fn.simplify(f["geometry"]),
            "properties": {k: p[k] for k in
                ("right_type", "prefecture", "license_no", "area_ha", "bbox")}})
    # GitHub MCP pushの本文上限に合わせ、概観は4分割する
    parts, cur, cur_size = [], [], 0
    groups = []
    for f in overview:
        s = len(json.dumps(f, ensure_ascii=False))
        if cur and cur_size + s > 3_000_000:
            groups.append(cur); cur, cur_size = [], 0
        cur.append(f); cur_size += s
    if cur: groups.append(cur)
    for i, group in enumerate(groups, 1):
        path = BASE / f"japan-overview-{i}.geojson"
        path.write_text(json.dumps({"type": "FeatureCollection", "features": group},
            ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        parts.append(path.name)
        print("overview", path.name, len(group), path.stat().st_size)
    idx = json.loads((BASE / "index.json").read_text(encoding="utf-8"))
    idx["overview_parts"] = parts
    (BASE / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=1),
                                     encoding="utf-8")

if __name__ == "__main__":
    main()
