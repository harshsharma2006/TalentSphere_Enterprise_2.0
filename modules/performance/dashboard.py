"""
TalentSphere Enterprise 2.0 - Performance & Goals Module
Reviews management, KPI tracking, tier filtering, and trajectory analytics.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from ui.theme import THEME
from ui.components import page_header, stat_row, empty_state
from services.performance_service import PerformanceService
from services.employee_service import EmployeeService
from core.permissions import Role


def render_performance_module(current_user: dict):
    page_header("Enterprise Performance & KPI Reviews", "Conduct reviews, track quarterly milestones, and analyze rating trajectories.", "Performance", "blue")

    is_manager = current_user.get("role") in [Role.SUPER_ADMIN.value, Role.HR_ADMIN.value]
    reviews = PerformanceService.get_all_reviews()

    stat_row([
        {"title": "Total Reviews", "value": len(reviews), "subtitle": "Evaluations recorded", "icon": "award", "color": THEME["primary"]},
        {"title": "Avg Org Score", "value": f"{round(sum([r['overall_score'] for r in reviews])/max(len(reviews),1), 1)} / 5.0", "subtitle": "Workforce rating", "icon": "compass", "color": THEME["success"]},
        {"title": "Completed Cycles", "value": len([r for r in reviews if r['status'] == 'COMPLETED']), "subtitle": "Finalized reviews", "icon": "shield_check", "color": THEME["dark_blue"]},
        {"title": "Top Performers", "value": len([r for r in reviews if r['overall_score'] >= 4.5]), "subtitle": "Rating 4.5+ / 5.0", "icon": "award", "color": THEME["warning"]},
    ])

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["Evaluation Records", "Distribution & Trajectory Analytics", "Conduct New Review" if is_manager else "My Goals"])

    with tab1:
        st.subheader("Performance Evaluations Log")
        if reviews:
            col_f1, col_f2 = st.columns([2, 1])
            with col_f1:
                tier_filter = st.selectbox(
                    "Filter by Performance Tier",
                    ["All Ratings", "Top Performers (4.5+)", "Solid Performers (3.5 - 4.4)", "Needs Development (< 3.5)"],
                    key="perf_tier_filter"
                )
            with col_f2:
                view_mode = st.radio("View Mode", ["Table View", "Card View"], horizontal=True, key="perf_view_mode")

            filtered = reviews
            if tier_filter == "Top Performers (4.5+)":
                filtered = [r for r in reviews if r["overall_score"] >= 4.5]
            elif tier_filter == "Solid Performers (3.5 - 4.4)":
                filtered = [r for r in reviews if 3.5 <= r["overall_score"] < 4.5]
            elif tier_filter == "Needs Development (< 3.5)":
                filtered = [r for r in reviews if r["overall_score"] < 3.5]

            if not filtered:
                empty_state("No Matching Evaluations", "Adjust the rating tier filter to inspect other reviews.")
            elif view_mode == "Table View":
                df = pd.DataFrame(filtered)
                cols = ["id", "employee_name", "reviewer_name", "review_cycle", "overall_score", "status", "created_at"]
                avail = [c for c in cols if c in df.columns]
                st.dataframe(df[avail], use_container_width=True, hide_index=True)
            else:
                for r in filtered:
                    badge_cls = "ts-badge-green" if r["overall_score"] >= 4.5 else ("ts-badge-blue" if r["overall_score"] >= 3.5 else "ts-badge-yellow")
                    st.markdown(f"""
                    <div class="ts-card" style="border-left: 4px solid {THEME['primary']};">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <h4 style="margin:0;">{r['employee_name']} • {r['review_cycle']}</h4>
                            <span class="ts-badge {badge_cls}">Score: {r['overall_score']} / 5.0</span>
                        </div>
                        <div style="font-size:0.825rem; color:{THEME['secondary']}; margin:0.25rem 0;">Reviewer: {r['reviewer_name']} • Date: {r['created_at']}</div>
                        <p style="margin:0.45rem 0;"><strong>Achievements & Feedback:</strong> {r['manager_feedback']}</p>
                        <p style="margin:0; font-size:0.85rem; color:#475569;"><strong>Growth Areas:</strong> {r['areas_for_improvement']}</p>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            empty_state("No Evaluations Recorded", "Completed performance evaluations will appear here.")

    with tab2:
        st.subheader("Performance Distribution & Historical Trajectory")
        if reviews:
            df_chart = pd.DataFrame(reviews)
            col_c1, col_c2 = st.columns(2)
            with col_c1:
                fig_hist = px.histogram(
                    df_chart, x="overall_score", nbins=8,
                    title="Rating Score Distribution",
                    color_discrete_sequence=["#2563EB"]
                )
                fig_hist.update_layout(height=300, margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_hist, use_container_width=True)
            with col_c2:
                df_traj = df_chart.copy()
                df_traj["Eval #"] = list(range(1, len(df_traj) + 1))
                fig_line = px.line(
                    df_traj, x="Eval #", y="overall_score", markers=True,
                    title="Evaluation Rating Trajectory",
                    color_discrete_sequence=["#059669"]
                )
                fig_line.update_yaxes(range=[0, 5.2])
                fig_line.update_layout(height=300, margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_line, use_container_width=True)
        else:
            empty_state("No Analytics Data Yet", "Submit evaluations to visualize rating trajectories.")

    with tab3:
        if is_manager:
            st.subheader("Record Employee Evaluation")
            employees = EmployeeService.get_all_employees()

            with st.form("create_review_form"):
                col1, col2 = st.columns(2)
                with col1:
                    emp_id = st.selectbox(
                        "Employee Under Review*",
                        options=[e["id"] for e in employees] if employees else [0],
                        format_func=lambda eid: f"{[e['full_name'] for e in employees if e['id'] == eid][0]} ({[e['designation'] for e in employees if e['id'] == eid][0]})" if employees else "No employees"
                    )
                    cycle = st.selectbox("Review Cycle*", ["2026 Q1 Review", "2026 Q2 Review", "2026 Mid-Year Evaluation", "2026 Annual Review"])
                with col2:
                    score = st.slider("Overall Performance Score (1.0 to 5.0)*", 1.0, 5.0, 4.0, step=0.1)

                feedback = st.text_area("Manager Executive Feedback*", "Strong technical leadership and high delivery velocity on critical project milestones.")
                col_s1, col_s2 = st.columns(2)
                with col_s1:
                    strengths = st.text_input("Key Strengths", "System architecture, mentor to juniors, clean code")
                with col_s2:
                    improvements = st.text_input("Areas for Development", "Delegation on multi-team epics")

                submit = st.form_submit_button("Submit Performance Review", use_container_width=True)
                if submit:
                    if not employees:
                        st.error("No employee records available.")
                    else:
                        PerformanceService.create_review(
                            employee_id=emp_id,
                            reviewer_id=current_user["id"],
                            review_cycle=cycle,
                            overall_score=score,
                            manager_feedback=feedback,
                            strengths=strengths,
                            areas_for_improvement=improvements
                        )
                        st.success("Performance review submitted and finalized successfully!")
                        st.rerun()
        else:
            st.subheader("My Assigned Goals")
            emp = EmployeeService.get_employee_by_user_id(current_user["id"])
            emp_id = emp["id"] if emp else 1
            goals = PerformanceService.get_employee_goals(emp_id)
            if goals:
                for g in goals:
                    st.write(f"**{g['title']}** - Progress: {g['progress_percentage']}%")
                    st.progress(g['progress_percentage'] / 100.0)
            else:
                empty_state("No Goals Assigned", "Connect with your manager to establish quarterly goals.")
