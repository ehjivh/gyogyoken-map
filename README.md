# 和歌山県 漁業権マップ（試作）

MapLibre GL JS 4.7.1による試作。仕様は `SPEC.md`。

## 構成

- `app/wakayama-fishery-map.html` — データ埋め込み済み単一ファイル版。そのままブラウザで開ける（背景タイルとMapLibre CDNのためネット接続が必要）
- `app/index.html` + `app/data/wakayama.geojson` — 分離版。`app/` を静的サーバーで配信して使う
- `tools/fetch_wakayama.py` — 海しるAPIから再取得してGeoJSONを更新する

## データ

- 出典: 海洋状況表示システム（海しる）API、2026-12-10取得、データ年度2024
- 和歌山県分263件（共同129・区画124・定置10）。共同は免許番号の重複が1件ある（同一番号の複数図形）
- 存続期間: 共同は2023/09/01–2033/08/31、区画・定置は2023/09/01–2028/08/31
- 区域は概略。2026年3月31日免許予定の新規追加分（和区第619–622号等）は含まれていない
- 取得には開発者ポータルで公式公開されている試用サブスクリプションキーを使用した。定常利用では個別キーの発行を受けること。キーはコードに保存していない

## 再取得

```sh
MSIL_SUBSCRIPTION_KEY=<キー> python3 tools/fetch_wakayama.py
```

## 未検証

- 実ブラウザでのタイル描画・現在地取得（JS構文とデータ整合は確認済み）
- 水産庁の和歌山県漁業権情報一覧との件数突合
- 漁業権者名は海しるAPIの属性に含まれていないため未収録

## 全国版（2026-12-10追加）

- `app/japan.html` — 全国版。初期表示は概観データ（強簡略化、表示専用）、都道府県を選ぶと `app/data/pref/<都道府県コード>.geojson` の詳細を読み込む
- 全国14,136件（共同4,712・区画7,735・定置1,689）、沿岸39都道府県＋農林水産大臣免許（有明海）12件
- データ年度は大半が2024、一部2025・2026年の更新分を含む
- `tools/fetch_national.py` で全件再取得（`app/data/japan.geojson`、約22MB）、`tools/split_data.py` で都道府県別＋概観へ分割する
- 概観データは約10MB（gzip約1.6MB）。本番ではPMTiles化が望ましい

## PMTiles版（2026-12-11追加）

- `app/pmtiles.html` — 地図表示をPMTiles（`app/data/gyogyoken.pmtiles`、z4–12、6,194タイル、約13MB）で行う版。検索は従来どおり都道府県別GeoJSONを使う
- 生成はtippecanoe（`tippecanoe -o app/data/gyogyoken.pmtiles -l rights -Z4 -z12 --drop-densest-as-needed --extend-zooms-if-still-dropping -x bbox --force app/data/japan.geojson`）。`tools/build_pmtiles.py`はtippecanoeがない環境向けの代替実装
- 収録は14,135件。和歌山県 和共第22号は元図形が退化（面積0）しておりタイルに含まれない
- PMTilesはバイナリのためGitHub MCP経由ではpushできない。リポジトリへはReleaseアセットとして置くか、通常のgitで追加すること
- 配信サーバーはHTTP Rangeリクエスト対応が必要（GitHub Pages・Cloudflare Pages等は対応）

## ライセンス・出典

- コードとドキュメント: MIT License（`LICENSE`）
- データ（`app/data/`）: 海洋状況表示システム（海しる、情報提供元: 水産庁）の公共データ（PDL1.0、CC BY 4.0互換）を加工して作成。出典・加工明記・商用利用の注意は `NOTICE.md` を参照
- 背景地図: 国土地理院 地理院タイル（淡色地図、PDL1.0）
