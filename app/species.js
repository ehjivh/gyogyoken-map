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
const SP_EN = typeof document !== "undefined" && document.documentElement.lang === "en";
const SP_CAT_EN = {"貝":"Shellfish","ウニ・ナマコ":"Sea urchin / sea cucumber","タコ・イカ":"Octopus / squid","エビ・カニ":"Shrimp / crab","魚":"Fish","海藻":"Seaweed","その他":"Other"};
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
  const today = new Date();
  const dateLabel = SP_EN ? today.toISOString().slice(0,10) : `${today.getFullYear()}年${today.getMonth()+1}月${today.getDate()}日`;
  let html = `<div class="sp-panel"><div class="sp-head">${SP_EN ? "Species that may not be taken here" : "この区域で採捕できない生物"}<span class="sp-date">${SP_EN ? "as of " : "判定日 "}${dateLabel}</span></div>`;
  for (const cat of order){
    if (!byCat[cat]) continue;
    html += `<div class="sp-cat">${SP_EN ? SP_CAT_EN[cat] : cat}<span class="sp-count">${byCat[cat].length}${SP_EN ? "" : "種"}</span></div><ul class="sp-list">`;
    for (const s of byCat[cat]){
      const banned = NATIONAL_BAN.some(b => s.name.includes(b) || (b === "シラスウナギ" && s.name.includes("うなぎ")));
      const offSeason = !banned && s.season && s.season.inSeason === false;
      const reason = SP_EN ? (banned ? "Banned nationwide" : offSeason ? "Out of season" : "Covered by this right") : (banned ? "全国一律禁止" : offSeason ? "漁期外" : "漁業権の対象");
      const cls = banned ? "sp-tag-ban" : offSeason ? "sp-tag-off" : "sp-tag-right";
      const season = s.season && s.season.label && s.season.label !== "周年"
        ? `<span class="sp-season">${SP_EN ? "season " : "漁期 "}${esc(s.season.label)}</span>` : "";
      html += `<li class="sp-row"><span class="sp-name">${esc(s.name)}${season}</span><span class="sp-tag ${cls}">${reason}</span></li>`;
    }
    html += `</ul>`;
  }
  if (gears.length) html += `<div class="sp-note">${SP_EN ? "Recorded gear: " : "記載のある漁法: "}${esc([...new Set(gears)].join(SP_EN ? ", " : "、"))}</div>`;
  html += SP_EN
    ? `<div class="sp-note">Species not listed above are not recorded as targets of this right, but prefectural rules, sea-area fishery adjustment committee directives, and recreational fishing rules may still regulate them, so absence does not mean they may be taken. Abalone, sea cucumber, and glass eel are designated species under the Fisheries Act and may not be taken anywhere in Japan except under a license or fishery right. Species names are shown in Japanese as recorded.</div></div>`
    : `<div class="sp-note">上にない生物は、この漁業権の対象として記載がない。ただし都道府県漁業調整規則・海区漁業調整委員会指示・遊漁規則等で別途規制される場合があるため、「取れる」とは限らない。あわび・なまこ・シラスウナギは漁業法の特定水産動植物で、許可・漁業権等によらなければ全国で採捕できない。</div></div>`;
  return html;
}
const SPECIES_CSS = `
  .sp-panel{margin-top:10px;border-left:3px solid #2b7bbb;padding:2px 0 2px 10px}
  .sp-head{font-size:13px;font-weight:bold;color:#1d4e6b;display:flex;justify-content:space-between;align-items:baseline;gap:8px}
  .sp-date{font-size:11px;font-weight:normal;color:#777;white-space:nowrap}
  .sp-cat{font-size:11px;font-weight:bold;color:#555;margin:8px 0 2px}
  .sp-count{font-weight:normal;color:#999;margin-left:6px}
  .sp-list{list-style:none;margin:0;padding:0}
  .sp-row{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:3px 0;border-bottom:1px dotted #ddd}
  .sp-name{font-size:13px}
  .sp-season{font-size:11px;color:#888;margin-left:6px}
  .sp-tag{font-size:10px;line-height:1.4;padding:1px 7px;border-radius:999px;white-space:nowrap}
  .sp-tag-ban{background:#8b1a1a;color:#fff}
  .sp-tag-right{border:1px solid #2b7bbb;color:#1d4e6b}
  .sp-tag-off{border:1px solid #c98a1b;color:#8a5f10}
  .sp-note{font-size:11px;color:#555;margin-top:6px;line-height:1.5}`;
