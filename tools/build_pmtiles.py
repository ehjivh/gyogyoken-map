#!/usr/bin/env python3
"""japan.geojsonからPMTiles（MVT）を生成する。

tippecanoeが使える環境ではそちらが望ましい。本スクリプトは
shapely + mapbox-vector-tile + pmtiles による代替実装である。

使い方:
  python3 tools/build_pmtiles.py [--minzoom 4] [--maxzoom 12]
"""
import argparse, gzip, json, math
from pathlib import Path
from shapely.geometry import shape, box, mapping
from shapely.strtree import STRtree
import mapbox_vector_tile
from pmtiles.tile import zxy_to_tileid, TileType, Compression
from pmtiles.writer import Writer

BASE = Path(__file__).resolve().parent.parent / "app" / "data"
PROPS = ["right_type", "prefecture", "license_no", "location", "subtype",
         "fishery", "season", "validity", "area_ha", "remarks",
         "source_url", "data_year"]

def tile_bounds(z, x, y):
    n = 2 ** z
    lon0 = x / n * 360 - 180
    lon1 = (x + 1) / n * 360 - 180
    lat1 = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    lat0 = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + 1) / n))))
    return lon0, lat0, lon1, lat1

def lonlat_to_tile(lon, lat, z):
    n = 2 ** z
    x = int((lon + 180) / 360 * n)
    lat_r = math.radians(max(min(lat, 85.05), -85.05))
    y = int((1 - math.asinh(math.tan(lat_r)) / math.pi) / 2 * n)
    return min(max(x, 0), n - 1), min(max(y, 0), n - 1)

def clean_geometry(geom):
    """退化したリング（4点未満）を除いてからshapely化する。"""
    if geom["type"] == "Polygon":
        polys = [geom["coordinates"]]
    elif geom["type"] == "MultiPolygon":
        polys = geom["coordinates"]
    else:
        return shape(geom)
    cleaned = []
    for poly in polys:
        rings = [r for r in poly if len(r) >= 4]
        if rings:
            cleaned.append(rings)
    if not cleaned:
        return None
    return shape({"type": "MultiPolygon", "coordinates": cleaned})

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minzoom", type=int, default=4)
    ap.add_argument("--maxzoom", type=int, default=12)
    ap.add_argument("--input", default=str(BASE / "japan.geojson"))
    ap.add_argument("--output", default=str(BASE / "gyogyoken.pmtiles"))
    args = ap.parse_args()

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    geoms, props = [], []
    skipped = 0
    for f in data["features"]:
        try:
            g = clean_geometry(f["geometry"])
        except Exception:
            g = None
        if g is None:
            skipped += 1
            continue
        if not g.is_valid:
            g = g.buffer(0)
        if g.is_empty:
            continue
        geoms.append(g)
        props.append({k: f["properties"].get(k) for k in PROPS
                      if f["properties"].get(k) is not None})
    tree = STRtree(geoms)
    print(f"features: {len(geoms)} skipped: {skipped}")

    # 対象タイル列挙（フィーチャのbboxが掛かるものだけ）
    tiles = set()
    for g in geoms:
        minx, miny, maxx, maxy = g.bounds
        for z in range(args.minzoom, args.maxzoom + 1):
            x0, y1 = lonlat_to_tile(minx, miny, z)
            x1, y0 = lonlat_to_tile(maxx, maxy, z)
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    tiles.add((z, x, y))
    print(f"candidate tiles: {len(tiles)}")

    writer = Writer(open(args.output, "wb"))
    written = 0
    for z, x, y in sorted(tiles, key=lambda t: zxy_to_tileid(*t)):
        lon0, lat0, lon1, lat1 = tile_bounds(z, x, y)
        buf = (lon1 - lon0) * 0.05
        clip = box(lon0 - buf, lat0 - buf, lon1 + buf, lat1 + buf)
        tol = (lon1 - lon0) / 4096 * 1.5  # 約1.5ピクセル
        feats = []
        for i in tree.query(clip):
            g = geoms[i]
            if z < args.maxzoom:
                g = g.simplify(tol, preserve_topology=True)
                if g.is_empty:
                    continue
            g = g.intersection(clip)
            if g.is_empty or g.geom_type not in ("Polygon", "MultiPolygon"):
                continue
            feats.append({"geometry": mapping(g), "properties": props[i]})
        if not feats:
            continue
        mvt = mapbox_vector_tile.encode(
            [{"name": "rights", "features": feats}],
            quantize_bounds=(lon0, lat0, lon1, lat1))
        writer.write_tile(zxy_to_tileid(z, x, y), gzip.compress(mvt))
        written += 1
        if written % 2000 == 0:
            print(f"  {written} tiles (z{z})", flush=True)
    bounds = [min(g.bounds[0] for g in geoms), min(g.bounds[1] for g in geoms),
              max(g.bounds[2] for g in geoms), max(g.bounds[3] for g in geoms)]
    writer.finalize({
        "tile_type": TileType.MVT,
        "tile_compression": Compression.GZIP,
        "min_zoom": args.minzoom,
        "max_zoom": args.maxzoom,
        "min_lon_e7": int(bounds[0] * 1e7), "min_lat_e7": int(bounds[1] * 1e7),
        "max_lon_e7": int(bounds[2] * 1e7), "max_lat_e7": int(bounds[3] * 1e7),
        "center_zoom": 5,
        "center_lon_e7": int(137.5 * 1e7), "center_lat_e7": int(37.5 * 1e7),
    }, {
        "name": "gyogyoken-map",
        "description": "日本の漁業権区域（共同・区画・定置）。区域は概略。",
        "attribution": "海洋状況表示システム（海しる）APIから取得した情報をもとに作成",
        "vector_layers": [{"id": "rights", "fields": {k: "String" for k in PROPS}}],
    })
    out = Path(args.output)
    print(f"wrote {out} {written} tiles {out.stat().st_size} bytes")

if __name__ == "__main__":
    main()
