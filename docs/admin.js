/* Keyboard Master TR — Admin Dashboard Controller */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  let waitlistCache = [];

  // Tab switching
  document.querySelectorAll("#admin-tabs .inner-tab").forEach((b) => {
    b.addEventListener("click", () => {
      document.querySelectorAll("#admin-tabs .inner-tab").forEach((x) => x.classList.toggle("active", x === b));
      ["traffic", "notices", "feedback", "hof", "pro"].forEach((t) => {
        $("atab-" + t).hidden = t !== b.dataset.atab;
      });
    });
  });

  async function loadAll() {
    const [overview, notices, feedback, hof, waitlist, settings] = await Promise.all([
      window.KMCloud.fetchAdminOverview().catch(() => ({ totalUsers: 0, visits: [] })),
      window.KMCloud.fetchAnnouncements(30).catch(() => []),
      window.KMCloud.fetchFeedback(100).catch(() => []),
      window.KMCloud.fetchHallOfFame(100).catch(() => []),
      window.KMCloud.fetchWaitlist(200).catch(() => []),
      window.KMCloud.fetchSiteSettings().catch(() => null),
    ]);

    waitlistCache = waitlist || [];
    const today = new Date().toISOString().slice(0, 10);
    const visits = (overview && overview.visits) || [];
    const todayVisits = visits.filter((v) => v.date === today).length;
    const openFb = (feedback || []).filter((f) => f.status !== "done").length;

    $("k-today-v").textContent = String(todayVisits);
    $("k-users").textContent = String((overview && overview.totalUsers) || 0);
    $("k-hof").textContent = String((hof || []).length);
    $("k-fb-wl").textContent = `${openFb} · ${waitlistCache.length}`;

    // Referrers & Breakdown
    const refMap = {}, devMap = {}, pageMap = {}, dayMap = {};
    visits.forEach((v) => {
      const r = v.referrer || "direct";
      refMap[r] = (refMap[r] || 0) + 1;
      devMap[v.device || "desktop"] = (devMap[v.device || "desktop"] || 0) + 1;
      pageMap[v.page || "home"] = (pageMap[v.page || "home"] || 0) + 1;
      dayMap[v.date || today] = (dayMap[v.date || today] || 0) + 1;
    });
    const topRefs = Object.entries(refMap).sort((a, b) => b[1] - a[1]).slice(0, 10);
    $("tbl-ref").innerHTML = topRefs.length
      ? topRefs.map(([k, n]) => `<tr><td>${esc(k)}</td><td><strong>${n}</strong></td></tr>`).join("")
      : `<tr><td colspan="2" class="muted">방문 로그가 아직 없습니다.</td></tr>`;

    $("traffic-breakdown").innerHTML =
      `<div><strong>페이지별:</strong> ${Object.entries(pageMap).map(([k, v]) => `${esc(k)} (${v})`).join(" · ") || "-"}</div>` +
      `<div><strong>기기별:</strong> ${Object.entries(devMap).map(([k, v]) => `${esc(k)} (${v})`).join(" · ") || "-"}</div>`;

    const days = Object.entries(dayMap).sort((a, b) => b[0].localeCompare(a[0])).slice(0, 7);
    $("tbl-days").innerHTML = days.length
      ? days.map(([d, n]) => `<tr><td>${esc(d)}</td><td><strong>${n}</strong></td></tr>`).join("")
      : `<tr><td colspan="2" class="muted">데이터 없음</td></tr>`;

    // Announcements
    $("tbl-notices").innerHTML = (notices || []).length
      ? notices.map((n) => `<tr>
          <td class="muted">${esc(n.date || "")}</td>
          <td><strong>${esc(n.title)}</strong><div class="muted">${esc(n.body)}</div></td>
          <td>${n.pinned ? '<span class="tag tag-pin">📌 배너 고정</span>' : '<span class="muted">일반</span>'}</td>
          <td style="white-space:nowrap;">
            <button class="btn btn-sm" data-pin="${esc(n.id)}" data-cur="${n.pinned ? "1" : "0"}">${n.pinned ? "배너 해제" : "배너 고정"}</button>
            <button class="btn btn-sm" data-deln="${esc(n.id)}">삭제</button>
          </td>
        </tr>`).join("")
      : `<tr><td colspan="4" class="muted">등록된 공지사항이 없습니다.</td></tr>`;

    document.querySelectorAll("[data-pin]").forEach((b) => {
      b.addEventListener("click", async () => {
        await window.KMCloud.updateAnnouncement(b.dataset.pin, { pinned: b.dataset.cur !== "1" });
        loadAll();
      });
    });
    document.querySelectorAll("[data-deln]").forEach((b) => {
      b.addEventListener("click", async () => {
        if (!confirm("이 공지사항을 삭제할까요?")) return;
        await window.KMCloud.deleteAnnouncement(b.dataset.deln);
        loadAll();
      });
    });

    // Feedback
    $("tbl-fb").innerHTML = (feedback || []).length
      ? feedback.map((f) => {
          const d = f.createdAt ? new Date(f.createdAt).toISOString().slice(0, 10) : "";
          const done = f.status === "done";
          return `<tr>
            <td class="muted">${esc(d)}</td>
            <td><strong>${esc(f.type)}</strong></td>
            <td><strong>${esc(f.title || "(제목 없음)")}</strong><div class="muted">${esc(f.message)}</div></td>
            <td class="muted">${esc(f.contact || "-")}<br>${esc(f.source || "web")}</td>
            <td><span class="tag ${done ? "tag-done" : "tag-open"}">${done ? "완료" : "미확인"}</span></td>
            <td style="white-space:nowrap;">
              <button class="btn btn-sm" data-fbt="${esc(f.id)}" data-st="${done ? "open" : "done"}">${done ? "재오픈" : "완료"}</button>
              <button class="btn btn-sm" data-fbd="${esc(f.id)}">삭제</button>
            </td>
          </tr>`;
        }).join("")
      : `<tr><td colspan="6" class="muted">접수된 피드백이 아직 없습니다.</td></tr>`;

    document.querySelectorAll("[data-fbt]").forEach((b) => {
      b.addEventListener("click", async () => {
        await window.KMCloud.updateFeedbackStatus(b.dataset.fbt, b.dataset.st);
        loadAll();
      });
    });
    document.querySelectorAll("[data-fbd]").forEach((b) => {
      b.addEventListener("click", async () => {
        if (!confirm("이 피드백을 삭제할까요?")) return;
        await window.KMCloud.deleteFeedback(b.dataset.fbd);
        loadAll();
      });
    });

    // Hall of Fame
    $("tbl-hof").innerHTML = (hof || []).length
      ? hof.map((r, i) => `<tr>
          <td>${i + 1}</td>
          <td><strong>${esc(r.nickname)}</strong></td>
          <td>${esc(r.tier)}</td>
          <td><strong>${Math.round(r.cpm || 0)}</strong> V/dk</td>
          <td>${Number(r.acc || 0).toFixed(1)}%</td>
          <td class="muted">${esc(r.date || "")}</td>
          <td><button class="btn btn-sm" data-delh="${esc(r.uid)}">삭제</button></td>
        </tr>`).join("")
      : `<tr><td colspan="7" class="muted">등록된 기록이 없습니다.</td></tr>`;

    document.querySelectorAll("[data-delh]").forEach((b) => {
      b.addEventListener("click", async () => {
        if (!confirm("이 명예의 전당 기록을 삭제할까요?")) return;
        await window.KMCloud.deleteHallOfFameEntry(b.dataset.delh);
        loadAll();
      });
    });

    // Waitlist & Remote Settings
    $("wl-cnt").textContent = String(waitlistCache.length);
    $("tbl-wl").innerHTML = waitlistCache.length
      ? waitlistCache.map((w) => {
          const d = w.createdAt ? new Date(w.createdAt).toISOString().slice(0, 10) : "";
          return `<tr><td class="muted">${esc(d)}</td><td><strong>${esc(w.email)}</strong></td><td class="muted">${esc(w.note || "")}</td></tr>`;
        }).join("")
      : `<tr><td colspan="3" class="muted">대기 신청자가 아직 없습니다.</td></tr>`;

    if (settings) {
      $("rs-store").value = settings.storeUrl || "";
      $("rs-kreosus").value = settings.kreosusUrl || "";
      $("rs-banner").value = settings.customBanner || "";
    }
  }

  // Events
  $("btn-admin-login").addEventListener("click", async () => {
    try { await window.KMCloud.signInWithGoogle(); } catch (err) {
      alert("로그인 실패: " + (err.message || err));
    }
  });
  $("btn-admin-logout").addEventListener("click", () => window.KMCloud.signOut());
  $("btn-admin-refresh").addEventListener("click", () => loadAll());

  $("btn-n-add").addEventListener("click", async () => {
    const title = $("n-title").value.trim();
    const body = $("n-body").value.trim();
    if (!title) { alert("제목을 입력해 주세요."); return; }
    await window.KMCloud.createAnnouncement({
      title,
      body,
      tag: $("n-tag").value,
      pinned: $("n-pin").checked,
    });
    $("n-title").value = "";
    $("n-body").value = "";
    $("n-pin").checked = false;
    alert("✅ 공지사항이 등록되었습니다! 홈페이지와 앱에 즉시 반영됩니다.");
    loadAll();
  });

  $("btn-rs-save").addEventListener("click", async () => {
    await window.KMCloud.saveSiteSettings({
      storeUrl: $("rs-store").value.trim(),
      kreosusUrl: $("rs-kreosus").value.trim(),
      customBanner: $("rs-banner").value.trim(),
    });
    alert("✅ 원격 설정이 저장되었습니다!");
  });

  $("btn-wl-csv").addEventListener("click", () => {
    const lines = ["date,email,note"].concat(
      waitlistCache.map((w) => {
        const d = w.createdAt ? new Date(w.createdAt).toISOString().slice(0, 10) : "";
        return `"${d}","${String(w.email || "").replace(/"/g, '""')}","${String(w.note || "").replace(/"/g, '""')}"`;
      })
    );
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `desktop-pro-waitlist-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
  });

  // Auth listener
  window.KMCloud.onAuthChange((user) => {
    if (user && window.KMCloud.isAdmin(user)) {
      $("admin-gate").hidden = true;
      $("admin-main").hidden = false;
      $("admin-who").textContent = `✅ 관리자 인증됨: ${user.email}`;
      loadAll();
    } else {
      $("admin-gate").hidden = false;
      $("admin-main").hidden = true;
      if (user) {
        $("gate-msg").innerHTML = `<span style="color:#ef4444;font-weight:700;">접근 거부:</span> <code>${esc(user.email)}</code> 계정은 관리자가 아닙니다. <code>${window.KMCloud.ADMIN_EMAIL}</code> 계정으로 로그인하세요.`;
      }
    }
  });
  window.KMCloud.ensureInit();
})();
