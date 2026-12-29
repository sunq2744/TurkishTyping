(function () {
  const cfg = window.SITE_CONFIG || {};
  const repoUrl = `https://github.com/${cfg.GITHUB_OWNER || "sunq2744"}/${cfg.GITHUB_REPO || "TurkishTyping"}`;

  // Physical KeyboardEvent.code -> Turkish Q lowercase / uppercase mapping
  const TR_Q_MAP = {
    Digit1: ["1", "!"], Digit2: ["2", "'"], Digit3: ["3", "^"], Digit4: ["4", "+"], Digit5: ["5", "%"],
    Digit6: ["6", "&"], Digit7: ["7", "/"], Digit8: ["8", "("], Digit9: ["9", ")"], Digit0: ["0", "="],
    KeyQ: ["q", "Q"], KeyW: ["w", "W"], KeyE: ["e", "E"], KeyR: ["r", "R"], KeyT: ["t", "T"],
    KeyY: ["y", "Y"], KeyU: ["u", "U"], KeyI: ["ı", "I"], KeyO: ["o", "O"], KeyP: ["p", "P"],
    BracketLeft: ["ğ", "Ğ"], BracketRight: ["ü", "Ü"],
    KeyA: ["a", "A"], KeyS: ["s", "S"], KeyD: ["d", "D"], KeyF: ["f", "F"], KeyG: ["g", "G"],
    KeyH: ["h", "H"], KeyJ: ["j", "J"], KeyK: ["k", "K"], KeyL: ["l", "L"],
    Semicolon: ["ş", "Ş"], Quote: ["i", "İ"],
    KeyZ: ["z", "Z"], KeyX: ["x", "X"], KeyC: ["c", "C"], KeyV: ["v", "V"], KeyB: ["b", "B"],
    KeyN: ["n", "N"], KeyM: ["m", "M"], Comma: ["ö", "Ö"], Period: ["ç", "Ç"], Slash: [".", ":"],
    Space: [" ", " "],
  };

  const KB_ROWS = [
    ["q", "w", "e", "r", "t", "y", "u", "ı", "o", "p", "ğ", "ü"],
    ["a", "s", "d", "f", "g", "h", "j", "k", "l", "ş", "i"],
    ["z", "x", "c", "v", "b", "n", "m", "ö", "ç", "."],
  ];
  const ALL_TR_29 = "qwertyuıopğüasdfghjklşizxcvbnmöç";

  const TIERS = {
    starter:      { name: "🌱 Başlangıç", vAcc: 94, vCpm: 0,   bAcc: 96,   bCpm: 80,  wk: 94, bonusCpm: 40,  bonusAcc: 90 },
    beginner:     { name: "🍀 Temel",     vAcc: 95, vCpm: 75,  bAcc: 97,   bCpm: 130, wk: 95, bonusCpm: 65,  bonusAcc: 92 },
    intermediate: { name: "🌿 Orta",      vAcc: 95, vCpm: 130, bAcc: 97.5, bCpm: 220, wk: 95, bonusCpm: 110, bonusAcc: 94 },
    advanced:     { name: "🔥 İleri",     vAcc: 96, vCpm: 180, bAcc: 98,   bCpm: 300, wk: 96, bonusCpm: 150, bonusAcc: 95 },
    master:       { name: "👑 Usta %1",   vAcc: 97, vCpm: 240, bAcc: 98.5, bCpm: 400, wk: 97, bonusCpm: 200, bonusAcc: 96 },
  };

  // Full 13-Stage Cumulative Curriculum (matching Desktop App!)
  const STAGES = [
    { no: 1, title: "1. Orta Sıra (Sol 4 → Sağ 4 → 8 → +İ)", acts: [
      { key: "s1_l4", name: "Orta Sıra Sol 4 (A S D F)", kind: "drill", chars: "asdf" },
      { key: "s1_r4", name: "Orta Sıra Sağ 4 (J K L Ş)", kind: "drill", chars: "jklş" },
      { key: "s1_b8", name: "Orta Sıra 8 Tuş Karışık", kind: "drill", chars: "asdfjklş" },
      { key: "s1_rp", name: "Sağ Serçe Parmak (Ş İ)", kind: "drill", chars: "şi" },
      { key: "s1_all", name: "Orta Sıra Tüm Tuşlar (+G H İ)", kind: "drill", chars: "asdfghjklşi" },
    ]},
    { no: 2, title: "2. Orta Sıra Gerçek Kelimeler", acts: [
      { key: "s2_w", name: "Orta Sıra Gerçek Türkçe Kelimeler", kind: "words", allowed: "asdfghjklşi" },
    ]},
    { no: 3, title: "3. Merkez 6 Tuş (T·G·B / Y·H·N)", acts: [
      { key: "s3_l3", name: "Merkez Sol İşaret (T G B)", kind: "drill", chars: "tgb" },
      { key: "s3_r3", name: "Merkez Sağ İşaret (Y H N)", kind: "drill", chars: "yhn" },
      { key: "s3_c6", name: "Merkez 6 Tuş Karışık (T Y G H B N)", kind: "drill", chars: "tyghbn" },
      { key: "s3_ret", name: "F/J Temel Sıra Dönüşü", kind: "drill", chars: "fjtyghbn" },
    ]},
    { no: 4, title: "4. Orta+Üst Kademeli (Sol 8 → Sağ 8 → 16 → +TYGHBN)", acts: [
      { key: "s4_l8", name: "Orta+Üst Sol 8 (A S D F + Q W E R)", kind: "drill", chars: "asdfqwer" },
      { key: "s4_r8", name: "Orta+Üst Sağ 8 (J K L Ş + U I O P)", kind: "drill", chars: "jklşuıop" },
      { key: "s4_16", name: "Orta 8 + Üst 8 Karışık (16 Tuş)", kind: "drill", chars: "asdfjklşqweruıop" },
      { key: "s4_22", name: "Orta 8 + Üst 8 + TYGHBN (22 Tuş)", kind: "drill", chars: "asdfjklşqweruıoptyghbn" },
      { key: "s4_rp", name: "Üst Sağ Serçe (Ğ Ü)", kind: "drill", chars: "ğü" },
      { key: "s4_all", name: "Orta+Üst Tüm Tuşlar", kind: "drill", chars: "asdfghjklşiqwertyuıopğü" },
    ]},
    { no: 5, title: "5. Orta+Üst Gerçek Kelimeler", acts: [
      { key: "s5_w", name: "Orta+Üst Birleşik Türkçe Kelimeler", kind: "words", allowed: "asdfghjklşiqwertyuıopğü" },
    ]},
    { no: 6, title: "6. Orta+Alt Kademeli (Sol 8 → Sağ 8 → 16 → +TYGHBN)", acts: [
      { key: "s6_l8", name: "Orta+Alt Sol 8 (A S D F + Z X C V)", kind: "drill", chars: "asdfzxcv" },
      { key: "s6_r8", name: "Orta+Alt Sağ 8 (J K L Ş + M Ö Ç .)", kind: "drill", chars: "jklşmöç." },
      { key: "s6_16", name: "Orta 8 + Alt 8 Karışık (16 Tuş)", kind: "drill", chars: "asdfjklşzxcvmöç." },
      { key: "s6_22", name: "Orta 8 + Alt 8 + TYGHBN (22 Tuş)", kind: "drill", chars: "asdfjklşzxcvmöç.tyghbn" },
      { key: "s6_all", name: "Orta+Alt Tüm Tuşlar", kind: "drill", chars: "asdfghjklşizxcvbnmöç." },
    ]},
    { no: 7, title: "7. Orta+Alt Gerçek Kelimeler", acts: [
      { key: "s7_w", name: "Orta+Alt Birleşik Türkçe Kelimeler", kind: "words", allowed: "asdfghjklşizxcvbnmöç" },
    ]},
    { no: 8, title: "8. Tüm Klavye Karışık Kelimeler", acts: [
      { key: "s8_short", name: "Kısa Türkçe Kelimeler (2–5 harf)", kind: "words", allowed: ALL_TR_29, len: "short" },
      { key: "s8_long", name: "Orta & Uzun Türkçe Kelimeler (6+ harf)", kind: "words", allowed: ALL_TR_29, len: "long" },
    ]},
    { no: 9, title: "9. Türkçe Özel Harfler & Sol/Sağ El Dengesi", acts: [
      { key: "s9_pairs", name: "Karışan Çiftler (İ/I Ö/O Ü/U Ç/C Ş/S Ğ/G)", kind: "drill", chars: "iıoöuücçsşgğ" },
      { key: "s9_tr7", name: "Türkçe 7 Özel Harf (ç ğ ı i ö ş ü)", kind: "drill", chars: "çğıiöşü" },
      { key: "s9_lh", name: "Sol El Tam Güçlendirme", kind: "drill", chars: "qwertasdfgzxcvb" },
      { key: "s9_rh", name: "Sağ El Tam Güçlendirme", kind: "drill", chars: "yuıopğühjklşinmöç" },
      { key: "s9_w", name: "Özel Harfli Türkçe Kelimeler", kind: "words", allowed: ALL_TR_29, mustHave: "çğıöşü" },
    ]},
    { no: 10, isBonus: true, title: "10. ⭐ Bonus: Sayılar & Büyük Harf (Mezuniyet Dışı)", acts: [
      { key: "s10_num", name: "Üst Sıra Sayılar (1–0)", kind: "drill", chars: "1234567890" },
      { key: "s10_up", name: "Türkçe Büyük Harfler (İ I Ğ Ü Ş Ö Ç)", kind: "drill", chars: "İIĞÜŞÖÇASDFJKL" },
    ]},
    { no: 11, title: "11. Kısa Türkçe Cümleler", acts: [
      { key: "s11_s", name: "Günlük Kısa Cümleler", kind: "sentences", count: 4 },
    ]},
    { no: 12, title: "12. Uzun Paragraflar", acts: [
      { key: "s12_p", name: "Akıcı Uzun Paragraf Pratiği", kind: "sentences", count: 7 },
    ]},
    { no: 13, title: "13. 🏛️ Sertifika & Zabıt Katipliği Kör Sınavı", acts: [
      { key: "s13_1m", name: "1 Dakikalık Kör Yazım Testi", kind: "exam", sec: 60 },
      { key: "s13_3m", name: "3 Dakikalık Zabıt Katipliği Sınavı", kind: "exam", sec: 180 },
      { key: "s13_5m", name: "5 Dakikalık Usta Sertifika Sınavı", kind: "exam", sec: 300 },
    ]},
  ];

  const BADGE_DEFS = [
    { id: "first_step", title: "🌟 İlk Adım", desc: "İlk çalışmanı tamamladın" },
    { id: "perfect_100", title: "💎 Kusursuz %100", desc: "40+ vuruşta 0 hata" },
    { id: "precision_99", title: "🎯 Keskin Nişancı", desc: "40+ vuruşta %99+ doğruluk" },
    { id: "blind_1", title: "🥈 İlk Gümüş Madalya", desc: "İlk kez gizli modu açtın" },
    { id: "gold_1", title: "🥇 İlk Altın Madalya", desc: "İlk kez kör yazımla geçtin" },
    { id: "blind_10", title: "🙈 Kör Yazım Ustası", desc: "10+ Altın madalya kazan" },
    { id: "speed_150", title: "⚡ Hızlı Parmaklar", desc: "150+ V/dk & %96+ doğruluk" },
    { id: "speed_200", title: "⚡ Fırtına 200", desc: "200+ V/dk & %97+ doğruluk" },
    { id: "speed_250", title: "🚀 Turbo 250", desc: "250+ V/dk & %98+ doğruluk" },
    { id: "speed_300", title: "🏆 Efsane 300", desc: "300+ V/dk & %98+ doğruluk" },
    { id: "speed_400", title: "👑 İlk %1 (400 V/dk)", desc: "400+ V/dk & %98.5+ doğruluk" },
    { id: "tr7_artisan", title: "🇹🇷 Türkçe 7 Harf Ustası", desc: "ç ğ ı i ö ş ü tümü ≥%97" },
    { id: "zero_weak", title: "🛡️ Zayıf Tuş Yok", desc: "29 harfin tamamı ≥%95" },
    { id: "bonus_sym", title: "🔢 Bonus Sayı Ustası", desc: "10. Aşama tüm Altın madalyalar" },
    { id: "keys_1k", title: "💪 1.000 Vuruş", desc: "Toplam 1.000 tuş vuruşu" },
    { id: "keys_10k", title: "🔥 10.000 Vuruş Emeği", desc: "Toplam 10.000 tuş vuruşu" },
    { id: "sessions_10", title: "📅 10 Oturum Azmi", desc: "10 pratik oturumu tamamla" },
    { id: "grit_5", title: "🔄 Vazgeçmeyen Azim", desc: "Bir dersi 5+ denemede Altın yap" },
    { id: "exam_3m", title: "🏛️ Katiplik Sınavı", desc: "3 dk kör sınavı tamamla" },
    { id: "course_grad", title: "🎓 Kurs Mezunu", desc: "Zorunlu tüm aşamalarda Altın" },
  ];

  // Persistent state in localStorage
  const STORE_KEY = "km_web_v2_state";
  function loadState() {
    try {
      const s = JSON.parse(localStorage.getItem(STORE_KEY) || "{}");
      return {
        tier: s.tier || "starter",
        medals: s.medals || {},
        charStats: s.charStats || {}, // ch -> {tot, ok}
        badges: Array.isArray(s.badges) ? s.badges : [],
        totalKeys: Number(s.totalKeys || 0),
        sessions: Number(s.sessions || 0),
      };
    } catch {
      return { tier: "starter", medals: {}, charStats: {}, badges: [], totalKeys: 0, sessions: 0 };
    }
  }
  let state = loadState();
  function saveState() { localStorage.setItem(STORE_KEY, JSON.stringify(state)); }

  // Web Audio API zero-latency buffer cache
  let audioCtx = null;
  const audioBufs = {};
  async function loadAudioBuffer(url) {
    if (!url || url === "silent" || audioBufs[url]) return;
    try {
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const res = await fetch(url);
      const arr = await res.arrayBuffer();
      audioBufs[url] = await audioCtx.decodeAudioData(arr);
    } catch {}
  }
  function playFastSound(url) {
    if (!url || url === "silent") return;
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === "suspended") audioCtx.resume().catch(() => {});
    const buf = audioBufs[url];
    if (buf) {
      const src = audioCtx.createBufferSource();
      src.buffer = buf;
      const gain = audioCtx.createGain();
      gain.gain.value = 0.78;
      src.connect(gain);
      gain.connect(audioCtx.destination);
      src.start(0);
    } else {
      loadAudioBuffer(url);
    }
  }

  // Load 1,500-word Turkish corpus
  let corpus = { words: [], sentences: [] };
  fetch("data/web_corpus.json")
    .then((r) => r.json())
    .then((d) => {
      if (d && Array.isArray(d.words)) corpus = d;
      startRound(null);
    })
    .catch(() => startRound(null));

  // DOM refs
  const selStage = document.getElementById("sel-stage");
  const selAct = document.getElementById("sel-act");
  const selTier = document.getElementById("sel-tier");
  const selSound = document.getElementById("sel-sound");
  const selInput = document.getElementById("sel-input");
  const selMeaning = document.getElementById("sel-meaning");
  const btnBlind = document.getElementById("btn-blind-toggle");
  const promptBox = document.getElementById("prompt-box");
  const pauseMask = document.getElementById("pause-mask");
  const kbWrap = document.getElementById("kb-wrap");
  const meaningStrip = document.getElementById("meaning-strip");

  // Build visual keyboards (Practice + Heatmap)
  KB_ROWS.forEach((row, rIdx) => {
    kbWrap.querySelector(`.kb-row[data-row="${rIdx}"]`).innerHTML =
      row.map((ch) => `<span class="kb-key" data-ch="${ch}">${ch.toUpperCase()}</span>`).join("");
    document.querySelector(`#heatmap-kb .kb-row[data-hrow="${rIdx}"]`).innerHTML =
      row.map((ch) => `<span class="kb-key" data-hch="${ch}"><span>${ch.toUpperCase()}</span><small>—</small></span>`).join("");
  });

  // Populate stages dropdown
  STAGES.forEach((st) => {
    const opt = document.createElement("option");
    opt.value = String(st.no);
    opt.textContent = st.title;
    selStage.appendChild(opt);
  });
  selTier.value = state.tier;

  let curStageObj = STAGES[0];
  let curActObj = STAGES[0].acts[0];
  let targetText = "";
  let wordMetaMap = {}; // word -> {en, ko}
  let cursor = 0;
  let startedAt = null;
  let pausedAt = null;
  let pausedTotalMs = 0;
  let isPaused = false;
  let finished = false;
  let errors = 0;
  let totalKeys = 0;
  let isBlind = false;
  let timeLimitSec = 0;
  let timerId = null;
  let sessionKeyStats = {};

  function populateActivities() {
    curStageObj = STAGES.find((s) => String(s.no) === selStage.value) || STAGES[0];
    selAct.innerHTML = "";
    curStageObj.acts.forEach((a) => {
      const id = `${curStageObj.no}:${a.key}`;
      const m = (state.medals[id] || {}).medal || "none";
      const ic = m === "gold" ? "🥇 " : m === "silver" ? "🥈 " : "⬜ ";
      const opt = document.createElement("option");
      opt.value = a.key;
      opt.textContent = ic + a.name;
      selAct.appendChild(opt);
    });
    curActObj = curStageObj.acts[0];
  }

  function trLow(s) { return s.replace(/İ/g, "i").replace(/I/g, "ı").toLowerCase(); }

  function buildLessonText(act) {
    wordMetaMap = {};
    if (act.kind === "drill") {
      const arr = Array.from(act.chars);
      let out = "";
      let prev = "";
      for (let i = 0; i < 48; i++) {
        let c = arr[Math.floor(Math.random() * arr.length)];
        if (arr.length > 1 && c === prev) c = arr[(arr.indexOf(c) + 1) % arr.length];
        out += c;
        prev = c;
        if ((i + 1) % 6 === 0 && i + 1 < 48) out += " ";
      }
      return out;
    }
    if (act.kind === "words") {
      const allowed = new Set(Array.from(act.allowed || ALL_TR_29));
      const mustSet = act.mustHave ? new Set(Array.from(act.mustHave)) : null;
      let pool = (corpus.words || []).filter((it) => {
        const lw = trLow(it.w);
        if (act.len === "short" && lw.length > 5) return false;
        if (act.len === "long" && lw.length < 6) return false;
        for (const c of lw) if (!allowed.has(c)) return false;
        if (mustSet && !Array.from(lw).some((c) => mustSet.has(c))) return false;
        return true;
      });
      if (pool.length < 8) pool = (corpus.words || []).slice(0, 60);
      const chosen = [];
      for (let i = 0; i < 20; i++) {
        const pick = pool[Math.floor(Math.random() * pool.length)];
        if (!pick) break;
        chosen.push(pick.w);
        wordMetaMap[pick.w] = { en: pick.en || "", ko: pick.ko || "" };
      }
      return chosen.join(" ") || "merhaba dünya türkiye istanbul";
    }
    const sents = (corpus.sentences && corpus.sentences.length)
      ? corpus.sentences
      : ["Türkçe Q klavyede on parmak yazmak düzenli çalışma ile hızla gelişir."];
    const cnt = act.kind === "exam" ? 10 : (act.count || 4);
    const out = [];
    for (let i = 0; i < cnt; i++) out.push(sents[Math.floor(Math.random() * sents.length)]);
    return out.join(" ");
  }

  function updateGoalUI() {
    const id = `${curStageObj.no}:${curActObj.key}`;
    const t = TIERS[selTier.value];
    const rec = state.medals[id] || { medal: "none" };
    const m = rec.medal || "none";
    document.getElementById("medal-status").textContent =
      m === "gold" ? `🥇 Altın (${rec.bestCpm || 0} V/dk · %${rec.bestAcc || 0})`
      : m === "silver" ? `🥈 Gümüş (Gizli Mod Hazır)` : "⬜ Henüz Madalya Yok";

    if (curStageObj.isBonus) {
      document.getElementById("goal-text").textContent =
        `⭐ Bonus (Mezuniyet Dışı) — Önerilen: ≥${t.bonusCpm} V/dk · ≥%${t.bonusAcc}`;
    } else if (isBlind) {
      document.getElementById("goal-text").textContent =
        `🎯 ${t.name} Gizli → 🥇 Altın: ≥${t.bCpm} V/dk · ≥%${t.bAcc} (Zayıf tuş ≥%${t.wk})`;
    } else {
      const cp = t.vCpm > 0 ? ` · ≥${t.vCpm} V/dk` : "";
      document.getElementById("goal-text").textContent =
        `🎯 ${t.name} Görünür → 🥈 Gizli Aç: ≥%${t.vAcc}${cp} (Zayıf tuş ≥%${t.wk})`;
    }
    btnBlind.textContent = isBlind ? "🙈 Klavye: Gizli" : "👁 Klavye: Görünür";
    kbWrap.classList.toggle("hidden-kb", isBlind);
  }

  function updateMeaningStrip() {
    const mMode = selMeaning.value;
    if (curActObj.kind !== "words" || mMode === "off") {
      meaningStrip.hidden = true;
      return;
    }
    // Find current word around cursor
    let start = targetText.lastIndexOf(" ", cursor - 1) + 1;
    let end = targetText.indexOf(" ", cursor);
    if (end < 0) end = targetText.length;
    const w = targetText.slice(start, end);
    const meta = wordMetaMap[w];
    if (!meta || (!meta.en && !meta.ko)) {
      meaningStrip.hidden = true;
      return;
    }
    const parts = [];
    if ((mMode === "en" || mMode === "en_ko") && meta.en) parts.push(`EN: ${meta.en}`);
    if ((mMode === "ko" || mMode === "en_ko") && meta.ko) parts.push(`KO: ${meta.ko}`);
    if (parts.length) {
      meaningStrip.textContent = `📖 ${w}  —  ${parts.join("  |  ")}`;
      meaningStrip.hidden = false;
    } else {
      meaningStrip.hidden = true;
    }
  }

  function renderPrompt() {
    const done = targetText.slice(0, cursor);
    const cur = targetText[cursor] || "";
    const rem = targetText.slice(cursor + 1);
    const esc = (s) => s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
    promptBox.innerHTML =
      `<span class="ch-ok">${esc(done)}</span>` +
      (cur ? `<span class="ch-cur">${cur === " " ? "␣" : esc(cur)}</span>` : "") +
      `<span class="ch-rem">${esc(rem)}</span>`;

    kbWrap.querySelectorAll(".kb-key.target").forEach((el) => el.classList.remove("target"));
    if (cur) {
      const low = trLow(cur);
      const keyEl = kbWrap.querySelector(`.kb-key[data-ch="${CSS.escape(low)}"]`);
      if (keyEl) keyEl.classList.add("target");
    }
    updateMeaningStrip();
  }

  function getActiveSec() {
    if (!startedAt) return 0;
    const now = isPaused ? pausedAt : performance.now();
    return Math.max(0.2, (now - startedAt - pausedTotalMs) / 1000);
  }

  function updateMetrics() {
    const sec = getActiveSec();
    const cpm = sec > 0 ? Math.round((cursor / sec) * 60) : 0;
    const wpm = (cpm / 5).toFixed(1);
    const acc = totalKeys > 0 ? (((totalKeys - errors) / totalKeys) * 100).toFixed(1) : "100.0";
    document.getElementById("m-cpm").textContent = String(cpm);
    document.getElementById("m-wpm").textContent = wpm;
    document.getElementById("m-acc").textContent = `${acc}%`;
    document.getElementById("m-err").textContent = String(errors);

    const showSec = timeLimitSec > 0 ? Math.max(0, timeLimitSec - Math.floor(sec)) : Math.floor(sec);
    document.getElementById("m-time").textContent =
      `${String(Math.floor(showSec / 60)).padStart(2, "0")}:${String(showSec % 60).padStart(2, "0")}`;

    if (timeLimitSec > 0 && startedAt && !isPaused && sec >= timeLimitSec && !finished) {
      finishSession();
    }
  }

  function setPaused(p) {
    if (finished || isPaused === p) return;
    isPaused = p;
    if (p) {
      pausedAt = performance.now();
      pauseMask.hidden = false;
    } else {
      if (pausedAt) pausedTotalMs += performance.now() - pausedAt;
      pausedAt = null;
      pauseMask.hidden = true;
      promptBox.focus();
    }
  }

  function startRound(forceBlind = null) {
    clearInterval(timerId);
    const id = `${curStageObj.no}:${curActObj.key}`;
    if (forceBlind !== null) isBlind = forceBlind;
    else if (curStageObj.no === 13) isBlind = true;
    else isBlind = ["silver", "gold"].includes((state.medals[id] || {}).medal);

    timeLimitSec = curActObj.kind === "exam" ? (curActObj.sec || 180) : 0;
    targetText = buildLessonText(curActObj);
    cursor = 0;
    startedAt = null;
    pausedAt = null;
    pausedTotalMs = 0;
    isPaused = false;
    finished = false;
    errors = 0;
    totalKeys = 0;
    sessionKeyStats = {};
    pauseMask.hidden = true;
    document.getElementById("result-banner").hidden = true;
    updateGoalUI();
    renderPrompt();
    updateMetrics();
    timerId = setInterval(updateMetrics, 250);
    promptBox.focus();
  }

  function unlockBadge(id) {
    if (!state.badges.includes(id)) state.badges.push(id);
  }

  function evaluateBadges(cpm, acc) {
    unlockBadge("first_step");
    if (totalKeys >= 40 && errors === 0) unlockBadge("perfect_100");
    if (totalKeys >= 40 && acc >= 99) unlockBadge("precision_99");
    if (cpm >= 150 && acc >= 96) unlockBadge("speed_150");
    if (cpm >= 200 && acc >= 97) unlockBadge("speed_200");
    if (cpm >= 250 && acc >= 98) unlockBadge("speed_250");
    if (cpm >= 300 && acc >= 98) unlockBadge("speed_300");
    if (cpm >= 400 && acc >= 98.5) unlockBadge("speed_400");
    if (state.totalKeys >= 1000) unlockBadge("keys_1k");
    if (state.totalKeys >= 10000) unlockBadge("keys_10k");
    if (state.sessions >= 10) unlockBadge("sessions_10");
    if (curActObj.key === "s13_3m") unlockBadge("exam_3m");

    const allM = Object.values(state.medals);
    const golds = allM.filter((m) => m.medal === "gold").length;
    if (allM.some((m) => m.medal === "silver" || m.medal === "gold")) unlockBadge("blind_1");
    if (golds >= 1) unlockBadge("gold_1");
    if (golds >= 10) unlockBadge("blind_10");
    if (allM.some((m) => m.medal === "gold" && (m.attempts || 0) >= 5)) unlockBadge("grit_5");

    const bonusOk = STAGES.find((s) => s.no === 10).acts.every((a) => (state.medals[`10:${a.key}`] || {}).medal === "gold");
    if (bonusOk) unlockBadge("bonus_sym");

    const tr7Ok = Array.from("çğıiöşü").every((c) => {
      const st = state.charStats[c];
      return st && st.tot >= 10 && (st.ok / st.tot) * 100 >= 97;
    });
    if (tr7Ok) unlockBadge("tr7_artisan");

    const all29Ok = Array.from(ALL_TR_29).every((c) => {
      const st = state.charStats[c];
      return st && st.tot >= 5 && (st.ok / st.tot) * 100 >= 95;
    });
    if (all29Ok) unlockBadge("zero_weak");

    const gradOk = STAGES.filter((s) => !s.isBonus).every((s) =>
      s.acts.every((a) => (state.medals[`${s.no}:${a.key}`] || {}).medal === "gold")
    );
    if (gradOk) unlockBadge("course_grad");
  }

  function finishSession() {
    finished = true;
    clearInterval(timerId);
    updateMetrics();
    const sec = Math.max(1, getActiveSec());
    const cpm = Math.round((cursor / sec) * 60);
    const wpm = (cpm / 5).toFixed(1);
    const acc = totalKeys > 0 ? ((totalKeys - errors) / totalKeys) * 100 : 100;
    const t = TIERS[selTier.value];
    const id = `${curStageObj.no}:${curActObj.key}`;

    // Merge into persistent charStats
    Object.entries(sessionKeyStats).forEach(([k, st]) => {
      if (!state.charStats[k]) state.charStats[k] = { tot: 0, ok: 0 };
      state.charStats[k].tot += st.tot;
      state.charStats[k].ok += st.ok;
    });
    state.totalKeys += totalKeys;
    state.sessions += 1;

    const wkMin = curStageObj.isBonus ? Math.max(88, t.wk - 4) : t.wk;
    const weak = [];
    Object.entries(sessionKeyStats).forEach(([k, st]) => {
      const ka = (st.ok / Math.max(1, st.tot)) * 100;
      if (ka < wkMin) weak.push(`${k}(%${ka.toFixed(0)})`);
    });

    const prev = state.medals[id] || { medal: "none", bestCpm: 0, bestAcc: 0, attempts: 0 };
    const reqCpm = curStageObj.isBonus ? t.bonusCpm : (isBlind ? t.bCpm : t.vCpm);
    const reqAcc = curStageObj.isBonus ? t.bonusAcc : (isBlind ? t.bAcc : t.vAcc);
    let newMedal = prev.medal;

    const resTitle = document.getElementById("res-title");
    const resDetail = document.getElementById("res-detail");
    const resWeak = document.getElementById("res-weak");
    const btnNext = document.getElementById("btn-next-round");

    resDetail.textContent = `Hız: ${cpm} V/dk (${wpm} WPM) · Doğruluk: %${acc.toFixed(1)} · Hata: ${errors} | Hedef: ≥${reqCpm} V/dk · ≥%${reqAcc}`;
    resWeak.textContent = weak.length > 0 ? `⚠️ Zayıf Tuşlar (<%${wkMin}): ${weak.join(", ")}` : "✅ Tüm tuşlar hedef doğruluğun üzerinde!";
    resWeak.style.color = weak.length > 0 ? "var(--amber)" : "var(--green)";

    if (!isBlind && acc >= reqAcc && cpm >= reqCpm && weak.length === 0) {
      if (newMedal !== "gold") newMedal = "silver";
      resTitle.textContent = "🥈 Gümüş Madalya! Şimdi Gizli Modla Altın Madalyaya Geçin!";
      btnNext.textContent = "🙈 Gizli Modla Devam Et";
      btnNext.onclick = () => startRound(true);
    } else if (isBlind && acc >= reqAcc && cpm >= reqCpm && weak.length === 0) {
      newMedal = "gold";
      resTitle.textContent = "🥇 Altın Madalya Kazanıldı! Harika İş!";
      btnNext.textContent = "🔁 Tekrar Pratik Yap";
      btnNext.onclick = () => startRound(true);
    } else {
      resTitle.textContent = "🔁 Hedefe Çok Yaklaştınız — Tekrar Deneyin!";
      btnNext.textContent = "🔁 Aynı Turu Tekrarla";
      btnNext.onclick = () => startRound(isBlind);
    }

    state.medals[id] = {
      medal: newMedal,
      bestCpm: Math.max(prev.bestCpm || 0, cpm),
      bestAcc: Number(Math.max(prev.bestAcc || 0, acc).toFixed(1)),
      attempts: (prev.attempts || 0) + 1,
    };
    evaluateBadges(cpm, acc);
    saveState();
    populateActivities();
    selAct.value = curActObj.key;
    updateGoalUI();
    renderAnalyticsAndBadges();

    const hofBody = `### Seviye\n${t.name}\n\n### Skor\n${cpm} V/dk (${wpm} WPM), %${acc.toFixed(1)} (${isBlind ? "Gizli Mod" : "Görünür"})\n\n### Rozetler\n🏅 ${state.badges.length}/20\n\n*Keyboard Master TR Web Edition*`;
    document.getElementById("btn-hof-submit").href =
      `${repoUrl}/issues/new?template=hall_of_fame.yml&labels=hall-of-fame&title=${encodeURIComponent(`[Hall of Fame] ${cpm} V/dk (%${acc.toFixed(1)})`)}&body=${encodeURIComponent(hofBody)}`;
    document.getElementById("result-banner").hidden = false;
  }

  function renderAnalyticsAndBadges() {
    document.getElementById("tab-badge-cnt").textContent = `${state.badges.length}/${BADGE_DEFS.length}`;
    document.getElementById("badge-unlocked-txt").textContent = `${state.badges.length} / ${BADGE_DEFS.length}`;
    document.querySelectorAll("#heatmap-kb .kb-key[data-hch]").forEach((el) => {
      const ch = el.getAttribute("data-hch");
      const st = state.charStats[ch];
      el.classList.remove("hm-master", "hm-good", "hm-mid", "hm-weak");
      const sm = el.querySelector("small");
      if (!st || st.tot === 0) {
        sm.textContent = "—";
        return;
      }
      const acc = (st.ok / st.tot) * 100;
      sm.textContent = `${Math.round(acc)}%`;
      el.classList.add(acc >= 98 ? "hm-master" : acc >= 95 ? "hm-good" : acc >= 90 ? "hm-mid" : "hm-weak");
    });

    document.getElementById("badge-grid").innerHTML = BADGE_DEFS.map((b) => {
      const ok = state.badges.includes(b.id);
      return `<div class="badge-item ${ok ? "unlocked" : ""}"><div class="b-t">${b.title}</div><div class="b-d">${b.desc}</div></div>`;
    }).join("");
  }

  // Keyboard listener
  document.addEventListener("keydown", (e) => {
    if (document.getElementById("pane-practice").hidden) return;
    if (e.key === "Escape") { setPaused(!isPaused); return; }
    if (isPaused) {
      if (e.key === " " || e.key === "Enter") { e.preventDefault(); setPaused(false); }
      return;
    }
    if (finished || e.ctrlKey || e.altKey || e.metaKey) return;
    if (document.activeElement && ["SELECT", "INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) return;
    if (["Shift", "CapsLock", "Tab"].includes(e.key)) return;

    let ch = "";
    if (selInput.value === "internal_tr_q" && TR_Q_MAP[e.code]) {
      ch = TR_Q_MAP[e.code][e.shiftKey ? 1 : 0];
    } else if (e.key.length === 1) {
      ch = e.key;
    } else {
      return;
    }
    e.preventDefault();

    if (!startedAt) startedAt = performance.now();
    const expected = targetText[cursor];
    if (!expected) return;

    totalKeys++;
    const statKey = trLow(expected);
    if (!expected.match(/\s/)) {
      if (!sessionKeyStats[statKey]) sessionKeyStats[statKey] = { tot: 0, ok: 0 };
      sessionKeyStats[statKey].tot++;
    }

    const keyEl = kbWrap.querySelector(`.kb-key[data-ch="${CSS.escape(statKey)}"]`);
    if (ch === expected) {
      if (!expected.match(/\s/)) sessionKeyStats[statKey].ok++;
      playFastSound(selSound.value);
      if (keyEl) { keyEl.classList.add("hit-ok"); setTimeout(() => keyEl.classList.remove("hit-ok"), 120); }
      cursor++;
      renderPrompt();
      if (cursor >= targetText.length) finishSession();
    } else {
      errors++;
      playFastSound("audio/err_marimba_dip.wav");
      if (keyEl) { keyEl.classList.add("hit-err"); setTimeout(() => keyEl.classList.remove("hit-err"), 150); }
    }
    updateMetrics();
  });

  // Tab switching
  document.querySelectorAll(".sub-tab").forEach((tb) => {
    tb.addEventListener("click", () => {
      document.querySelectorAll(".sub-tab").forEach((b) => b.classList.remove("active"));
      tb.classList.add("active");
      const target = tb.getAttribute("data-tab");
      document.querySelectorAll(".tab-pane").forEach((p) => { p.hidden = p.id !== `pane-${target}`; });
      if (target === "analytics") renderAnalyticsAndBadges();
    });
  });

  // Backup / Restore JSON
  document.getElementById("btn-export-json").addEventListener("click", () => {
    const blob = new Blob([JSON.stringify(state, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "keyboard_master_tr_backup.json";
    a.click();
  });
  document.getElementById("btn-import-json").addEventListener("click", () => document.getElementById("file-import-json").click());
  document.getElementById("file-import-json").addEventListener("change", (e) => {
    const f = e.target.files && e.target.files[0];
    if (!f) return;
    f.text().then((txt) => {
      const parsed = JSON.parse(txt);
      if (parsed && typeof parsed === "object" && parsed.medals) {
        state = { ...state, ...parsed };
        saveState();
        populateActivities();
        renderAnalyticsAndBadges();
        updateGoalUI();
        alert("Yedek başarıyla yüklendi!");
      }
    }).catch(() => alert("Geçersiz yedek dosyası."));
  });

  // Controls wiring
  selStage.addEventListener("change", () => { populateActivities(); startRound(null); });
  selAct.addEventListener("change", () => {
    curActObj = curStageObj.acts.find((a) => a.key === selAct.value) || curStageObj.acts[0];
    startRound(null);
  });
  selTier.addEventListener("change", () => { state.tier = selTier.value; saveState(); updateGoalUI(); });
  selSound.addEventListener("change", () => loadAudioBuffer(selSound.value));
  selMeaning.addEventListener("change", updateMeaningStrip);
  btnBlind.addEventListener("click", () => { isBlind = !isBlind; updateGoalUI(); promptBox.focus(); });
  document.getElementById("btn-pause").addEventListener("click", () => setPaused(!isPaused));
  document.getElementById("btn-resume").addEventListener("click", () => setPaused(false));
  document.getElementById("btn-restart").addEventListener("click", () => startRound(isBlind));
  document.getElementById("btn-next-act").addEventListener("click", () => {
    const idx = curStageObj.acts.findIndex((a) => a.key === curActObj.key);
    if (idx + 1 < curStageObj.acts.length) {
      curActObj = curStageObj.acts[idx + 1];
      selAct.value = curActObj.key;
    } else {
      const sIdx = STAGES.findIndex((s) => s.no === curStageObj.no);
      const nextSt = STAGES[Math.min(STAGES.length - 1, sIdx + 1)];
      selStage.value = String(nextSt.no);
      populateActivities();
    }
    startRound(null);
  });
  document.getElementById("play-theme").addEventListener("click", () => {
    const cur = document.documentElement.getAttribute("data-theme") || "light";
    const nxt = cur === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", nxt);
    localStorage.setItem("km_theme", nxt);
    document.getElementById("play-theme").textContent = nxt === "dark" ? "☀️" : "🌙";
  });

  // Preload free audio buffers & init
  ["audio/key_clack_abs.wav", "audio/key_stone_pebble.wav", "audio/key_mahjong_tile.wav", "audio/err_marimba_dip.wav"].forEach(loadAudioBuffer);
  const savedTheme = localStorage.getItem("km_theme") || "light";
  document.documentElement.setAttribute("data-theme", savedTheme);
  document.getElementById("play-theme").textContent = savedTheme === "dark" ? "☀️" : "🌙";
  populateActivities();
  renderAnalyticsAndBadges();
})();
