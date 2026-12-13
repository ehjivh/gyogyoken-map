# gyogyoken-map（漁業権マップ）

全国の海面漁業権（共同・区画・定置）の区域を地図で調べるための試作である。
地図ライブラリは MapLibre GL JS、背景は国土地理院の淡色地図を使う。
仕様と設計判断は `SPEC.md`、出典とライセンスは `NOTICE.md` を参照。

区域は概略であり、区域の内外だけで遊漁・採捕の可否は決まらない。
本マップは「釣れる／釣れない」「釣り禁止区域」といった法的結論を断定しない。
詳細・最新情報は所管都道府県の担当部署へ確認すること。

## できること

- 全国14,136件（共同4,712・区画7,735・定置1,689、沿岸39都道府県＋
  農林水産大臣免許・有明海12件）を種類別に色分け表示し、表示を切り替える
- 地点クリック／タップで、その地点に重なる漁業権を全件列挙する
- 都道府県、免許番号、漁場の位置、漁業の種類などで検索する
- 免許番号・位置・漁業の種類・漁業時期・存続期間・面積・出典リンクを表示する
- 対象生物を分類別に列挙し、全国一律禁止・漁業権の対象・漁期外を区別して表示する
- 背景地図を切り替える（地理院 淡色・標準・ベクター・航空写真、
  OpenStreetMap ベクター／ラスター）

## 画面

`app/` を静的サーバーで配信して開く（例: `python3 -m http.server -d app`）。

| ファイル | 内容 |
|---|---|
| `app/pmtiles.html` | 全国版（PMTiles）。表示はベクタータイル、検索は都道府県別GeoJSON |
| `app/japan.html` | 全国版（GeoJSON）。初期表示は概観データ、都道府県選択で詳細を読み込む |
| `app/index.html` | 和歌山県版（263件）。最初の試作 |

PMTiles本体（`app/data/gyogyoken.pmtiles`、約13MB、z4–12）はリポジトリに収録済みである。
配信サーバーはHTTP Rangeリクエスト対応が必要（GitHub Pages・Cloudflare Pages等は対応）。
GitHub Pagesではリポジトリ直下の`index.html`からPMTiles版へ転送する。
PMTiles収録は14,135件で、和歌山県 和共第22号は元図形が退化（面積0）のため含まれない。

## データ

- 出典: 海洋状況表示システム（海しる）API（情報提供元: 水産庁）、2026-12-10取得
- データ年度は大半が2024、一部に2025・2026年の更新分を含む（計59件）
- 存続期間は原則、共同が2023/09/01–2033/08/31、区画・定置が2023/09/01–2028/08/31
- 区域は概略。免許後の新規追加分（例: 和歌山県 和区第619–622号）は含まれていない
- 漁業権者名は海しるAPIの属性に含まれていないため未収録
  （水産庁の一覧PDFには記載があり、補完は今後の課題）
- 内水面（河川・湖沼）の漁業権は未収録

### 照合

水産庁公開の免許一覧PDF151件と免許番号単位で照合済みである（`verify/REPORT.md`）。
116件・9,637件分が完全一致し、9件・1,366件分はHTTP 403で未照合、
不一致は欠落50件・余分47件で、大半はPDF更新時期の差と出典URLの対応ずれ
（北海道定置）で説明できる。実データの欠落と断定できるものはなかった。

## 再取得・再生成

取得には海しるAPIのサブスクリプションキーが必要である。
試用キーは開発者ポータルで公式公開されているが、予告なく停止・変更され得るため、
定常利用では個別キーの発行を受けること。キーはコードに保存していない。

```sh
# 全国全件を取得（app/data/japan.geojson、約22MB。リポジトリ未収録）
MSIL_SUBSCRIPTION_KEY=<キー> python3 tools/fetch_national.py
# 都道府県別＋概観データへ分割
python3 tools/split_data.py
# PMTilesを生成（tippecanoe）
tippecanoe -o app/data/gyogyoken.pmtiles -l rights -Z4 -z12 \
  --drop-densest-as-needed --extend-zooms-if-still-dropping \
  -x bbox --force app/data/japan.geojson
# 免許一覧との照合
python3 tools/verify_counts.py
```

`tools/fetch_wakayama.py` は和歌山県分のみの取得用、
`tools/build_pmtiles.py` はtippecanoeがない環境向けの代替実装である。

## 構成

```
app/            画面（HTML）とデータ（GeoJSON / PMTiles）
tools/          取得・分割・タイル生成・照合スクリプト
verify/         免許一覧との照合レポート（REPORT.md / report.json）
SPEC.md         仕様案と設計判断
NOTICE.md       出典・ライセンス表示
LICENSE         MIT License（コード用）
```

## ライセンス・出典

- コードとドキュメント: MIT License（`LICENSE`）
- データ（`app/data/`）: 海洋状況表示システム（海しる、情報提供元: 水産庁）の
  公共データ（PDL1.0、CC BY 4.0互換）を加工して作成。
  出典・加工明記・商用利用の注意は `NOTICE.md` を参照
- 背景地図: 国土地理院 地理院タイル／地理院地図Vector（PDL1.0）、
  OpenStreetMap（ODbL、ベクターはOpenFreeMap経由）
- 使用ライブラリ: MapLibre GL JS、pmtiles（いずれもBSD-3-Clause、CDN読み込み）

このサービスは、海しるAPIを利用して取得した情報をもとに作成しているが、
サービスの内容は海上保安庁によって保証されたものではない。

## 未検証・今後の課題

- 現在地取得の実機確認（公開版の描画・背景切替・地点判定は実機確認済み）
- 海しるAPI個別キーの取得、海しるAPI v3への移行
- 照合で未取得だった一覧PDF9件の再取得、北海道定置の出典対応修正
- 漁業権者名の補完、内水面の収録

---

# gyogyoken-map (Fishery Rights Map) — English

A prototype map for exploring Japan's sea-area fishery rights
(common, demarcated, and fixed-gear rights). Built with MapLibre GL JS.
See `SPEC.md` for the specification and design decisions (Japanese) and
`NOTICE.md` for data provenance and licensing.

The polygons are approximate. Whether recreational fishing or collection
is allowed at a given spot cannot be determined from these boundaries
alone, and this map deliberately makes no such legal claim
(no "you can / cannot fish here"). For authoritative, up-to-date
information, contact the responsible prefectural authority.

## Features

- 14,136 rights nationwide (4,712 common, 7,735 demarcated, 1,689
  fixed-gear; 39 coastal prefectures plus 12 licenses issued by the
  Minister of Agriculture, Forestry and Fisheries for the Ariake Sea),
  colour-coded by type with per-type toggles
- Click/tap a point to list every fishery right covering that point
- Search by prefecture, license number, fishing-ground location, and
  fishery type
- Detail cards: license number, location, fishery type, season,
  validity period, area, and a link to the source record
- Target species listed by category, distinguishing species banned
  nationwide, species covered by the right, and species out of season
- Switchable basemaps: GSI pale / standard / vector / aerial photo,
  and OpenStreetMap vector / raster

## Pages

Serve `app/` with any static file server
(e.g. `python3 -m http.server -d app`).

| File | Description |
|---|---|
| `app/pmtiles.html` | Nationwide (PMTiles vector tiles; search uses per-prefecture GeoJSON) |
| `app/japan.html` | Nationwide (GeoJSON; overview first, detail per prefecture) |
| `app/index.html` | Wakayama Prefecture only (263 rights); the first prototype |

The PMTiles archive (`app/data/gyogyoken.pmtiles`, ~13 MB, zooms 4–12)
is included in the repository. The hosting server must support HTTP
Range requests (GitHub Pages and Cloudflare Pages do). On GitHub Pages,
the root `index.html` redirects to the PMTiles page.
The archive holds 14,135 rights; Wakayama license Wa-kyo No. 22 is
excluded because its source geometry is degenerate (zero area).

## Data

- Source: Marine Situation Indication System (Umishiru / 海しる) API,
  data provided by the Fisheries Agency of Japan; fetched 2026-12-10
- Mostly data year 2024, with 59 records updated in 2025–2026
- Validity is generally 2023-09-01 to 2033-08-31 for common rights and
  2023-09-01 to 2028-08-31 for demarcated and fixed-gear rights
- Areas are approximate; rights licensed after the data snapshot
  (e.g. Wakayama Wa-ku Nos. 619–622) are not included
- Right-holder names are not in the API attributes and are not shown
  (they appear in the Fisheries Agency license-list PDFs; adding them
  is future work)
- Inland-water (river/lake) fishery rights are not included

### Cross-check

License numbers were reconciled against 151 license-list PDFs published
by the Fisheries Agency (`verify/REPORT.md`, Japanese). 116 PDFs covering
9,637 records matched exactly; 9 PDFs (1,366 records) could not be
fetched (HTTP 403). The remaining differences (50 missing / 47 extra)
are mostly explained by PDF update timing and a source-URL mismatch for
Hokkaido fixed-gear rights; no confirmed data omission was found.

## Re-fetching and regenerating

Fetching requires an Umishiru API subscription key. A trial key is
officially published on the developer portal but may be stopped or
changed without notice; obtain an individual key for regular use.
No key is stored in this repository.

```sh
# Fetch all records nationwide (app/data/japan.geojson, ~22 MB, not in repo)
MSIL_SUBSCRIPTION_KEY=<key> python3 tools/fetch_national.py
# Split into per-prefecture and overview files
python3 tools/split_data.py
# Build PMTiles (tippecanoe)
tippecanoe -o app/data/gyogyoken.pmtiles -l rights -Z4 -z12 \
  --drop-densest-as-needed --extend-zooms-if-still-dropping \
  -x bbox --force app/data/japan.geojson
# Reconcile against the license lists
python3 tools/verify_counts.py
```

`tools/fetch_wakayama.py` fetches Wakayama Prefecture only;
`tools/build_pmtiles.py` is a fallback PMTiles builder for environments
without tippecanoe.

## Layout

```
app/            Pages (HTML) and data (GeoJSON / PMTiles)
tools/          Fetch, split, tile-building, and reconciliation scripts
verify/         License-list reconciliation report (REPORT.md / report.json)
SPEC.md         Specification and design decisions (Japanese)
NOTICE.md       Attribution and licensing notes
LICENSE         MIT License (code)
```

## License and attribution

- Code and documentation: MIT License (`LICENSE`)
- Data (`app/data/`): processed from public data of the Marine Situation
  Indication System (Umishiru; provider: Fisheries Agency of Japan)
  under the Japanese Public Data License 1.0 (PDL1.0, CC BY 4.0
  compatible). See `NOTICE.md` for attribution, processing notes, and
  the caution on commercial use
- Basemaps: Geospatial Information Authority of Japan (GSI) tiles and
  GSI Maps Vector (PDL1.0); OpenStreetMap (ODbL; vector via OpenFreeMap)
- Libraries: MapLibre GL JS and pmtiles (both BSD-3-Clause, loaded
  from CDN)

This service is built from information obtained through the Umishiru
API, but its content is not guaranteed by the Japan Coast Guard.

## Unverified / future work

- Geolocation in a real browser (the published site's rendering,
  basemap switching, and point lookup are verified on a real device)
- Obtaining an individual Umishiru API key; migrating to API v3
- Re-fetching the 9 license-list PDFs that returned HTTP 403; fixing the
  Hokkaido fixed-gear source correspondence
- Adding right-holder names; covering inland waters
