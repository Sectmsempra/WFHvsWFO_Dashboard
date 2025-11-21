# app.py

import streamlit as st
import pandas as pd
import plotly.express as px

# ---------------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------------
st.set_page_config(
    page_title="WFH vs Back-to-Office Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("WFH vs Back-to-Office Dashboard")
st.caption(
    "Using WFH Research data (Barrero, Bloom & Davis) to understand how work-from-home evolved from pre-COVID to the new normal."
)

# ---------------------------------------------------------
# LOAD DATA
# ---------------------------------------------------------
@st.cache_data
def load_trend():
    # Assumes trend_clean.csv has at least: date + 1 numeric WFH column
    df = pd.read_csv("trend_clean.csv", parse_dates=["date"])
    return df

trend = load_trend()



# ---------------------------------------------------------
# LOAD WFH DESIRED / ACTUAL DAYS DATA
# ---------------------------------------------------------
@st.cache_data
def load_desired():
    df = pd.read_csv("wfh_desired_clean.csv", parse_dates=["date"])
    return df

desired = load_desired()

# ---------------------------------------------------------
# LOAD INDUSTRY DATA
# ---------------------------------------------------------
@st.cache_data
def load_industry():
    # long format: date, percentage, arrangement, industry
    df = pd.read_csv("industry_clean_imputed.csv", parse_dates=["date"])
    return df

industry = load_industry()

# ---------------------------------------------------------
# LOAD CITY / METRO DATA
# ---------------------------------------------------------
@st.cache_data
def load_city():
    df = pd.read_csv("city_clean_imputed.csv", parse_dates=["date"])
    return df

city = load_city()

# ---------------------------------------------------------
# LOAD GENDER DATA
# ---------------------------------------------------------
@st.cache_data
def load_gender():
    df = pd.read_csv("gender.csv", parse_dates=["date"])
    return df

gender = load_gender()




# ---------------------------------------------------------
# HELPER: detect main WFH numeric column
# ---------------------------------------------------------
def detect_main_numeric_col(df, exclude=("date", "Notes", "License", "Citation")):
    for c in df.columns:
        if c in exclude:
            continue
        if pd.api.types.is_numeric_dtype(df[c]):
            return c
    return None

TREND_WFH_COL = detect_main_numeric_col(trend)

if TREND_WFH_COL is None:
    st.error("Could not detect a main numeric WFH column in trend_clean.csv.")
    st.stop()

# ---------------------------------------------------------
# SIDEBAR – Global Filters (simple and clean)
# ---------------------------------------------------------
st.sidebar.markdown("## 🔍 Filter the Data")
st.sidebar.write(
    "Use the slider below to focus on a specific time period in the work-from-home trend."
)

# Date range slider
min_date = trend["date"].min()
max_date = trend["date"].max()

date_range = st.sidebar.slider(
    "Time period",
    min_value=min_date.to_pydatetime(),
    max_value=max_date.to_pydatetime(),
    value=(min_date.to_pydatetime(), max_date.to_pydatetime()),
    format="YYYY-MM-DD",
)

start_date = pd.to_datetime(date_range[0])
end_date = pd.to_datetime(date_range[1])

# Apply filter
mask = (trend["date"] >= start_date) & (trend["date"] <= end_date)
trend_f = trend.loc[mask].copy()




# ---------------------------------------------------------
# TABS
# ---------------------------------------------------------
tab1, tab2, tab3, tab4= st.tabs(
    ["Overview", "Industries", "Regions & Cities", "People & Preferences"]
)

# ---------------------------------------------------------
# TAB 1: OVERVIEW (macro only – clean)
# ---------------------------------------------------------
with tab1:
    st.subheader("Overview – How Much America Works From Home (2020–2025)")
    st.write(
        "This tab shows the big picture: how the share of paid working days done from home "
        "changed from pre-COVID to the pandemic peak and where it has stabilized today."
    )

    # ----- Sort main trend for metrics -----
    trend_sorted = trend.sort_values("date")
    current_wfh = trend_sorted[TREND_WFH_COL].iloc[-1]
    peak_wfh = trend_sorted[TREND_WFH_COL].max()
    peak_date = trend_sorted.loc[trend_sorted[TREND_WFH_COL].idxmax(), "date"]

    # Pre-COVID baseline for % of days WFH
    pre_covid_baseline_pct = 5.0  # from WFH Research (~5% of days were remote)

    # "New normal": average WFH in the last 12 months (percent of days)
    last_date = trend_sorted["date"].max()
    last_12_start = last_date - pd.DateOffset(months=12)
    last_12_mask = trend_sorted["date"] >= last_12_start
    if last_12_mask.sum() > 0:
        avg_wfh_last12 = trend_sorted.loc[last_12_mask, TREND_WFH_COL].mean()
    else:
        avg_wfh_last12 = trend_sorted[TREND_WFH_COL].mean()

    # ---------------- KPI ROW: Macro view ----------------
    c1, c2, c3 = st.columns(3)

    with c1:
        st.metric(
            label="Current Share of Work-From-Home (%)",
            value=f"{current_wfh:.1f}",
            help="Share of all paid working days in the latest month that are done from home."
        )

    with c2:
        st.metric(
            label="WFH at the COVID Peak (%)",
            value=f"{peak_wfh:.1f}",
            help=f"Highest observed share of paid working days done from home (peak month: {peak_date.strftime('%b %Y')})."
        )

    with c3:
        st.metric(
            label="Average WFH in the Past Year (%)",
            value=f"{avg_wfh_last12:.1f}",
            help="Average share of paid working days done from home over the most recent 12 months."
        )

    st.markdown("---")

    # ---------------- MAIN LINE CHART (monthly trend) ----------------
    st.markdown("### How Work-From-Home Evolved Over Time (2020–2025)")

    fig_trend = px.line(
        trend_f,
        x="date",
        y=TREND_WFH_COL,
        labels={
            "date": "Month (2020 → 2025)",
            TREND_WFH_COL: "% of All Paid Working Days Done From Home",
        },
    )

    # Lines + markers + unified hover
    fig_trend.update_traces(mode="lines+markers")
    fig_trend.update_layout(
        hovermode="x unified",
        legend_title_text="Series"
    )

    # Pre-COVID baseline line (percent of days)
    fig_trend.add_hline(
        y=pre_covid_baseline_pct,
        line_dash="dot",
        annotation_text="Pre-COVID normal (~5%)",
        annotation_position="top left",
    )

    # Vertical marker at March 2020 if in range
    covid_start = pd.to_datetime("2020-03-01")
    if trend_f["date"].min() <= covid_start <= trend_f["date"].max():
        fig_trend.add_vline(
            x=covid_start,
            line_dash="dash",
            annotation_text="COVID-19 begins",
            annotation_position="top right",
        )

    # Highlight the peak point
    peak_point = trend_sorted.loc[trend_sorted[TREND_WFH_COL].idxmax()]
    fig_trend.add_scatter(
        x=[peak_point["date"]],
        y=[peak_point[TREND_WFH_COL]],
        mode="markers+text",
        text=[f"Peak: {peak_wfh:.1f}%"],
        textposition="top center",
        marker=dict(size=10),
        name="Peak WFH",
        showlegend=False,
    )

    st.plotly_chart(fig_trend, use_container_width=True)

    # ---------------- KEY INSIGHTS TEXT ----------------
    st.markdown("### Key Insights from This Chart")

    st.markdown(
        f"""
- **Before COVID**, only about **{pre_covid_baseline_pct:.0f}%** of paid working days were done from home.
- During the pandemic peak (around **{peak_date.strftime('%b %Y')}**), WFH surged to about **{peak_wfh:.1f}%** of all workdays.
- Over the most recent 12 months, WFH has **averaged around {avg_wfh_last12:.1f}%**, and the latest reading is **{current_wfh:.1f}%**.
- This is roughly **{avg_wfh_last12 / pre_covid_baseline_pct:.1f}× higher** than the pre-COVID level, suggesting that **work-from-home has become a structural, long-term feature of the U.S. labor market**, not just a temporary COVID response.
"""
    )





# ---------------------------------------------------------
# OTHER TABS (KEEPING PLACEHOLDERS FOR NOW)
# ---------------------------------------------------------

    # ---------------------------------------------------------
# TAB 2: INDUSTRIES
# ---------------------------------------------------------
with tab2:
    st.subheader("Which Industries Make Flexible Work Happen?")

    st.write(
        "This tab compares how different industries balance fully in-office work, fully remote work, "
        "and mixed (hybrid) work styles. Values are averaged over the selected time period."
    )

    # Filter industry data by the same global date range
    industry_f = industry[(industry["date"] >= start_date) & (industry["date"] <= end_date)].copy()
    if industry_f.empty:
        st.warning("No industry data available for the selected date range.")
        st.stop()

    # Clean arrangement labels
    industry_f["arrangement"] = industry_f["arrangement"].str.lower()

    # Average percentage by industry × arrangement over the selected period
    avg_mix = (
        industry_f
        .groupby(["industry", "arrangement"], as_index=False)["percentage"]
        .mean()
    )

    # Pivot to wide: columns = onsite / hybrid / remote
    pivot_bar = avg_mix.pivot_table(
        index="industry",
        columns="arrangement",
        values="percentage",
        aggfunc="mean"
    ).fillna(0)

    # ---------- Compute % Flexible (Hybrid + Remote) for the table ----------
    flexible_pct = pivot_bar.get("hybrid", 0) + pivot_bar.get("remote", 0)
    flex_table = (
        flexible_pct
        .rename("% Flexible")
        .reset_index()
        .sort_values("% Flexible", ascending=False)
    )

    # ---------- Normalize rows to 100% for the stacked bar ----------
    row_sums = pivot_bar.sum(axis=1).replace(0, 1)
    pivot_bar_norm = pivot_bar.div(row_sums, axis=0) * 100
    pivot_bar_norm = pivot_bar_norm.reset_index()

    # Melt for Plotly
    bar_melt = pivot_bar_norm.melt(
        id_vars="industry",
        var_name="arrangement",
        value_name="Percentage"
    )

    # Map to nicer legend labels
    label_map = {
        "onsite": "All in Office",
        "remote": "Fully Remote",
        "hybrid": "Mix of Office & Home",
    }
    bar_melt["Work Style"] = bar_melt["arrangement"].map(label_map).fillna(bar_melt["arrangement"])

    # ---------- Layout: left = bar chart, right = table ----------
    left_col, right_col = st.columns([2, 1])

    with left_col:
        st.markdown("### How Work Styles Vary by Industry")

        fig_bar = px.bar(
            bar_melt,
            x="Percentage",
            y="industry",
            color="Work Style",
            orientation="h",
            text=bar_melt["Percentage"].round(1).astype(str) + "%",
            labels={
                "industry": "",
                "Percentage": "% of Workers",
                "Work Style": "Work Style",
            },
        )

        fig_bar.update_layout(
            barmode="stack",
            yaxis=dict(autorange="reversed"),
            hovermode="y unified",
            legend_title_text="Work Style",
        )
        fig_bar.update_traces(textposition="inside", insidetextanchor="middle")

        st.plotly_chart(fig_bar, use_container_width=True)

    with right_col:
        st.markdown("### Most Flexible Industries")

        # Show top 5 industries by % flexible
        top_flex = flex_table.head(5).copy()
        top_flex["% Flexible"] = top_flex["% Flexible"].round(1)

        st.dataframe(
            top_flex.reset_index(drop=True),
            use_container_width=True,
            hide_index=True,
        )

        st.markdown(
            "These industries already have a high share of workers who either work fully remote "
            "or in a hybrid (office + home) arrangement. This shows that flexible work is not just "
            "possible in theory — it's already happening in practice."
        )


    st.markdown("---")
    st.markdown("## How Work Styles Have Changed Over Time")

    # Industry selector
    all_industries = sorted(industry_f["industry"].unique())
    selected_industry = st.selectbox(
        "Select an industry to view its WFH trend:",
        all_industries,
        index=0
    )

    # Filter for selected industry
    ind_hist = industry_f[industry_f["industry"] == selected_industry].copy()

    # Pivot for line chart
    pivot_line = ind_hist.pivot_table(
        index="date",
        columns="arrangement",
        values="percentage",
        aggfunc="mean"
    ).fillna(0)

    # Rename arrangements nicely
    pivot_line = pivot_line.rename(
        columns={
            "onsite": "All in Office",
            "remote": "Fully Remote",
            "hybrid": "Mix of Office & Home"
        }
    )

    fig_line = px.line(
        pivot_line,
        x=pivot_line.index,
        y=pivot_line.columns,
        labels={
            "value": "% of Workers",
            "date": "Date",
            "variable": "Work Style"
        },
        title=f"Work Arrangement Trends in {selected_industry.capitalize()}"
    )

    fig_line.update_layout(hovermode="x unified")
    st.plotly_chart(fig_line, use_container_width=True)

    st.markdown("---")
    st.markdown("## Shift Back to Office (2020 → 2025)")

    # Pick earliest and latest dates available
    earliest_date = industry_f["date"].min()
    latest_date = industry_f["date"].max()

    early = industry[industry["date"] == earliest_date]
    late = industry[industry["date"] == latest_date]

    # Compute remote percentage change
    early_remote = early[early["arrangement"] == "remote"].groupby("industry")["percentage"].mean()
    late_remote = late[late["arrangement"] == "remote"].groupby("industry")["percentage"].mean()

    remote_change = (late_remote - early_remote).fillna(0)
    remote_change_df = remote_change.reset_index()
    remote_change_df.columns = ["industry", "Change in Remote %"]

    remote_change_df = remote_change_df.sort_values("Change in Remote %")

    # Bar chart
    fig_shift = px.bar(
        remote_change_df,
        x="Change in Remote %",
        y="industry",
        orientation="h",
        color="Change in Remote %",
        color_continuous_scale="RdBu",
        labels={"industry": "Industry"},
        title="Which Industries Returned to the Office Most?"
    )

    fig_shift.update_layout(yaxis=dict(autorange="reversed"))
    st.plotly_chart(fig_shift, use_container_width=True)

    st.markdown(
        "Industries with **negative values** reduced WFH (return-to-office). "
        "Industries with **positive values** increased remote work over time."
    )





# ---------------------------------------------------------
# TAB 3: REGIONS & CITIES
# ---------------------------------------------------------
with tab3:
    st.subheader("How Work-From-Home Differs Across Cities and Regions")

    st.write(
        "This tab shows how work-from-home levels vary across metro areas and how big-city regions "
        "compare to smaller metros and the rest of the country."
    )

    # Apply same global date filter
    city_f = city[(city["date"] >= start_date) & (city["date"] <= end_date)].copy()
    if city_f.empty:
        st.warning("No city data available for the selected date range.")
        st.stop()

    # ---------- METRO LIST ----------
    metro_cols = ["Atlanta", "BayArea", "Chicagoland", "DC",
                  "Dallas", "Houston", "LosAngeles", "Miami", "NewYork"]

    # ---------- KPIs (latest month) ----------
    latest_city_date = city_f["date"].max()
    latest_city = city_f[city_f["date"] == latest_city_date].iloc[0]

    # Most and least remote metros (based on latest date)
    metro_values = {m: latest_city[m] for m in metro_cols if m in latest_city.index}

    most_remote_metro = max(metro_values, key=metro_values.get)
    least_remote_metro = min(metro_values, key=metro_values.get)

    most_remote_val = metro_values[most_remote_metro]
    least_remote_val = metro_values[least_remote_metro]

    # Gap between Top 10 metros and Other metros
    gap_top10_other = latest_city["Top10_Metros"] - latest_city["Other_Metros"]

    # c1, c2, c3 = st.columns(3)

    # with c1:
    #     st.metric(
    #         label="Most Remote Metro (Latest Month)",
    #         value=f"{most_remote_metro} ({most_remote_val:.1f}%)",
    #         help=f"Metro area with the highest share of paid working days done from home in {latest_city_date.strftime('%b %Y')}."
    #     )

    # with c2:
    #     st.metric(
    #         label="Least Remote Metro (Latest Month)",
    #         value=f"{least_remote_metro} ({least_remote_val:.1f}%)",
    #         help=f"Metro area with the lowest share of WFH in {latest_city_date.strftime('%b %Y')}."
    #     )

    # with c3:
    #     st.metric(
    #         label="WFH Gap: Top 10 vs Other Metros",
    #         value=f"{gap_top10_other:.1f} pp",
    #         help="Difference in WFH share between the Top 10 largest metros and all other metros in the latest month (percentage points)."
    #     )

    # st.markdown(f"*Latest snapshot: **{latest_city_date.strftime('%B %Y')}***")
    # st.markdown("---")

    # ---------- SECTION 2: Regional groups trend ----------
    st.markdown("### Big Cities vs Smaller Metros vs Other Areas")

    groups_long = city_f.melt(
        id_vars="date",
        value_vars=["Top10_Metros", "Metro_11to50", "Other_Metros"],
        var_name="RegionGroup",
        value_name="WFH_Share",
    )

    group_label_map = {
        "Top10_Metros": "Top 10 Metros",
        "Metro_11to50": "Metros Ranked 11–50",
        "Other_Metros": "Other Metros / Areas",
    }
    groups_long["RegionGroup"] = groups_long["RegionGroup"].map(group_label_map)

    fig_groups = px.line(
        groups_long,
        x="date",
        y="WFH_Share",
        color="RegionGroup",
        labels={
            "date": "Date",
            "WFH_Share": "% of Paid Working Days Done From Home",
            "RegionGroup": "Region Group",
        },
    )

    fig_groups.update_layout(
        hovermode="x unified",
        legend_title_text="Region Group",
        title="WFH Trends by Metro Size Group",
    )

    st.plotly_chart(fig_groups, use_container_width=True)

    st.markdown(
        "Large metro areas (Top 10) typically show **higher and more persistent WFH levels**, "
        "while smaller metros and other areas tend to move back toward in-office work faster."
    )

    st.markdown("---")

    # ---------- SECTION 3: City-level trend explorer ----------

    st.markdown("### Explore WFH Trends for a Specific Metro")

    available_metros = [m for m in metro_cols if m in city_f.columns]

    selected_metros = st.multiselect(
        "Choose one or more metro areas:",
        options=available_metros,
        default=["NewYork"] if "NewYork" in available_metros else [],  # valid default for multiselect
    )

    # If nothing selected, stop cleanly
    if not selected_metros:
        st.warning("Select at least one metro to view the trend.")
    else:
        # Melt the dataframe so multiple metros can be plotted easily
        metro_series = (
            city_f[["date"] + selected_metros]
            .melt(id_vars="date", var_name="Metro", value_name="WFH_Share")
        )

        fig_metro = px.line(
            metro_series,
            x="date",
            y="WFH_Share",
            color="Metro",
            labels={
                "date": "Date",
                "WFH_Share": "% of Paid Working Days Done From Home",
                "Metro": "Metro Area",
            },
            title="Work-From-Home Trends for Selected Metros",
        )

        fig_metro.update_traces(mode="lines+markers")
        fig_metro.update_layout(hovermode="x unified")

        st.plotly_chart(fig_metro, use_container_width=True)

    st.markdown(
        "Use this view to compare how metros responded during COVID and how much work-from-home "
        "has persisted or declined since then."
    )

    # ---------- SECTION 4: Leaders & Laggards (latest month) ----------
    st.markdown("### Which Metros Are the Most Remote Today?")

    latest_city_all = city_f[city_f["date"] == latest_city_date].iloc[0]

    metro_latest_df = (
        pd.DataFrame({m: [latest_city_all[m]] for m in metro_cols if m in latest_city_all.index})
        .T
        .reset_index()
    )
    metro_latest_df.columns = ["Metro", "WFH_Share"]

    metro_latest_df = metro_latest_df.sort_values("WFH_Share", ascending=False)

    fig_leaders = px.bar(
        metro_latest_df,
        x="WFH_Share",
        y="Metro",
        orientation="h",
        labels={
            "WFH_Share": "% of Paid Working Days Done From Home",
            "Metro": "Metro Area",
        },
    )

    fig_leaders.update_layout(
        yaxis=dict(autorange="reversed"),
        title=f"WFH Share by Metro (Latest Month: {latest_city_date.strftime('%b %Y')})",
    )

    st.plotly_chart(fig_leaders, use_container_width=True)


    st.markdown(
        "Metros at the top of the chart have the **highest share of remote work** today, "
        "while those at the bottom are **more office-centric**."
    )


# ---------------------------------------------------------
# TAB 4: PEOPLE & PREFERENCES
# ---------------------------------------------------------
with tab4:
    st.subheader("People & Preferences – How Many Days Do We Really Work From Home?")

    st.write(
        "This tab focuses on how many days per week employees actually work from home, "
        "how many days they would like to, and how that compares to the actual share "
        "of workdays done from home reported by employers and employees. It also explores "
        "whether men and women use WFH differently."
    )

    # Filter desired data by global date range
    desired_f = desired[(desired["date"] >= start_date) & (desired["date"] <= end_date)].copy()
    if desired_f.empty:
        st.warning("No preference / WFH-days data available for the selected date range.")
        st.stop()

    desired_sorted = desired.sort_values("date")

    # Latest observation for KPIs
    latest_desired_date = desired_sorted["date"].max()
    latest_row = desired_sorted[desired_sorted["date"] == latest_desired_date].iloc[0]

    employee_actual_days_current = latest_row["Employee_Actual_Days"]
    employee_desired_days_current = latest_row["Employee_Desired_Days"]

    # Pre-COVID estimate (from WFH Research)
    pre_covid_days_per_week = 0.5  # approx average WFH days/week before COVID

    # Expectation gap = desired - actual (if not precomputed)
    expectation_gap_current = employee_desired_days_current - employee_actual_days_current

    # Approx share of workers WFH ≥ 1 day/week
    percent_workers_one_day = min((employee_actual_days_current / 5.0) * 100.0, 100.0)

    # ---------------- KPI ROW 1: WFH days per week ----------------
    k1, k2, k3 = st.columns(3)

    with k1:
        st.metric(
            label="Pre-COVID WFH Days per Week (Estimate)",
            value=f"{pre_covid_days_per_week:.1f}",
            help="Approximate average number of days per week employees worked from home before COVID."
        )

    with k2:
        st.metric(
            label="Current Employee WFH Days per Week",
            value=f"{employee_actual_days_current:.1f}",
            help=f"Average days per week employees actually work from home in the latest survey ({latest_desired_date.strftime('%b %Y')})."
        )

    with k3:
        st.metric(
            label="Current Employee Desired WFH Days/Week",
            value=f"{employee_desired_days_current:.1f}",
            help="Average number of days per week employees would like to work from home."
        )

    # ---------------- KPI ROW 2: Gap & participation ----------------
    st.markdown("")
    g1, g2 = st.columns(2)

    with g1:
        st.metric(
            label="Current Employee Expectation Gap (Days/Week)",
            value=f"{expectation_gap_current:.2f}",
            help="Employee desired WFH days minus actual WFH days per week (latest survey)."
        )

    with g2:
        st.metric(
            label="Estimated % of Workers WFH ≥ 1 Day/Week",
            value=f"{percent_workers_one_day:.0f}%",
            help="Approximate share of workers doing at least one WFH day per week, based on average WFH days."
        )

    st.markdown("---")

    # ---------------- SECTION 1: Employees – desired vs actual days ----------------
    st.markdown("### How Many WFH Days Do Employees Want vs Actually Get?")

    fig_pref = px.line(
        desired_f,
        x="date",
        y=["Employee_Desired_Days", "Employee_Actual_Days"],
        labels={
            "date": "Date",
            "value": "WFH Days per Week",
            "variable": "",
        },
    )

    fig_pref.update_traces(mode="lines+markers")
    fig_pref.update_layout(
        hovermode="x unified",
        legend_title_text="",
    )

    st.plotly_chart(fig_pref, use_container_width=True)

    st.markdown(
        """
- The **desired** line shows how many days per week employees would like to work from home.
- The **actual** line shows how many days per week they currently work from home.
- The vertical gap between the two lines captures how much **unmet demand** remains for WFH.
        """
    )

    st.markdown("---")

    # ---------------- SECTION 2: Actual WFH share – Employers vs Employees ----------------
    st.markdown("### How Much Work Is Actually Done From Home? (Reported by Employers vs Employees)")

    if {"Employer_Actual_Percent", "Employee_Actual_Percent"}.issubset(desired_f.columns):
        share_long = desired_f.melt(
            id_vars="date",
            value_vars=["Employer_Actual_Percent", "Employee_Actual_Percent"],
            var_name="Reporter",
            value_name="WFH_Share",
        )

        share_long["Reporter"] = share_long["Reporter"].map({
            "Employer_Actual_Percent": "Employers' reports",
            "Employee_Actual_Percent": "Employees' reports",
        })

        fig_share = px.line(
            share_long,
            x="date",
            y="WFH_Share",
            color="Reporter",
            labels={
                "date": "Date",
                "WFH_Share": "% of Paid Working Days Done From Home",
                "Reporter": "",
            },
        )
        fig_share.update_traces(mode="lines+markers")
        fig_share.update_layout(hovermode="x unified")

        st.plotly_chart(fig_share, use_container_width=True)

        st.markdown(
            "This chart compares the **reported share of all paid working days done from home**. "
            "If employees consistently report higher values than employers, it may reflect differences "
            "in how WFH is measured or perceived in practice."
        )
    else:
        st.info(
            "Columns for employer/employee WFH share (`Employer_Actual_Percent`, `Employee_Actual_Percent`) "
            "were not found in the dataset, so this comparison cannot be displayed."
        )

    st.markdown("---")

    # ---------------- SECTION 3: Expectation gap over time ----------------
    st.markdown("### Expectation Gap Over Time (Employees)")

    # Compute expectation gap if not present
    if "Expectation_Gap" not in desired_f.columns:
        desired_f["Expectation_Gap"] = desired_f["Employee_Desired_Days"] - desired_f["Employee_Actual_Days"]

    gap_series = desired_f[["date", "Expectation_Gap"]].copy()

    fig_gap = px.area(
        gap_series,
        x="date",
        y="Expectation_Gap",
        labels={
            "date": "Date",
            "Expectation_Gap": "Gap (Desired − Actual WFH Days/Week)",
        },
    )
    fig_gap.update_layout(
        hovermode="x unified",
        showlegend=False,
    )

    st.plotly_chart(fig_gap, use_container_width=True)

    st.markdown(
        "Positive values indicate that employees **want more WFH** than they currently have. "
        "If the gap narrows over time, policies are moving closer to worker preferences; "
        "if it stays large, there is persistent unmet demand for remote work."
    )

    st.markdown("---")

    # ---------------- SECTION 4: WFH by gender ----------------
    st.markdown("### Do Men and Women Use WFH Differently?")

    gender_f = gender[(gender["date"] >= start_date) & (gender["date"] <= end_date)].copy()
    if gender_f.empty:
        st.info("No gender-by-WFH data available for the selected period.")
    else:
        # Rename to nicer labels if these columns exist
        if {"Women_WFH", "Men_WFH"}.issubset(gender_f.columns):
            gender_plot = gender_f.rename(
                columns={
                    "Women_WFH": "Women",
                    "Men_WFH": "Men",
                }
            )

            fig_gender = px.line(
                gender_plot,
                x="date",
                y=["Women", "Men"],
                labels={
                    "date": "Date",
                    "value": "% of Workers Working From Home",
                    "variable": "Gender",
                },
            )
            fig_gender.update_traces(mode="lines+markers")
            fig_gender.update_layout(
                hovermode="x unified",
                legend_title_text="Gender",
            )

            st.plotly_chart(fig_gender, use_container_width=True)

            st.markdown(
                "If the line for **women** tends to sit above the line for **men**, it suggests that "
                "women either have greater access to WFH or make more use of it, which can matter for "
                "topics like caregiving, flexibility, and inclusion."
            )
        else:
            st.info(
                "Expected columns `wfhcovid_fracmat_women` and `wfhcovid_fracmat_men` "
                "were not found in gender.csv, so the gender comparison cannot be shown."
            )



