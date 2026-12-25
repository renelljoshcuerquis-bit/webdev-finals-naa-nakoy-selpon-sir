/**
 * Veil – shared client logic for every page.
 * Data lives on the FastAPI server; every private request sends a JWT.
 * Sections: helpers, API/session, layout, per-page init (chosen by <body data-page>), boot.
 */
(() => {
  "use strict";
  /* ---------- helpers ---------- */
  const ROOT = document.body.dataset.root || "";       // "" on index, "../" inside /pages
  const PAGE = document.body.dataset.page;
  const $ = (s, e = document) => e.querySelector(s);
  /** Escape user text before inserting into HTML (prevents XSS). */
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const ago = t => { const m = Math.floor((Date.now() - t) / 6e4); return m < 1 ? "just now" : m < 60 ? m + "m" : m < 1440 ? Math.floor(m / 60) + "h" : Math.floor(m / 1440) + "d"; };
  const go = p => { location.href = ROOT + p; };

  /* ---------- API + session (JWT kept for this tab only) ---------- */
  const KEY = "veil.token";
  let user = null;
  const logout = () => { sessionStorage.removeItem(KEY); go("index.html"); };
  async function api(path, method = "GET", body) {
    const headers = {}, token = sessionStorage.getItem(KEY);
    if (token) headers.Authorization = "Bearer " + token;
    if (body && !(body instanceof URLSearchParams)) { headers["Content-Type"] = "application/json"; body = JSON.stringify(body); }
    const r = await fetch("/api/" + path, { method, headers, body });
    const data = r.status === 204 ? null : await r.json();
    if (r.ok) return data;
    if (r.status === 401 && token) { sessionStorage.removeItem(KEY); go("pages/login.html"); }
    throw new Error(typeof data.detail === "string" ? data.detail : "Please check what you entered.");
  }
  const signIn = t => { sessionStorage.setItem(KEY, t.access_token); go("pages/feed.html"); };
  const fail = e => { const m = $(".msg"); if (m) { m.textContent = e.message; m.className = "msg"; } else alert(e.message); };

  /* ---------- layout (shared nav + footer) ---------- */
  function layout() {
    const u = user;
    const links = u
      ? [["pages/feed.html", "feed", "Feed"], ["pages/profile.html", "profile", "Profile"], ["pages/privacy.html", "privacy", "Privacy"], ["pages/about.html", "about", "About"]]
      : [["pages/about.html", "about", "About"], ["pages/login.html", "login", "Log in"], ["pages/signup.html", "signup", "Sign up"]];
    $("#nav").innerHTML = `<a class="brand" href="${ROOT}index.html"><img src="${ROOT}assets/img/logo.svg" alt="">Veil</a>` +
      links.map(([h, p, t]) => `<a class="l" href="${ROOT}${h}"${p === PAGE ? " aria-current=page" : ""}>${t}</a>`).join("") +
      (u ? `<a class="l" href="#" id="out">Log out</a>` : "");
    if (u) $("#out").onclick = e => { e.preventDefault(); logout(); };
    $("#foot").textContent = "Veil prototype · No tracking, no cookies, no ads.";
  }

  /* ---------- page initialisers ---------- */
  const init = {
    login() {
      $("form").onsubmit = e => {
        e.preventDefault();
        api("login", "POST", new URLSearchParams(new FormData(e.target))).then(signIn, fail);
      };
    },
    signup() {
      $("form").onsubmit = e => {
        e.preventDefault();
        const f = Object.fromEntries(new FormData(e.target));
        if (!/^[a-z0-9_]{3,20}$/i.test(f.username)) return fail(new Error("Username: 3-20 letters, numbers or underscores."));
        if (f.password.length < 8) return fail(new Error("Password must be at least 8 characters."));
        if (f.password !== f.confirm) return fail(new Error("Passwords don't match."));
        api("register", "POST", f).then(signIn, fail);
      };
    },
    feed() {
      const box = $("#list"), ta = $("textarea");
      const draw = async () => {
        const posts = await api("posts");
        box.innerHTML = posts.map(p => `<article class="card post" data-id="${p.id}"><div class="meta"><b>${esc(p.name)}</b>@${esc(p.author)} · ${ago(p.created * 1000)}</div><p>${esc(p.text)}</p><div class="acts"><button class="btn sec sm" data-a="like" aria-pressed="${!!p.liked}">${p.liked ? "♥" : "♡"} ${p.likes}</button>${p.can_delete ? '<button class="btn sec sm" data-a="del">Delete</button>' : ""}</div></article>`).join("") || "<p>No posts yet.</p>";
      };
      ta.oninput = () => $(".cnt").textContent = ta.value.length + "/280";
      $("form").onsubmit = e => {
        e.preventDefault();
        const text = ta.value.trim(); if (!text) return;
        api("posts", "POST", { text }).then(() => { ta.value = ""; ta.oninput(); return draw(); }).catch(fail);
      };
      box.onclick = e => {
        const a = e.target.dataset.a; if (!a) return;
        const id = e.target.closest("article").dataset.id;
        (a === "del" ? api("posts/" + id, "DELETE") : api(`posts/${id}/like`, "POST")).then(draw).catch(fail);
      };
      draw().catch(fail);
    },
    profile() {
      const f = $("form");
      const draw = () => { $("#pname").textContent = user.name; $("#puser").textContent = "@" + user.username + (user.role === "admin" ? " (admin)" : ""); $("#pbio").textContent = user.bio || "No bio yet."; $("#pcount").textContent = user.post_count; $("#pdate").textContent = new Date(user.joined * 1000).toLocaleDateString(); };
      f.elements.name.value = user.name; f.elements.bio.value = user.bio;
      f.onsubmit = e => {
        e.preventDefault();
        const next = { ...user, name: f.elements.name.value.trim() || user.username, bio: f.elements.bio.value.trim() };
        api("me", "PUT", next).then(() => { user = next; draw(); $(".msg").textContent = "Saved."; $(".msg").className = "msg ok"; }, fail);
      };
      draw();
    },
    privacy() {
      const t = $("#auto");
      t.checked = !!user.auto_delete;
      t.onchange = () => api("me", "PUT", { ...user, auto_delete: t.checked }).then(() => { user.auto_delete = t.checked; }, fail);
      $("#export").onclick = () => api("me/export").then(data => {
        const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" })); a.download = "veil-my-data.json"; a.click();
      }, fail);
      $("#erase").onclick = () => {
        if (confirm("Delete your account and posts? This cannot be undone.")) api("me", "DELETE").then(logout, fail);
      };
    }
  };

  /* ---------- boot ---------- */
  const PRIVATE = ["feed", "profile", "privacy"], GUEST = ["login", "signup"];
  (async () => {
    if (sessionStorage.getItem(KEY)) user = await api("me").catch(() => null);
    if (PRIVATE.includes(PAGE) && !user) go("pages/login.html");
    else if (GUEST.includes(PAGE) && user) go("pages/feed.html");
    else { layout(); init[PAGE]?.(); }
  })();
})();
