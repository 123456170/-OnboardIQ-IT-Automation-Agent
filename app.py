"""
OnboardIQ — Intelligent IT Onboarding & Offboarding Automation Agent
Zero-trust, rule-based, no API key required.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from fpdf import FPDF
import io
import json

# ──────────────────────────────────────────────────────────────────────────────
# ROLE → SYSTEMS MAPPING  (zero-trust: minimum access by default)
# ──────────────────────────────────────────────────────────────────────────────
ROLE_MATRIX = {
    "Software Engineer": {
        "Active Directory": {"access": "Domain User", "group": "Engineering-Users", "lead_days": 1},
        "Google / M365": {"access": "Standard Email + Drive", "license": "Business Standard", "lead_days": 1},
        "GitHub": {"access": "Developer (write to team repos)", "group": "eng-team", "lead_days": 1},
        "Slack": {"access": "Member – #engineering, #general", "lead_days": 1},
        "Jira": {"access": "Developer role", "lead_days": 1},
        "Confluence": {"access": "Editor – Engineering space", "lead_days": 1},
        "VPN": {"access": "Standard VPN profile", "lead_days": 2},
        "AWS / Cloud Console": {"access": "Read-only + Deploy (dev env only)", "lead_days": 3},
        "1Password / Secrets Manager": {"access": "Engineering vault – read", "lead_days": 2},
        "Laptop (Hardware)": {"access": "MacBook Pro 14\" or Dell XPS 15", "lead_days": 5},
    },
    "Data Scientist": {
        "Active Directory": {"access": "Domain User", "group": "DataScience-Users", "lead_days": 1},
        "Google / M365": {"access": "Standard Email + Drive", "license": "Business Standard", "lead_days": 1},
        "GitHub": {"access": "Developer (write to ds-team repos)", "group": "ds-team", "lead_days": 1},
        "Slack": {"access": "Member – #data, #general", "lead_days": 1},
        "Jira": {"access": "Developer role", "lead_days": 1},
        "Confluence": {"access": "Editor – Data space", "lead_days": 1},
        "VPN": {"access": "Standard VPN profile", "lead_days": 2},
        "AWS / Cloud Console": {"access": "Read-only S3 + SageMaker Studio (sandbox)", "lead_days": 3},
        "Databricks / Snowflake": {"access": "Analyst role – dev workspace", "lead_days": 4},
        "Laptop (Hardware)": {"access": "MacBook Pro 16\" (GPU config)", "lead_days": 5},
    },
    "Product Manager": {
        "Active Directory": {"access": "Domain User", "group": "Product-Users", "lead_days": 1},
        "Google / M365": {"access": "Standard Email + Drive", "license": "Business Standard", "lead_days": 1},
        "GitHub": {"access": "Read-only (product repos)", "lead_days": 1},
        "Slack": {"access": "Member – #product, #general, #eng-announcements", "lead_days": 1},
        "Jira": {"access": "Product Manager role", "lead_days": 1},
        "Confluence": {"access": "Editor – Product space", "lead_days": 1},
        "VPN": {"access": "Standard VPN profile", "lead_days": 2},
        "Figma": {"access": "Viewer (Editor on request + justification)", "lead_days": 2},
        "Analytics (Amplitude/Mixpanel)": {"access": "Viewer", "lead_days": 2},
        "Laptop (Hardware)": {"access": "MacBook Air 15\"", "lead_days": 5},
    },
    "HR Specialist": {
        "Active Directory": {"access": "Domain User", "group": "HR-Users", "lead_days": 1},
        "Google / M365": {"access": "Standard Email + Drive", "license": "Business Standard", "lead_days": 1},
        "Slack": {"access": "Member – #hr, #general", "lead_days": 1},
        "Jira": {"access": "Viewer", "lead_days": 1},
        "Confluence": {"access": "Editor – HR space", "lead_days": 1},
        "VPN": {"access": "Standard VPN profile", "lead_days": 2},
        "HRIS (Workday/BambooHR)": {"access": "HR Analyst role", "lead_days": 3},
        "DocuSign": {"access": "Sender", "lead_days": 2},
        "Laptop (Hardware)": {"access": "MacBook Air 13\" or Dell Latitude", "lead_days": 5},
    },
    "Finance Analyst": {
        "Active Directory": {"access": "Domain User", "group": "Finance-Users", "lead_days": 1},
        "Google / M365": {"access": "Standard Email + Drive", "license": "Business Standard", "lead_days": 1},
        "Slack": {"access": "Member – #finance, #general", "lead_days": 1},
        "Jira": {"access": "Viewer", "lead_days": 1},
        "Confluence": {"access": "Editor – Finance space", "lead_days": 1},
        "VPN": {"access": "Standard VPN profile", "lead_days": 2},
        "ERP (NetSuite/SAP)": {"access": "Analyst role – read + journal entry", "lead_days": 4},
        "Expensify / Concur": {"access": "Employee", "lead_days": 2},
        "Laptop (Hardware)": {"access": "Dell Latitude or MacBook Air", "lead_days": 5},
    },
    "IT Engineer": {
        "Active Directory": {"access": "Domain Admin (scoped OU)", "group": "IT-Admins", "lead_days": 1},
        "Google / M365": {"access": "Standard Email + Admin Console (limited)", "license": "Business Plus", "lead_days": 1},
        "GitHub": {"access": "Developer + Infra repos", "group": "infra-team", "lead_days": 1},
        "Slack": {"access": "Member – #it, #infra, #general", "lead_days": 1},
        "Jira": {"access": "IT Admin role", "lead_days": 1},
        "Confluence": {"access": "Editor – IT space", "lead_days": 1},
        "VPN": {"access": "Privileged VPN profile", "lead_days": 2},
        "AWS / Cloud Console": {"access": "PowerUser (prod read-only, dev full)", "lead_days": 3},
        "1Password / Secrets Manager": {"access": "IT vault – read/write", "lead_days": 2},
        "MDM (Jamf/Intune)": {"access": "Admin", "lead_days": 2},
        "Laptop (Hardware)": {"access": "MacBook Pro 14\" + YubiKey", "lead_days": 5},
    },
    "Sales Representative": {
        "Active Directory": {"access": "Domain User", "group": "Sales-Users", "lead_days": 1},
        "Google / M365": {"access": "Standard Email + Drive", "license": "Business Standard", "lead_days": 1},
        "Slack": {"access": "Member – #sales, #general", "lead_days": 1},
        "Jira": {"access": "Viewer", "lead_days": 1},
        "Confluence": {"access": "Viewer", "lead_days": 1},
        "VPN": {"access": "Standard VPN profile", "lead_days": 2},
        "CRM (Salesforce/HubSpot)": {"access": "Sales User", "lead_days": 2},
        "Outreach / SalesLoft": {"access": "Rep", "lead_days": 2},
        "ZoomInfo / Apollo": {"access": "Prospecting seat", "lead_days": 3},
        "Laptop (Hardware)": {"access": "MacBook Air 13\" or Dell Latitude", "lead_days": 5},
    },
    "DevOps / SRE": {
        "Active Directory": {"access": "Domain User + Service Account rights", "group": "DevOps-Users", "lead_days": 1},
        "Google / M365": {"access": "Standard Email + Drive", "license": "Business Standard", "lead_days": 1},
        "GitHub": {"access": "Developer + CI/CD repos (write)", "group": "devops-team", "lead_days": 1},
        "Slack": {"access": "Member – #devops, #alerts, #general", "lead_days": 1},
        "Jira": {"access": "Developer role", "lead_days": 1},
        "Confluence": {"access": "Editor – DevOps / Runbooks space", "lead_days": 1},
        "VPN": {"access": "Privileged VPN profile", "lead_days": 2},
        "AWS / Cloud Console": {"access": "PowerUser (all envs read, prod deploy gated)", "lead_days": 3},
        "PagerDuty / OpsGenie": {"access": "Responder", "lead_days": 2},
        "Datadog / Grafana": {"access": "Editor", "lead_days": 2},
        "1Password / Secrets Manager": {"access": "DevOps vault – read/write", "lead_days": 2},
        "Laptop (Hardware)": {"access": "MacBook Pro 14\" + YubiKey", "lead_days": 5},
    },
}

AT_RISK_THRESHOLD = 3  # business days

# ──────────────────────────────────────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def business_days_from_now(n: int) -> str:
    count, d = 0, datetime.today()
    while count < n:
        d += timedelta(days=1)
        if d.weekday() < 5:
            count += 1
    return d.strftime("%Y-%m-%d")


def review_dates(start: str) -> dict:
    sd = datetime.strptime(start, "%Y-%m-%d")
    return {
        "30-day": (sd + timedelta(days=30)).strftime("%Y-%m-%d"),
        "60-day": (sd + timedelta(days=60)).strftime("%Y-%m-%d"),
        "90-day": (sd + timedelta(days=90)).strftime("%Y-%m-%d"),
    }


def generate_checklist(role: str) -> pd.DataFrame:
    systems = ROLE_MATRIX.get(role, {})
    rows = []
    for system, meta in systems.items():
        risk = "🔴 AT_RISK" if meta["lead_days"] > AT_RISK_THRESHOLD else "✅ On-Track"
        rows.append({
            "System / Item": system,
            "Access Level": meta.get("access", "—"),
            "License / Group": meta.get("license", meta.get("group", "—")),
            "Lead Time (days)": meta["lead_days"],
            "Target Ready Date": business_days_from_now(meta["lead_days"]),
            "Status": risk,
        })
    return pd.DataFrame(rows)


def generate_tickets(info: dict, role: str) -> list:
    systems = ROLE_MATRIX.get(role, {})
    tickets = []
    for system, meta in systems.items():
        tickets.append({
            "Ticket": f"PROV-{system.replace(' ','').upper()[:10]}",
            "System": system,
            "Summary": f"[Onboarding] Provision {system} for {info['name']}",
            "Assignee": "IT Provisioning Team",
            "Priority": "High" if meta["lead_days"] > AT_RISK_THRESHOLD else "Medium",
            "Description": (
                f"New Hire: {info['name']}\n"
                f"Role: {role}\n"
                f"Department: {info['department']}\n"
                f"Manager: {info['manager']}\n"
                f"Start Date: {info['start_date']}\n"
                f"Location: {info['location']}\n\n"
                f"Access Required: {meta.get('access','—')}\n"
                f"Group / License: {meta.get('license', meta.get('group','—'))}\n"
                f"Lead Time: {meta['lead_days']} business day(s)\n"
                f"Target Ready: {business_days_from_now(meta['lead_days'])}\n\n"
                f"ZERO-TRUST NOTE: Grant minimum access only. "
                f"Any elevation requires manager justification ticket."
            ),
            "Due Date": business_days_from_now(meta["lead_days"]),
        })
    return tickets


def generate_welcome_email(info: dict, role: str) -> str:
    systems = ROLE_MATRIX.get(role, {})
    system_list = "\n".join([f"  • {s}: {m.get('access','—')}" for s, m in systems.items()])
    return f"""
Subject: Welcome to the Team, {info['name'].split()[0]}! 🎉 — Your IT Setup & Day-One Guide

Hi {info['name'].split()[0]},

Welcome aboard! We're thrilled to have you join us as {role} in the {info['department']} team.
Your manager {info['manager']} is excited to have you start on {info['start_date']}.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔐 YOUR ACCOUNT & LOGIN INSTRUCTIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Corporate Email  : {info['name'].replace(' ','.').lower()}@company.com
• Temporary Password: Welcome@{info['start_date'].replace('-','')}!  (change on first login)
• MFA Setup        : You MUST enroll MFA before accessing any system.
  → Guide: https://intranet.company.com/mfa-setup
• VPN              : Download GlobalProtect from https://intranet.company.com/vpn

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💻 SYSTEMS PROVISIONED FOR YOUR ROLE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{system_list}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 FIRST-WEEK TECHNOLOGY CHECKLIST
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Day 1  □ Collect laptop from IT (Room 101 or courier delivery)
       □ Log in and change your temporary password
       □ Enroll MFA on all required apps
       □ Connect to VPN & verify access
       □ Set up Slack and join your team channels
Day 2  □ Verify email, calendar, and Google/M365 Drive access
       □ Log in to Jira / Confluence
       □ Accept GitHub org invite (check your email)
Day 3  □ Review your role-specific tool access above
       □ Complete Security Awareness Training (link in your email)
Day 5  □ Confirm all accesses are working with your manager
       □ Raise an IT ticket if anything is missing: it-support@company.com

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📞 IT SUPPORT CONTACTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• IT Helpdesk   : it-support@company.com | Slack: #it-help
• IT Hotline    : +1-800-IT-HELPX (Mon–Fri 8 am–6 pm)
• Self-Service  : https://intranet.company.com/it-portal
• Emergency     : it-oncall@company.com

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠️  SECURITY REMINDERS (Zero-Trust Policy)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Never share passwords or MFA codes.
• Access is granted on least-privilege; request elevation via your manager.
• Report suspicious activity immediately to security@company.com.

Looking forward to seeing you on {info['start_date']}!

Warm regards,
IT Onboarding Team — OnboardIQ Automated System
"""


def generate_offboarding(info: dict, role: str, offboard_date: str) -> tuple[pd.DataFrame, str]:
    systems = ROLE_MATRIX.get(role, {})
    # Reverse order: most critical / privileged first
    reversed_systems = list(reversed(list(systems.items())))
    rows, audit = [], []
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")

    for system, meta in reversed_systems:
        rows.append({
            "Step": len(rows) + 1,
            "Action": f"Revoke {system} access",
            "System": system,
            "Access Being Removed": meta.get("access", "—"),
            "Owner": "IT Provisioning Team",
            "Due Date": offboard_date,
            "Status": "⬜ Pending",
        })
        audit.append(f"[{ts}] SCHEDULED | REVOKE | {system} | User: {info['name']} | Access: {meta.get('access','—')}")

    # Additional offboarding steps
    extra_steps = [
        ("Transfer data ownership", "Google Drive / M365 / GitHub", "Manager + IT"),
        ("Archive email & messaging", "Google / M365 / Slack", "IT"),
        ("Recover hardware", f"Laptop, peripherals, YubiKey", "IT Asset Management"),
        ("Remove from distribution lists", "Active Directory / Google Groups", "IT"),
        ("Disable Active Directory account", "Active Directory", "IT"),
        ("Archive AD account (hold 90 days)", "Active Directory", "IT"),
        ("Notify payroll & HR systems", "HRIS / Payroll", "HR + IT"),
        ("Compliance audit log finalized", "IT Security GRC Tool", "IT Security"),
    ]
    for action, system, owner in extra_steps:
        rows.append({
            "Step": len(rows) + 1,
            "Action": action,
            "System": system,
            "Access Being Removed": "—",
            "Owner": owner,
            "Due Date": offboard_date,
            "Status": "⬜ Pending",
        })
        audit.append(f"[{ts}] SCHEDULED | {action.upper()} | {system} | User: {info['name']}")

    audit_trail = "\n".join(audit)
    return pd.DataFrame(rows), audit_trail


def _safe(text: str) -> str:
    """Replace characters outside latin-1 range with ASCII equivalents."""
    return (
        text.replace("\u2014", "-")   # em dash
            .replace("\u2013", "-")   # en dash
            .replace("\u2019", "'")   # right single quote
            .replace("\u2018", "'")   # left single quote
            .replace("\u201c", '"')   # left double quote
            .replace("\u201d", '"')   # right double quote
            .encode("latin-1", errors="replace")
            .decode("latin-1")
    )


def df_to_pdf_bytes(title: str, df: pd.DataFrame) -> bytes:
    pdf = FPDF(orientation="L", unit="mm", format="A3")
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, _safe(title), ln=True, align="C")
    pdf.set_font("Helvetica", "B", 8)
    cols = list(df.columns)
    col_w = (pdf.w - 20) / len(cols)
    for c in cols:
        pdf.cell(col_w, 8, _safe(str(c))[:25], border=1, align="C")
    pdf.ln()
    pdf.set_font("Helvetica", size=7)
    for _, row in df.iterrows():
        for c in cols:
            val = _safe(str(row[c]))[:35]
            pdf.cell(col_w, 7, val, border=1)
        pdf.ln()
    return bytes(pdf.output())


# ──────────────────────────────────────────────────────────────────────────────
# STREAMLIT UI
# ──────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="OnboardIQ",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar ──
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/000000/security-checked.png", width=72)
    st.title("OnboardIQ")
    st.caption("Intelligent IT Onboarding & Offboarding Agent")
    st.divider()
    mode = st.radio("Mode", ["🟢 Onboarding", "🔴 Offboarding"], index=0)
    st.divider()
    st.markdown("**Zero-Trust Policy Active**")
    st.markdown("Default: minimum access  \nElevation requires justification")
    st.divider()
    st.caption("v1.0 · No API key required")

# ── Main ──
st.title("🤖 OnboardIQ — IT Automation Agent")

# ═══════════════════════════════════════════════════════════════════════════════
#  ONBOARDING
# ═══════════════════════════════════════════════════════════════════════════════
if mode == "🟢 Onboarding":
    st.header("New Hire Onboarding")

    with st.form("onboard_form"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Full Name *", placeholder="Jane Smith")
            role = st.selectbox("Role *", list(ROLE_MATRIX.keys()))
            department = st.text_input("Department *", placeholder="Engineering")
        with col2:
            location = st.text_input("Location *", placeholder="New York, NY")
            start_date = st.date_input("Start Date *", min_value=datetime.today().date())
            manager = st.text_input("Manager Name *", placeholder="John Doe")
        submitted = st.form_submit_button("🚀 Generate Onboarding Package", use_container_width=True)

    if submitted:
        if not all([name, department, location, manager]):
            st.error("Please fill in all required fields.")
            st.stop()

        info = {
            "name": name,
            "department": department,
            "location": location,
            "start_date": str(start_date),
            "manager": manager,
        }

        st.success(f"✅ Onboarding package generated for **{name}** ({role})")

        # ── 1. Provisioning Checklist ──────────────────────────────────────────
        st.subheader("1 · Provisioning Checklist")
        checklist_df = generate_checklist(role)

        at_risk = checklist_df[checklist_df["Status"] == "🔴 AT_RISK"]
        on_track = checklist_df[checklist_df["Status"] == "✅ On-Track"]
        c1, c2, c3 = st.columns(3)
        c1.metric("Total Items", len(checklist_df))
        c2.metric("✅ On-Track", len(on_track))
        c3.metric("🔴 AT_RISK (>3 days lead)", len(at_risk))

        st.dataframe(checklist_df, use_container_width=True, hide_index=True,
                     column_config={"Status": st.column_config.TextColumn(width="small")})

        if not at_risk.empty:
            st.warning(f"⚠️ **AT_RISK items** require >3 business days. Initiate requests immediately!\n\n" +
                       ", ".join(at_risk["System / Item"].tolist()))

        pdf_bytes = df_to_pdf_bytes(f"Provisioning Checklist — {name} ({role})", checklist_df)
        st.download_button("⬇ Download Checklist PDF", pdf_bytes,
                           f"checklist_{name.replace(' ','_')}.pdf", "application/pdf")

        # ── 2. Dependencies & Critical Path ───────────────────────────────────
        st.subheader("2 · Dependencies & Critical Path")
        st.markdown("""
| Dependency | Blocks | Notes |
|---|---|---|
| Active Directory account created | All SSO-integrated apps | Must be first step |
| MFA enrollment | VPN, Cloud, GitHub | User must have device |
| VPN operational | AWS/Cloud, internal tools | Needs AD + MFA first |
| Hardware delivered | Local setup | AT_RISK if > 3 days |
| GitHub org invite accepted | Code access | Depends on email |
""")
        if not at_risk.empty:
            for _, row in at_risk.iterrows():
                st.error(f"🔴 **AT_RISK**: {row['System / Item']} — "
                         f"{row['Lead Time (days)']}d lead → ready {row['Target Ready Date']}. "
                         f"Raise request TODAY.")

        # ── 3. Provisioning Tickets ────────────────────────────────────────────
        st.subheader("3 · Provisioning Request Tickets")
        tickets = generate_tickets(info, role)
        tickets_df = pd.DataFrame([{k: v for k, v in t.items() if k != "Description"} for t in tickets])
        st.dataframe(tickets_df, use_container_width=True, hide_index=True)

        with st.expander("📋 View Full Ticket Descriptions"):
            for t in tickets:
                st.markdown(f"---\n**{t['Ticket']} · {t['Summary']}**")
                st.code(t["Description"], language="text")

        pdf_bytes2 = df_to_pdf_bytes(f"Provisioning Tickets — {name} ({role})", tickets_df)
        st.download_button("⬇ Download Tickets PDF", pdf_bytes2,
                           f"tickets_{name.replace(' ','_')}.pdf", "application/pdf")

        # ── 4. Welcome Email ───────────────────────────────────────────────────
        st.subheader("4 · Day-One Welcome Email")
        email_body = generate_welcome_email(info, role)
        st.text_area("Welcome Email (copy & send)", email_body, height=420)
        st.download_button("⬇ Download Email (.txt)", email_body,
                           f"welcome_email_{name.replace(' ','_')}.txt", "text/plain")

        # ── 5. Access Reviews ──────────────────────────────────────────────────
        st.subheader("5 · Automated Access Review Schedule")
        reviews = review_dates(str(start_date))
        review_df = pd.DataFrame([
            {"Review": "30-Day Access Review", "Date": reviews["30-day"],
             "Reviewer": manager, "Focus": "Confirm all provisioned access is actively used; revoke unused."},
            {"Review": "60-Day Access Review", "Date": reviews["60-day"],
             "Reviewer": manager, "Focus": "Review elevated permissions; validate role alignment."},
            {"Review": "90-Day Access Review", "Date": reviews["90-day"],
             "Reviewer": f"{manager} + IT Security",
             "Focus": "Full access audit; confirm zero-trust posture; document any exceptions."},
        ])
        st.dataframe(review_df, use_container_width=True, hide_index=True)
        cal_text = "\n\n".join([
            f"ACCESS REVIEW — {r['Review']}\nDate: {r['Date']}\nReviewer: {r['Reviewer']}\nFocus: {r['Focus']}"
            for _, r in review_df.iterrows()
        ])
        st.download_button("⬇ Download Review Schedule (.txt)", cal_text,
                           f"access_reviews_{name.replace(' ','_')}.txt", "text/plain")


# ═══════════════════════════════════════════════════════════════════════════════
#  OFFBOARDING
# ═══════════════════════════════════════════════════════════════════════════════
else:
    st.header("Employee Offboarding")

    with st.form("offboard_form"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Full Name *", placeholder="Jane Smith")
            role = st.selectbox("Role *", list(ROLE_MATRIX.keys()))
            department = st.text_input("Department *", placeholder="Engineering")
        with col2:
            location = st.text_input("Location *", placeholder="New York, NY")
            offboard_date = st.date_input("Last Working Date *", min_value=datetime.today().date())
            manager = st.text_input("Manager Name *", placeholder="John Doe")
        reason = st.selectbox("Separation Type", ["Voluntary Resignation", "Involuntary Termination",
                                                   "Contract End", "Retirement", "Transfer"])
        submitted_off = st.form_submit_button("🔴 Generate Offboarding Package", use_container_width=True)

    if submitted_off:
        if not all([name, department, location, manager]):
            st.error("Please fill in all required fields.")
            st.stop()

        info = {"name": name, "department": department, "location": location,
                "manager": manager, "reason": reason}

        st.error(f"🔴 Offboarding initiated for **{name}** ({role}) · Last day: {offboard_date}")

        offboard_df, audit_trail = generate_offboarding(info, role, str(offboard_date))

        # ── Deprovisioning Checklist ───────────────────────────────────────────
        st.subheader("Deprovisioning Checklist (Reverse Order)")
        st.info("Access revocations are listed from highest-privilege to lowest per zero-trust protocol.")

        total = len(offboard_df)
        revoke_count = len(offboard_df[offboard_df["Action"].str.startswith("Revoke")])
        st.metric("Total Steps", total)

        st.dataframe(offboard_df, use_container_width=True, hide_index=True)

        pdf_bytes3 = df_to_pdf_bytes(f"Offboarding Checklist — {name} ({role})", offboard_df)
        st.download_button("⬇ Download Checklist PDF", pdf_bytes3,
                           f"offboard_{name.replace(' ','_')}.pdf", "application/pdf")

        # ── Compliance Audit Trail ─────────────────────────────────────────────
        st.subheader("Compliance Audit Trail")
        st.code(audit_trail, language="text")
        st.download_button("⬇ Download Audit Log (.txt)", audit_trail,
                           f"audit_{name.replace(' ','_')}.txt", "text/plain")

        # ── Separation Summary ─────────────────────────────────────────────────
        with st.expander("📄 Separation Summary"):
            summary = {
                "employee": name, "role": role, "department": department,
                "manager": manager, "last_day": str(offboard_date),
                "reason": reason, "total_deprovisioning_steps": total,
                "access_revocations": revoke_count,
                "generated_at": datetime.now().isoformat(),
                "zero_trust_policy": "All access revoked on or before last working day.",
                "data_retention": "Email/Drive archived 90 days per data retention policy.",
            }
            st.json(summary)
            st.download_button("⬇ Download Summary JSON",
                               json.dumps(summary, indent=2),
                               f"separation_summary_{name.replace(' ','_')}.json",
                               "application/json")

# ── Footer ──
st.divider()
st.caption("OnboardIQ · Zero-Trust IT Automation · All access grants follow least-privilege by default.")
