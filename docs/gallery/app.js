"use strict";
(() => {
const D = window.GALLERY, $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const norm = s => s.normalize("NFKC").toUpperCase().replace(/[‐‑–—−]/g, "-");
const TYPES = [["role","角色"],["cloth","服装"],["makeup","化妆发型"],["prop","道具"],["set","场景"],["scene","场次"],["shot","镜头"]];
const HIDDEN = new Set(["画外","提及"]);
const KIND = {"排戏表":"预演排戏表列出","指定":"制作文件写明","点名":"镜头表文字点到","对白":"对白表记说话","推定":"按上下文推定","相片":"只在相片里","画外":"只有声音","提及":"只被谈到"};

/* 实体与双向关系 */
const E = new Map(), add = (kind, x, o) => { const e = {key: kind + ":" + x.id, kind, x, adj: new Set(), chs: new Set(), ...o}; E.set(e.key, e); return e; };
const link = (a, b) => { const A = E.get(a), B = E.get(b); if (A && B && A !== B) { A.adj.add(b); B.adj.add(a); } };
for (const x of D.looks) add("look", x, {type:"role", title:x.name, code:x.id, sub:x.look, img:x.img});
for (const x of D.crowds) add("crowd", x, {type:"role", title:x.name, code:x.id, sub:"群演，" + x.look, img:x.img});
for (const x of D.props) add("prop", x, {type:"prop", title:x.name, code:x.id, sub:x.cat, img:x.img});
for (const x of D.items) add("item", x, {type:{"服装":"cloth","化妆发型":"makeup","道具":"prop"}[x.cat], title:x.name, code:"", sub:x.part, img:[]});
for (const x of D.sets) add("set", x, {type:"set", title:x.name, code:x.id, sub:x.st, img:x.img});
for (const x of D.scenes) add("scene", x, {type:"scene", title:x.place, code:x.id, sub:x.ch + "，" + x.n + "镜", img:x.img});
for (const x of D.shots) add("shot", x, {type:"shot", title:x.act, code:x.id, sub:x.chk, img:[]});
const person = id => E.has("look:" + id) ? "look:" + id : "crowd:" + id;
const nm = key => { const e = E.get(key); return e.kind === "look" || e.kind === "crowd" ? e.code + " " + e.title : e.title; };
const chOf = Object.fromEntries(D.scenes.map(s => [s.id, s.ch]));
const itemsOf = {};
for (const x of D.items) for (const u of x.users) { link("item:" + x.id, person(u)); (itemsOf[person(u)] ??= []).push("item:" + x.id); }
for (const x of D.props) for (const u of x.users) link("prop:" + x.id, person(u));
for (const x of [...D.looks, ...D.crowds]) for (const r of x.rows) if (r[5].startsWith("prop:")) link(r[5], person(x.id));
for (const x of D.scenes) for (const s of x.sets) link("scene:" + x.id, "set:" + s);
for (const s of D.shots) {
  const k = "shot:" + s.id, sc = "scene:" + s.sc;
  link(k, sc);
  const put = o => { link(k, o); link(sc, o); for (const t of s.sets) link("set:" + t, o); };
  for (const t of s.sets) link(k, "set:" + t);
  for (const p of s.props) put("prop:" + p);
  for (const [w, kind] of s.cast) { put(person(w)); if (!HIDDEN.has(kind)) for (const i of itemsOf[person(w)] || []) put(i); }
}
for (const e of E.values()) {
  if (e.kind === "scene") e.chs.add(e.x.ch);
  else for (const a of e.adj) if (a.startsWith("scene:")) e.chs.add(chOf[a.slice(6)]);
}
for (const e of E.values()) {
  if (e.kind === "item") e.img = e.x.users.flatMap(u => E.get(person(u)).img.slice(0, 1).map(i => [i[0], u + " " + E.get(person(u)).title]));
  if (e.kind === "scene" || e.kind === "shot") e.img = (e.kind === "scene" ? e.x.img : []).concat(e.x.sets.flatMap(s => E.get("set:" + s).img.slice(0, 2).map(i => [i[0], "本场布景参考，不是镜头画面。" + i[1]])));
}
const bad = {}; for (const c of D.conflicts) for (const r of c.refs) (bad[r] ??= []).push(c);
/* own 是自身文字，far 是关联对象的名字 */
for (const e of E.values()) {
  const x = e.x, own = [e.code, e.title, e.sub === "痣与雀斑" ? "" : e.sub];
  if (x.rows) own.push(...x.rows.filter(r => r[5]).map(r => (r[1] === "痣与雀斑" ? "" : r[1] + " ") + r[2]));
  if (e.kind === "prop") own.push(x.note);
  if (e.kind === "set") own.push(x.space, x.props);
  if (e.kind === "scene") own.push(x.chk, ...x.lit.flatMap(l => [l[1], l[2], l[3]]));
  if (e.kind === "shot") own.push(x.size, x.move, x.st);
  e.head = norm(e.code + " " + e.title); e.own = norm(own.join(" "));
  const far = [...e.adj].filter(a => !/^(item|shot):/.test(a) && !(e.kind === "item" && a.startsWith("prop:")));
  e.far = norm(far.map(a => { const o = E.get(a); return o.title + (o.kind === "look" ? " " + o.sub : "") + (o.kind === "scene" ? " " + o.x.ch : ""); }).join(" "));
}

/* 搜索 */
function score(e, t) {
  for (const k of ["look:", "crowd:", "scene:", "set:", "prop:", "shot:"]) if (E.has(k + t)) return e.key === k + t ? 9 : e.adj.has(k + t) ? 3 : 0;
  if (/^\d\d-\d\d-S?H?\d*$/.test(t)) return e.kind === "shot" && e.code.startsWith(t) ? 9 : 0;
  if (/^SH\d+$/.test(t)) return e.kind === "shot" && e.code.slice(6).startsWith(t) ? 9 : 0;
  return e.head.includes(t) ? 6 : e.own.includes(t) ? 4 : e.far.includes(t) ? 1 : 0;
}
let S = {}, last = [], shown = {}, back = null;
const list = v => v ? v.split(",").filter(Boolean) : [];
function parse() {
  const h = new URLSearchParams(location.hash.slice(1));
  S = {q: h.get("q") || "", t: list(h.get("t")).filter(t => TYPES.some(x => x[0] === t)), who: h.get("who") || "", ch: h.get("ch") || "", set: h.get("set") || "", rel: list(h.get("rel")).filter(r => E.has(r)), v: h.get("v") || "", open: E.has(h.get("open")) ? h.get("open") : "", i: +h.get("i") || 0};
}
function url() {
  const h = new URLSearchParams();
  for (const k of ["q","who","ch","set","v","open"]) if (S[k]) h.set(k, S[k]);
  for (const k of ["t","rel"]) if (S[k].length) h.set(k, S[k].join(","));
  if (S.open && S.i) h.set("i", S.i);
  return "#" + h.toString().replace(/%2C/g, ",").replace(/%3A/g, ":");
}
function go(change, replace) { Object.assign(S, change); const u = url(); if (u !== (location.hash || "#")) history[replace ? "replaceState" : "pushState"](null, "", u); draw(); }
const byName = {}; for (const x of D.looks) (byName[x.name] ??= []).push("look:" + x.id);
function find() {
  const toks = norm(S.q).split(/\s+/).filter(Boolean), out = [];
  const who = byName[S.who] || (E.has(S.who) ? [S.who] : null);
  for (const e of E.values()) {
    if (S.t.length && !S.t.includes(e.type)) continue;
    if (S.ch && !e.chs.has(S.ch)) continue;
    if (S.set && e.key !== "set:" + S.set && !e.adj.has("set:" + S.set)) continue;
    if (who && !who.some(w => e.key === w || e.adj.has(w))) continue;
    if (!S.rel.every(r => e.key === r || e.adj.has(r))) continue;
    let sum = 0, ok = true;
    for (const t of toks) { const n = score(e, t); if (!n) { ok = false; break; } sum += n; }
    if (ok) out.push([sum, e]);
  }
  if (toks.length) out.sort((a, b) => b[0] - a[0]);
  return out.map(o => o[1]);
}

/* 列表 */
const img = (id, size, alt) => `<img src="img/${size}/${id}.webp" alt="${esc(alt)}" ${size === "s" ? 'loading="lazy" decoding="async"' : ""}>`;
function hit(e) {
  const t = norm(S.q).split(/\s+/).filter(Boolean);
  if (!t.length || !e.x.rows) return "";
  const r = e.x.rows.filter(r => t.some(k => norm(r[2]).includes(k)) && r[3] !== "待补").slice(0, 2);
  return r.length ? `<span class="hit">${esc(r.map(r => r[2]).join("，"))}</span>` : "";
}
function card(e) {
  const wide = e.kind === "set", p = e.img[0];
  let extra = "";
  if (e.kind === "look") extra = `<span>${e.x.img.some(i => i[0].includes("-new")) ? "有新头模，待审" : "头模为旧版v004"}</span>`;
  if (e.kind === "prop" || e.kind === "item") extra = `<span>${e.x.users.length ? esc(e.x.users.slice(0, 4).map(u => u + " " + E.get(person(u)).title).join("，")) + (e.x.users.length > 4 ? "等" + e.x.users.length + "套" : "") : "使用人待补"}</span>`;
  return `<button type="button" class="card" data-open="${e.key}"><span class="pic${e.kind === "crowd" || (e.kind === "prop" && !/look-/.test(p?.[0])) ? " fit" : ""}">${p ? img(p[0], "s", e.title) : '<span class="none">预览图待补</span>'}</span><span class="cap"><b>${esc((e.kind === "look" || e.kind === "crowd" || wide ? e.code + " " : "") + e.title)}</b><span>${esc(e.sub)}</span>${extra}${hit(e)}</span></button>`;
}
const row = e => `<button type="button" class="line" data-open="${e.key}"><b>${esc(e.code)}</b><span>${esc(e.title)}<i>${esc(e.sub)}</i></span></button>`;
function draw() {
  if (document.activeElement !== $("q") || $("q").value.trim() !== S.q.trim()) $("q").value = S.q;
  $("types").innerHTML = TYPES.map(([k, n]) => `<button type="button" class="chip" data-type="${k}" aria-pressed="${S.t.includes(k)}">${n}</button>`).join("");
  $("who").value = S.who; $("ch").value = S.ch; $("set").value = S.set;
  $("rels").innerHTML = S.rel.map(r => `<button type="button" class="chip rel" data-unrel="${r}" aria-label="移除 ${esc(nm(r))}">${esc(E.get(r).kind === "shot" || E.get(r).kind === "scene" ? E.get(r).code : nm(r))} ×</button>`).join("");
  if (S.v === "issues") issues(); else results();
  $("issues").textContent = S.v ? "返回图鉴" : "矛盾与待补";
  detail();
}
function results() {
  last = find();
  const active = S.q.trim() || S.t.length || S.who || S.ch || S.set || S.rel.length;
  $("count").textContent = `${active ? "找到" : "共"} ${last.length} 条`;
  const groups = TYPES.map(([k, n]) => [k, n, last.filter(e => e.type === k)]).filter(g => g[2].length);
  if (!groups.length) { $("main").innerHTML = '<div class="empty">没有找到。换个词，或清除部分条件。</div>'; return; }
  last = groups.flatMap(g => g[2]);
  $("main").innerHTML = groups.map(([k, n, es]) => {
    const text = k === "shot" || k === "scene", lim = shown[k] || (k === "role" ? 99 : text ? 48 : 24), some = es.slice(0, lim);
    return `<section><h2>${n}<small>${es.length}</small></h2><div class="${text ? "list" : k === "set" ? "grid wide" : "grid"}">${some.map(text ? row : card).join("")}</div>${es.length > lim ? `<button type="button" class="more" data-more="${k}">再显示 ${Math.min(96, es.length - lim)} 条，还有 ${es.length - lim} 条</button>` : ""}</section>`;
  }).join("");
}
const ref = r => `<button type="button" class="lk" data-open="${r}">${esc(E.get(r).kind === "shot" || E.get(r).kind === "scene" ? E.get(r).code : nm(r))}</button>`;
function issues() {
  last = [];
  const st = D.stats, noimg = D.props.filter(p => !p.img.length), nob = D.shots.filter(s => !s.cast.length);
  $("count").textContent = `矛盾 ${D.conflicts.length} 条，服化待补 ${D.gaps.length} 条`;
  $("main").innerHTML = `<h2>资料矛盾<small>${D.conflicts.length}</small></h2>` + D.conflicts.map(c => `<div class="issue"><p>${esc(c.text)}</p><p class="mute">依据　${esc(c.src)}</p><p class="mute">处理　${esc(c.todo)}</p><p>${c.refs.map(ref).join("　")}</p></div>`).join("")
  + `<h2>镜头表里没见到的造型<small>${st["待补_未见出场造型"].length}</small></h2><p>${st["待补_未见出场造型"].map(i => ref(person(i))).join("　")}</p>`
  + `<h2>道具预览图待补<small>${noimg.length}</small></h2><p>${noimg.map(p => ref("prop:" + p.id)).join("　")}</p>`
  + `<h2>没有标出人物的镜头<small>${nob.length}</small></h2><p class="mute">多为空镜、道具特写或手部特写，镜头表没有写是谁。</p><div class="shots">${nob.map(s => `<button type="button" class="sh" data-open="shot:${s.id}">${s.id}</button>`).join("")}</div>`
  + `<h2>服装与化妆待补<small>${D.gaps.length}</small></h2><table><tr><th>造型</th><th>缺项</th><th>原因</th></tr>${D.gaps.map(g => `<tr><td>${ref(person(g[0]))}</td><td>${esc(g[2])}</td><td>${esc(g[3])}</td></tr>`).join("")}</table>`;
}

/* 详情 */
const clip = sc => E.get("scene:" + sc).x.mp4 ? `../camera/preview/${sc}.mp4` : "";
const clipNote = sc => (n => n ? n + "。" : "")(E.get("scene:" + sc).x.mn);
const film = (src, t, note) => `<h4>灰模视频</h4><video controls preload="metadata" playsinline src="${src}${t}"></video><p class="mute">${note}　<a href="${src}${t}" target="_blank">单独打开</a></p>`;
const shotBtn = (s, kind) => `<button type="button" class="sh${kind === "推定" || HIDDEN.has(kind) || kind === "相片" ? " g" : ""}" data-open="shot:${s.id}" title="${esc((kind ? KIND[kind] + "　" : "") + s.act)}">${s.id.slice(6)}${kind && kind !== "点名" && kind !== "对白" && kind !== "推定" ? " " + kind : ""}</button>`;
function byScene(pairs) {
  const m = new Map(); for (const [s, k] of pairs) { if (!m.has(s.sc)) m.set(s.sc, []); m.get(s.sc).push(shotBtn(s, k)); }
  return [...m].map(([sc, b]) => { const c = E.get("scene:" + sc); return `<div><button type="button" class="lk" data-open="scene:${sc}">${sc} ${esc(c.title)}</button> <span class="mute">${esc(c.x.ch)}，${b.length}镜</span></div><div class="shots">${b.join("")}</div>`; }).join("") || '<p class="todo">待补，镜头表没有写到</p>';
}
const LEGEND = '<p class="mute">实线为表里点名、对白或排戏表，虚线为推定、画外、相片或只被谈到。</p>';
function whoRow(id, note) { const e = E.get(person(id)), p = e.img[0]; return `<button type="button" class="who" data-open="${e.key}">${p ? img(p[0], "s", "") : '<span class="ph"></span>'}<span><b>${esc(e.code + " " + e.title)}</b> <span class="mute">${esc(e.sub)}</span>${note ? `<span class="src">${esc(note)}</span>` : ""}</span></button>`; }
function body(e) {
  const x = e.x; let h = "";
  if (x.rows) {
    if (e.kind === "look") h += `<p class="mute">${x.h ? `预演身高 ${esc(x.h)} 米，${esc(x.hn)}。` : ""}头模均待审。来源　${esc(x.src)}</p>`;
    else h += `<p class="mute">来源　${esc(x.src)}</p>`;
    for (const c of ["服装", "化妆发型"]) h += `<h4>${c}</h4><dl>${x.rows.filter(r => r[0] === c).map(r => `<dt>${esc(r[1])}</dt><dd>${r[5] ? `<button type="button" class="lk" data-open="${r[5]}">${esc(r[2])}</button>` : `<span class="${r[3] === "待补" ? "todo" : ""}">${esc(r[2])}</span>`}<span class="src">${esc(r[4])}</span></dd>`).join("")}</dl>`;
    const ps = [...new Set([...x.rows.filter(r => r[0] === "道具").map(r => r[5]), ...[...e.adj].filter(a => a.startsWith("prop:") && E.get(a).x.users.includes(x.id))])];
    h += `<h4>道具</h4>${ps.length ? `<dl>${ps.map(p => { const o = E.get(p), r = x.rows.find(r => r[5] === p); return `<dt>${esc(o.sub)}</dt><dd>${ref(p)}<span class="src">${esc(r ? r[4] : o.x.src)}</span></dd>`; }).join("")}</dl>` : '<p class="todo">待补</p>'}`;
    const pairs = D.shots.flatMap(s => s.cast.filter(c => person(c[0]) === e.key).map(c => [s, c[1]]));
    const vis = pairs.filter(p => !HIDDEN.has(p[1])).length;
    h += `<h4>出场　${new Set(pairs.map(p => p[0].sc)).size}场${vis}镜${pairs.length > vis ? `，另有${pairs.length - vis}镜只闻声或只被谈到` : ""}</h4>${pairs.length ? LEGEND : ""}${byScene(pairs)}`;
  } else if (e.kind === "prop") {
    h += `<p class="mute">来源　${esc(x.src)}</p>${x.note ? `<p>${esc(x.note)}</p>` : ""}<h4>使用人</h4>${x.users.map(u => whoRow(u)).join("") || '<p class="todo">待补</p>'}`;
    const ss = D.shots.filter(s => s.props.includes(x.id));
    h += `<h4>出现镜头　${ss.length}</h4>${ss.length ? '<p class="mute">按镜头表文字匹配。虚线为来源清单补充。</p>' : ""}${byScene(ss.map(s => [s, x.ex.includes(s.id) ? "推定" : ""]))}`;
  } else if (e.kind === "item") {
    h += `<p class="mute">来源　见各造型条目</p><h4>用到的造型　${x.users.length}</h4>${x.users.map(u => whoRow(u, E.get(person(u)).x.rows.find(r => r[5] === e.key)?.[4])).join("")}`;
    h += `<h4>出现镜头</h4>${LEGEND}${byScene(D.shots.flatMap(s => { const c = s.cast.find(c => x.users.includes(c[0]) && !HIDDEN.has(c[1])); return c ? [[s, c[1]]] : []; }))}`;
  } else if (e.kind === "set") {
    h += `<p class="mute">${esc(x.st)}。来源　${esc(x.src)}</p><h4>空间</h4><p>${esc(x.space)}</p><h4>道具与可动件</h4><p>${esc(x.props)}</p>`;
    const sc = D.scenes.filter(s => s.sets.includes(x.id));
    h += `<h4>用到的场次　${sc.length}</h4>${sc.map(s => row(E.get("scene:" + s.id))).join("")}`;
    h += group(e, sc.length > 1 || sc[0]?.sets.length > 1 ? "多布景场次按整场统计，未逐镜拆分。" : "");
  } else if (e.kind === "scene") {
    h += `<p class="mute">第${+x.id.slice(0, 2)}章《${esc(x.ch)}》，${x.n}镜，${esc(x.st)}</p><p>${esc(x.chk)}</p><p class="mute">来源　docs/camera/47场灰模进度.csv 第${x.row}行</p>${clip(x.id) ? film(clip(x.id), "", "整场预览，无声，站位含推断，待审。" + clipNote(x.id)) : ""}<p>布景　${x.sets.map(s => ref("set:" + s)).join("　")}</p>${group(e, "")}`;
    h += `<h4>打光与色值</h4>${x.lit.map(([id, tm, key, rest, cs, src, st, lamp]) => `<p>${ref("shot:" + id)}　${esc(tm)}，<b>${esc(st)}</b><br>主光　${esc(key)}<br>其余　${esc(rest)}</p><div class="sw">${cs.map(([n, c]) => `<span><i style="background:${esc(c)}"></i>${esc(n)}<br>${esc(c)}</span>`).join("")}</div><p class="mute">灯位依据　${esc(lamp)}<br>色值来源　${esc(src)}</p>`).join("")}`;
    h += `<h4>镜头　${x.n}</h4>${D.shots.filter(s => s.sc === x.id).map(s => row(E.get("shot:" + s.id))).join("")}`;
  } else {
    h += `<p>${esc(x.chk)}</p><dl><dt>场次</dt><dd>${ref("scene:" + x.sc)} ${esc(E.get("scene:" + x.sc).title)}</dd><dt>布景</dt><dd>${x.sets.map(s => ref("set:" + s)).join("　")}</dd><dt>入点</dt><dd>${x.tc}，${x.len}帧</dd><dt>镜头</dt><dd>${esc([x.size, x.lens && x.lens + "mm", x.move].filter(Boolean).join("，"))}</dd><dt>进度</dt><dd>${esc(x.st)}</dd><dt>线稿</dt><dd>${esc(x.board)}</dd><dt>来源</dt><dd>docs/camera/751镜接续表.csv 第${x.row}行</dd></dl>`;
    h += `<h4>人物</h4>${x.cast.map(c => whoRow(c[0], KIND[c[1]] + (c[2] ? "。" + c[2] : ""))).join("") || '<p class="todo">待补，镜头表没有写是谁</p>'}`;
    if (clip(x.sc)) h += film(clip(x.sc), `#t=${((x.at + .5) / 24).toFixed(2)},${((x.at + x.len) / 24).toFixed(2)}`, "从本镜起播，无声，待审。" + clipNote(x.sc));
    if (x.sp) h += `<p class="mute">对白表记说话人　${esc(x.sp[0].replace(/;/g, "、"))}（逐镜设计_v001.csv 第${x.sp[1]}行）</p>`;
    h += `<h4>道具</h4>${x.props.length ? `<p>${x.props.map(p => ref("prop:" + p)).join("　")}</p>` : '<p class="mute">镜头表没有写到已登记的道具</p>'}`;
  }
  return h;
}
function group(e, note) {
  const p = [...e.adj].filter(a => /^(look|crowd):/.test(a)).sort(), q = [...e.adj].filter(a => a.startsWith("prop:")).sort();
  const how = a => { const id = E.get(a).x.id, ks = new Set(D.shots.filter(s => e.adj.has("shot:" + s.id)).flatMap(s => s.cast.filter(c => c[0] === id).map(c => c[1]))); return [...ks].map(k => KIND[k]).join("，"); };
  return `<h4>人物　${p.length}</h4>${note ? `<p class="mute">${note}</p>` : ""}${p.map(a => whoRow(E.get(a).x.id, how(a))).join("") || '<p class="todo">待补</p>'}<h4>道具　${q.length}</h4><p>${q.map(ref).join("　") || '<span class="todo">待补</span>'}</p>`;
}
let openKey = "";
function detail() {
  const box = $("box"), e = E.get(S.open);
  document.body.classList.toggle("lock", !!e); $("page").inert = !!e;
  if (!e) { if (!box.hidden) { box.hidden = true; box.innerHTML = ""; box.className = ""; openKey = ""; const k = back; back = null; (k && document.querySelector(`#main [data-open="${k}"]`) || $("q")).focus({preventScroll: true}); } return; }
  S.i = Math.min(Math.max(S.i, 0), Math.max(e.img.length - 1, 0));
  if (openKey !== e.key) {
    if (box.hidden) back = e.key;
    openKey = e.key; box.hidden = false; box.className = "";
    box.setAttribute("aria-label", e.title);
    box.innerHTML = `<div class="stage"><div class="view"><button type="button" class="nav p" data-step="-1" aria-label="上一张">‹</button><button type="button" class="nav n" data-step="1" aria-label="下一张">›</button></div><div class="label"></div><div class="thumbs">${e.img.length > 1 ? e.img.map((p, i) => `<button type="button" data-i="${i}" aria-label="第${i + 1}张 ${esc(p[1])}">${img(p[0], "s", "")}</button>`).join("") : ""}</div></div>
    <div class="info"><div class="top"><button type="button" data-item="-1">上一项</button><button type="button" data-item="1">下一项</button><button type="button" data-rel="${e.key}">筛出相关内容</button><button type="button" class="x" data-close>关闭</button></div>
    <h3>${esc(e.kind === "prop" || e.kind === "item" ? e.title : e.code + " " + e.title)}</h3><p class="mute">${esc(e.kind === "shot" ? "" : e.sub)}</p>${(bad[e.key] || []).map(c => `<div class="note">资料有矛盾。${esc(c.text)}</div>`).join("")}${body(e)}</div>`;
    box.scrollTop = 0; box.querySelector("[data-close]").focus({preventScroll: true});
  }
  const p = e.img[S.i], v = box.querySelector(".view");
  v.querySelector("img,p")?.remove();
  v.insertAdjacentHTML("beforeend", p ? img(p[0], "l", e.title + " " + p[1]) : "<p>预览图待补</p>");
  const m = p && D.images[p[0]];
  box.querySelector(".label").textContent = p ? `${p[1]}　${m.v}，${m.s}　${S.i + 1}/${e.img.length}` : "";
  box.querySelectorAll("[data-i]").forEach((b, i) => { b.setAttribute("aria-current", i === S.i); if (i === S.i) b.parentNode.scrollLeft = b.offsetLeft - b.parentNode.clientWidth / 2; });
}
function item(d) { if (!last.length) return; const n = last.findIndex(e => e.key === S.open), k = n < 0 ? 0 : (n + d + last.length) % last.length; go({open: last[k].key, i: 0}, true); return true; }
function step(d) {
  const e = E.get(S.open), n = S.i + d;
  if (n >= 0 && n < e.img.length) return go({i: n}, true);
  if (last.length > 1) { item(d); if (d < 0) go({i: E.get(S.open).img.length - 1}, true); }
  else if (e.img.length) go({i: (n + e.img.length) % e.img.length}, true);
}
const close = () => go({open: "", i: 0});

document.addEventListener("click", ev => {
  const b = ev.target.closest("button"), d = b?.dataset;
  if (!b) { if (ev.target.matches(".view img")) $("box").classList.toggle("zoom"); return; }
  if (d.open) go({open: d.open, i: 0});
  else if (d.type) { shown = {}; go({v: "", t: S.t.includes(d.type) ? S.t.filter(t => t !== d.type) : [...S.t, d.type]}); $("types").querySelector(`[data-type="${d.type}"]`).focus(); }
  else if (d.unrel) go({rel: S.rel.filter(r => r !== d.unrel)});
  else if (d.rel) { shown = {}; go({rel: [...new Set([...S.rel, d.rel])], open: "", i: 0, v: ""}); scrollTo(0, 0); }
  else if (d.more) { shown[d.more] = (shown[d.more] || (d.more === "shot" || d.more === "scene" ? 48 : 24)) + 96; results(); }
  else if (d.step) step(+d.step);
  else if (d.item) item(+d.item);
  else if (d.i) go({i: +d.i}, true);
  else if ("close" in d) close();
  else if (b.id === "clear") { shown = {}; go({q: "", t: [], who: "", ch: "", set: "", rel: [], v: ""}); $("q").focus(); }
  else if (b.id === "issues") { go({v: S.v ? "" : "issues"}); scrollTo(0, 0); }
});
document.addEventListener("keydown", ev => {
  if (!S.open) { if (ev.key === "/" && document.activeElement !== $("q")) { ev.preventDefault(); $("q").focus(); } return; }
  if (ev.key === "Escape") { ev.preventDefault(); if ($("box").classList.contains("zoom")) $("box").classList.remove("zoom"); else close(); }
  else if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") { ev.preventDefault(); (ev.shiftKey ? item : step)(ev.key === "ArrowLeft" ? -1 : 1); }
});
let typing; $("q").addEventListener("input", () => { clearTimeout(typing); typing = setTimeout(() => { shown = {}; go({q: $("q").value, v: ""}, true); }, 120); });
for (const k of ["who", "ch", "set"]) $(k).addEventListener("change", ev => { shown = {}; go({[k]: ev.target.value, v: ""}); });
let sx = null, sy = 0;
$("box").addEventListener("touchstart", ev => { sx = ev.touches.length === 1 && ev.target.closest(".view") ? ev.touches[0].clientX : null; sy = ev.touches[0].clientY; }, {passive: true});
$("box").addEventListener("touchend", ev => { if (sx === null) return; const dx = ev.changedTouches[0].clientX - sx, dy = ev.changedTouches[0].clientY - sy; sx = null; if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy)) step(dx < 0 ? 1 : -1); });
const reload = () => { parse(); draw(); };
addEventListener("popstate", reload); addEventListener("hashchange", reload);

const opt = (v, n) => `<option value="${esc(v)}">${esc(n)}</option>`;
$("who").innerHTML = opt("", "全部角色") + Object.keys(byName).map(n => opt(n, n)).join("") + D.crowds.map(c => opt("crowd:" + c.id, c.id + " " + c.name)).join("");
$("ch").innerHTML = opt("", "全部章节") + [...new Set(D.scenes.map(s => s.ch))].map((c, i) => opt(c, `${i + 1} ${c}`)).join("");
$("set").innerHTML = opt("", "全部布景") + D.sets.map(s => opt(s.id, s.id + " " + s.name)).join("");
const st = D.stats;
$("sum").textContent = `${st["造型"]}套造型，另列19号老年昂热。${st["布景"]}个布景，${st["场次"]}场${st["镜头"]}镜。`;
$("foot").innerHTML = "造型、头模、场景和灰模均待审。服装与化妆依据原画，出场依据镜头表文字，推定处已标明。来源里的“发布包”和“灰模工程包”指本仓库 Releases 的附件，其余目录为制作素材。";
reload();
})();
