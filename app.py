
import os
import sqlite3
import hashlib

import pandas as pd
import streamlit as st
import plotly.express as px

from dotenv import load_dotenv
from hindsight_client import Hindsight


# ==========================================
# 1. CONFIGURATION
# ==========================================

load_dotenv()

st.set_page_config(
    page_title="Memora AI",
    page_icon="🧠",
    layout="wide"
)

BANK_ID = "memora-feedback"
DATA_FILE = "data/memora_feedback.csv"


# ==========================================
# 2. DATABASE
# ==========================================

conn = sqlite3.connect(
    "memora.db",
    check_same_thread=False
)

conn.execute("""
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product TEXT,
    date TEXT,
    feedback TEXT,
    rating REAL,
    sentiment TEXT,
    topic TEXT,
    fingerprint TEXT UNIQUE,
    memory_synced INTEGER DEFAULT 0
)
""")

conn.commit()


# ==========================================
# 3. HINDSIGHT CONNECTION
# ==========================================

@st.cache_resource
def connect_hindsight():

    api_key = os.getenv("HINDSIGHT_API_KEY")

    if not api_key:
        raise ValueError(
            "Hindsight API key missing in .env"
        )

    return Hindsight(
        base_url=os.getenv(
            "HINDSIGHT_BASE_URL",
            "https://api.hindsight.ai"
        ),
        api_key=api_key
    )


try:
    client = connect_hindsight()
    hindsight_status = True
    connection_error = None

except Exception as e:
    client = None
    hindsight_status = False
    connection_error = str(e)


# ==========================================
# 4. SENTIMENT ANALYSIS
# ==========================================

def sentiment(rating):

    if rating <= 2:
        return "Negative"

    elif rating == 3:
        return "Neutral"

    return "Positive"


# ==========================================
# 5. TOPIC IDENTIFICATION
# ==========================================

def identify_topic(text):

    text = str(text).lower()

    keywords = {

        "Product Quality": [
            "quality", "fresh", "stale",
            "smell", "damaged"
        ],

        "Taste": [
            "taste", "flavor", "delicious",
            "sweet", "bitter", "tasty"
        ],

        "Delivery": [
            "shipping", "delivery",
            "late", "arrived"
        ],

        "Packaging": [
            "packaging", "package",
            "box", "container"
        ],

        "Price": [
            "price", "expensive",
            "cost", "value"
        ]
    }

    for topic, words in keywords.items():

        if any(word in text for word in words):
            return topic

    return "General"


# ==========================================
# 6. PROCESS CUSTOMER FEEDBACK
# ==========================================

def prepare_reviews(df):

    df.columns = [
        str(col).strip().lower()
        for col in df.columns
    ]

    required = [
        "date", "product", "feedback", "rating"
    ]

    if not all(col in df.columns for col in required):

        raise ValueError(
            "CSV must contain date, product, "
            "feedback and rating columns."
        )

    df = df[required].copy()

    df["feedback"] = (
        df["feedback"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    df["product"] = (
        df["product"]
        .fillna("Unknown")
        .astype(str)
    )

    df["rating"] = pd.to_numeric(
        df["rating"],
        errors="coerce"
    )

    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce"
    ).dt.strftime("%Y-%m-%d")

    df = df.dropna(
        subset=["date", "rating"]
    )

    df = df[
        df["feedback"] != ""
    ]

    df = df[
        df["rating"].between(1, 5)
    ]

    df["sentiment"] = df["rating"].apply(
        sentiment
    )

    df["topic"] = df["feedback"].apply(
        identify_topic
    )

    return df


# ==========================================
# 7. SAVE FEEDBACK IN SQLITE
# ==========================================

def save_reviews(df):

    added = 0

    for _, row in df.iterrows():

        fingerprint = hashlib.sha256(
            (
                str(row["product"])
                + str(row["date"])
                + str(row["feedback"])
            ).lower().encode()
        ).hexdigest()

        result = conn.execute("""
            INSERT OR IGNORE INTO feedback
            (
                product,
                date,
                feedback,
                rating,
                sentiment,
                topic,
                fingerprint
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            row["product"],
            row["date"],
            row["feedback"],
            row["rating"],
            row["sentiment"],
            row["topic"],
            fingerprint
        ))

        added += result.rowcount

    conn.commit()

    return added


# ==========================================
# 8. RETAIN CUSTOMER REVIEWS IN HINDSIGHT
# ==========================================

def retain_reviews():

    rows = conn.execute("""
        SELECT
            id,
            product,
            date,
            feedback,
            rating,
            sentiment,
            topic
        FROM feedback
        WHERE memory_synced = 0
        ORDER BY date ASC, id ASC
        LIMIT 10
    """).fetchall()

    count = 0

    for row in rows:

        content = f"""
        Customer Feedback Record

        Product: {row[1]}
        Review Date: {row[2]}
        Customer Feedback: {row[3]}
        Rating: {row[4]} out of 5
        Sentiment: {row[5]}
        Topic: {row[6]}
        """

        # Store in Hindsight
        client.retain(
            bank_id=BANK_ID,
            content=content,
            context="Amazon customer product review"
        )

        # Mark as synced only after successful retain
        conn.execute("""
            UPDATE feedback
            SET memory_synced = 1
            WHERE id = ?
        """, (row[0],))

        conn.commit()

        count += 1

    return count


# ==========================================
# 9. APPLICATION HEADER
# ==========================================

st.title("🧠 MEMORA")

st.subheader(
    "AI-Powered User Feedback Synthesizer"
)

st.write(
    "Remember customer feedback. "
    "Discover recurring issues. "
    "Generate better product decisions."
)

if hindsight_status:

    st.success(
        "Hindsight connected successfully"
    )

else:

    st.error(
        "Hindsight connection failed: "
        + str(connection_error)
    )


# ==========================================
# 10. SIDEBAR
# ==========================================

st.sidebar.title("Memora Controls")

st.sidebar.write(
    "Upload and analyse customer feedback."
)

if st.sidebar.button("Import Prepared Dataset"):

    try:

        df = pd.read_csv(DATA_FILE)

        df = prepare_reviews(df)

        added = save_reviews(df)

        st.sidebar.success(
            f"{added} new reviews imported!"
        )

    except Exception as e:

        st.sidebar.error(
            f"Import error: {e}"
        )


# ==========================================
# 11. LOAD DATABASE
# ==========================================

data = pd.read_sql_query(
    "SELECT * FROM feedback",
    conn
)


# ==========================================
# 12. NAVIGATION
# ==========================================

tab1, tab2, tab3 = st.tabs([
    "📊 Overview",
    "📈 Analytics",
    "🧠 Memory & AI Insights"
])


# ==========================================
# 13. OVERVIEW DASHBOARD
# ==========================================

with tab1:

    st.header(
        "Customer Feedback Overview"
    )

    if not data.empty:

        total = len(data)

        positive = (
            data["sentiment"] == "Positive"
        ).sum()

        negative = (
            data["sentiment"] == "Negative"
        ).sum()

        neutral = (
            data["sentiment"] == "Neutral"
        ).sum()

        a, b, c, d = st.columns(4)

        a.metric(
            "Total Reviews",
            total
        )

        b.metric(
            "Positive",
            int(positive)
        )

        c.metric(
            "Negative",
            int(negative)
        )

        d.metric(
            "Neutral",
            int(neutral)
        )

        # Sentiment Pie Chart

        st.subheader(
            "Customer Sentiment Distribution"
        )

        chart = px.pie(
            data,
            names="sentiment",
            title="Sentiment Distribution",
            hole=0.4
        )

        st.plotly_chart(
            chart,
            use_container_width=True
        )

        # Customer Feedback Table

        st.subheader(
            "Customer Feedback Records"
        )

        st.dataframe(
            data[[
                "date",
                "product",
                "feedback",
                "rating",
                "sentiment",
                "topic"
            ]],
            use_container_width=True
        )

    else:

        st.info(
            "Click Import Prepared Dataset "
            "in the sidebar to begin."
        )


# ==========================================
# 14. ANALYTICS DASHBOARD
# ==========================================

with tab2:

    st.header(
        "Feedback Analytics"
    )

    if not data.empty:

        # ----------------------------
        # Topic Analysis
        # ----------------------------

        st.subheader(
            "Most Discussed Topics"
        )

        topics = (
            data["topic"]
            .value_counts()
            .reset_index()
        )

        topics.columns = [
            "Topic",
            "Count"
        ]

        fig = px.bar(
            topics,
            x="Topic",
            y="Count",
            title="Most Discussed Customer Topics",
            text="Count"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        # ----------------------------
        # Sentiment Trends
        # ----------------------------

        st.subheader(
            "Customer Sentiment Trends"
        )

        trend_data = data.copy()

        trend_data["month"] = (
            pd.to_datetime(
                trend_data["date"],
                errors="coerce"
            )
            .dt.to_period("M")
            .astype(str)
        )

        trends = (
            trend_data.groupby(
                ["month", "sentiment"]
            )
            .size()
            .reset_index(name="count")
        )

        fig2 = px.line(
            trends,
            x="month",
            y="count",
            color="sentiment",
            markers=True,
            title="Customer Sentiment Over Time"
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

        # ----------------------------
        # Historical Comparison
        # ----------------------------

        st.subheader(
            "Historical Feedback Comparison"
        )

        compare = data.copy()

        compare["date"] = pd.to_datetime(
            compare["date"],
            errors="coerce"
        )

        compare = (
            compare
            .dropna(subset=["date"])
            .sort_values("date")
            .reset_index(drop=True)
        )

        if len(compare) > 1:

            split = int(
                len(compare) * 0.70
            )

            # Ensure both periods contain records
            split = max(
                1,
                min(split, len(compare) - 1)
            )

            compare["period"] = (
                ["Older 70%"] * split
                + ["Newer 30%"] * (len(compare) - split)
            )

            # Calculate topic counts
            topic_counts = (
                compare.groupby(
                    ["period", "topic"]
                )
                .size()
                .reset_index(name="reviews")
            )

            # Calculate group totals
            totals = (
                compare.groupby("period").size()
            )

            # Calculate percentages
            topic_counts["percentage"] = (
                topic_counts.apply(
                    lambda row: round(
                        row["reviews"]
                        / totals[row["period"]]
                        * 100,
                        1
                    ),
                    axis=1
                )
            )

            # Plot comparison
            fig3 = px.bar(
                topic_counts,
                x="topic",
                y="percentage",
                color="period",
                barmode="group",
                title=(
                    "Topic Distribution: "
                    "Older vs Newer Reviews"
                ),
                labels={
                    "topic": "Customer Topic",
                    "percentage": "Percentage of Reviews"
                }
            )

            st.plotly_chart(
                fig3,
                use_container_width=True
            )

            st.caption(
                "Reviews are sorted chronologically "
                "and divided into older 70% and newer "
                "30%. Percentages account for different "
                "group sizes."
            )

            # Display exact topic statistics

            st.subheader(
                "Historical Topic Statistics"
            )

            st.dataframe(
                topic_counts,
                use_container_width=True
            )

        else:

            st.info(
                "More feedback records are required "
                "for historical comparison."
            )

    else:

        st.info(
            "Import feedback to view analytics."
        )


# ==========================================
# 15. MEMORY AND AI INSIGHTS
# ==========================================

with tab3:

    st.header(
        "🧠 Long-Term Agent Memory"
    )

    if not data.empty:

        synced = conn.execute("""
            SELECT COUNT(*)
            FROM feedback
            WHERE memory_synced = 1
        """).fetchone()[0]

        pending = conn.execute("""
            SELECT COUNT(*)
            FROM feedback
            WHERE memory_synced = 0
        """).fetchone()[0]

        a, b = st.columns(2)

        a.metric(
            "Reviews Retained",
            synced
        )

        b.metric(
            "Pending Records",
            pending
        )

    else:

        st.info(
            "Import customer reviews first."
        )

    # ----------------------------
    # Retain Memories
    # ----------------------------

    st.subheader(
        "Retain Customer Feedback"
    )

    if "retain_message" in st.session_state:

        st.success(
            st.session_state.pop("retain_message")
        )

    if st.button(
        "Retain Next 10 Reviews"
    ):

        if client:

            try:

                with st.spinner(
                    "Retaining customer memories..."
                ):

                    count = retain_reviews()

                st.session_state["retain_message"] = (
                    f"{count} new reviews retained successfully!"
                )

                st.rerun()

            except Exception as e:

                st.error(
                    f"Retention error: {e}"
                )

        else:

            st.error(
                "Hindsight is not connected."
            )

    st.divider()

    # ----------------------------
    # Recall Memories
    # ----------------------------

    st.subheader(
        "Recall Previous Memories"
    )

    query = st.text_input(
        "Ask Memora",
        placeholder=(
            "What product quality complaints "
            "were reported?"
        ),
        key="memory_query"
    )

    if st.button(
        "Recall Memories"
    ):

        if client and query.strip():

            try:

                with st.spinner(
                    "Retrieving historical memories..."
                ):

                    result = client.recall(
                        bank_id=BANK_ID,
                        query=query
                    )

                if result.results:

                    st.success(
                        f"Retrieved {len(result.results)} memories"
                    )

                    for item in result.results:

                        with st.expander(
                            "Retrieved Customer Memory"
                        ):

                            st.write(item.text)

                else:

                    st.info(
                        "No relevant memories found."
                    )

            except Exception as e:

                st.error(
                    f"Recall error: {e}"
                )

        elif not client:

            st.error(
                "Hindsight is not connected."
            )

        else:

            st.warning(
                "Please enter a search query."
            )

    st.divider()

    # ----------------------------
    # AI Recommendations
    # ----------------------------


# ==========================================
# AI RECOMMENDATIONS WITH EVIDENCE
# ==========================================

st.subheader("💡 Evidence-Based AI Recommendations")

if st.button("Generate AI Insights"):

    if client and not data.empty:

        try:

            # 1. Identify negative feedback
            negative = data[
                data["sentiment"] == "Negative"
            ].copy()

            st.subheader(
                "Verified Customer Complaint Statistics"
            )

            if negative.empty:

                st.info("No negative reviews found.")

            else:

                # 2. Calculate topic counts
                topic_counts = (
                    negative.groupby("topic")
                    .size()
                    .sort_values(ascending=False)
                )

                stats_df = (
                    topic_counts
                    .reset_index()
                )

                stats_df.columns = [
                    "Customer Issue",
                    "Negative Reviews"
                ]

                st.dataframe(
                    stats_df,
                    use_container_width=True
                )

                # 3. Extract actual customer evidence
                top_topics = topic_counts.head(3).index

                evidence = (
                    negative[
                        negative["topic"].isin(top_topics)
                    ]
                    .sort_values(
                        ["rating", "date"],
                        ascending=[True, False]
                    )
                    .groupby("topic")
                    .head(2)
                )

                st.subheader(
                    "Original Customer Reviews"
                )

                for topic in top_topics:

                    st.write(f"### {topic}")

                    examples = evidence[
                        evidence["topic"] == topic
                    ]

                    for _, review in examples.iterrows():

                        with st.expander(
                            f"Rating: {review['rating']}/5"
                        ):

                            st.write(
                                review["feedback"]
                            )

                            st.caption(
                                f"Product: {review['product']} | "
                                f"Date: {review['date']}"
                            )

                # 4. Prepare verified database information
                stats_text = topic_counts.to_dict()

                evidence_text = "\n".join(
                    [
                        f"Topic: {row['topic']}; "
                        f"Rating: {row['rating']}; "
                        f"Review: {row['feedback']}"
                        for _, row in evidence.iterrows()
                    ]
                )

                # 5. Generate Hindsight reflection
                query = f"""
                You are analysing customer feedback
                using historical agent memory.

                Analyse the stored Hindsight memories
                and the supplied customer evidence.

                VERIFIED DATABASE STATISTICS:
                {stats_text}

                ORIGINAL CUSTOMER REVIEW EVIDENCE:
                {evidence_text}

                Generate a structured report containing:

                1. Most important recurring complaints.
                2. Historical customer concerns.
                3. Product improvement opportunities.
                4. Three practical recommendations.
                5. Priority: High, Medium or Low.

                IMPORTANT:
                - Do not invent numerical statistics.
                - Use only the supplied database counts
                  for numerical claims.
                - Distinguish database evidence from
                  historical Hindsight memories.
                - Do not claim a trend unless the data
                  supports it.
                - Explain why each recommendation matters.
                """

                with st.spinner(
                    "Analysing memories and customer evidence..."
                ):

                    response = client.reflect(
                        bank_id=BANK_ID,
                        query=query
                    )

                # 6. Display AI recommendations
                st.divider()

                st.subheader(
                    "AI-Generated Product Recommendations"
                )

                st.markdown(response.text)

                # 7. Display Hindsight sources
                sources = (
                    getattr(response, "based_on", None)
                    or getattr(response, "sources", None)
                )

                if sources:

                    st.divider()

                    st.subheader(
                        "Historical Memory Evidence"
                    )

                    for source in sources:

                        with st.expander(
                            "View supporting memory"
                        ):

                            st.write(str(source))

                st.success(
                    "Evidence-based insights generated successfully!"
                )

                st.caption(
                    "Database statistics are calculated from "
                    "SQLite. Historical context is retrieved "
                    "through Hindsight."
                )

        except Exception as e:

            st.error(
                f"AI recommendation error: {e}"
            )

    elif not client:

        st.error("Hindsight is not connected.")

    else:

        st.warning("Import customer feedback first.")


# ==========================================
# 16. DOWNLOAD REPORT
# ==========================================

st.divider()

if not data.empty:

    st.download_button(
        label="Download Feedback Report",
        data=data.to_csv(index=False),
        file_name="memora_report.csv",
        mime="text/csv"
    )


# ==========================================
# 17. FOOTER
# ==========================================

st.caption(
    "MEMORA | Python | Streamlit | SQLite | Hindsight"
)

