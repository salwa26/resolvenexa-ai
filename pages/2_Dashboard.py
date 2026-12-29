"""ResolveNexa AI — results dashboard page.

Reads the local SQLite store populated by the workspace and shows totals,
severity and routing breakdowns, approval outcomes, and the interaction table.
"""

import os
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

import streamlit as st

from complaint_system import store


def main() -> None:
    st.set_page_config(page_title="ResolveNexa AI — Dashboard", page_icon="📊", layout="wide")
    st.title("📊 Results Dashboard")
    st.caption("Every processed interaction from the workspace, stored locally in SQLite.")

    try:
        stats = store.summary_stats()
    except Exception as e:
        st.error(f"Could not read the local database: {e}")
        return

    if stats["total"] == 0:
        st.info(
            "No interactions recorded yet. Open the workspace, run a sample complaint, "
            "approve or dismiss the recommendation, and the results will appear here."
        )
        st.page_link("pages/1_Live_Demo.py", label="⚡ Go to the workspace", icon="🚀")
        return

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total interactions", stats["total"])
    col2.metric("Complaints", stats["complaints"])
    col3.metric("Non-complaints", stats["non_complaints"])
    col4.metric("Human-approved", stats["approved"])

    col5, col6, col7 = st.columns(3)
    col5.metric("Pending review", stats["pending"])
    col6.metric("Dismissed", stats["dismissed"])
    col7.metric("Complaint rate", f"{(100 * stats['complaints'] / stats['total']):.0f}%")

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Severity distribution")
        if stats["severity_counts"]:
            st.bar_chart(
                [{"severity": k, "count": v} for k, v in stats["severity_counts"].items()],
                x="severity",
                y="count",
            )
        else:
            st.caption("No complaints recorded yet.")

        st.subheader("Routing groups")
        if stats["routing_counts"]:
            st.bar_chart(
                [{"routing": k, "count": v} for k, v in stats["routing_counts"].items()],
                x="routing",
                y="count",
            )
        else:
            st.caption("No routing data yet.")

    with right:
        st.subheader("Complaint categories")
        if stats["category_counts"]:
            st.bar_chart(
                [{"category": k, "count": v} for k, v in stats["category_counts"].items()],
                x="category",
                y="count",
            )
        else:
            st.caption("No category data yet.")

        st.subheader("Approval outcomes")
        outcome_rows = [
            {"outcome": "Approved", "count": stats["approved"]},
            {"outcome": "Pending", "count": stats["pending"]},
            {"outcome": "Dismissed", "count": stats["dismissed"]},
        ]
        st.bar_chart(outcome_rows, x="outcome", y="count")

    st.divider()
    st.subheader("Interaction log")

    rows = store.list_interactions(limit=100)
    table_rows = []
    for row in rows:
        table_rows.append(
            {
                "id": row["id"],
                "time": row["created_at"],
                "mode": row["mode"],
                "classification": row["classification"],
                "severity": row["severity"] or "-",
                "category": (row["category"] or "-").replace("_", " "),
                "routing": (row["routing_group"] or "-").replace("_", " "),
                "approval": row["approval_status"],
            }
        )

    st.dataframe(table_rows, use_container_width=True)

    with st.expander("Show full reasoning and transcripts"):
        for row in rows[:10]:
            st.markdown(f"**#{row['id']} — {row['created_at']} ({row['mode']})**")
            st.markdown(row["reasoning"] or "")
            with st.expander("Transcript"):
                st.text(row["transcript"])
            st.divider()


if __name__ == "__main__":
    main()
