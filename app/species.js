// 対象生物カード表示
// 漁業の種類テキストから対象生物を抽出し、分類別カードで表示する。
// 「取れる」とは断定しない。表示するのは「この漁業権の対象として
// 記載があるもの（＝権利者以外は採捕できない）」と、漁業法上の
// 特定水産動植物（あわび・なまこ・シラスウナギ）の全国一律禁止である。
const SPECIES_CATEGORIES = [
  ["貝", ["あわび","とこぶし","さざえ","かき","ばい","いそも","にまいがい","まがきがい","あさり","はまぐり","ほたて","ほっき","つぶ","あかがい","たいらぎ","みるがい","しじみ","えむし","うばがい","ほらがい","にし","あわびがい"]],
  ["ウニ・ナマコ", ["うに","なまこ"]],
  ["タコ・イカ", ["たこ","いか"]],
  ["エビ・カニ", ["いせえび","えび","かに","がざみ","しゃこ"]],
  ["海藻", ["わかめ","ひろめ","め","ひじき","もずく","てんぐさ","のり","ふのり","こんぶ","あかもく","あおさ","おごのり","いぎす","ふくろふのり","まくさ","ところてんぐさ"]],
  ["魚", ["いわし","あじ","さば","たい","ぶり","はまち","かんぱち","ひらめ","かれい","すずき","ぼら","このしろ","さより","たちうお","うなぎ","あなご","はも","ふぐ","めばる","かさご","あいなめ","ほっけ","たら","にしん","さけ","ます","まぐろ","かつお","しいら","とびうお","きす","はぜ","どじょう","こい","ふな","あゆ","わかさぎ","しらす","いかなご","雑魚","うつぼ","えい","さめ"]],
];
const NATIONAL_BAN = ["あわび", "なまこ", "シラスウナギ"];
const GEAR_WORDS = ["網","定置","かご","養殖","漁業","釣","延縄","はえなわ","刺し","敷","地曳","船曳","まき","すくい","採貝","採藻","潜水","手繰","底曳","引網","建網","落とし","袋待","壺","たこつぼ"];

function speciesCategory(name){
  for (const [cat, list] of SPECIES_CATEGORIES)
    if (list.some(s => name.includes(s))) return cat;
  return "その他";
}
function parseSeason(text){
  // （周年）/（1月1日から12月31日まで）等を返す。判定不能はnull
  const m = text.match(/（([^）]*)）\s*$/);
  if (!m) return null;
  const s = m[1];
  if (s.includes("周年")) return {label: "周年", inSeason: true};
  const r = s.match(/(\d+)月(\d+)日から(\d+)月(\d+)日まで/);
  if (!r) return {label: s, inSeason: null};
  const now = new Date();
  const cur = (now.getMonth() + 1) * 100 + now.getDate();
  const from = (+r[1]) * 100 + (+r[2]), to = (+r[3]) * 100 + (+r[4]);
  const inSeason = from <= to ? (cur >= from && cur <= to) : (cur >= from || cur <= to);
  return {label: s, inSeason};
}
function parseFisherySpecies(fishery){
  if (!fishery) return {species: [], gears: []};
  const species = [], gears = [], seen = new Set();
  for (const segRaw of String(fishery).split(/\s*\/\s*/)){
    let seg = segRaw.replace(/^第[一二三四五]種[:：]\s*/, "").trim();
    const season = parseSeason(seg);
    seg = seg.replace(/（[^）]*）\s*$/, "").trim();
    if (!seg) continue;
    // 漁法が複数並ぶ形（小型定置（雑魚）、刺し網（雑魚））は先に分ける
    if (seg.includes("（") && seg.includes("、")){
      for (const part of seg.split("、")){
        const gm = part.trim().match(/^(.+?)（(.+)）$/);
        if (gm && GEAR_WORDS.some(w => gm[1].includes(w))){
          gears.push(gm[1]);
          for (const t of gm[2].split(/[･・]/)){
            const name = t.trim();
            if (name && !seen.has(name)){ seen.add(name); species.push({name, season, viaGear: gm[1]}); }
          }
        }
      }
      continue;
    }
    // 漁法（括弧内に対象がある形）は漁法として分ける
    const gearMatch = seg.match(/^(.+?)（(.+)）$/);
    if (gearMatch && GEAR_WORDS.some(w => gearMatch[1].includes(w))){
      gears.push(gearMatch[1]);
      for (const t of gearMatch[2].split(/[、･・]/)){
        const name = t.trim();
        if (name && !seen.has(name)){ seen.add(name); species.push({name, season, viaGear: gearMatch[1]}); }
      }
      continue;
    }
    if (GEAR_WORDS.some(w => seg.includes(w)) && !SPECIES_CATEGORIES.some(([,l]) => l.some(s => seg === s))){
      gears.push(seg);
      continue;
    }
    for (const t of seg.split(/[、･・]/)){
      const name = t.trim().replace(/（[^）]*）$/, "");
      if (name && !seen.has(name)){ seen.add(name); species.push({name, season}); }
    }
  }
  return {species, gears};
}
function speciesPanel(p){
  const {species, gears} = parseFisherySpecies(p.fishery);
  const names = new Set(species.map(s => s.name));
  // 特定水産動植物は対象記載がなくても全国一律で表示する
  for (const b of NATIONAL_BAN)
    if (![...names].some(n => n.includes(b.replace("シラスウナギ", "うなぎ"))))
      species.push({name: b, season: null, nationalOnly: true});
  const byCat = {};
  for (const s of species){
    const cat = s.name === "シラスウナギ" ? "魚" : speciesCategory(s.name);
    (byCat[cat] = byCat[cat] || []).push(s);
  }
  const order = ["貝","ウニ・ナマコ","タコ・イカ","エビ・カニ","魚","海藻","その他"];
  let html = `<div class="sp-head">採捕できないもの（判定日: 今日）</div>`;
  for (const cat of order){
    if (!byCat[cat]) continue;
    html += `<div class="sp-cat">${cat}</div><div class="sp-grid">`;
    for (const s of byCat[cat]){
      const banned = NATIONAL_BAN.some(b => s.name.includes(b) || (b === "シラスウナギ" && s.name.includes("うなぎ")));
      const reason = banned ? "全国で採捕禁止"
        : (s.season && s.season.inSeason === false) ? "漁期外（対象生物）"
        : "漁業権の対象";
      html += `<div class="sp-card"><span class="sp-x">×</span><div class="sp-name">${esc(s.name)}</div><div class="sp-reason">${reason}</div></div>`;
    }
    html += `</div>`;
  }
  if (gears.length) html += `<div class="sp-note">漁法: ${esc([...new Set(gears)].join("、"))}</div>`;
  html += `<div class="sp-note">上にない生物は、この漁業権の対象として記載がない。ただし都道府県漁業調整規則・海区漁業調整委員会指示・遊漁規則等で別途規制される場合があるため、「取れる」とは限らない。あわび・なまこ・シラスウナギは漁業法の特定水産動植物で、許可・漁業権等によらなければ全国で採捕できない。</div>`;
  return html;
}
const SPECIES_CSS = `
  .sp-head{font-size:13px;font-weight:bold;margin-top:8px;color:#8b1a1a}
  .sp-cat{font-size:11px;color:#666;margin:6px 0 3px}
  .sp-grid{display:flex;flex-wrap:wrap;gap:5px}
  .sp-card{position:relative;background:#fdf0f0;border:1px solid #e5a3a3;border-radius:8px;padding:6px 8px;min-width:64px;text-align:center}
  .sp-x{position:absolute;top:1px;right:5px;color:#c62828;font-weight:bold;font-size:13px}
  .sp-name{font-size:13px;font-weight:bold;margin-top:6px}
  .sp-reason{font-size:10px;color:#c62828}
  .sp-note{font-size:11px;color:#555;margin-top:6px;line-height:1.5}`;
