"""Health Tips module backed by SQLite with 7 categories, search, daily tip, and view tracking."""

from datetime import date
import streamlit as st

from database.dashboard_queries import (
    get_health_tip_categories,
    get_health_tips,
    get_viewed_tip_ids,
    record_tip_view,
)
from utils.session import require_authentication
from utils.styles import render_hero_header, render_tip_card

CATEGORY_META = [
    ("Nutrition", "🥗", "Balanced meals & whole foods"),
    ("Hydration", "💧", "Daily fluid & water habits"),
    ("Sleep", "😴", "Restful sleep hygiene"),
    ("Exercise", "🏃", "Daily movement & fitness"),
    ("Mental Wellness", "🧠", "Stress relief & mindfulness"),
    ("Personal Hygiene", "🧼", "Cleanliness & infection prevention"),
    ("Preventive Healthcare", "🩺", "Checkups & proactive care"),
]


def render_health_tips_page() -> None:
    """Render categorized general wellness tips with search, daily highlight, and view tracking."""
    user = require_authentication()

    render_hero_header(
        title="💡 Daily Health & Wellness Tips",
        subtitle=(
            "Evidence-informed everyday habits across nutrition, hydration, sleep, "
            "exercise, mental wellness, personal hygiene, and preventive healthcare."
        ),
        badge_text="Educational Wellness Library",
    )

    all_tips = get_health_tips()
    viewed_ids = get_viewed_tip_ids(user["id"])

    # Daily Wellness Tip Highlight (deterministic daily selection from DB)
    if all_tips:
        daily_index = date.today().toordinal() % len(all_tips)
        daily_tip = all_tips[daily_index]
        st.markdown("### 🌟 Daily Wellness Tip")
        render_tip_card(
            f"Daily Pick • {daily_tip['category']}",
            daily_tip["title"],
            daily_tip["content"],
        )

    # Category Overview Cards
    st.markdown("### 📚 Wellness Categories")
    counts_by_cat: dict[str, int] = {}
    for item in all_tips:
        counts_by_cat[item["category"]] = counts_by_cat.get(item["category"], 0) + 1

    c_cols = st.columns(4)
    for idx, (cat_name, icon, desc) in enumerate(CATEGORY_META):
        with c_cols[idx % 4]:
            count = counts_by_cat.get(cat_name, 0)
            st.markdown(
                f"""
                <div class="medi-info-box">
                    <h4>{icon} {cat_name} ({count})</h4>
                    <p>{desc}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()
    f_col1, f_col2 = st.columns([1, 2])
    categories = ["All"] + get_health_tip_categories()
    with f_col1:
        selected_category = st.selectbox(
            "Filter by Category",
            options=categories,
            key="health_tips_category_filter",
        )
    with f_col2:
        search_query = st.text_input(
            "Search Health Tips",
            placeholder="Search by keyword (e.g., water, sleep, hand, vegetables)...",
            key="health_tips_search_input",
        )

    tips = get_health_tips(category=selected_category, search_query=search_query)

    if not tips:
        st.info("No health tips matched your filter or search query.")
        return

    st.caption(
        f"Showing {len(tips)} wellness tip(s) • You have viewed {len(viewed_ids)} of {len(all_tips)} tip(s)."
    )

    for idx in range(0, len(tips), 2):
        col1, col2 = st.columns(2)
        with col1:
            tip = tips[idx]
            render_tip_card(tip["category"], tip["title"], tip["content"])
            is_viewed = tip["id"] in viewed_ids
            btn_label = "✅ Viewed (Saved to Dashboard)" if is_viewed else "📖 Mark Tip as Read"
            if st.button(
                btn_label,
                key=f"mark_tip_viewed_{tip['id']}",
                disabled=is_viewed,
                width="stretch",
            ):
                record_tip_view(user["id"], tip["id"])
                st.rerun()

        if idx + 1 < len(tips):
            with col2:
                tip_next = tips[idx + 1]
                render_tip_card(
                    tip_next["category"],
                    tip_next["title"],
                    tip_next["content"],
                )
                is_viewed_next = tip_next["id"] in viewed_ids
                btn_label_next = (
                    "✅ Viewed (Saved to Dashboard)" if is_viewed_next else "📖 Mark Tip as Read"
                )
                if st.button(
                    btn_label_next,
                    key=f"mark_tip_viewed_{tip_next['id']}",
                    disabled=is_viewed_next,
                    width="stretch",
                ):
                    record_tip_view(user["id"], tip_next["id"])
                    st.rerun()
