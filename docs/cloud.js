/* Keyboard Master TR — Firebase (Google Cloud Firestore + Google Auth) Cloud Sync, Live HoF & Admin API */
(function () {
  "use strict";

  const FB_VER = "10.14.1";
  const BASE = `https://www.gstatic.com/firebasejs/${FB_VER}`;
  const ADMIN_EMAIL = "sunq2744@gmail.com";

  let initialized = false;
  let initPromise = null;
  let auth = null;
  let db = null;
  let mods = null;
  let currentUser = null;
  const authListeners = [];

  function getConfig() {
    return (window.SITE_CONFIG && window.SITE_CONFIG.FIREBASE_CONFIG) || {};
  }

  function isConfigured() {
    const c = getConfig();
    return Boolean(c && c.apiKey && c.projectId);
  }

  function isAdmin(user) {
    const u = user || currentUser;
    return Boolean(u && u.email && u.email.toLowerCase() === ADMIN_EMAIL);
  }

  async function ensureInit() {
    if (!isConfigured()) return false;
    if (initialized) return true;
    if (initPromise) return initPromise;

    initPromise = (async () => {
      const [appMod, authMod, fsMod] = await Promise.all([
        import(`${BASE}/firebase-app.js`),
        import(`${BASE}/firebase-auth.js`),
        import(`${BASE}/firebase-firestore.js`),
      ]);
      mods = { appMod, authMod, fsMod };
      const app = appMod.initializeApp(getConfig());
      auth = authMod.getAuth(app);
      db = fsMod.getFirestore(app);
      authMod.onAuthStateChanged(auth, (user) => {
        currentUser = user || null;
        authListeners.forEach((fn) => {
          try { fn(currentUser); } catch (_) {}
        });
      });
      initialized = true;
      return true;
    })().catch((err) => {
      console.warn("[KMCloud] Firebase init failed:", err);
      initPromise = null;
      return false;
    });

    return initPromise;
  }

  function onAuthChange(fn) {
    authListeners.push(fn);
    if (initialized) fn(currentUser);
  }

  async function signInWithGoogle() {
    const ok = await ensureInit();
    if (!ok) throw new Error("FIREBASE_NOT_CONFIGURED");
    const provider = new mods.authMod.GoogleAuthProvider();
    provider.setCustomParameters({ prompt: "select_account" });
    const res = await mods.authMod.signInWithPopup(auth, provider);
    return res.user;
  }

  async function signOut() {
    if (!initialized || !auth) return;
    await mods.authMod.signOut(auth);
  }

  /* ── 1. Personal User DB Sync ─────────────────────────── */
  async function loadUserState(uid) {
    if (!(await ensureInit()) || !uid) return null;
    const snap = await mods.fsMod.getDoc(mods.fsMod.doc(db, "users", uid));
    return snap.exists() ? snap.data() : null;
  }

  async function saveUserState(uid, stateObj) {
    if (!(await ensureInit()) || !uid) return false;
    await mods.fsMod.setDoc(mods.fsMod.doc(db, "users", uid), {
      state: stateObj,
      updatedAt: Date.now(),
    });
    return true;
  }

  /* ── 2. Real-Time Hall of Fame ────────────────────────── */
  async function submitHallOfFame(uid, entry) {
    if (!(await ensureInit()) || !uid) return false;
    const cpm = Math.round(Number(entry.cpm) || 0);
    const acc = Number((Number(entry.acc) || 0).toFixed(1));
    const validTiers = new Set(["starter", "beginner", "intermediate", "advanced", "master"]);
    const tier = validTiers.has(entry.tier) ? entry.tier : "starter";
    if (cpm <= 0 || cpm > 800 || acc < 0 || acc > 100) return false;

    const ref = mods.fsMod.doc(db, "hall_of_fame", uid);
    const prevSnap = await mods.fsMod.getDoc(ref);
    if (prevSnap.exists()) {
      const prev = prevSnap.data();
      if ((Number(prev.cpm) || 0) > cpm && !entry.force) return false;
    }
    await mods.fsMod.setDoc(ref, {
      nickname: String(entry.nickname || "Guest").trim().slice(0, 32) || "Guest",
      tier,
      cpm,
      wpm: Number((cpm / 5).toFixed(1)),
      acc,
      badges: Math.min(20, Math.max(0, Math.round(Number(entry.badges) || 0))),
      golds: Math.max(0, Math.round(Number(entry.golds) || 0)),
      date: new Date().toISOString().slice(0, 10),
      updatedAt: Date.now(),
    });
    return true;
  }

  async function fetchHallOfFame(limitCount) {
    if (!(await ensureInit())) return null;
    const q = mods.fsMod.query(
      mods.fsMod.collection(db, "hall_of_fame"),
      mods.fsMod.orderBy("cpm", "desc"),
      mods.fsMod.limit(limitCount || 50)
    );
    const snap = await mods.fsMod.getDocs(q);
    const rows = [];
    snap.forEach((d) => rows.push(Object.assign({ uid: d.id }, d.data())));
    return rows;
  }

  async function deleteHallOfFameEntry(uid) {
    if (!(await ensureInit()) || !uid) return false;
    await mods.fsMod.deleteDoc(mods.fsMod.doc(db, "hall_of_fame", uid));
    return true;
  }

  /* ── 3. Announcements & Top Banner ────────────────────── */
  async function fetchAnnouncements(limitCount) {
    if (!(await ensureInit())) return [];
    const q = mods.fsMod.query(
      mods.fsMod.collection(db, "announcements"),
      mods.fsMod.orderBy("createdAt", "desc"),
      mods.fsMod.limit(limitCount || 20)
    );
    const snap = await mods.fsMod.getDocs(q);
    const rows = [];
    snap.forEach((d) => rows.push(Object.assign({ id: d.id }, d.data())));
    return rows;
  }

  async function createAnnouncement(item) {
    if (!(await ensureInit())) return false;
    await mods.fsMod.addDoc(mods.fsMod.collection(db, "announcements"), {
      title: String(item.title || "").trim().slice(0, 160),
      body: String(item.body || "").trim().slice(0, 3000),
      pinned: Boolean(item.pinned),
      tag: String(item.tag || "notice").slice(0, 30),
      createdAt: Date.now(),
      date: new Date().toISOString().slice(0, 10),
    });
    return true;
  }

  async function updateAnnouncement(id, patch) {
    if (!(await ensureInit()) || !id) return false;
    await mods.fsMod.updateDoc(mods.fsMod.doc(db, "announcements", id), patch);
    return true;
  }

  async function deleteAnnouncement(id) {
    if (!(await ensureInit()) || !id) return false;
    await mods.fsMod.deleteDoc(mods.fsMod.doc(db, "announcements", id));
    return true;
  }

  /* ── 4. Non-GitHub Feedback & Bug Inbox ───────────────── */
  async function submitFeedback(item) {
    if (!(await ensureInit())) throw new Error("FIREBASE_NOT_CONFIGURED");
    const type = ["bug", "suggestion", "other"].includes(item.type) ? item.type : "other";
    const message = String(item.message || "").trim().slice(0, 2000);
    if (message.length < 2) throw new Error("MESSAGE_TOO_SHORT");
    await mods.fsMod.addDoc(mods.fsMod.collection(db, "feedback"), {
      type,
      title: String(item.title || "").trim().slice(0, 150),
      message,
      contact: String(item.contact || "").trim().slice(0, 120),
      source: String(item.source || "web").slice(0, 30),
      status: "open",
      createdAt: Date.now(),
    });
    return true;
  }

  async function fetchFeedback(limitCount) {
    if (!(await ensureInit())) return [];
    const q = mods.fsMod.query(
      mods.fsMod.collection(db, "feedback"),
      mods.fsMod.orderBy("createdAt", "desc"),
      mods.fsMod.limit(limitCount || 100)
    );
    const snap = await mods.fsMod.getDocs(q);
    const rows = [];
    snap.forEach((d) => rows.push(Object.assign({ id: d.id }, d.data())));
    return rows;
  }

  async function updateFeedbackStatus(id, status) {
    if (!(await ensureInit()) || !id) return false;
    await mods.fsMod.updateDoc(mods.fsMod.doc(db, "feedback", id), { status });
    return true;
  }

  async function deleteFeedback(id) {
    if (!(await ensureInit()) || !id) return false;
    await mods.fsMod.deleteDoc(mods.fsMod.doc(db, "feedback", id));
    return true;
  }

  /* ── 5. Desktop Pro Waitlist ──────────────────────────── */
  async function joinWaitlist(email, note) {
    if (!(await ensureInit())) throw new Error("FIREBASE_NOT_CONFIGURED");
    const em = String(email || "").trim().slice(0, 120);
    if (!em.includes("@") || em.length < 5) throw new Error("INVALID_EMAIL");
    await mods.fsMod.addDoc(mods.fsMod.collection(db, "waitlist"), {
      email: em,
      note: String(note || "").trim().slice(0, 300),
      createdAt: Date.now(),
    });
    return true;
  }

  async function fetchWaitlist(limitCount) {
    if (!(await ensureInit())) return [];
    const q = mods.fsMod.query(
      mods.fsMod.collection(db, "waitlist"),
      mods.fsMod.orderBy("createdAt", "desc"),
      mods.fsMod.limit(limitCount || 200)
    );
    const snap = await mods.fsMod.getDocs(q);
    const rows = [];
    snap.forEach((d) => rows.push(Object.assign({ id: d.id }, d.data())));
    return rows;
  }

  /* ── 6. Remote Site Settings ──────────────────────────── */
  async function fetchSiteSettings() {
    if (!(await ensureInit())) return null;
    const snap = await mods.fsMod.getDoc(mods.fsMod.doc(db, "site_settings", "global"));
    return snap.exists() ? snap.data() : null;
  }

  async function saveSiteSettings(data) {
    if (!(await ensureInit())) return false;
    await mods.fsMod.setDoc(
      mods.fsMod.doc(db, "site_settings", "global"),
      Object.assign({}, data, { updatedAt: Date.now() }),
      { merge: true }
    );
    return true;
  }

  /* ── 7. Lightweight Visit & Referrer Tracking ─────────── */
  async function trackVisit(pageName) {
    if (!(await ensureInit())) return;
    const sessKey = "km_visit_" + pageName + "_" + new Date().toISOString().slice(0, 10);
    try {
      if (sessionStorage.getItem(sessKey)) return;
      sessionStorage.setItem(sessKey, "1");
    } catch (_) {}

    let ref = "direct";
    try {
      if (document.referrer) {
        const u = new URL(document.referrer);
        if (u.hostname && u.hostname !== location.hostname) ref = u.hostname.slice(0, 120);
      }
    } catch (_) {}
    const ua = navigator.userAgent || "";
    const device = /Mobi|Android/i.test(ua) ? "mobile" : /iPad|Tablet/i.test(ua) ? "tablet" : "desktop";
    const lang = (navigator.language || "tr").slice(0, 10);

    try {
      await mods.fsMod.addDoc(mods.fsMod.collection(db, "visit_logs"), {
        date: new Date().toISOString().slice(0, 10),
        page: String(pageName || "home").slice(0, 40),
        referrer: ref,
        device,
        lang,
        ts: Date.now(),
      });
    } catch (_) {}
  }

  async function fetchAdminOverview() {
    if (!(await ensureInit())) return null;
    const [usersSnap, visitsSnap] = await Promise.all([
      mods.fsMod.getDocs(mods.fsMod.collection(db, "users")),
      mods.fsMod.getDocs(
        mods.fsMod.query(
          mods.fsMod.collection(db, "visit_logs"),
          mods.fsMod.orderBy("ts", "desc"),
          mods.fsMod.limit(500)
        )
      ),
    ]);
    const visits = [];
    visitsSnap.forEach((d) => visits.push(d.data()));
    return {
      totalUsers: usersSnap.size,
      visits,
    };
  }

  window.KMCloud = {
    ADMIN_EMAIL,
    isConfigured,
    isAdmin,
    ensureInit,
    onAuthChange,
    getUser: () => currentUser,
    signInWithGoogle,
    signOut,
    loadUserState,
    saveUserState,
    submitHallOfFame,
    fetchHallOfFame,
    deleteHallOfFameEntry,
    fetchAnnouncements,
    createAnnouncement,
    updateAnnouncement,
    deleteAnnouncement,
    submitFeedback,
    fetchFeedback,
    updateFeedbackStatus,
    deleteFeedback,
    joinWaitlist,
    fetchWaitlist,
    fetchSiteSettings,
    saveSiteSettings,
    trackVisit,
    fetchAdminOverview,
  };
})();
