const T = {
  en: {
    title: "Where could a wildfire start?",
    intro: "A machine learning model estimates, for each municipality of mainland Portugal, the chance that a fire of 1 hectare or more starts on a given day.",
    period: "Period", forecast: "Next 7 days", summer25: "Summer 2025", summer24: "Summer 2024",
    noForecast: "The forecast is not available right now. Showing summer 2025 instead.",
    lastUpdate: d => `The latest forecast could not be made. This one dates from ${d}.`,
    oldForecast: d => `This forecast is out of date: it starts on ${d}.`,
    sumForecast: (d, n) => `<b>${d}</b><br>${n} ${n === "1" ? "municipality" : "municipalities"} expected to have a fire`,
    sumLow: d => `<b>${d}</b><br>Low risk overall: less than one municipality expected to have a fire`,
    sumReplay: (d, n, o) => `<b>${d}</b><br>${n} municipalities expected to have a fire, ${o} had one`,
    keyObs: "Municipalities with a fire", keyExp: "Expected by the model",
    play: "Play", pause: "Pause", day: "Day",
    legend: "Chance of a fire", legendFires: "Actual fires", zoomIn: "Zoom in", zoomOut: "Zoom out", zoomReset: "Show the whole map",
    mapLabel: "Map of fire risk by municipality. The same figures are in the ranking and the search field.",
    district: d => `District of ${d}`,
    chance: "chance of a fire of 1 hectare or more on this day",
    above: (x, m) => `, ${x} times the usual level for ${m}`, near: (x, m) => `, close to the usual level for ${m}`, below: (x, m) => `, below the usual level for ${m}`,
    trend: "Risk by day", why: "What drives this estimate", lowers: "Lowers the risk", raises: "Raises the risk",
    place: "Location and past fires", season: "Time of year", dry_air: "Dryness of the air", heat: "Heat", wind: "Wind", drought: "Rain and drought",
    rank: "Highest risk", search: "Find a municipality",
    aboutTitle: "How reliable is it?",
    about1: "The model learned from fires and weather between 2014 and 2021. It was then tested once on 2024 and 2025, two years it had never seen: almost half of the fires fell in the 5% of cases it ranked as most risky.",
    about2: "It tends to overestimate the highest risks. The summers shown here use measured weather, so the 7-day forecast is less accurate.",
    about3: 'This is a student project, not an official warning. For official fire danger, see <a href="https://www.ipma.pt/en/riscoincendio/rcm.pt/">IPMA</a>. In an emergency, call 112.',
    sources: 'Fires: ICNF. Weather: ERA5 and ECMWF via <a href="https://open-meteo.com/">Open-Meteo</a> (CC BY 4.0). Boundaries: CAOP, Direção-Geral do Território, simplified. <a href="https://github.com/guerguet-matisse/portugal-fire-risk">Code and method on GitHub</a>',
  },
  pt: {
    title: "Onde pode começar um incêndio?",
    intro: "Um modelo de aprendizagem automática estima, para cada concelho de Portugal continental, a probabilidade de começar um incêndio de 1 hectare ou mais num dado dia.",
    period: "Período", forecast: "Próximos 7 dias", summer25: "Verão de 2025", summer24: "Verão de 2024",
    noForecast: "A previsão não está disponível neste momento. É mostrado o verão de 2025.",
    lastUpdate: d => `Não foi possível obter a previsão mais recente. Esta é de ${d}.`,
    oldForecast: d => `Esta previsão está desatualizada: começa em ${d}.`,
    sumForecast: (d, n) => `<b>${d}</b><br>${n} ${n === "1" ? "concelho" : "concelhos"} com incêndio previsto`,
    sumLow: d => `<b>${d}</b><br>Risco global baixo: menos de um concelho com incêndio previsto`,
    sumReplay: (d, n, o) => `<b>${d}</b><br>${n} concelhos com incêndio previstos, ${o} observados`,
    keyObs: "Concelhos com incêndio", keyExp: "Previsto pelo modelo",
    play: "Reproduzir", pause: "Pausa", day: "Dia",
    legend: "Probabilidade de incêndio", legendFires: "Incêndios reais", zoomIn: "Aproximar", zoomOut: "Afastar", zoomReset: "Mostrar o mapa inteiro",
    mapLabel: "Mapa do risco de incêndio por concelho. Os mesmos valores estão na lista e na pesquisa.",
    district: d => `Distrito de ${d}`,
    chance: "de probabilidade de um incêndio de 1 hectare ou mais neste dia",
    above: (x, m) => `, ${x} vezes o nível habitual de ${m}`, near: (x, m) => `, perto do nível habitual de ${m}`, below: (x, m) => `, abaixo do nível habitual de ${m}`,
    trend: "Risco por dia", why: "O que explica esta estimativa", lowers: "Reduz o risco", raises: "Aumenta o risco",
    place: "Local e incêndios passados", season: "Época do ano", dry_air: "Secura do ar", heat: "Calor", wind: "Vento", drought: "Chuva e seca",
    rank: "Risco mais elevado", search: "Procurar um concelho",
    aboutTitle: "Qual é a fiabilidade?",
    about1: "O modelo aprendeu com os incêndios e a meteorologia de 2014 a 2021. Foi depois testado uma única vez em 2024 e 2025, dois anos que nunca tinha visto: quase metade dos incêndios ocorreu nos 5% de casos que classificou como mais arriscados.",
    about2: "Tende a sobrestimar os riscos mais elevados. Os verões aqui mostrados usam meteorologia medida, por isso a previsão a 7 dias é menos precisa.",
    about3: 'Este é um projeto de estudante, não um aviso oficial. Para o perigo de incêndio oficial, consulte o <a href="https://www.ipma.pt/pt/riscoincendio/rcm.pt/">IPMA</a>. Em caso de emergência, ligue 112.',
    sources: 'Incêndios: ICNF. Meteorologia: ERA5 e ECMWF via <a href="https://open-meteo.com/">Open-Meteo</a> (CC BY 4.0). Limites: CAOP, Direção-Geral do Território, simplificados. <a href="https://github.com/guerguet-matisse/portugal-fire-risk">Código e método no GitHub</a>',
  },
};

const $ = s => document.querySelector(s);
const asked = new URLSearchParams(location.search).get("lang");
const S = { lang: T[asked] ? asked : navigator.language.startsWith("pt") ? "pt" : "en", mode: "forecast", day: 0, sel: null };
const cache = {};
let munis, data, timer, notice = null;

// Log colour scale: winter and summer days both stay readable.
const STOPS = [[5, "#dce8f1"], [30, "#b5cfe0"], [100, "#f4dc9c"], [300, "#efb03a"], [800, "#dc7022"], [1800, "#b02c1e"], [4000, "#5a1230"]];
const color = d3.scaleLog(STOPS.map(s => s[0]), STOPS.map(s => s[1])).interpolate(d3.interpolateLab).clamp(true);
const fill = v => color(Math.max(v, 5));
const inkOn = v => d3.lab(fill(v)).l > 58 ? "#142c5f" : "#fff";

const t = k => T[S.lang][k];
const num = (x, d = 0) => x.toLocaleString(S.lang === "pt" ? "pt-PT" : "en-GB", { maximumFractionDigits: d, minimumFractionDigits: d });
const pct = v => v < 10 ? `<${num(.1, 1)}%` : `${num(v / 100, v < 1000 ? 1 : 0)}%`;
const date = (s, o) => new Intl.DateTimeFormat(S.lang === "pt" ? "pt-PT" : "en-GB", { timeZone: "UTC", ...o }).format(new Date(s + "T00:00Z"));
const LONG = { weekday: "long", day: "numeric", month: "long", year: "numeric" };
const expected = d => d3.sum(data.risk[d]) / 1e4;

// Map ------------------------------------------------------------------
const K = Math.cos(39.6 * Math.PI / 180);
const svg = d3.select("#map"), root = svg.append("g");
const gM = root.append("g"), coast = root.append("path").attr("class", "coast"), gF = root.append("g"), sel = root.append("path").attr("class", "sel");
let geo, border, project, zoomK = 1;
const zoom = d3.zoom().scaleExtent([1, 9])
  .filter(e => !e.button && (e.type !== "wheel" || e.ctrlKey || zoomK > 1) && (e.type !== "touchstart" || e.touches.length > 1 || zoomK > 1))
  .on("zoom", e => {
    zoomK = e.transform.k;
    root.attr("transform", e.transform);
    gF.selectAll("circle").attr("r", radius);
    svg.classed("zoomed", zoomK > 1);
    $("#zreset").hidden = zoomK === 1;
    $("#tip").hidden = true;
  });
svg.call(zoom).on("dblclick.zoom", null);
const radius = f => (3 + Math.sqrt(f[4]) / 7) / Math.sqrt(zoomK);
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const ease = () => calm ? svg : svg.transition().duration(450);
$("#zin").onclick = () => zoom.scaleBy(ease(), 1.8);
$("#zout").onclick = () => zoom.scaleBy(ease(), 1 / 1.8);
$("#zreset").onclick = () => zoom.transform(ease(), d3.zoomIdentity);

// Shared arcs belong to two municipalities; edges seen once are the outline.
function outline(features) {
  const seen = new Map();
  for (const f of features) for (const poly of f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates)
    for (const ring of poly) for (let i = 1; i < ring.length; i++) {
      const a = ring[i - 1].join(), b = ring[i].join(), k = a < b ? a + "|" + b : b + "|" + a;
      seen.has(k) ? seen.set(k, null) : seen.set(k, [ring[i - 1], ring[i]]);
    }
  return { type: "MultiLineString", coordinates: [...seen.values()].filter(Boolean) };
}

function layout() {
  const panel = $(".panel"), wide = innerWidth > 1080;
  const tile = parseFloat(getComputedStyle(panel).getPropertyValue("--tile"));
  const snap = (x, step) => Math.floor(x / step) * step;
  const big = tile * 4, pad = 2 * tile;
  // The glazed field is a whole number of large tiles, the frame of small ones.
  const h = wide ? Math.max(snap(innerHeight - 48 - pad, big), big * 5) : snap(Math.min(innerWidth * 1.45, 860) - pad, big);
  const w = wide ? Math.min(snap(innerWidth - 640 - 120 - pad, big), snap(h * .78, big)) : snap(Math.min(innerWidth, 760) - pad, tile);
  panel.style.setProperty("--w", w + pad + "px");
  panel.style.setProperty("--h", h + pad + "px");
  const m = 16, x0 = -9.517, x1 = -6.189, y0 = 36.96, y1 = 42.155;
  const k = Math.min((h - 2 * m) / (y1 - y0), (w - 2 * m) / ((x1 - x0) * K));
  const left = w - m - (x1 - x0) * K * k - Math.max(0, (w - 2 * m - (x1 - x0) * K * k) * .22), top = (h - (y1 - y0) * k) / 2;
  project = (lon, lat) => [left + (lon - x0) * K * k, top + (y1 - lat) * k];
  const path = d3.geoPath(d3.geoTransform({ point(x, y) { this.stream.point(...project(x, y)); } }));
  svg.attr("viewBox", `0 0 ${w} ${h}`);
  zoom.extent([[0, 0], [w, h]]).translateExtent([[0, 0], [w, h]]);
  zoom.transform(svg, d3.zoomIdentity);
  gM.selectAll("path").data(geo.features).join("path").attr("class", "m").attr("d", path);
  coast.attr("d", path(border));
  if (data) draw();
}

function drawMap() {
  const r = data.risk[S.day];
  gM.selectAll("path").attr("fill", f => fill(r[f.i]));
  sel.attr("d", gM.selectAll("path").filter(f => f.i === S.sel).attr("d"));
  gF.selectAll("circle").data(data.fires ? data.fires.filter(f => f[0] === S.day).sort((a, b) => b[4] - a[4]) : []).join("circle")
    .attr("cx", f => project(f[3], f[2])[0]).attr("cy", f => project(f[3], f[2])[1]).attr("r", radius);
}

function legend() {
  const h = innerWidth > 560 ? 150 : 96, y = d3.scaleLog([5, 4000], [h, 0]), id = "ramp";
  $("#legend").innerHTML = `<b>${t("legend")}</b><svg width="90" height="${h}"><defs><linearGradient id="${id}" x1="0" y1="1" x2="0" y2="0">${
    STOPS.map(([v, c]) => `<stop offset="${1 - y(v) / h}" stop-color="${c}"/>`).join("")}</linearGradient></defs>
    <rect width="16" height="${h}" fill="url(#${id})" stroke="#1f4e9e"/>${
    [[10, .1, 1], [100, 1, 0], [1000, 10, 0], [4000, 40, 0]].map(([v, p, d]) => `<path d="M16 ${y(v)}h6" stroke="#142c5f"/><text x="27" y="${y(v) + 4}">${num(p, d)}%${v === 4000 ? "+" : ""}</text>`).join("")}</svg>${
    data.fires ? `<div class="f"><i></i>${t("legendFires")}</div>` : ""}`;
}

// Side column ------------------------------------------------------------
function buildTime() {
  const n = data.dates.length;
  if (!data.fires) {
    $("#time").innerHTML = `<p class="sum"></p><div class="days">${data.dates.map((d, i) => `<button type="button" data-day="${i}">${date(d, { weekday: "short" })}<strong>${date(d, { day: "numeric" })}</strong>${date(d, { month: "short" })}</button>`).join("")}</div>`;
    return;
  }
  const exp = data.dates.map((_, i) => expected(i)), y = d3.scaleLinear([0, d3.max([...exp, ...data.observed])], [84, 2]);
  const line = d3.line((_, i) => i + .5, y).curve(d3.curveMonotoneX);
  $("#time").innerHTML = `<p class="sum"></p><div class="player"><button type="button" class="play" id="play"></button><div class="track">
    <svg viewBox="0 0 ${n} 84" preserveAspectRatio="none" aria-hidden="true">${data.observed.map((o, i) => `<rect x="${i + .1}" width=".8" y="${y(o)}" height="${84 - y(o)}" fill="#9db8d8"/>`).join("")}
    <path d="${line(exp)}" fill="none" stroke="#b5301f" stroke-width="2.5" vector-effect="non-scaling-stroke"/><path id="cursor" stroke="#142c5f" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>
    <input type="range" id="slider" min="0" max="${n - 1}" aria-label="${t("day")}">
    <div class="months">${[0, 31, 62, n - 1].map(i => `<span>${date(data.dates[i], { day: "numeric", month: "short" })}</span>`).join("")}</div></div></div>
    <div class="key"><span>${t("keyObs")}</span><span>${t("keyExp")}</span></div>`;
  $("#slider").oninput = e => { stop(); S.day = +e.target.value; draw(); };
  $("#play").onclick = () => timer ? stop() : play();
  playIcon();
}

function playIcon() {
  const b = $("#play");
  if (!b) return;
  b.innerHTML = timer ? '<svg viewBox="0 0 20 20"><path d="M3 2h5v16H3zM12 2h5v16h-5z"/></svg>' : '<svg viewBox="0 0 20 20"><path d="M4 1.5 18 10 4 18.500z"/></svg>';
  b.setAttribute("aria-label", t(timer ? "pause" : "play"));
}
function play() {
  if (S.day === data.dates.length - 1) S.day = 0;
  $("#place").setAttribute("aria-live", "off");
  timer = setInterval(() => { if (S.day === data.dates.length - 1) return stop(); S.day++; draw(); }, 260);
  playIcon();
}
function stop() { clearInterval(timer); timer = null; $("#place").setAttribute("aria-live", "polite"); playIcon(); }

function drawTime() {
  const d = data.dates[S.day], e = num(expected(S.day));
  const long = date(d, LONG), cap = long[0].toUpperCase() + long.slice(1);
  $(".sum").innerHTML = data.fires ? t("sumReplay")(cap, e, data.observed[S.day]) : expected(S.day) < .5 ? t("sumLow")(cap) : t("sumForecast")(cap, e);
  document.querySelectorAll(".days button").forEach((b, i) => b.setAttribute("aria-pressed", i === S.day));
  if (data.fires) {
    $("#slider").value = S.day;
    $("#slider").setAttribute("aria-valuetext", long);
    $("#cursor").setAttribute("d", `M${S.day + .5} 0V84`);
  }
}

function drawPlace() {
  const m = munis[S.sel], v = data.risk[S.day][S.sel], month = +data.dates[S.day].slice(5, 7) - 1;
  const ratio = v / Math.max(m.usual[month], 1), name = date(data.dates[S.day], { month: "long" });
  const vs = ratio >= 1.5 ? "above" : ratio >= .67 ? "near" : "below";
  const series = data.risk.map(r => r[S.sel]), top = Math.max(d3.max(series), 100), ends = [0, series.length - 1];
  const why = data.groups.map((g, i) => [g, data.why[S.day][S.sel][i]]).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));
  const span = Math.max(150, Math.abs(why[0][1]));
  const short = i => date(data.dates[i], { day: "numeric", month: "short" });
  $("#place").innerHTML = `<h2>${m.name}</h2><p class="d">${t("district")(m.district)}</p>
    <div class="now"><div class="pct" style="background:${fill(v)};color:${inkOn(v)}">${pct(v)}</div><p>${t("chance")}${t(vs)(num(ratio, ratio < 10 ? 1 : 0), name)}</p></div>
    <h3>${t("trend")}</h3><div class="bars${data.fires ? "" : " week"}">${series.map((x, i) => `<button type="button" tabindex="-1" data-day="${i}" title="${short(i)}: ${pct(x)}" aria-label="${short(i)}: ${pct(x)}" aria-pressed="${i === S.day}"><i style="height:${100 * x / top}%;background:${fill(x)}"></i></button>`).join("")}</div>
    <div class="ends">${ends.map(i => `<span>${short(i)}</span>`).join("")}</div>
    <h3>${t("why")}</h3><div class="why"><span></span><div class="ax"><span>${t("lowers")}</span><span>${t("raises")}</span></div>${
    why.map(([g, x]) => { const w = 50 * Math.abs(x) / span; return `<span>${t(g)}</span><div class="bar"><i style="width:${w}%;left:${x < 0 ? 50 - w : 50}%;background:${x < 0 ? "#1f4e9e" : "#b5301f"}"></i></div>`; }).join("")}</div>`;
}

function drawRank() {
  const r = data.risk[S.day];
  $("#rank").innerHTML = d3.range(r.length).sort((a, b) => r[b] - r[a]).slice(0, 10)
    .map(i => `<li><button type="button" data-m="${i}"><i style="background:${fill(r[i])}"></i><span>${munis[i].name}</span><b>${pct(r[i])}</b></button></li>`).join("");
}

function draw() { drawMap(); drawTime(); drawPlace(); drawRank(); }

function texts() {
  document.documentElement.lang = S.lang;
  document.querySelectorAll("[data-t]").forEach(e => e.innerHTML = t(e.dataset.t));
  document.querySelectorAll("[data-aria]").forEach(e => { e.setAttribute("aria-label", t(e.dataset.aria)); });
  $("#search").placeholder = t("search");
  $("#map").setAttribute("aria-label", t("mapLabel"));
  document.querySelectorAll("[data-lang]").forEach(b => b.setAttribute("aria-pressed", b.dataset.lang === S.lang));
  document.querySelectorAll("[data-mode]").forEach(b => b.setAttribute("aria-pressed", b.dataset.mode === S.mode));
  $("#notice").hidden = !notice;
  if (notice) $("#notice").textContent = notice();
}
function refresh() { texts(); legend(); buildTime(); draw(); }

async function json(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json();
}

async function setMode(mode, pick) {
  if (timer) stop();
  notice = null;
  let d;
  try {
    d = cache[mode] ??= await json(mode === "forecast" ? "forecast.json" : `replay_${mode}.json`);
  } catch (e) {
    if (mode !== "forecast") throw e;
    await setMode("2025");
    notice = () => t("noForecast");
    return texts();
  }
  data = d;
  S.mode = mode;
  if (mode === "forecast") {
    const today = new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Lisbon" }).format(new Date());
    S.day = Math.max(0, d.dates.indexOf(today));
    const first = () => date(d.dates[0], { day: "numeric", month: "long", year: "numeric" });
    if (d.dates[d.dates.length - 1] < today) notice = () => t("oldForecast")(first());
    else if (S.day > 1) notice = () => t("lastUpdate")(first()); // one day late is normal before the morning run
  } else S.day = d3.maxIndex(d.observed);
  if (S.sel === null) S.sel = d3.maxIndex(d.risk[S.day]);
  refresh();
}

function choose(i, move) {
  S.sel = i;
  drawMap(); drawPlace();
  if (move && innerWidth <= 1080) $("#place").scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "nearest" });
}

document.addEventListener("click", e => {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.dataset.lang) { S.lang = b.dataset.lang; if (timer) stop(); refresh(); }
  if (b.dataset.mode && b.dataset.mode !== S.mode) setMode(b.dataset.mode);
  if (b.dataset.day) { if (timer) stop(); S.day = +b.dataset.day; draw(); }
  if (b.dataset.m) choose(+b.dataset.m, true);
});
$("#search").addEventListener("input", e => {
  const plain = s => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim();
  const i = munis.findIndex(m => plain(m.name) === plain(e.target.value));
  if (i >= 0) { choose(i, true); }
});

(async () => {
  [munis, geo] = await Promise.all([json("municipalities.json"), json("municipalities.geojson")]);
  const index = new Map(munis.map((m, i) => [m.code, i]));
  geo.features.forEach(f => f.i = index.get(f.id));
  border = outline(geo.features);
  $("#names").innerHTML = munis.map(m => m.name).sort((a, b) => a.localeCompare(b, "pt")).map(n => `<option value="${n}">`).join("");
  layout();
  const tip = $("#tip");
  gM.selectAll("path").on("click", (e, f) => choose(f.i))
    .on("pointermove", (e, f) => {
      if (e.pointerType === "touch") return;
      tip.hidden = false;
      tip.innerHTML = `${munis[f.i].name}<b>${pct(data.risk[S.day][f.i])}</b>`;
      const box = $(".glaze").getBoundingClientRect(), x = e.clientX - box.left, y = e.clientY - box.top;
      tip.style.transform = `translate(${Math.min(Math.max(x - tip.offsetWidth / 2, 4), box.width - tip.offsetWidth - 4)}px, ${y < 50 ? y + 22 : y - 44}px)`;
    }).on("pointerleave", () => tip.hidden = true);
  await setMode("forecast");
  let w = innerWidth, wait;
  addEventListener("resize", () => {
    if (innerWidth <= 1080 && innerWidth === w) return; // mobile address bar
    w = innerWidth;
    clearTimeout(wait);
    wait = setTimeout(layout, 120);
  });
})();
