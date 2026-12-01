"""
TalentSphere Enterprise 2.0 - Reusable UI Components
Calibrated to match exact Enterprise Design System specifications.
"""

import streamlit as st
from ui.theme import THEME
from ui.icons import get_icon_svg

def page_header(title: str, subtitle: str = None, badge_text: str = None, badge_type: str = "blue"):
    """
    Renders an enterprise page header matching exact screenshot specifications:
    - Large Title (h1)
    - Distinct status badge directly below title
    - Explanatory subtitle below badge
    - Clean whitespace without distracting horizontal borders
    """
    badge_html = f'<div style="margin: 0.5rem 0 0.6rem 0;"><span class="ts-badge ts-badge-{badge_type}">{badge_text}</span></div>' if badge_text else ""
    sub_html = f'<p style="margin: 0; color: #64748B; font-size: 0.95rem; line-height: 1.5;">{subtitle}</p>' if subtitle else ""
    
    st.markdown(f"""
    <div style="margin-bottom: 2rem;">
        <h1 style="margin: 0; font-size: 1.95rem; font-weight: 700; color: #1E293B; letter-spacing: -0.02em;">{title}</h1>
        {badge_html}
        {sub_html}
    </div>
    """, unsafe_allow_html=True)

def metric_card(title: str, value: str, subtitle: str = None, icon_name: str = None, border_color: str = None):
    """
    Renders an enterprise KPI stat card matching exact screenshot specifications:
    - Vertical colored left-accent bar (3px)
    - Top-left aligned icon colored to match the accent
    - Small bold uppercase metric title
    - High-contrast prominent metric value
    - Descriptive muted subtitle
    """
    accent = border_color if border_color else THEME['primary']
    icon_html = f'<div style="color: {accent}; margin-bottom: 0.65rem; display: flex; align-items: center;">{get_icon_svg(icon_name, size=22, color=accent)}</div>' if icon_name else ''
    sub_html = f'<div class="ts-metric-sub">{subtitle}</div>' if subtitle else ''
    
    st.markdown(f"""
    <div class="ts-metric-card" style="border-left: 3px solid {accent} !important;">
        {icon_html}
        <div class="ts-metric-title">{title}</div>
        <div class="ts-metric-val">{value}</div>
        {sub_html}
    </div>
    """, unsafe_allow_html=True)

def stat_row(metrics: list):
    """
    Renders a responsive horizontal row of metric cards.
    metrics: list of dicts with keys: title, value, subtitle (optional), icon (optional), color (optional)
    """
    cols = st.columns(len(metrics))
    for col, m in zip(cols, metrics):
        with col:
            metric_card(
                title=m.get("title", ""),
                value=str(m.get("value", "")),
                subtitle=m.get("subtitle"),
                icon_name=m.get("icon"),
                border_color=m.get("color")
            )

def profile_card(name: str, role_title: str, email: str, org_name: str = "TalentSphere Global", stats: list = None):
    """
    Renders an executive/employee summary profile card matching screenshot specifications:
    - Circular deep-navy avatar with white capitalized initials
    - Prominent bold employee name, role title & department, and email
    - Dotted horizontal rule separator
    - Multi-column horizontal stats with large bold values and small labels
    """
    initials = "".join([part[0].upper() for part in name.split()[:2]]) if name else "TS"
    stats_html = ""
    if stats:
        stats_items = "".join([
            f'<div style="text-align: left;">'
            f'<div style="font-weight: 800; color: #0F172A; font-size: 1.15rem; line-height: 1.2;">{s.get("val")}</div>'
            f'<div style="font-size: 0.775rem; color: #64748B; margin-top: 0.25rem; font-weight: 500;">{s.get("label")}</div>'
            f'</div>'
            for s in stats
        ])
        stats_html = f'<div style="display: flex; gap: 3.5rem; margin-top: 1.25rem; padding-top: 1rem; border-top: 1px dotted #E2E8F0;">{stats_items}</div>'

    subtitle_line = f"{role_title} • {org_name}" if org_name else role_title

    st.markdown(f"""
    <div class="ts-card" style="padding: 1.75rem 2rem;">
        <div style="display: flex; align-items: center; gap: 1.25rem;">
            <div style="width: 54px; height: 54px; border-radius: 50%; background: #174A82; color: white; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 1.25rem;">
                {initials}
            </div>
            <div style="flex: 1;">
                <h3 style="margin: 0 0 0.25rem 0; color: #0F172A; font-size: 1.35rem; font-weight: 700;">{name}</h3>
                <div style="font-size: 0.85rem; color: #475569; margin-bottom: 0.2rem;">{subtitle_line}</div>
                <div style="font-size: 0.825rem; color: #2563EB;">{email}</div>
            </div>
        </div>
        {stats_html}
    </div>
    """, unsafe_allow_html=True)

def empty_state(title: str, message: str, icon_name: str = "search"):
    """Renders a graceful empty state container."""
    icon_svg = get_icon_svg(icon_name, size=40, color=THEME['secondary'])
    st.markdown(f"""
    <div style="text-align: center; padding: 2.5rem 1.5rem; background: #FFFFFF; border: 1px dashed {THEME['border']}; border-radius: 12px; margin: 1rem 0;">
        <div style="margin-bottom: 0.75rem;">{icon_svg}</div>
        <h4 style="margin: 0 0 0.35rem 0; color: {THEME['text']};">{title}</h4>
        <p style="margin: 0; color: {THEME['secondary']}; font-size: 0.9rem;">{message}</p>
    </div>
    """, unsafe_allow_html=True)

def badge(text: str, variant: str = "blue") -> str:
    """Returns HTML for inline status badge."""
    return f'<span class="ts-badge ts-badge-{variant}">{text}</span>'

def recent_activity_feed(user_id: int, fallback_items: list = None):
    """Renders a compact Recent Activities timeline card for the active user."""
    from database.session import get_db_session
    from database.models.user import ActivityLog

    events = []
    try:
        with get_db_session() as db:
            logs = (
                db.query(ActivityLog)
                .filter(ActivityLog.user_id == user_id)
                .order_by(ActivityLog.created_at.desc())
                .limit(5)
                .all()
            )
            for l in logs:
                events.append({
                    "tag": (l.action or "EVENT").split("_")[0][:8].upper(),
                    "title": l.details or l.action,
                    "timestamp": l.created_at.strftime("%Y-%m-%d %H:%M") if l.created_at else "Recent",
                    "variant": "green" if "SUCCESS" in (l.action or "") else "blue",
                })
    except Exception:
        pass

    if fallback_items:
        for item in fallback_items:
            if len(events) >= 5:
                break
            events.append(item)

    if not events:
        return

    rows_html = "".join([
        f'<div style="display:flex; justify-content:space-between; align-items:flex-start; padding:0.55rem 0; border-bottom:1px solid #F1F5F9;">'
        f'<div style="display:flex; align-items:flex-start; gap:0.65rem;">'
        f'<span class="ts-badge ts-badge-{e.get("variant", "blue")}" style="font-size:0.7rem; padding:0.15rem 0.5rem;">{e.get("tag", "INFO")}</span>'
        f'<span style="font-size:0.875rem; color:#1E293B; font-weight:500;">{e.get("title", "")}</span>'
        f'</div>'
        f'<span style="font-size:0.75rem; color:#64748B; white-space:nowrap; margin-left:0.5rem;">{e.get("timestamp", "")}</span>'
        f'</div>'
        for e in events[:5]
    ])

    st.markdown(f"""
    <div class="ts-card">
        <h4 style="margin: 0 0 0.65rem 0; color: #0F2D59;">🕒 Recent Activities</h4>
        {rows_html}
    </div>
    """, unsafe_allow_html=True)

def quick_acceleration_cards(cards: list, key_prefix: str = "accel"):
    """
    Renders a row of AI & Career Acceleration CTA cards with 1-click module routing.
    cards: list of dicts with keys: title, desc, button_label, nav_id, accent (optional)
    """
    st.markdown("#### ✨ Career Growth & AI Acceleration Tools")
    cols = st.columns(len(cards))
    for idx, (col, card) in enumerate(zip(cols, cards)):
        accent = card.get("accent", THEME["primary"])
        with col:
            st.markdown(f"""
            <div class="ts-card" style="border-left: 4px solid {accent} !important; min-height: 125px; margin-bottom: 0.6rem;">
                <div style="font-weight: 700; font-size: 1rem; color: #0F2D59; margin-bottom: 0.35rem;">{card['title']}</div>
                <div style="font-size: 0.85rem; color: #475569; line-height: 1.45;">{card['desc']}</div>
            </div>
            """, unsafe_allow_html=True)
            if st.button(card["button_label"], key=f"{key_prefix}_{idx}_{card['nav_id']}", use_container_width=True):
                st.session_state["nav_selection"] = card["nav_id"]
                st.rerun()
