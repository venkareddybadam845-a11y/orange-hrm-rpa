"""Simulated run (no browser, no network). Mirrors the live bot's steps so the dashboard can be
demonstrated offline. Accepts only the documented demo login to show success/failure handling."""
import random
import time

from automation import exporter
from automation.run_state import AutomationError, Run

_PEOPLE = [
    ("Amelia", "Brooks", "Chief Technology Officer", "Full-Time Permanent", "Engineering", "Rhea Kapoor"),
    ("Rhea", "Kapoor", "Chief Executive Officer", "Full-Time Permanent", "Management", ""),
    ("Daniel", "Okafor", "HR Manager", "Full-Time Permanent", "Human Resources", "Rhea Kapoor"),
    ("Sofia", "Marino", "QA Engineer", "Full-Time Contract", "Quality Assurance", "Amelia Brooks"),
    ("Kenji", "Watanabe", "Software Engineer", "Full-Time Permanent", "Engineering", "Amelia Brooks"),
    ("Priya", "Nair", "Business Analyst", "Part-Time Contract", "Business Development", "Daniel Okafor"),
    ("Lucas", "Fernandez", "Payroll Administrator", "Full-Time Permanent", "Finance", "Daniel Okafor"),
    ("Hana", "Lindqvist", "Sales Executive", "Full-Time Probation", "Sales & Marketing", "Rhea Kapoor"),
    ("Omar", "Haddad", "Support Engineer", "Full-Time Permanent", "Customer Success", "Amelia Brooks"),
    ("Chloe", "Dubois", "Recruiter", "Part-Time Internship", "Human Resources", "Daniel Okafor"),
]


def _pause(lo=0.5, hi=1.0):
    time.sleep(random.uniform(lo, hi))


def execute(run: Run, creds: dict, emp: dict, headless: bool = True) -> None:
    try:
        with run.step("open", "Opening OrangeHRM (simulated)") as note:
            _pause(); note("Login page loaded")
        with run.step("login", f"Logging in as '{creds['username']}'") as note:
            _pause()
            if creds["username"] != "Admin" or creds["password"] != "admin123":
                raise AutomationError("Login rejected: Invalid credentials")
            note("Authenticated, dashboard reached")
        with run.step("pim", "Opening the PIM module") as note:
            _pause(); note("PIM employee list opened")
        with run.step("add", f"Adding employee {emp['first_name']} {emp['last_name']} ({emp['employee_id']})") as note:
            _pause(0.8, 1.4); note("Employee saved")
        with run.step("verify", f"Searching for Employee Id {emp['employee_id']}") as note:
            _pause(); run.verified = True; note("Employee found in the list - creation verified")
        with run.step("extract", "Extracting employee list") as note:
            _pause()
            rows = [{
                "emp_id": emp["employee_id"], "first_name": emp["first_name"], "last_name": emp["last_name"],
                "job_title": "", "status": "", "sub_unit": "", "supervisor": "",
            }]
            for i, (f, l, job, st, unit, sup) in enumerate(_PEOPLE):
                rows.append({"emp_id": f"{i + 1:04d}", "first_name": f, "last_name": l, "job_title": job,
                             "status": st, "sub_unit": unit, "supervisor": sup})
            run.employees = rows
            run.files = exporter.export(run.id, rows)
            note(f"Extracted {len(rows)} records, exported CSV + Excel")
        with run.step("logout", "Logging out") as note:
            _pause(0.3, 0.6); note("Logged out")
        run.finish(True)
    except AutomationError as exc:
        run.finish(False, str(exc))
