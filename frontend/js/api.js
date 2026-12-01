// Thin API client. If the backend cannot be reached, falls back to the in-browser mock (preview only).
const Api = (() => {
  const base = () => window.APP_CONFIG.API_BASE;
  let offline = false;

  async function json(path, opts) {
    const res = await fetch(base() + path, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) { const e = new Error(data.error || res.statusText); e.fields = data.fields; throw e; }
    return data;
  }

  return {
    get offline() { return offline; },
    async config() {
      try { const c = await json("/api/config"); offline = false; return c; }
      catch { offline = true; return Mock.config(); }
    },
    startRun(payload) {
      if (offline) return Promise.resolve(Mock.start(payload));
      return json("/api/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    },
    getRun: (id) => offline ? Promise.resolve(Mock.get(id)) : json(`/api/run/${id}`),
    listRuns: () => offline ? Promise.resolve(Mock.list()) : json("/api/runs"),
    url: (path) => base() + path,
  };
})();
