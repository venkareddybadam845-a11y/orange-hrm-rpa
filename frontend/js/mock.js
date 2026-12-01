// In-browser simulation used ONLY when no backend is reachable (e.g. static preview).
const Mock = (() => {
  const runs = {};
  const STEPS = [["open","Open OrangeHRM"],["login","Login"],["pim","Navigate to PIM"],["add","Add employee"],["verify","Verify creation"],["extract","Extract employee list"],["logout","Logout"]];
  const MSG = { open:"Login page loaded", login:"Authenticated, dashboard reached", pim:"PIM employee list opened", add:"Employee saved", verify:"Employee found in the list - creation verified", extract:"Extracted 11 records, exported CSV + Excel", logout:"Logged out" };
  const PEOPLE = [["Amelia","Brooks","Chief Technology Officer","Full-Time Permanent","Engineering","Rhea Kapoor"],["Rhea","Kapoor","Chief Executive Officer","Full-Time Permanent","Management",""],["Daniel","Okafor","HR Manager","Full-Time Permanent","Human Resources","Rhea Kapoor"],["Sofia","Marino","QA Engineer","Full-Time Contract","Quality Assurance","Amelia Brooks"],["Kenji","Watanabe","Software Engineer","Full-Time Permanent","Engineering","Amelia Brooks"],["Priya","Nair","Business Analyst","Part-Time Contract","Business Development","Daniel Okafor"],["Lucas","Fernandez","Payroll Administrator","Full-Time Permanent","Finance","Daniel Okafor"],["Hana","Lindqvist","Sales Executive","Full-Time Probation","Sales & Marketing","Rhea Kapoor"],["Omar","Haddad","Support Engineer","Full-Time Permanent","Customer Success","Amelia Brooks"],["Chloe","Dubois","Recruiter","Part-Time Internship","Human Resources","Daniel Okafor"]];
  const ts = () => new Date().toTimeString().slice(0, 8);

  function start(p) {
    const id = Math.random().toString(16).slice(2, 10);
    const r = { id, mode: "demo", status: "running", error: null, username: p.username, verified: false, employees: [], logs: [], files: {}, screenshots: [],
      employee: { first_name: p.first_name, last_name: p.last_name, employee_id: p.employee_id },
      steps: STEPS.map(([key, label]) => ({ key, label, status: "pending", message: "" })), started_at: Date.now()/1000, finished_at: null };
    runs[id] = r;
    const log = (msg, level = "INFO") => r.logs.push({ ts: ts(), level, msg });
    log("Run started in DEMO mode (browser preview – backend not connected)");
    let i = 0;
    const next = () => {
      if (i >= STEPS.length) { r.status = "success"; r.finished_at = Date.now()/1000; log("Automation completed successfully"); return; }
      const s = r.steps[i]; s.status = "running"; s.message = "In progress…"; log(`${s.key}: ${s.label}…`);
      setTimeout(() => {
        if (s.key === "login" && (p.username !== "Admin" || p.password !== "admin123")) {
          s.status = "failed"; s.message = "Login rejected: Invalid credentials"; log("login: FAILED - Invalid credentials", "ERROR");
          r.status = "failed"; r.error = "Login rejected: Invalid credentials"; r.finished_at = Date.now()/1000; return;
        }
        s.status = "done"; s.message = MSG[s.key]; log(`${s.key}: done - ${s.message}`);
        if (s.key === "verify") r.verified = true;
        if (s.key === "extract") {
          r.employees = [{ emp_id: p.employee_id, first_name: p.first_name, last_name: p.last_name, job_title: "", status: "", sub_unit: "", supervisor: "" },
            ...PEOPLE.map((x, n) => ({ emp_id: String(n + 1).padStart(4, "0"), first_name: x[0], last_name: x[1], job_title: x[2], status: x[3], sub_unit: x[4], supervisor: x[5] }))];
        }
        i++; next();
      }, 650 + Math.random() * 450);
    };
    next();
    return { run_id: id };
  }
  return { config: () => ({ default_username: "Admin", default_password: "admin123", target_url: "https://opensource-demo.orangehrmlive.com", headless: true }),
    start, get: (id) => JSON.parse(JSON.stringify(runs[id])), list: () => Object.values(runs).reverse() };
})();
