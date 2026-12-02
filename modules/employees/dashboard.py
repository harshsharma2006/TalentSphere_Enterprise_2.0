"""
TalentSphere Enterprise 2.0 - Employees Module
Handles HR Admin Employee Directory and Employee Self-Service Dashboard.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from ui.theme import THEME
from ui.components import (
    page_header, stat_row, metric_card, profile_card, empty_state,
    recent_activity_feed, quick_acceleration_cards
)
from services.employee_service import EmployeeService
from services.performance_service import PerformanceService
from services.career_service import CareerService
from services.report_service import ReportService
from core.permissions import Role

@st.cache_data(ttl=120, show_spinner=False)
def _cached_hr_pdf(employees_tuple: tuple) -> bytes:
    return ReportService.generate_talent_summary_pdf([dict(item) for item in employees_tuple])


def render_employee_module(current_user: dict):
    is_hr = current_user.get("role") in [Role.SUPER_ADMIN.value, Role.HR_ADMIN.value]

    if is_hr:
        render_hr_employee_management(current_user)
    else:
        render_employee_self_service(current_user)

def render_hr_employee_management(current_user: dict):
    page_header("Enterprise Workforce Directory", "Manage employee profiles, departments, designations, and talent records.", "HR Admin", "blue")

    employees = EmployeeService.get_all_employees()
    departments = EmployeeService.get_all_departments()

    stat_row([
        {"title": "Total Employees", "value": len(employees), "subtitle": "Full workforce count", "icon": "users", "color": THEME["primary"]},
        {"title": "Departments", "value": len(departments), "subtitle": "Operational units", "icon": "briefcase", "color": THEME["dark_blue"]},
        {"title": "Remote / Hybrid", "value": len([e for e in employees if e.get("work_location") in ["Remote", "Hybrid"]]), "subtitle": "Flexible workforce", "icon": "compass", "color": THEME["success"]},
        {"title": "Active Reviews", "value": len(PerformanceService.get_all_reviews()), "subtitle": "Cycles in progress", "icon": "award", "color": THEME["warning"]},
    ])

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Employee Directory", "Add New Employee", "Bulk CSV Import", "Invitation Codes", "Export Talent Reports"
    ])

    with tab1:
        st.subheader("Workforce Records")
        if employees:
            df = pd.DataFrame(employees)
            cols = ["employee_code", "full_name", "designation", "department", "email", "work_location", "manager"]
            avail = [c for c in cols if c in df.columns]

            # Search bar
            search = st.text_input("Filter by Name, Designation, or Department", placeholder="Search...", key="emp_search")
            if search:
                term = search.lower()
                df = df[df["full_name"].str.lower().str.contains(term) | df["designation"].str.lower().str.contains(term) | df["department"].str.lower().str.contains(term)]

            st.dataframe(df[avail], use_container_width=True, hide_index=True)

            if departments:
                st.markdown("#### Department Headcount Distribution")
                dept_df = pd.DataFrame([{"Department": d["name"], "Employees": d.get("employee_count", 0)} for d in departments])
                fig = px.bar(
                    dept_df, x="Department", y="Employees",
                    color="Department",
                    color_discrete_sequence=["#2563EB", "#007CC3", "#059669", "#D97706", "#1E40AF"]
                )
                fig.update_layout(
                    showlegend=False, height=280, margin=dict(l=10, r=10, t=10, b=10),
                    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
                )
                st.plotly_chart(fig, use_container_width=True)
        else:
            empty_state("No Employees Found", "Add employee records or seed demo data.")

    with tab2:
        st.subheader("Add Employee Record")
        from services.auth_service import AuthService
        users = [u for u in AuthService.list_users() if u.get("role") == Role.EMPLOYEE.value]

        with st.form("create_emp_form"):
            col1, col2 = st.columns(2)
            with col1:
                assigned_user_id = st.selectbox(
                    "Select Associated User Account*",
                    options=[u["id"] for u in users] if users else [0],
                    format_func=lambda uid: f"{[u['full_name'] for u in users if u['id'] == uid][0]} ({[u['email'] for u in users if u['id'] == uid][0]})" if users else "No unassigned employee users"
                )
                emp_code = st.text_input("Employee Code*", placeholder="e.g. EMP-1002")
                designation = st.text_input("Designation / Title*", placeholder="e.g. Senior Software Engineer")
            with col2:
                dept_id = st.selectbox(
                    "Department",
                    options=[d["id"] for d in departments],
                    format_func=lambda did: [d["name"] for d in departments if d["id"] == did][0]
                )
                location = st.selectbox("Work Location", ["Remote", "Hybrid", "New York HQ", "San Francisco Office", "London Hub"])

            submitted = st.form_submit_button("Register Employee", use_container_width=True)
            if submitted:
                if not emp_code or not designation or not users:
                    st.error("Please fill in all required fields.")
                else:
                    try:
                        res = EmployeeService.create_employee(
                            user_id=assigned_user_id,
                            employee_code=emp_code,
                            designation=designation,
                            department_id=dept_id,
                            work_location=location
                        )
                        st.success(f"Employee {emp_code} registered successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {str(e)}")

    with tab3:
        st.subheader("Bulk Employee Dataset Upload (CSV)")
        st.write("Upload a CSV file containing `employee_code`, `first_name`, `last_name`, `email`, `designation`, and optional `department_code` (`ENG`, `DS`, `HR`, `FIN`, `PROD`).")
        sample_csv = "employee_code,first_name,last_name,email,designation,department_code\nEMP-1002,Priya,Nair,priya.nair@talentsphere.local,Cloud DevOps Engineer,ENG\nEMP-1003,Rohan,Mehta,rohan.mehta@talentsphere.local,Data Scientist,DS\n"
        st.download_button("⬇️ Download Sample CSV Template", data=sample_csv, file_name="talentsphere_employee_template.csv", mime="text/csv")

        csv_file = st.file_uploader("Upload Employee CSV", type=["csv"], key="bulk_emp_csv")
        if csv_file is not None:
            try:
                import_df = pd.read_csv(csv_file)
                st.dataframe(import_df.head(10), use_container_width=True, hide_index=True)
                if st.button("🚀 Import Employees into Directory", type="primary"):
                    dept_by_code = {d["code"].upper(): d["id"] for d in departments}
                    default_dept_id = departments[0]["id"] if departments else None
                    created, skipped = 0, 0
                    for _, row in import_df.iterrows():
                        def _clean_cell(col_name):
                            val = row.get(col_name, "")
                            return "" if pd.isna(val) else str(val).strip()

                        code = _clean_cell("employee_code")
                        desig = _clean_cell("designation")
                        if not code or not desig:
                            skipped += 1
                            continue
                        d_code = _clean_cell("department_code").upper()
                        try:
                            EmployeeService.create_employee(
                                user_id=0,
                                employee_code=code,
                                designation=desig,
                                department_id=dept_by_code.get(d_code, default_dept_id),
                                first_name=_clean_cell("first_name"),
                                last_name=_clean_cell("last_name"),
                                email=_clean_cell("email")
                            )
                            created += 1
                        except Exception:
                            skipped += 1
                    st.success(f"Bulk import finished: {created} employee(s) added, {skipped} skipped (duplicates or incomplete rows).")
                    if created > 0:
                        st.rerun()
            except Exception as ex:
                st.error(f"Could not parse CSV: {ex}")

    with tab4:
        st.subheader("Organization & Department Invitation Codes")
        st.write("Share department invitation codes with new hires so they automatically join the right corporate department during self-registration.")

        invite_rows = [
            {
                "Department": d["name"],
                "Code": d["code"],
                "Invitation Code": f"TS-{d['code'].upper()}-2026",
                "Current Headcount": d.get("employee_count", 0)
            }
            for d in departments
        ]
        if invite_rows:
            st.dataframe(pd.DataFrame(invite_rows), use_container_width=True, hide_index=True)

        if "custom_invites" not in st.session_state:
            st.session_state["custom_invites"] = []

        col_inv1, col_inv2 = st.columns([2, 1])
        with col_inv1:
            sel_dept_code = st.selectbox(
                "Generate Custom Invite Code for Department",
                options=[d["code"] for d in departments] if departments else ["ENG"],
                key="hr_invite_dept_sel"
            )
        with col_inv2:
            st.markdown("<div style='margin-top: 1.8rem;'></div>", unsafe_allow_html=True)
            if st.button("🔑 Generate New Invite Code", use_container_width=True):
                import secrets
                new_code = f"TS-{sel_dept_code.upper()}-{secrets.token_hex(2).upper()}"
                st.session_state["custom_invites"].append({"Department": sel_dept_code, "Invite Code": new_code})
                st.success(f"Generated Invite Code: `{new_code}`")

        if st.session_state["custom_invites"]:
            st.markdown("#### Recently Generated Codes")
            st.dataframe(pd.DataFrame(st.session_state["custom_invites"]), use_container_width=True, hide_index=True)

    with tab5:
        st.subheader("Executive Talent Reports")
        st.write("Generate and download confidential PDF talent records or export CSV files for enterprise HRIS systems.")

        pdf_bytes = _cached_hr_pdf(tuple(tuple(sorted(e.items())) for e in employees))
        csv_str = ReportService.export_csv(employees)
        col_p1, col_p2 = st.columns(2)
        with col_p1:
            st.download_button(
                label="⬇️ Download Talent Summary PDF",
                data=pdf_bytes,
                file_name="TalentSphere_Workforce_Report.pdf",
                mime="application/pdf",
                key="hr_dir_pdf_dl",
                type="primary",
                use_container_width=True
            )
        with col_p2:
            st.download_button(
                label="⬇️ Export Directory to CSV",
                data=csv_str or "No records",
                file_name="TalentSphere_Employees.csv",
                mime="text/csv",
                key="hr_dir_csv_dl",
                use_container_width=True
            )

def render_employee_self_service(current_user: dict):
    page_header("Employee Self-Service Portal", "Personal performance, assigned KPI goals, and professional development.", "Employee", "green")

    emp = EmployeeService.get_employee_by_user_id(current_user["id"])
    emp_id = emp["id"] if emp else 1

    profile_card(
        name=f"{current_user.get('first_name', '')} {current_user.get('last_name', '')}".strip() or current_user.get("username"),
        role_title=emp.get("designation", "Software Engineer") if emp else "Enterprise Employee",
        email=current_user.get("email"),
        org_name=emp.get("department", "Engineering") if emp else "TalentSphere Global",
        stats=[
            {"label": "Code", "val": emp.get("employee_code", "EMP-001") if emp else "EMP-001"},
            {"label": "Location", "val": emp.get("work_location", "Remote") if emp else "Remote"},
            {"label": "Status", "val": "Active"}
        ]
    )

    tab1, tab2, tab3 = st.tabs(["Active Goals", "Performance Reviews", "Career Pathways"])

    with tab1:
        st.subheader("My Assigned KPI Goals & Milestone Momentum")
        goals = PerformanceService.get_employee_goals(emp_id)

        if goals:
            total_g = len(goals)
            achieved_g = len([g for g in goals if g["progress_percentage"] >= 100 or g["status"] in ["Achieved", "Completed"]])
            in_prog_g = total_g - achieved_g
            avg_prog = round(sum(g["progress_percentage"] for g in goals) / max(total_g, 1), 1)

            stat_row([
                {"title": "Total Goals", "value": total_g, "subtitle": "Assigned KPIs", "icon": "award", "color": THEME["primary"]},
                {"title": "In Progress", "value": in_prog_g, "subtitle": "Active milestones", "icon": "compass", "color": THEME["warning"]},
                {"title": "Completed", "value": achieved_g, "subtitle": "100% achieved", "icon": "shield_check", "color": THEME["success"]},
                {"title": "Overall Momentum", "value": f"{avg_prog}%", "subtitle": "Weighted completion", "icon": "cpu", "color": THEME["dark_blue"]},
            ])
            st.progress(min(1.0, avg_prog / 100.0))
            st.markdown("<div style='margin-top: 1rem;'></div>", unsafe_allow_html=True)

            for g in goals:
                status_cls = "ts-badge-green" if g["progress_percentage"] >= 100 else "ts-badge-blue"
                st.markdown(f"""
                <div class="ts-card">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <h4 style="margin: 0;">{g['title']}</h4>
                        <span class="ts-badge {status_cls}">{g['status']} ({g['progress_percentage']}%)</span>
                    </div>
                    <p style="color: {THEME['secondary']}; margin: 0.5rem 0; font-size: 0.9rem;">{g['description']}</p>
                    <div style="font-size: 0.8rem; color: {THEME['secondary']}; margin-bottom: 0.25rem;">Target Date: {g['target_date']} • Weight: {g['weightage']}</div>
                </div>
                """, unsafe_allow_html=True)
                col_sl, col_b1, col_b2 = st.columns([2.2, 0.9, 0.9])
                with col_sl:
                    new_prog = st.slider(f"Progress for '{g['title']}'", 0, 100, g["progress_percentage"], key=f"goal_prog_{g['id']}")
                    if new_prog != g["progress_percentage"]:
                        PerformanceService.update_goal_progress(g["id"], new_prog)
                        st.success("Progress saved!")
                        st.rerun()
                with col_b1:
                    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
                    if st.button("+25%", key=f"goal_plus25_{g['id']}", use_container_width=True, disabled=g["progress_percentage"] >= 100):
                        PerformanceService.update_goal_progress(g["id"], min(100, g["progress_percentage"] + 25))
                        st.rerun()
                with col_b2:
                    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
                    if st.button("✓ Complete", key=f"goal_done_{g['id']}", use_container_width=True, disabled=g["progress_percentage"] >= 100):
                        PerformanceService.update_goal_progress(g["id"], 100)
                        st.rerun()
        else:
            empty_state("No Active Goals", "Create a SMART goal below or work with your manager to establish quarterly KPIs.")

        with st.expander("➕ Create New SMART Goal", expanded=False):
            from datetime import date as dt_date
            with st.form("emp_new_goal_form"):
                g_title = st.text_input("Goal Title*", placeholder="e.g. Complete Kubernetes Security Certification")
                g_desc = st.text_area("Actionable Milestone Description", placeholder="Pass CKA exam and apply network policies to staging cluster.")
                g_due = st.date_input("Target Completion Date", value=dt_date(2026, 12, 31))
                if st.form_submit_button("Add SMART Goal", use_container_width=True):
                    if not g_title.strip():
                        st.error("Goal title is required.")
                    else:
                        PerformanceService.create_goal(emp_id, g_title.strip(), g_desc.strip() or g_title.strip(), g_due)
                        st.success(f"SMART Goal '{g_title}' added!")
                        st.rerun()

    with tab2:
        st.subheader("Performance Review History")
        reviews = PerformanceService.get_all_reviews(emp_id)
        if reviews:
            for r in reviews:
                st.markdown(f"""
                <div class="ts-card" style="border-left: 4px solid {THEME['primary']};">
                    <div style="display: flex; justify-content: space-between;">
                        <h4 style="margin: 0;">Cycle: {r['review_cycle']}</h4>
                        <div style="font-weight: 700; font-size: 1.15rem; color: {THEME['primary']};">Score: {r['overall_score']} / 5.0</div>
                    </div>
                    <p style="margin: 0.5rem 0; font-size: 0.9rem;"><strong>Manager Feedback:</strong> {r['manager_feedback']}</p>
                    <p style="margin: 0; font-size: 0.85rem; color: {THEME['secondary']};">Strengths: {r['strengths']} • Areas for Improvement: {r['areas_for_improvement']}</p>
                </div>
                """, unsafe_allow_html=True)
        else:
            empty_state("No Reviews on File", "Annual performance cycle evaluations will appear here.")

    with tab3:
        st.subheader("Career Progression Plan")
        c_goals = CareerService.get_career_goals(current_user["id"])
        if c_goals:
            for cg in c_goals:
                st.markdown(f"""
                <div class="ts-card">
                    <h4>Target: {cg['target_role']}</h4>
                    <p>Timeline: {cg['target_timeline_months']} months • Progress: {cg['progress_percentage']}%</p>
                    <ul>
                        {''.join([f'<li>{a}</li>' for a in cg.get('action_items', [])])}
                    </ul>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No active career goals saved yet. Navigate to Career Planning to set a roadmap.")

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
    quick_acceleration_cards([
        {
            "title": "📄 AI Resume Bullet Optimizer",
            "desc": "Transform plain responsibilities into high-impact STAR statements & verify ATS alignment.",
            "button_label": "Open Resume Optimizer",
            "nav_id": "resume",
            "accent": THEME["primary"],
        },
        {
            "title": "🧭 90-Day Career Coach",
            "desc": "Run skill-gap diagnostics and generate phased 30/60/90-day promotion blueprints.",
            "button_label": "Open Career Growth",
            "nav_id": "career",
            "accent": THEME["dark_blue"],
        },
        {
            "title": "📚 Learning Academy",
            "desc": "Enroll in verified technical and leadership courses aligned with your KPI goals.",
            "button_label": "Open Learning Academy",
            "nav_id": "learning",
            "accent": THEME["success"],
        },
    ], key_prefix="emp_accel")

    fallback_events = [
        {"tag": "GOAL", "title": f"Tracking {len(goals)} active KPI goal(s)", "timestamp": "Active Cycle", "variant": "blue"},
        {"tag": "PROFILE", "title": f"Verified Employee Record ({emp.get('employee_code', 'EMP-1001') if emp else 'EMP-1001'})", "timestamp": "Verified", "variant": "green"},
    ]
    recent_activity_feed(current_user["id"], fallback_items=fallback_events)
