#!/usr/bin/env python3
"""海しる取得データの免許番号を、水産庁公開の都道府県別一覧PDFと照合する。

- 各レコードの source_url（水産庁PDF）を全件ダウンロードし、pdftotextで抽出
- データ側の免許番号がPDF本文に現れるか（欠落検出）
- PDF側の免許番号候補のうちデータに無いもの（追加・未収録検出）
結果は verify/report.json と verify/REPORT.md に書く。
"""
import json, re, subprocess, sys, unicodedata, urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "verify" / "pdfs"
CORE_RE = re.compile(r"(共同|区画|定置|共|区|定)(魚|の|か\(垂\)|わ|母\(垂\)|も|ひ\(垂\)|ひじ|あ\(垂\)|あ\(地\)|く|と\(地\))?第0*(\d[\d,]*)号")
CANON = {"共同": "共", "区画": "区", "定置": "定"}
def canon(m):
    sub = m.group(2) or ""
    if sub == "も": sub = "母(垂)"  # 鹿児島: データ側「区も」= PDF「区母(垂)」
    return f"{CANON.get(m.group(1), m.group(1))}{sub}第{int(m.group(3).replace(",", ""))}号"

def normalize(text):
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"\s+", "", text)

def download(url):
    name = url.rsplit("/", 1)[-1]
    if not name.endswith(".pdf"):
        name += ".pdf"
    path = PDF_DIR / name
    if not path.exists() or path.stat().st_size == 0:
        req = urllib.request.Request(url, headers={"User-Agent": "gyogyoken-map-verify"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                path.write_bytes(r.read())
        except Exception as e:
            # 例: .../gyogyouken_jouhou3-400pdf のようなドット欠落URLを補正
            fixed = re.sub(r"(\d)pdf$", r"\1.pdf", url)
            if fixed != url:
                return download(fixed)
            print(f"DOWNLOAD FAIL {url}: {e}", file=sys.stderr)
            return None
    return path

def pdf_text(path):
    out = subprocess.run(["pdftotext", "-raw", str(path), "-"],
                         capture_output=True, text=True)
    return out.stdout

def main():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads((ROOT / "app/data/japan.geojson").read_text(encoding="utf-8"))
    by_url = defaultdict(list)
    no_source = []
    for f in data["features"]:
        p = f["properties"]
        if p["source_url"]:
            by_url[p["source_url"]].append(p)
        else:
            no_source.append(p)
    print(f"records {len(data['features'])} urls {len(by_url)} no_source {len(no_source)}")

    report = {"urls": {}, "no_source": [
        {k: p[k] for k in ("prefecture", "right_type", "license_no", "data_year")}
        for p in no_source]}
    for url, props in sorted(by_url.items()):
        path = download(url)
        entry = {"prefectures": sorted({p["prefecture"] for p in props}),
                 "types": sorted({p["right_type"] for p in props}),
                 "data_records": len(props),
                 "data_licenses": len({p["license_no"] for p in props})}
        if path is None:
            entry["error"] = "download failed"
            report["urls"][url] = entry
            continue
        text = normalize(pdf_text(path))
        entry["pdf_chars"] = len(text)
        data_lics = {normalize(p["license_no"]) for p in props}
        # 全文一致での欠落（表記揺れ・改行分割の影響を受ける）
        entry["missing_full"] = sorted(l for l in data_lics if l not in text)
        # 核（共/区/定＋番号）での照合。接頭辞の表記差を吸収する
        def core(lic):
            m = CORE_RE.search(lic)
            return canon(m) if m else lic
        data_cores = {core(l) for l in data_lics}
        # 基点番号（基点共第◯号等）は免許番号ではない
        text_nobase = re.sub(r"基点(?:共同|区画|定置|共|区|定)(?:魚|の|か\(垂\)|わ|母\(垂\)|も|ひ\(垂\)|ひじ|あ\(垂\)|あ\(地\)|く|と\(地\))?第0*\d[\d,]*号", "", text)
        pdf_cores = {canon(m) for m in CORE_RE.finditer(text_nobase)}
        entry["data_cores"] = len(data_cores)
        entry["pdf_cores"] = len(pdf_cores)
        entry["missing_in_pdf"] = sorted(data_cores - pdf_cores)
        entry["extra_in_pdf"] = sorted(pdf_cores - data_cores)
        report["urls"][url] = entry
        print(url.rsplit("/", 1)[-1], entry["prefectures"], entry["types"],
              "data", entry["data_records"], "/", entry["data_licenses"],
              "pdf_cores", entry.get("pdf_cores"),
              "missing", len(entry["missing_in_pdf"]),
              "extra", len(entry["extra_in_pdf"]), flush=True)

    (ROOT / "verify/report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    total_missing = sum(len(e.get("missing_in_pdf", [])) for e in report["urls"].values())
    total_extra = sum(len(e.get("extra_in_pdf", [])) for e in report["urls"].values())
    print(f"TOTAL missing_in_pdf={total_missing} extra_in_pdf={total_extra} "
          f"no_source={len(no_source)}")

if __name__ == "__main__":
    main()
