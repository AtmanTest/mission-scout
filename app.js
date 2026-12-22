/* Mission Scout — logique sans framework, sans animation. */
(function () {
"use strict";
const D = window.DATA || { jobs: [], generated_at: "", profile: "" };
const CFG = window.MS_CONFIG || {};
const LS_STATE = "ms_state_v1";
const LS_VISIT = "ms_last_visit";

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const hash = (s) => { let h = 5381; for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) >>> 0; return h.toString(36); };

const idOf = (j) => hash(j.url);
const STATUSES = ["nouveau", "verifie", "poste", "relance", "refuse"];
const STATUS_LABEL = { nouveau: "à vérifier", verifie: "vérifié", poste: "postulé", relance: "relance", refuse: "refusé" };

/* ---------- état local ---------- */
let state = {};
try { state = JSON.parse(localStorage.getItem(LS_STATE) || "{}"); } catch (e) { state = {}; }
function saveLocal() { localStorage.setItem(LS_STATE, JSON.stringify(state)); }
function st(id) { if (!state[id]) state[id] = { status: "nouveau", note: "", lettre: null }; return state[id]; }

/* ---------- Supabase (optionnel) ---------- */
const sbOn = () => CFG.SUPABASE_URL && CFG.SUPABASE_ANON_KEY;
async function sbFetch() {
  if (!sbOn()) return;
  const r = await fetch(`${CFG.SUPABASE_URL}/rest/v1/${CFG.TABLE}?select=*`, {
    headers: { apikey: CFG.SUPABASE_ANON_KEY, Authorization: "Bearer " + CFG.SUPABASE_ANON_KEY }
  });
  if (!r.ok) throw new Error("Supabase " + r.status);
  const rows = await r.json();
  for (const row of rows) {
    const s = st(row.id);
    if (row.status) s.status = row.status;
    if (row.note != null) s.note = row.note;
    if (row.lettre) s.lettre = row.lettre;
    if (row.updated_at && row.status === "supprime") s.status = "refuse";
  }
  saveLocal();
}
async function sbUpsert(id) {
  if (!sbOn()) return;
  const s = st(id);
  await fetch(`${CFG.SUPABASE_URL}/rest/v1/${CFG.TABLE}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", apikey: CFG.SUPABASE_ANON_KEY,
               Authorization: "Bearer " + CFG.SUPABASE_ANON_KEY, Prefer: "resolution=merge-duplicates" },
    body: JSON.stringify({ id, status: s.status, note: s.note, lettre: s.lettre, updated_at: new Date().toISOString() })
  });
}

/* ---------- utilitaires ---------- */
const IDF = /île-de-france|ile-de-france|paris|versailles|sèvres|sevres|saint-denis|neuilly|levallois|boulogne|courbevoie|puteaux|issy|montrouge|châtillon|chatillon|suresnes|guidel|guyancourt|velizy|vélizy|rueil|massy|évry|evry|saclay|noisy|saint-cloud| Antony|antony|bagneux|arcueil|castres?\b/i;
function isIdfOrRemote(j) {
  const loc = (j.location || "").toLowerCase();
  const txt = (j.description || "").toLowerCase();
  const remote = /remote|télétravail|teletravail|full distance|100 % distance|100% distance|home office/.test(txt);
  return IDF.test(loc) || /france/i.test(loc) || remote;
}
function ageLabel(j) {
  if (j.age_days == null) return "";
  if (j.age_days === 0) return "aujourd'hui";
  if (j.age_days === 1) return "hier";
  return "il y a " + j.age_days + " j";
}

/* ---------- rendu ---------- */
const lastVisit = +(localStorage.getItem(LS_VISIT) || 0);
localStorage.setItem(LS_VISIT, Date.now());
let open = new Set();

function passes(j) {
  const q = $("#q").value.trim().toLowerCase();
  if (q) {
    const hay = (j.title + " " + j.company + " " + j.location + " " + (j.keywords || []).join(" ")).toLowerCase();
    if (!hay.includes(q)) return false;
  }
  if (j.score < +$("#f-score").value) return false;
  if ($("#f-idf").checked && !isIdfOrRemote(j)) return false;
  const fstat = $("#f-status").value;
  if (fstat && st(idOf(j)).status !== fstat) return false;
  return true;
}

function stats() {
  const counts = { total: D.jobs.length };
  for (const s of STATUSES) counts[s] = 0;
  for (const j of D.jobs) counts[st(idOf(j)).status]++;
  const hi = D.jobs.filter(j => j.score >= 25).length;
  $("#statsbar").innerHTML =
    `<span><b>${counts.total}</b> missions collectées</span>` +
    `<span><b>${hi}</b> score ≥ 25</span>` +
    `<span>à vérifier <b>${counts.nouveau}</b></span>` +
    `<span>vérifié <b>${counts.verifie}</b></span>` +
    `<span>postulé <b>${counts.poste}</b></span>` +
    `<span>relance <b>${counts.relance}</b></span>` +
    `<span>refusé <b>${counts.refuse}</b></span>`;
}

function lettreOf(j) {
  const s = st(idOf(j));
  return s.lettre || j.lettre || fallbackLettre(j);
}
function fallbackLettre(j) {
  return `Bonjour,\n\nVotre mission « ${j.title} » (${j.company}) correspond à mon cœur de métier : ${j.keywords ? j.keywords.slice(0,3).join(", ") : "tests et recette fonctionnelle"}. Je suis ingénieur QA senior freelance (SASU, facturation directe), 15 ans de recette dont 3 ans à la BRED sur un projet bancaire réglementaire (Jira, Xray, SQL) et 5 ans chez Accor comme Mobile QA Lead (iOS/Android, 100+ pays).\n\nDisponible immédiatement, je peux commencer sous une semaine et rejoindre un premier échange téléphonique dès aujourd'hui.\n\nCordialement,\nThasin Jahangir\nthasin@live.com · 07 69 78 72 13`;
}

function row(j) {
  const id = idOf(j);
  const s = st(id);
  const sc = j.score >= 25 ? "hi" : j.score >= 15 ? "mid" : "lo";
  const fresh = j.epoch && lastVisit && j.epoch > lastVisit ? '<span class="new">NOUVEAU</span>' : "";
  const isNew = s.status === "nouveau";
  const pin = isNew ? "pinned-nouveau" : "p-" + s.status;
  const expanded = open.has(id);
  return `
  <article class="job ${pin}" data-id="${id}">
    <div class="jrow" data-toggle="${id}">
      <div class="score ${sc}">${Math.min(99, Math.round(j.score))}</div>
      <div class="jmain">
        <div class="jtitle">${esc(j.title)}${fresh}</div>
        <div class="jmeta">${esc(j.company)} · ${esc(j.location || "—")} · ${ageLabel(j)}${j.tjm ? " · " + esc(j.tjm) + " €/" + "j" : ""} · ${esc(j.source)}</div>
      </div>
      <div class="jright">
        <select class="status" data-status="${id}" title="Statut">
          ${STATUSES.map(x => `<option value="${x}" ${s.status===x?"selected":""}>${STATUS_LABEL[x]}</option>`).join("")}
        </select>
        <span>${expanded ? "▲" : "▼"}</span>
      </div>
    </div>
    ${expanded ? body(j, s, id) : ""}
  </article>`;
}

function body(j, s, id) {
  const kw = (j.keywords || []).map(k => `<li>${esc(k)}</li>`).join("");
  const raison = j.raison ? `<div class="reason"><b>Pourquoi toi :</b> ${esc(j.raison)}</div>` : "";
  const pitch = j.pitch ? `<div><h3>Pitch d'accroche</h3><div class="pitch">${esc(j.pitch)}</div></div>` : "";
  return `
  <div class="jbody">
    <div class="col-src">${raison}</div>
    <div>
      <h3>Description de l'offre</h3>
      <div class="desc">${esc(j.description || "")}</div>
      <ul class="kw">${kw}</ul>
    </div>
    <div>
      ${pitch}
      <h3 style="margin-top:.6rem">Lettre pré-rédigée (modifiable)</h3>
      <textarea class="lettre note" data-lettre="${id}">${esc(lettreOf(j))}</textarea>
      <h3 style="margin-top:.6rem">Mes notes</h3>
      <textarea class="note" data-note="${id}" placeholder="contact, date d'échange, retour…">${esc(s.note || "")}</textarea>
      <div class="actions">
        <a class="btn primary" href="${esc(j.url)}" target="_blank" rel="noopener">Ouvrir l'offre ↗</a>
        <button data-copy="lettre:${id}">Copier la lettre</button>
        ${j.pitch ? `<button data-copy="pitch:${id}">Copier le pitch</button>` : ""}
      </div>
    </div>
  </div>`;
}

function render() {
  const jobs = D.jobs.filter(passes);
  $("#count").textContent = jobs.length + " affichée(s)";
  $("#list").innerHTML = jobs.map(row).join("") || '<p>Aucune offre avec ces filtres.</p>';
  stats();
  $("#foot").textContent = "Données générées le " + (D.generated_at || "?") + " · " + D.jobs.length + " offres";
}

/* ---------- interactions ---------- */
$("#list").addEventListener("click", (e) => {
  const t = e.target.closest("[data-toggle]");
  if (t) { const id = t.dataset.toggle; open.has(id) ? open.delete(id) : open.add(id); render(); return; }
  const c = e.target.closest("[data-copy]");
  if (c) {
    const [kind, id] = c.dataset.copy.split(":");
    const j = D.jobs.find(x => idOf(x) === id);
    const txt = kind === "pitch" ? (j.pitch || "") : lettreOf(j);
    navigator.clipboard.writeText(txt).then(() => {
      const span = document.createElement("span");
      span.className = "copied"; span.textContent = "copié ✓";
      c.parentNode.appendChild(span); setTimeout(() => span.remove(), 1500);
    });
  }
});
$("#list").addEventListener("change", async (e) => {
  const sel = e.target.closest("[data-status]");
  if (sel) {
    const id = sel.dataset.status; st(id).status = sel.value; saveLocal(); render();
    try { await sbUpsert(id); } catch (err) { console.warn("sync supabase:", err); }
    return;
  }
  const note = e.target.closest("[data-note]");
  if (note) { const id = note.dataset.note; st(id).note = note.value; saveLocal(); try { await sbUpsert(id); } catch (e2) {} return; }
  const l = e.target.closest("[data-lettre]");
  if (l) { const id = l.dataset.lettre; st(id).lettre = l.value; saveLocal(); try { await sbUpsert(id); } catch (e2) {} }
});
for (const sel of ["#q", "#f-score", "#f-idf", "#f-status"]) $(sel).addEventListener("input", render);

/* liens directs */
$("#direct-links").innerHTML = [
  ["LinkedIn — missions QA IDF (à parcourir À LA MAIN, jamais de bot)", "https://www.linkedin.com/jobs/search/?keywords=ing%C3%A9nieur%20test%20QA&location=Paris%2C%20France&f_TPR=r604800&f_JT=C"],
  ["Free-Work — recherche test/QA", "https://www.free-work.com/fr/tech-it/jobs?query=test"],
  ["Welcome to the Jungle — freelance QA", "https://www.welcometothejungle.com/fr/jobs?query=QA&refinementList%5Bcontract_type%5D%5B%5D=freelance&refinementList%5Blocations%5D%5B%5D=Paris"],
  ["HelloWork — type freelance", "https://www.hellowork.com/fr-fr/emploi/recherche.html?k=ing%C3%A9nieur+test&ty=FRE"],
  ["LeHibou — annonces freelance IT", "https://www.lehibou.com/fr/recherche/annonces"],
  ["Comet — missions (profil requis)", "https://app.comet.co"],
  ["Malt — profil à pousser (15 ans QA banque)", "https://www.malt.fr"],
  ["Cleantix — jobs tech", "https://cleantix.com/fr/jobs?searchapi_q=test"]
].map(([l, u]) => `<li><a href="${u}" target="_blank" rel="noopener">${l}</a></li>`).join("");

/* ---------- init ---------- */
$("#sub-title").textContent = (D.profile || "QA Senior · freelance SASU") + " · données " + (D.generated_at || "");
(async () => {
  if (sbOn()) {
    try { await sbFetch(); $("#sync-state").textContent = "Supabase connecté ✓"; $("#sync-state").classList.add("on"); }
    catch (e) { $("#sync-state").textContent = "Supabase KO — local uniquement"; }
  } else {
    $("#sync-state").textContent = "Local (localStorage) — Supabase non configuré";
  }
  render();
})();
})();
