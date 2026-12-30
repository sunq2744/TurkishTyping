/* Keyboard Master TR — Firebase (Google Cloud Firestore + Google Auth) Cloud Sync & Live Hall of Fame */
(function () {
  "use strict";

  const FB_VER = "10.14.1";
  const BASE = `https://www.gstatic.com/firebasejs/${FB_VER}`;

  let initialized = false;
  let initPromise = null;
  let auth = null;
  let db = null;
  let mods = null;
  let currentUser = null;
  const authListeners = [];

  function getConfig() {
    const cfg = (window.SITE_CONFIG && window.SITE_CONFIG.FIREBASE_CONFIG) || {};
    return cfg;
  }

  function isConfigured() {
    const c = getConfig();
    return Boolean(c && c.apiKey && c.projectId);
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
    if (!ok) {
      throw new Error("FIREBASE_NOT_CONFIGURED");
    }
    const provider = new mods.authMod.GoogleAuthProvider();
    provider.setCustomParameters({ prompt: "select_account" });
    const res = await mods.authMod.signInWithPopup(auth, provider);
    return res.user;
  }

  async function signOut() {
    if (!initialized || !auth) return;
    await mods.authMod.signOut(auth);
  }

  async function loadUserState(uid) {
    if (!(await ensureInit()) || !uid) return null;
    const ref = mods.fsMod.doc(db, "users", uid);
    const snap = await mods.fsMod.getDoc(ref);
    if (!snap.exists()) return null;
    return snap.data();
  }

  async function saveUserState(uid, stateObj) {
    if (!(await ensureInit()) || !uid) return false;
    const ref = mods.fsMod.doc(db, "users", uid);
    await mods.fsMod.setDoc(ref, {
      state: stateObj,
      updatedAt: Date.now(),
    });
    return true;
  }

  async function submitHallOfFame(uid, entry) {
    if (!(await ensureInit()) || !uid) return false;
    const cpm = Math.round(Number(entry.cpm) || 0);
    const acc = Number((Number(entry.acc) || 0).toFixed(1));
    if (cpm <= 0 || cpm > 800 || acc < 0 || acc > 100) return false;

    const ref = mods.fsMod.doc(db, "hall_of_fame", uid);
    const prevSnap = await mods.fsMod.getDoc(ref);
    if (prevSnap.exists()) {
      const prev = prevSnap.data();
      if ((Number(prev.cpm) || 0) > cpm && !entry.force) {
        return false; // Keep higher personal record on Hall of Fame
      }
    }
    await mods.fsMod.setDoc(ref, {
      nickname: String(entry.nickname || "Guest").slice(0, 32),
      tier: String(entry.tier || "starter"),
      cpm,
      wpm: Number((cpm / 5).toFixed(1)),
      acc,
      badges: Math.min(20, Math.max(0, Number(entry.badges) || 0)),
      golds: Math.max(0, Number(entry.golds) || 0),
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
    snap.forEach((docSnap) => rows.push(docSnap.data()));
    return rows;
  }

  window.KMCloud = {
    isConfigured,
    ensureInit,
    onAuthChange,
    getUser: () => currentUser,
    signInWithGoogle,
    signOut,
    loadUserState,
    saveUserState,
    submitHallOfFame,
    fetchHallOfFame,
  };
})();
