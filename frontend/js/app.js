(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const form = $("#run-form");
  let pollTimer = null, currentRows = [], timerId = null, startedAt = 0;

  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  function toast(msg, kind = "info") {
    const t = $("#toast"); t.textContent = msg; t.dataset.kind = kind; t.classList.add("show");
    setTimeout(() => t.classList.remove("show"), 3200);
  }

  // ---------- init ----------
  const STEP_DEFS = [["open","Open OrangeHRM"],["login","Login"],["pim","Navigate to PIM"],["add","Add employee"],["verify","Verify creation"],["extract","Extract employee list"],["logout","Logout"]];
  const ICON = { pending: "○", running: "◔", done: "✓", failed: "✕" };

  function renderSteps(steps) {
    $("#steps").innerHTML = steps.map((s, i) => `
      <li class="step ${s.status}"><span class="s-ico">${s.status === "pending" ? i + 1 : ICON[s.status]}</span>
        <div><b>${esc(s.label)}</b><small>${esc(s.message || "Waiting")}</small></div></li>`).join("");
    const done = steps.filter((s) => s.status === "done").length;
    $("#bar-fill").style.width = `${(done / steps.length) * 100}%`;
  }
  renderSteps(STEP_DEFS.map(([key, label]) => ({ key, label, status: "pending", message: "" })));

  (async () => {
    const cfg = await Api.config();
    form.username.value = cfg.default_username || "";
    form.password.value = cfg.default_password || "";
    form.headless.checked = cfg.headless !== false;
    if (cfg.force_headless) {
      form.headless.checked = true;
      form.headless.disabled = true;
      form.headless.title = "Headless mode is required on the deployed server";
    }
    $("#target-url").textContent = (cfg.target_url || "").replace("https://", "");
    $("#conn-text").textContent = Api.offline ? "Preview mode (no backend)" : "Backend connected";
    $("#conn-pill").dataset.state = Api.offline ? "warn" : "ok";
    if (Api.offline) { form.mode.value = "demo"; $("#raw-log").style.display = "none"; }
    refreshHistory();
  })();

  // ---------- form helpers ----------
  $("#toggle-pw").onclick = () => { form.password.type = form.password.type === "password" ? "text" : "password"; };
  $("#gen-id").onclick = () => { form.employee_id.value = String(Math.floor(1000 + Math.random() * 8999)); clearErr("employee_id"); };
  $("#reset-btn").onclick = () => { ["first_name", "last_name", "employee_id"].forEach((n) => (form[n].value = "")); document.querySelectorAll(".field.invalid").forEach((f) => f.classList.remove("invalid")); };
  function clearErr(n) { form[n].closest(".field").classList.remove("invalid"); }
  form.addEventListener("input", (e) => e.target.name && e.target.closest(".field") && clearErr(e.target.name));

  function showErrors(fields) {
    Object.entries(fields).forEach(([n, m]) => { const f = form[n].closest(".field"); f.classList.add("invalid"); f.querySelector(".err").textContent = m; });
  }
  function clientValidate(p) {
    const e = {};
    if (!p.username) e.username = "Username is required";
    if (!p.password) e.password = "Password is required";
    if (!/^[A-Za-z][A-Za-z .'-]{0,29}$/.test(p.first_name)) e.first_name = "Enter a valid first name";
    if (!/^[A-Za-z][A-Za-z .'-]{0,29}$/.test(p.last_name)) e.last_name = "Enter a valid last name";
    if (!/^[A-Za-z0-9]{1,10}$/.test(p.employee_id)) e.employee_id = "1-10 letters/digits";
    return e;
  }

  // ---------- run ----------
  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const p = Object.fromEntries(["username", "password", "first_name", "last_name", "employee_id"].map((n) => [n, form[n].value.trim()]));
    p.password = form.password.value;
    p.mode = form.mode.value; p.headless = form.headless.checked;
    const errs = clientValidate(p);
    if (Object.keys(errs).length) { showErrors(errs); toast("Please fix the highlighted fields", "error"); return; }

    setBusy(true); resetResults();
    try {
      const { run_id } = await Api.startRun(p);
      startedAt = Date.now(); clearInterval(timerId);
      timerId = setInterval(() => ($("#elapsed").textContent = `${((Date.now() - startedAt) / 1000).toFixed(1)}s`), 200);
      poll(run_id);
    } catch (e) {
      setBusy(false);
      if (e.fields) showErrors(e.fields);
      toast(e.message || "Could not start the run", "error");
    }
  });

  function poll(id) {
    clearTimeout(pollTimer);
    Api.getRun(id).then((run) => {
      render(run);
      if (run.status === "running" || run.status === "queued") pollTimer = setTimeout(() => poll(id), 700);
      else finish(run);
    }).catch(() => { setBusy(false); toast("Lost connection to the backend", "error"); });
  }

  function finish(run) {
    clearInterval(timerId); setBusy(false);
    $("#elapsed").textContent = `${((run.finished_at - run.started_at)).toFixed(1)}s total`;
    toast(run.status === "success" ? "Automation completed ✓" : "Automation failed", run.status === "success" ? "ok" : "error");
    refreshHistory();
  }

  function setBusy(b) { const btn = $("#submit-btn"); btn.disabled = b; btn.classList.toggle("loading", b); btn.querySelector(".lbl").textContent = b ? "Running…" : "Run Automation"; }

  function resetResults() {
    renderSteps(STEP_DEFS.map(([key, label]) => ({ key, label, status: "pending", message: "" })));
    $("#terminal").innerHTML = ""; $("#inserted").className = "empty"; $("#inserted").textContent = "Waiting for the bot…";
    currentRows = []; renderTable(); $("#shots").innerHTML = "";
    ["dl-csv", "dl-xlsx"].forEach((i) => { $("#" + i).classList.add("disabled"); $("#" + i).removeAttribute("href"); });
  }

  // ---------- render ----------
  function render(run) {
    setBadge(run.status);
    renderSteps(run.steps);
    const term = $("#terminal");
    term.innerHTML = run.logs.map((l) => `<div class="ln ${l.level}"><time>${l.ts}</time><span class="lv">${l.level}</span><span>${esc(l.msg)}</span></div>`).join("");
    term.scrollTop = term.scrollHeight;

    const hero = $(".status-hero");
    const map = {
      queued: ["…", "Queued", "Starting up"], running: ["◔", "Running", "The bot is working through the steps…"],
      success: ["✓", "Success", "Employee created, verified and data extracted."], failed: ["✕", "Failed", run.error || "Automation failed"],
    };
    const [ico, title, msg] = map[run.status];
    hero.dataset.state = run.status; $("#status-ico").textContent = ico; $("#status-title").textContent = title; $("#status-msg").textContent = msg;
    $("#chips").innerHTML = `<span class="chip">Mode: <b>${run.mode.toUpperCase()}</b></span><span class="chip">User: <b>${esc(run.username)}</b></span>
      <span class="chip ${run.verified ? "ok" : ""}">Verified: <b>${run.verified ? "Yes" : "No"}</b></span><span class="chip">Run: <b>#${run.id}</b></span>`;

    const e = run.employee;
    $("#inserted").className = "";
    $("#inserted").innerHTML = `<div class="emp"><div class="avatar">${esc((e.first_name[0] || "?") + (e.last_name[0] || ""))}</div>
      <div class="emp-grid"><div><small>First Name</small><b>${esc(e.first_name)}</b></div><div><small>Last Name</small><b>${esc(e.last_name)}</b></div>
      <div><small>Employee ID</small><b>${esc(e.employee_id)}</b></div>
      <div><small>Creation</small><b class="${run.verified ? "okt" : ""}">${run.verified ? "Verified ✓" : run.status === "failed" ? "Not created" : "Pending…"}</b></div></div></div>`;

    if (run.employees.length && run.employees.length !== currentRows.length) { currentRows = run.employees; renderTable(run.employee.employee_id); }
    if (run.files && run.files.csv) {
      $("#dl-csv").href = Api.url("/api/download/" + run.files.csv); $("#dl-csv").classList.remove("disabled");
      $("#dl-xlsx").href = Api.url("/api/download/" + run.files.xlsx); $("#dl-xlsx").classList.remove("disabled");
    }
    $("#shots").innerHTML = (run.screenshots || []).map((s) => `<a href="${Api.url("/api/screenshots/" + s)}" target="_blank"><img src="${Api.url("/api/screenshots/" + s)}" alt="${esc(s)}" /><span>${esc(s.replace(/^\w+?_/, "").replace(".png", "").replace(/_/g, " "))}</span></a>`).join("");
  }

  function setBadge(state) {
    const b = $("#status-badge"); b.dataset.state = state;
    b.textContent = { idle: "Idle", queued: "Queued", running: "Running", success: "Success", failed: "Failed" }[state];
  }

  function renderTable(highlight) {
    const q = $("#filter").value.toLowerCase();
    const rows = currentRows.filter((r) => Object.values(r).join(" ").toLowerCase().includes(q));
    $("#row-count").textContent = currentRows.length;
    $("#tbody").innerHTML = rows.length ? rows.map((r) => `<tr class="${r.emp_id === highlight ? "hl" : ""}"><td><code>${esc(r.emp_id)}</code></td><td>${esc(r.first_name)}</td><td>${esc(r.last_name)}</td>
      <td>${esc(r.job_title) || "—"}</td><td>${r.status ? `<span class="tag">${esc(r.status)}</span>` : "—"}</td><td>${esc(r.sub_unit) || "—"}</td><td>${esc(r.supervisor) || "—"}</td></tr>`).join("")
      : `<tr><td colspan="7" class="empty">${currentRows.length ? "No rows match your filter." : "No data extracted yet."}</td></tr>`;
    if (highlight) renderTable.hl = highlight;
  }
  $("#filter").addEventListener("input", () => renderTable(renderTable.hl));

  async function refreshHistory() {
    const runs = await Api.listRuns().catch(() => []);
    $("#history-list").className = runs.length ? "" : "empty";
    $("#history-list").innerHTML = runs.length ? runs.map((r) => `<div class="h-row"><span class="dotc ${r.status}"></span><b>#${r.id}</b>
      <span>${esc(r.employee.first_name)} ${esc(r.employee.last_name)} · ${esc(r.employee.employee_id)}</span><span class="tag">${r.mode}</span>
      <span class="muted">${new Date(r.started_at * 1000).toLocaleTimeString()}</span><span class="st ${r.status}">${r.status}</span></div>`).join("") : "No runs yet.";
  }

  // nav highlight
  document.querySelectorAll(".sidebar nav a").forEach((a) => a.addEventListener("click", () => {
    document.querySelectorAll(".sidebar nav a").forEach((x) => x.classList.remove("active")); a.classList.add("active");
  }));
})();
