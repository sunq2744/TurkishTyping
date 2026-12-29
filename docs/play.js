(function () {
  const cfg = window.SITE_CONFIG || {};
  const repoUrl = `https://github.com/${cfg.GITHUB_OWNER || "sunq2744"}/${cfg.GITHUB_REPO || "TurkishTyping"}`;

  // Physical KeyboardEvent.code -> Turkish Q lowercase / uppercase mapping (works on ANY keyboard!)
  const TR_Q_MAP = {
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

  const TIERS = {
    starter:      { name: "🌱 Başlangıç", vAcc: 94, vCpm: 0,   bAcc: 96,   bCpm: 80,  wk: 94 },
    beginner:     { name: "🍀 Temel",     vAcc: 95, vCpm: 75,  bAcc: 97,   bCpm: 130, wk: 95 },
    intermediate: { name: "🌿 Orta",      vAcc: 95, vCpm: 130, bAcc: 97.5, bCpm: 220, wk: 95 },
    advanced:     { name: "🔥 İleri",     vAcc: 96, vCpm: 180, bAcc: 98,   bCpm: 300, wk: 96 },
    master:       { name: "👑 Usta %1",   vAcc: 97, vCpm: 240, bAcc: 98.5, bCpm: 400, wk: 97 },
  };

  const WORDS_TR = [
    "merhaba", "günaydın", "teşekkür", "kitap", "kalem", "bilgisayar", "klavye", "öğrenmek",
    "çalışmak", "başarı", "güzel", "zaman", "insan", "hayat", "dünya", "türkiye", "istanbul",
    "ankara", "deniz", "güneş", "yağmur", "rüzgar", "bahçe", "çiçek", "kahve", "arkadaş",
    "aile", "okul", "öğretmen", "öğrenci", "yazmak", "okumak", "düşünmek", "konuşmak",
    "dinlemek", "anlamak", "sevmek", "beklemek", "gelmek", "gitmek", "yapmak", "almak",
    "vermek", "görmek", "bilmek", "istemek", "şeker", "çay", "ekmek", "sabah", "akşam",
    "gece", "yarın", "bugün", "şimdi", "sonra", "önce", "hızlı", "doğru", "temiz", "kolay",
    "önemli", "mutlu", "huzur", "umut", "sevgi", "saygı", "adalet", "özgürlük", "gelecek",
  ];

  const EXAM_SENTENCES = [
    "Türkçe Q klavyede on parmak yazmak düzenli çalışma ile kısa sürede alışkanlık haline gelir.",
    "Önce yüksek doğruluk kazanmak, gereksiz düzeltme gecikmelerini ortadan kaldırarak gerçek hızı artırır.",
    "Her gün on beş dakika klavyeye bakmadan pratik yapmak parmakların kas hafızasını hızla güçlendirir.",
    "İstanbul boğazında sabah güneşi doğarken serin rüzgar şehrin sokaklarına huzur getirir.",
    "İyi bir katip ve hızlı bir yazar için noktalı i ile noktasız ı ayrımını şaşırmamak büyük önem taşır.",
    "Sağ serçe parmakla basılan yumuşak g, ü, ş ve i tuşları Türkçe metinlerde çok sık kullanılır.",
    "Başarılı sonuçlar elde etmek için acele etmeden, sakin ve dengeli bir yazım ritmi kurmalısınız.",
  ];

  const SCOPES = {
    home_left4: "asdf",
    home_right4: "jklş",
    home_base8: "asdfjklş",
    center6: "tyghbn",
    home_top16: "asdfjklşqweruıoptyghbn",
    home_bot16: "asdfjklşzxcvmöç.tyghbn",
    tr_pairs: "iıoöuücçsşgğ",
  };

  let targetText = "";
  let cursor = 0;
  let startedAt = null;
  let finished = false;
  let errors = 0;
  let totalKeys = 0;
  let isBlind = false;
  let timeLimitSec = 0;
  let timerId = null;
  let keyStats = {}; // ch -> {tot, ok}
  let medals = JSON.parse(localStorage.getItem("km_web_medals") || "{}");

  const promptBox = document.getElementById("prompt-box");
  const kbWrap = document.getElementById("kb-wrap");
  const selMode = document.getElementById("sel-mode");
  const selTier = document.getElementById("sel-tier");
  const selSound = document.getElementById("sel-sound");
  const selInput = document.getElementById("sel-input");
  const btnBlind = document.getElementById("btn-blind-toggle");

  // Build visual keyboard
  KB_ROWS.forEach((row, rIdx) => {
    const rowEl = kbWrap.querySelector(`.kb-row[data-row="${rIdx}"]`);
    rowEl.innerHTML = row.map((ch) => `<span class="kb-key" data-ch="${ch}">${ch.toUpperCase()}</span>`).join("");
  });

  function playSound(url) {
    if (!url || url === "silent") return;
    const a = new Audio(url);
    a.volume = 0.75;
    a.play().catch(() => {});
  }

  function genDrill(chars, count = 48) {
    const arr = Array.from(chars);
    let out = "";
    let prev = "";
    for (let i = 0; i < count; i++) {
      let c = arr[Math.floor(Math.random() * arr.length)];
      if (arr.length > 1 && c === prev) c = arr[(arr.indexOf(c) + 1) % arr.length];
      out += c;
      prev = c;
      if ((i + 1) % 6 === 0 && i + 1 < count) out += " ";
    }
    return out;
  }

  function genWords(count = 24) {
    const out = [];
    for (let i = 0; i < count; i++) out.push(WORDS_TR[Math.floor(Math.random() * WORDS_TR.length)]);
    return out.join(" ");
  }

  function genExam() {
    const out = [];
    for (let i = 0; i < 6; i++) out.push(EXAM_SENTENCES[i % EXAM_SENTENCES.length]);
    return out.join(" ");
  }

  function updateGoalUI() {
    const mode = selMode.value;
    const t = TIERS[selTier.value];
    const m = medals[mode] || "none";
    document.getElementById("medal-status").textContent =
      m === "gold" ? "🥇 Altın Madalya" : m === "silver" ? "🥈 Gümüş (Gizli Mod Hazır)" : "⬜ Henüz Madalya Yok";
    if (isBlind) {
      document.getElementById("goal-text").textContent =
        `🎯 ${t.name} Gizli Mod → 🥇 Altın: ≥${t.bCpm} V/dk · ≥%${t.bAcc} (Zayıf tuş ≥%${t.wk})`;
    } else {
      const cpmPart = t.vCpm > 0 ? ` · ≥${t.vCpm} V/dk` : "";
      document.getElementById("goal-text").textContent =
        `🎯 ${t.name} Görünür → 🥈 Gizli Aç: ≥%${t.vAcc}${cpmPart} (Zayıf tuş ≥%${t.wk})`;
    }
    btnBlind.textContent = isBlind ? "🙈 Klavye: Gizli" : "👁 Klavye: Görünür";
    kbWrap.classList.toggle("hidden-kb", isBlind);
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

    // Highlight next key on keyboard
    kbWrap.querySelectorAll(".kb-key.target").forEach((el) => el.classList.remove("target"));
    if (cur) {
      const low = cur === "İ" ? "i" : cur === "I" ? "ı" : cur.toLowerCase();
      const keyEl = kbWrap.querySelector(`.kb-key[data-ch="${CSS.escape(low)}"]`);
      if (keyEl) keyEl.classList.add("target");
    }
  }

  function updateMetrics() {
    const now = performance.now();
    const elapsedSec = startedAt ? Math.max(0.5, (now - startedAt) / 1000) : 0;
    const cpm = elapsedSec > 0 ? Math.round((cursor / elapsedSec) * 60) : 0;
    const wpm = (cpm / 5).toFixed(1);
    const acc = totalKeys > 0 ? (((totalKeys - errors) / totalKeys) * 100).toFixed(1) : "100.0";
    document.getElementById("m-cpm").textContent = String(cpm);
    document.getElementById("m-wpm").textContent = wpm;
    document.getElementById("m-acc").textContent = `${acc}%`;
    document.getElementById("m-err").textContent = String(errors);

    const secShow = timeLimitSec > 0 ? Math.max(0, timeLimitSec - Math.floor(elapsedSec)) : Math.floor(elapsedSec);
    const mm = String(Math.floor(secShow / 60)).padStart(2, "0");
    const ss = String(secShow % 60).padStart(2, "0");
    document.getElementById("m-time").textContent = `${mm}:${ss}`;

    if (timeLimitSec > 0 && startedAt && elapsedSec >= timeLimitSec && !finished) {
      finishSession();
    }
  }

  function startRound(forceBlind = null) {
    clearInterval(timerId);
    const mode = selMode.value;
    if (forceBlind !== null) {
      isBlind = forceBlind;
    } else if (mode === "exam_3m") {
      isBlind = true;
    } else {
      isBlind = (medals[mode] === "silver" || medals[mode] === "gold");
    }
    timeLimitSec = mode === "exam_3m" ? 180 : 0;
    if (mode === "words") targetText = genWords(24);
    else if (mode === "exam_3m") targetText = genExam();
    else targetText = genDrill(SCOPES[mode] || "asdfjklş", 48);

    cursor = 0;
    startedAt = null;
    finished = false;
    errors = 0;
    totalKeys = 0;
    keyStats = {};
    document.getElementById("result-banner").hidden = true;
    updateGoalUI();
    renderPrompt();
    updateMetrics();
    timerId = setInterval(updateMetrics, 250);
    promptBox.focus();
  }

  function finishSession() {
    finished = true;
    clearInterval(timerId);
    updateMetrics();
    const elapsedSec = startedAt ? Math.max(1, (performance.now() - startedAt) / 1000) : 1;
    const cpm = Math.round((cursor / elapsedSec) * 60);
    const wpm = (cpm / 5).toFixed(1);
    const acc = totalKeys > 0 ? ((totalKeys - errors) / totalKeys) * 100 : 100;
    const t = TIERS[selTier.value];
    const mode = selMode.value;

    const weak = [];
    Object.entries(keyStats).forEach(([k, st]) => {
      const ka = (st.ok / Math.max(1, st.tot)) * 100;
      if (ka < t.wk) weak.push(`${k}(%${ka.toFixed(0)})`);
    });

    const resTitle = document.getElementById("res-title");
    const resDetail = document.getElementById("res-detail");
    const resWeak = document.getElementById("res-weak");
    const btnNext = document.getElementById("btn-next-round");

    resDetail.textContent = `Hız: ${cpm} V/dk (${wpm} WPM) · Doğruluk: %${acc.toFixed(1)} · Hata: ${errors}`;
    resWeak.textContent = weak.length > 0 ? `⚠️ Zayıf Tuşlar (<%${t.wk}): ${weak.join(", ")}` : "✅ Tüm tuşlar hedef doğruluğun üzerinde!";
    resWeak.style.color = weak.length > 0 ? "var(--amber)" : "var(--green)";

    if (!isBlind && acc >= t.vAcc && cpm >= t.vCpm && weak.length === 0) {
      if (medals[mode] !== "gold") medals[mode] = "silver";
      localStorage.setItem("km_web_medals", JSON.stringify(medals));
      resTitle.textContent = "🥈 Gümüş Madalya! Şimdi Klavyeyi Gizleyip Altın Madalyaya Geçin!";
      btnNext.textContent = "🙈 Gizli Modla Başla";
      btnNext.onclick = () => startRound(true);
    } else if (isBlind && acc >= t.bAcc && cpm >= t.bCpm && weak.length === 0) {
      medals[mode] = "gold";
      localStorage.setItem("km_web_medals", JSON.stringify(medals));
      resTitle.textContent = "🥇 Altın Madalya Kazanıldı! Tebrikler!";
      btnNext.textContent = "▶ Yeni Tur Başlat";
      btnNext.onclick = () => startRound(true);
    } else {
      resTitle.textContent = "🔁 Hedefe Çok Yaklaştınız — Tekrar Deneyin!";
      btnNext.textContent = "🔁 Aynı Turu Tekrarla";
      btnNext.onclick = () => startRound(isBlind);
    }

    const hofBody = `### Seviye / Tier\n${t.name}\n\n### Skor / Score\n${cpm} V/dk (${wpm} WPM), %${acc.toFixed(1)} (${isBlind ? "Gizli Mod" : "Görünür"})\n\n*Keyboard Master TR Web Edition*`;
    document.getElementById("btn-hof-submit").href =
      `${repoUrl}/issues/new?template=hall_of_fame.yml&labels=hall-of-fame&title=${encodeURIComponent(`[Hall of Fame] ${cpm} V/dk (%${acc.toFixed(1)})`)}&body=${encodeURIComponent(hofBody)}`;

    updateGoalUI();
    document.getElementById("result-banner").hidden = false;
  }

  document.addEventListener("keydown", (e) => {
    if (finished || e.ctrlKey || e.altKey || e.metaKey) return;
    if (document.activeElement && ["SELECT", "INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) return;
    if (e.key === "Shift" || e.key === "CapsLock" || e.key === "Tab") return;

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
    const statKey = expected === "İ" ? "i" : expected === "I" ? "ı" : expected.toLowerCase();
    if (!expected.match(/\s/)) {
      if (!keyStats[statKey]) keyStats[statKey] = { tot: 0, ok: 0 };
      keyStats[statKey].tot++;
    }

    const keyEl = kbWrap.querySelector(`.kb-key[data-ch="${CSS.escape(statKey)}"]`);
    if (ch === expected) {
      if (!expected.match(/\s/)) keyStats[statKey].ok++;
      playSound(selSound.value);
      if (keyEl) {
        keyEl.classList.add("hit-ok");
        setTimeout(() => keyEl.classList.remove("hit-ok"), 130);
      }
      cursor++;
      renderPrompt();
      if (cursor >= targetText.length) finishSession();
    } else {
      errors++;
      playSound("audio/err_marimba_dip.wav");
      if (keyEl) {
        keyEl.classList.add("hit-err");
        setTimeout(() => keyEl.classList.remove("hit-err"), 160);
      }
    }
    updateMetrics();
  });

  // Wire controls
  selMode.addEventListener("change", () => startRound(null));
  selTier.addEventListener("change", updateGoalUI);
  btnBlind.addEventListener("click", () => { isBlind = !isBlind; updateGoalUI(); promptBox.focus(); });
  document.getElementById("btn-restart").addEventListener("click", () => startRound(isBlind));
  document.getElementById("play-theme").addEventListener("click", () => {
    const cur = document.documentElement.getAttribute("data-theme") || "light";
    const nxt = cur === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", nxt);
    localStorage.setItem("km_theme", nxt);
    document.getElementById("play-theme").textContent = nxt === "dark" ? "☀️" : "🌙";
  });

  const savedTheme = localStorage.getItem("km_theme") || "light";
  document.documentElement.setAttribute("data-theme", savedTheme);
  document.getElementById("play-theme").textContent = savedTheme === "dark" ? "☀️" : "🌙";
  startRound(null);
})();
