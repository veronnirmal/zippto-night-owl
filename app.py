"""Zippto Night Owl. From your project root, run python -m streamlit run app.py."""

from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Zippto | Night Owl", page_icon="🌙", layout="wide")
OUT = Path(__file__).resolve().parent / "outputs"
DATA = OUT / "dashboard_data" / "dashboard_orders.parquet"
PURPLE, BLUE, RED, GREEN = "#8365E8", "#3985DA", "#E26356", "#139B80"

# Keep the native Streamlit text and background colours for light and dark mode.
st.markdown("""
<style>
.block-container {padding-top: 3.6rem; max-width: 1480px;}
[data-testid="stMetric"] {border-radius: 14px; padding: 1rem;
    background: rgba(128,112,200,.055); border: 1px solid rgba(133,144,166,.27);}
[data-testid="stMetricValue"] {font-size: clamp(1.22rem,2vw,1.95rem);
    font-weight: 650; font-variant-numeric: tabular-nums;}
.eyebrow {font-size:.78rem; font-weight:700; letter-spacing:.13em; color:#9174E9;}
</style>
""", unsafe_allow_html=True)


# 1. Refresh cached data if the notebook rewrites the file.
@st.cache_data
def load_orders(path, modified_time):
    return pd.read_parquet(path)


def money(value):
    return f"{'−' if value < 0 else ''}₹{abs(value):,.2f}"


def download(table, name):
    st.download_button("Download CSV", table.to_csv(index=False).encode("utf-8-sig"),
                       file_name=name + ".csv", mime="text/csv", key=name)


def table_and_download(table, name):
    st.dataframe(table.round(2), hide_index=True, width="stretch")
    download(table, name)


def chart(fig):
    fig.update_layout(height=330, margin=dict(t=20, b=15, r=25, l=5),
                      legend=dict(orientation="h", y=1.14), hovermode="closest")
    st.plotly_chart(fig, width="stretch")


# 2. Apply each filter before calculating any KPIs. Retain the original store cost.
def filter_orders(data):
    labels = {"city": "City", "hour_band": "Hour band",
              "launch_week": "Launch week", "experiment_group": "Experiment group"}
    st.sidebar.subheader("Filters")
    if st.sidebar.button("Reset filters", width="stretch"):
        for key in labels:
            st.session_state[key] = "All"

    selected = data
    for col, label in labels.items():
        choices = sorted(data[col].dropna().unique().tolist())
        if col == "launch_week":
            names = {i: f"Week {i}" for i in choices}
        else:
            names = {"free_delivery": "Free delivery", "control": "Control"}
        selection = st.sidebar.selectbox(
            label, ["All"] + choices, key=col,
            format_func=lambda x, names=names: names.get(x, str(x))
        )
        if selection != "All":
            selected = selected[selected[col] == selection]
    st.sidebar.caption("Night covers 00:00–03:59 IST. Week 1 starts on 28 September 2026.")
    if selected.empty:
        st.warning("No deliveries match these filters. Try Reset filters.")
        st.stop()
    return selected


# 3. Repeat rate uses distinct active customers within the current selection.
def kpis(rows):
    counts = rows["customer_key"].value_counts()
    return {
        "Delivered orders": f"{len(rows):,}",
        "Gross GMV": money(rows.gmv.sum()),
        "Average order value": money(rows.gmv.mean()),
        "Contribution / order": money(rows.contribution_margin.mean()),
        "Repeat rate": f"{(counts >= 2).mean():.2%}",
        "On-time delivery": f"{rows.is_on_time.mean():.2%}"
    }


def show_kpis(rows):
    items = list(kpis(rows).items())
    for start in (0, 3):
        for tile, (label, value) in zip(st.columns(3), items[start:start + 3]):
            tile.metric(label, value)
    st.caption("Repeat rate counts customers with at least two deliveries among active "
               "customers in this selection. On-time includes delivery at the promised minute.")


def summary(rows, keys):
    # observed=True prevents pandas from producing empty combinations of categories.
    result = rows.groupby(keys, observed=True).agg(
        Orders=("gmv", "size"), GMV=("gmv", "sum"), AOV=("gmv", "mean"),
        Contribution=("contribution_margin", "sum"),
        CM_per_order=("contribution_margin", "mean"), On_time_pct=("is_on_time", "mean")
    ).reset_index()
    result["On_time_pct"] *= 100
    return result


# 4. Executive overview and financial bridge.
def overview(rows):
    # This short explanation follows the filters just like the cards below.
    night = rows[rows.hour_band == "Night"]
    if not night.empty:
        margin = night.contribution_margin.mean()
        verb = "lost" if margin < 0 else "earned"
        st.markdown(
            f"**Night delivery {verb} {money(abs(margin))} per order** across "
            f"{len(night):,} selected night deliveries. Variable contribution averaged "
            f"{money(night.variable_cm.mean())} against {money(night.store_cost.mean())} "
            "in allocated store costs."
        )
    else:
        st.caption("Daytime deliveries carry no night store operating cost.")
    show_kpis(rows)
    left, right = st.columns(2)
    with left:
        st.subheader("Order volume")
        time = "order_date" if rows.launch_week.nunique() == 1 else "launch_week"
        trend = summary(rows, [time, "hour_band"]).sort_values(time)
        fig = px.line(trend, x=time, y="Orders", color="hour_band", markers=True,
                      labels={time: "Date" if time == "order_date" else "Launch week",
                              "hour_band": "Band"},
                      color_discrete_map={"Day": BLUE, "Night": PURPLE})
        fig.update_yaxes(rangemode="tozero")
        chart(fig)
    with right:
        st.subheader("Contribution per order")
        cities = summary(rows, ["city"]).sort_values("CM_per_order")
        fig = px.bar(cities, x="CM_per_order", y="city", orientation="h",
                     labels={"city": "", "CM_per_order": "₹ per order"},
                     hover_data={"Orders": ":,", "CM_per_order": ":.2f"})
        fig.update_traces(marker_color=[RED if n < 0 else GREEN for n in cities.CM_per_order])
        fig.add_vline(x=0, line_width=1, line_color="#8994A6")
        chart(fig)
    st.subheader("City and delivery period")
    table_and_download(summary(rows, ["city", "hour_band"]), "city_performance")


def economics(rows):
    show_kpis(rows)
    st.subheader("Where the money goes")
    st.caption("Revenue = 22% × (GMV − discounts) + delivery fees. The sensitivity "
               "column also deducts 22% of refunds from contribution.")
    totals = rows.groupby(["city", "hour_band"], observed=True).agg(
        Orders=("gmv", "size"), GMV=("gmv", "sum"), Refunds=("refund_amount", "sum"),
        Discounts=("discount", "sum"), Fees=("delivery_fee", "sum"),
        Revenue=("net_revenue", "sum"), Rider=("rider_cost", "sum"),
        Packaging=("packaging_cost", "sum"), Store=("store_cost", "sum"),
        Total_CM=("contribution_margin", "sum"), CM_per_order=("contribution_margin", "mean"),
        Sensitivity_CM_per_order=("adjusted_cm", "mean")
    ).reset_index()
    table_and_download(totals, "unit_economics")
    st.caption("Each enabled store costs ₹2,300 a night. The calendar audit found deliveries "
               "on all 896 store-nights. Each order keeps its original share during filtering. "
               "An experiment-group slice shows allocated cost, not the savings from removing the offer.")


# 5. Drill down from a city to a single store and its hourly breakdown.
def operations(rows):
    a, b = st.columns(2)
    city = a.selectbox("Drill-down city", sorted(rows.city.unique().tolist()))
    local = rows[rows.city == city]
    stores = sorted(local.store_id.unique().tolist())
    store = b.selectbox("Store", ["All stores"] + stores)
    detail = local if store == "All stores" else local[local.store_id == store]
    show_kpis(detail)
    hourly = summary(detail, ["order_hour", "hour_band"]).sort_values("order_hour")
    hourly["Hour"] = hourly.order_hour.map(lambda hour: f"{hour:02d}:00")
    st.subheader("Orders by hour · IST")
    fig = px.bar(hourly, x="Hour", y="Orders", color="hour_band",
                 color_discrete_map={"Night": PURPLE, "Day": BLUE},
                 labels={"hour_band": "Band"}, hover_data={"CM_per_order": ":.2f"})
    fig.update_xaxes(categoryorder="array", categoryarray=hourly.Hour.tolist())
    chart(fig)
    table_and_download(hourly.drop(columns="order_hour"), "hourly_detail")
    st.subheader("Compare stores in " + city)
    table_and_download(summary(local, ["store_id"]), "store_comparison")


# 6. These pages display the notebooks' fixed reporting scopes.
def read_report(filename):
    path = OUT / filename
    if not path.is_file():
        st.warning(f"Missing outputs/{filename}. Run the corresponding notebook export cell.")
        st.stop()
    return pd.read_csv(path)


def experiment():
    st.caption("Full eight-week experiment · All assigned customers, including non-buyers")
    folder = "experiment_analysis/"
    stats = read_report(folder + "statistical_results.csv")
    lift = read_report(folder + "lift_summary.csv").iloc[0]
    weekly = read_report(folder + "weekly_frequency.csv")
    st.metric("Night orders per assigned user · relative lift", f"{lift.Lift_Percentage:.2f}%")
    st.caption(f"95% bootstrap interval from {lift.CI_Lower:.2f}% to {lift.CI_Upper:.2f}%.")
    st.subheader("Did the lift last?")
    fig = px.line(weekly, x="Week", y="Lift_Percentage", markers=True,
                  labels={"Lift_Percentage": "Relative lift (%)"}, color_discrete_sequence=[PURPLE])
    fig.add_hline(y=0, line_dash="dot", line_color="#8994A6")
    chart(fig)
    st.subheader("Free delivery minus control")
    st.caption("Conversion differences are percentage points. Variable contribution per assigned "
               "user excludes shared store expenses. The allocated figure includes them.")
    # Keep very small p-values visible rather than rounding them to zero.
    display_stats = stats.round(4)
    display_stats["P_Value"] = stats["P_Value"].map(lambda p: f"{p:.3g}")
    st.dataframe(display_stats, width="stretch", hide_index=True)
    download(stats, "experiment_effects")
    for name, title in [("experiment_summary", "Group totals and rates"),
                        ("randomisation_checks", "Assignment checks"),
                        ("baseline_results", "Pre-launch balance"),
                        ("tenure_sensitivity", "Customer tenure adjustment"),
                        ("novelty_test", "Change from weeks 1–2 to weeks 7–8")]:
        with st.expander(title):
            table = read_report(folder + name + ".csv")
            st.dataframe(table, width="stretch", hide_index=True)
            download(table, name)


def answers():
    st.caption("Fixed question scopes from the brief. Expand a question for its result and SQL.")
    table = read_report("answer_table.csv")
    download(table, "answer_table")
    for row in table.itertuples(index=False):
        with st.expander(f"{row.Question_No} · {row.Question}"):
            st.code(row.Answer, language="text")
            st.code(row.SQL_Query, language="sql")


def audit():
    st.caption("All 16 weeks · Corrections can affect the same row more than once.")
    for title, filename in [("Record counts", "cleaning_summary.csv"),
                            ("Issues and fixes", "data_quality_audit.csv"),
                            ("Validation results", "validation_report.csv")]:
        st.subheader(title)
        table_and_download(read_report(filename), filename[:-4])


def main():
    st.sidebar.title("🌙 Night Owl")
    live = {"Overview": overview, "Unit economics": economics, "Store drill-down": operations}
    reports = {"Experiment": experiment, "SQL answers": answers, "Data quality": audit}
    page = st.sidebar.radio("Explore", list(live) + list(reports))
    st.markdown('<div class="eyebrow">ZIPPTO &nbsp; / &nbsp; NIGHT OWL</div>',
                unsafe_allow_html=True)
    st.title(page)
    if page in reports:
        reports[page]()
        return
    if not DATA.is_file():
        st.error("Run notebook 05 to create outputs/dashboard_data/dashboard_orders.parquet.")
        st.stop()
    orders = load_orders(DATA, DATA.stat().st_mtime_ns)
    rows = filter_orders(orders)
    city_count = rows.city.nunique()
    store_count = rows.store_id.nunique()
    city_label = "city" if city_count == 1 else "cities"
    store_label = "store" if store_count == 1 else "stores"
    st.caption(f"{rows.order_date.min():%d %b %Y} – {rows.order_date.max():%d %b %Y} IST"
               f"   ·   {city_count} {city_label}   ·   {store_count} {store_label}")
    live[page](rows)


if __name__ == "__main__":
    main()
