// 背景地図の切り替え（地理院淡色・標準・ベクター・航空写真・OSM）
// 漁業権レイヤの下に背景レイヤ群を置き、表示/非表示で切り替える。
const BASEMAPS = [
  {id: "gsi-pale", label: "地理院 淡色地図", labelEn: "GSI pale", type: "raster",
   tiles: ["https://cyberjapandata.gsi.go.jp/xyz/pale/{z}/{x}/{y}.png"], maxzoom: 18,
   credit: "国土地理院 淡色地図"},
  {id: "gsi-std", label: "地理院 標準地図", labelEn: "GSI standard", type: "raster",
   tiles: ["https://cyberjapandata.gsi.go.jp/xyz/std/{z}/{x}/{y}.png"], maxzoom: 18,
   credit: "国土地理院 標準地図"},
  {id: "gsi-vector", label: "地理院 ベクター（標準）", labelEn: "GSI vector (standard)", type: "vector-style",
   styleUrl: "https://gsi-cyberjapan.github.io/gsivectortile-mapbox-gl-js/std.json",
   credit: "国土地理院 地理院地図Vector"},
  {id: "gsi-photo", label: "地理院 航空写真", labelEn: "GSI aerial photo", type: "raster",
   tiles: ["https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{x}/{y}.jpg"], maxzoom: 18,
   credit: "国土地理院 全国最新写真（シームレス）"},
  {id: "osm-vector", label: "OpenStreetMap ベクター（OpenFreeMap）", labelEn: "OpenStreetMap vector (OpenFreeMap)", type: "vector-style",
   styleUrl: "https://tiles.openfreemap.org/styles/liberty",
   credit: "OpenFreeMap © OpenMapTiles © OpenStreetMap contributors"},
  {id: "osm", label: "OpenStreetMap ラスター", labelEn: "OpenStreetMap raster", type: "raster",
   tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"], maxzoom: 19,
   credit: "© OpenStreetMap contributors"},
];

function initBasemap(map, anchorEl){
  const EN = document.documentElement.lang === "en";
  const wrap = document.createElement("div");
  wrap.innerHTML = `<label style="font-size:12px;color:#555">${EN ? "Basemap" : "背景地図"}
    <select id="basemap" style="width:100%;padding:8px;margin-top:4px"></select></label>`;
  anchorEl.parentNode.insertBefore(wrap, anchorEl);
  const sel = wrap.querySelector("#basemap");
  for (const b of BASEMAPS){
    const o = document.createElement("option");
    o.value = b.id; o.textContent = EN ? b.labelEn : b.label; sel.appendChild(o);
  }
  const layerIds = {};   // basemap id -> [layer ids]
  const vectorLoaded = {};

  function firstOverlayLayer(){
    const layers = map.getStyle().layers || [];
    const hit = layers.find(l => l.id.startsWith("fill-") || l.id.startsWith("line-"));
    return hit ? hit.id : undefined;
  }
  function addRaster(b){
    if (map.getSource("bm-" + b.id)) return;
    map.addSource("bm-" + b.id, {type: "raster", tiles: b.tiles, tileSize: 256,
      maxzoom: b.maxzoom, attribution: b.credit});
    map.addLayer({id: "bm-" + b.id, type: "raster", source: "bm-" + b.id,
      layout: {visibility: "none"}}, firstOverlayLayer());
    layerIds[b.id] = ["bm-" + b.id];
  }
  async function addVector(b){
    if (vectorLoaded[b.id]) return;
    const pre = "bmv-" + b.id + "-";
    const style = await (await fetch(b.styleUrl)).json();
    if (style.glyphs && map.setGlyphs) map.setGlyphs(style.glyphs);
    if (style.sprite && map.setSprite) map.setSprite(style.sprite);
    for (const [name, src] of Object.entries(style.sources || {})){
      if (!map.getSource(pre + name))
        map.addSource(pre + name, {...src, attribution: b.credit});
    }
    layerIds[b.id] = [];
    for (const layer of style.layers || []){
      const l = {...layer, id: pre + layer.id,
        layout: {...(layer.layout || {}), visibility: "none"}};
      if (l.source) l.source = pre + l.source;
      try { map.addLayer(l, firstOverlayLayer()); layerIds[b.id].push(l.id); }
      catch (e) { /* 対応できないレイヤは飛ばす */ }
    }
    vectorLoaded[b.id] = true;
  }
  async function show(id){
    const b = BASEMAPS.find(x => x.id === id);
    try {
      if (b.type === "raster") addRaster(b); else await addVector(b);
    } catch (e) {
      sel.value = "gsi-pale";
      return show("gsi-pale");
    }
    for (const [bid, ids] of Object.entries(layerIds))
      for (const lid of ids)
        if (map.getLayer(lid))
          map.setLayoutProperty(lid, "visibility", bid === id ? "visible" : "none");
    const credit = document.getElementById("basemap-credit");
    if (credit) credit.textContent = (EN ? "Basemap: " : "背景: ") + b.credit + (EN ? "." : "。");
  }
  sel.onchange = () => show(sel.value);
  // 初期表示（淡色）は既存のgsiレイヤをそのまま使う
  layerIds["gsi-pale"] = ["gsi"];
  return {show};
}
