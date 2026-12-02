"""
TalentSphere Enterprise 2.0 - Notifications & Reports Module
"""

import streamlit as st
import pandas as pd
from ui.theme import THEME
from ui.components import page_header, stat_row, empty_state
from database.session import get_db_session
from database.models.notification import Notification
from services.employee_service import EmployeeService
from services.performance_service import PerformanceService
from services.recruitment_service import RecruitmentService
from services.career_service import CareerService
from services.learning_service import LearningService
from services.report_service import ReportService
from core.permissions import Role


def render_notifications_module(current_user: dict):
    page_header("Notification Center", "System broadcasts, review invitations, and status alerts.", "Alerts", "blue")

    with get_db_session() as db:
        notes = db.query(Notification).filter(Notification.user_id == current_user["id"]).order_by(Notification.created_at.desc()).all()
        if notes:
            for n in notes:
                st.markdown(f"""
                <div class="ts-card" style="border-left: 4px solid {THEME['primary']};">
                    <div style="display: flex; justify-content: space-between;">
                        <h4 style="margin: 0;">{n.title}</h4>
                        <span class="ts-badge ts-badge-{'blue' if not n.is_read else 'gray'}">{'Unread' if not n.is_read else 'Read'}</span>
                    </div>
                    <p style="margin: 0.4rem 0; font-size: 0.9rem; color: {THEME['secondary']};">{n.message}</p>
                    <div style="font-size: 0.75rem; color: {THEME['secondary']};">{str(n.created_at.date()) if n.created_at else ''}</div>
                </div>
                """, unsafe_allow_html=True)
        else:
            empty_state("No Notifications", "You're all caught up! New alerts will appear here.", "bell")


def render_reports_module(current_user: dict):
    role = current_user.get("role", "")
    is_admin = role in [Role.SUPER_ADMIN.value, Role.HR_ADMIN.value]

    if is_admin:
        _render_admin_reports(current_user)
    else:
        _render_personal_reports(current_user)


@st.cache_data(ttl=120, show_spinner=False)
def _cached_talent_pdf(employees_tuple: tuple) -> bytes:
    return ReportService.generate_talent_summary_pdf([dict(item) for item in employees_tuple])


@st.cache_data(ttl=120, show_spinner=False)
def _cached_perf_pdf(reviews_tuple: tuple, apps_tuple: tuple) -> bytes:
    return ReportService.generate_performance_recruitment_pdf(
        [dict(item) for item in reviews_tuple],
        [dict(item) for item in apps_tuple],
    )


def _render_admin_reports(current_user: dict):
    page_header("Enterprise Reports & Intelligence", "Preview corporate datasets and download 1-click PDF dossiers & CSV exports.", "Reporting", "blue")

    employees = EmployeeService.get_all_employees()
    reviews = PerformanceService.get_all_reviews()
    applications = RecruitmentService.get_applications()

    stat_row([
        {"title": "Workforce Records", "value": len(employees), "subtitle": "Included in Talent PDF", "icon": "users", "color": THEME["primary"]},
        {"title": "Performance Reviews", "value": len(reviews), "subtitle": "Appraisal evaluations", "icon": "award", "color": THEME["dark_blue"]},
        {"title": "Candidate Pipeline", "value": len(applications), "subtitle": "Recruitment applications", "icon": "briefcase", "color": THEME["success"]},
    ])

    st.markdown("<div style='margin-top: 1.25rem;'></div>", unsafe_allow_html=True)
    tab_wf, tab_perf, tab_pers = st.tabs(["📊 Workforce Talent Report", "📈 Performance & Recruitment Report", "👤 Personal Executive Dossier"])

    with tab_wf:
        st.markdown(f"""
        <div class="ts-card" style="border-left: 4px solid {THEME['primary']};">
            <h4 style="margin: 0 0 0.35rem 0;">Workforce Talent Review Report</h4>
            <p style="margin: 0; color: {THEME['secondary']}; font-size: 0.9rem;">Complete directory with employee codes, designations, departments, and work locations.</p>
        </div>
        """, unsafe_allow_html=True)

        wf_pdf = _cached_talent_pdf(tuple(tuple(sorted(e.items())) for e in employees))
        wf_csv = ReportService.export_csv(employees)
        col_d1, col_d2 = st.columns(2)
        with col_d1:
            st.download_button(
                "⬇️ Download Workforce PDF Report",
                data=wf_pdf,
                file_name="TalentSphere_Workforce_Report.pdf",
                mime="application/pdf",
                key="dl_admin_wf_pdf",
                use_container_width=True,
                type="primary",
            )
        with col_d2:
            st.download_button(
                "⬇️ Export Workforce CSV",
                data=wf_csv or "No records",
                file_name="TalentSphere_Workforce.csv",
                mime="text/csv",
                key="dl_admin_wf_csv",
                use_container_width=True,
            )

        if employees:
            st.markdown("#### Live Report Data Preview")
            df_e = pd.DataFrame(employees)
            cols = [c for c in ["employee_code", "full_name", "designation", "department", "work_location", "status"] if c in df_e.columns]
            st.dataframe(df_e[cols], use_container_width=True, hide_index=True)

    with tab_perf:
        st.markdown(f"""
        <div class="ts-card" style="border-left: 4px solid {THEME['success']};">
            <h4 style="margin: 0 0 0.35rem 0;">Performance & Recruitment Summary Report</h4>
            <p style="margin: 0; color: {THEME['secondary']}; font-size: 0.9rem;">Consolidated employee appraisal ratings, manager feedback, and candidate screening pipeline.</p>
        </div>
        """, unsafe_allow_html=True)

        perf_pdf = _cached_perf_pdf(
            tuple(tuple(sorted(r.items())) for r in reviews),
            tuple(tuple(sorted(a.items())) for a in applications),
        )
        perf_csv = ReportService.export_csv(reviews)
        col_p1, col_p2 = st.columns(2)
        with col_p1:
            st.download_button(
                "⬇️ Download Performance & Hiring PDF",
                data=perf_pdf,
                file_name="TalentSphere_Performance_Hiring_Report.pdf",
                mime="application/pdf",
                key="dl_admin_perf_pdf",
                use_container_width=True,
                type="primary",
            )
        with col_p2:
            st.download_button(
                "⬇️ Export Performance Reviews CSV",
                data=perf_csv or "No records",
                file_name="TalentSphere_Reviews.csv",
                mime="text/csv",
                key="dl_admin_perf_csv",
                use_container_width=True,
            )

        if reviews:
            st.markdown("#### Live Performance Data Preview")
            df_r = pd.DataFrame(reviews)
            cols_r = [c for c in ["employee_name", "review_cycle", "overall_score", "reviewer_name", "status"] if c in df_r.columns]
            st.dataframe(df_r[cols_r], use_container_width=True, hide_index=True)

    with tab_pers:
        _render_personal_report_section(current_user)


def _render_personal_reports(current_user: dict):
    page_header("My Career & Performance Report", "Generate and download your personalized PDF dossier, KPI progress, and career milestones.", "Career Report", "blue")
    _render_personal_report_section(current_user)


def _render_personal_report_section(current_user: dict):
    role = current_user.get("role", "")
    user_id = current_user["id"]
    summary_items = []
    goals = []
    reviews = []

    emp = EmployeeService.get_employee_by_user_id(user_id)
    enrollments = LearningService.get_user_enrollments(user_id)
    career_goals = CareerService.get_career_goals(user_id)

    if emp:
        goals = PerformanceService.get_employee_goals(emp["id"])
        reviews = PerformanceService.get_all_reviews(emp["id"])
        summary_items.extend([
            {"label": "Employee Code", "value": emp.get("employee_code", "-")},
            {"label": "Designation", "value": emp.get("designation", "-")},
            {"label": "Department", "value": emp.get("department", "-")},
            {"label": "Active KPI Goals", "value": str(len(goals))},
            {"label": "Completed Reviews", "value": str(len(reviews))},
        ])
    else:
        summary_items.append({"label": "Account Status", "value": "Active Enterprise Member"})

    summary_items.append({"label": "Courses Enrolled", "value": str(len(enrollments))})
    combined_goals = goals + career_goals

    stat_row([
        {"title": "Profile Type", "value": role, "subtitle": "Verified workspace", "icon": "shield_check", "color": THEME["primary"]},
        {"title": "Goals & Milestones", "value": len(combined_goals), "subtitle": "KPIs & Career tracks", "icon": "award", "color": THEME["success"]},
        {"title": "Learning Enrollments", "value": len(enrollments), "subtitle": "Academy courses", "icon": "cpu", "color": THEME["dark_blue"]},
    ])

    st.markdown("<div style='margin-top: 1.25rem;'></div>", unsafe_allow_html=True)
    personal_pdf = ReportService.generate_personal_career_pdf(current_user, summary_items, combined_goals, reviews)
    personal_csv = ReportService.export_csv(combined_goals or summary_items)

    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "⬇️ Download My Personal Career PDF",
            data=personal_pdf,
            file_name="TalentSphere_Personal_Career_Report.pdf",
            mime="application/pdf",
            key="dl_personal_career_pdf",
            use_container_width=True,
            type="primary",
        )
    with col2:
        st.download_button(
            "⬇️ Export My Career Data (CSV)",
            data=personal_csv or "No records",
            file_name="TalentSphere_Personal_Career.csv",
            mime="text/csv",
            key="dl_personal_career_csv",
            use_container_width=True,
        )

    st.markdown("#### Live Report Preview")
    if combined_goals:
        st.dataframe(pd.DataFrame(combined_goals), use_container_width=True, hide_index=True)
    else:
        st.dataframe(pd.DataFrame(summary_items), use_container_width=True, hide_index=True)
