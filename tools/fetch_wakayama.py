#!/usr/bin/env python3
"""海しるAPI v2から和歌山県の漁業権（共同・区画・定置）を取得しGeoJSON化する。

使い方:
  MSIL_SUBSCRIPTION_KEY=<キー> python3 tools/fetch_wakayama.py
試用キーは開発者ポータルの利用方法ページで公式に公開されている。
定常利用では個別キーの発行を受けること。
"""
import json, os, re, sys, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ENDPOINTS = {
    "共同": "common-fishery-right2024",
    "区画": "demarcated-fishery-right2024",
    "定置": "fixed-gear-fishery-right2024",
}
BBOX = "134.55,33.35,136.05,34.45"  # 和歌山県沿岸を含む範囲（近隣県分は後段で除外）
OUT = Path(__file__).resolve().parent.parent / "app" / "data" / "wakayama.geojson"

def fetch_all(name, key):
    feats, offset = [], 0
    while True:
        q = urllib.parse.urlencode({
            "f": "geojson", "where": "1=1", "geometry": BBOX,
            "geometryType": "esriGeometryEnvelope", "inSR": 4326, "outSR": 4326,
            "resultRecordCount": 1000, "resultOffset": offset,
        })
        req = urllib.request.Request(
            f"https://api.msil.go.jp/{name}/v2/MapServer/3/query?{q}",
            headers={"Ocp-Apim-Subscription-Key": key})
        with urllib.request.urlopen(req, timeout=60) as r:
            page = json.load(r)["features"]
        feats += page
        if len(page) < 1000:
            return feats
        offset += 1000

def normalize(kind, f):
    p = f["properties"]
    src = p.get("出典_情報提供者") or ""
    m = re.search(r'href="([^"]+)"', src)
    if kind == "共同":
        parts = []
        for i, label in enumerate(["第一種", "第二種", "第三種", "第四種"], 1):
            v = p.get(f"{label}共同漁業権")
            if v:
                season = p.get(f"漁期{i}")
                parts.append(f"{label}: {v}" + (f"（{season}）" if season else ""))
        fishery = " / ".join(parts)
        subtype = "共同漁業"
        season = None
    else:
        fishery = p.get("営む漁業種類")
        subtype = p.get("漁業権の種類")
        season = p.get("操業_養殖_時期")
    return {
        "type": "Feature",
        "geometry": f["geometry"],
        "properties": {
            "right_type": kind,
            "license_no": p.get("免許番号"),
            "location": p.get("所在地"),
            "subtype": subtype,
            "fishery": fishery,
            "season": season,
            "validity": p.get("免許有効期間"),
            "area_ha": p.get("面積_ha"),
            "perimeter_m": p.get("外周_m"),
            "remarks": p.get("備考"),
            "source_url": m.group(1) if m else None,
            "data_year": p.get("データ年度"),
            "note": p.get("注意記事"),
        },
    }

def main():
    key = os.environ.get("MSIL_SUBSCRIPTION_KEY")
    if not key:
        sys.exit("MSIL_SUBSCRIPTION_KEY を設定すること")
    out = []
    for kind, name in ENDPOINTS.items():
        raw = fetch_all(name, key)
        kept = [normalize(kind, f) for f in raw
                if "和歌山県" in (f["properties"].get("出典_情報提供者") or "")]
        print(kind, "bbox内", len(raw), "和歌山県", len(kept))
        out += kept
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "type": "FeatureCollection",
        "metadata": {
            "source": "海洋状況表示システム（海しる）API",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "geometry_accuracy": "概略",
        },
        "features": out,
    }, ensure_ascii=False), encoding="utf-8")
    print("wrote", OUT, len(out), "features")

if __name__ == "__main__":
    main()
