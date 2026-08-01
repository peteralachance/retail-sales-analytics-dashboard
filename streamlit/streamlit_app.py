import altair as alt
import pandas as pd
import streamlit as st

# ---------------------------------------------------------
# Page configuration
# ---------------------------------------------------------

st.set_page_config(
    page_title="Retail Sales Analytics Dashboard",
    page_icon="📊",
    layout="wide",
)

# ---------------------------------------------------------
# Visual styling
# ---------------------------------------------------------

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1400px;
        }

        h1 {
            letter-spacing: -0.03em;
            margin-bottom: 0.15rem;
        }

        h2, h3 {
            letter-spacing: -0.02em;
        }

        div[data-testid="stMetric"] {
            background: rgba(128, 128, 128, 0.08);
            border: 1px solid rgba(128, 128, 128, 0.20);
            border-radius: 0.75rem;
            padding: 1rem;
        }

        section[data-testid="stSidebar"] .block-container {
            padding-top: 2rem;
        }

        div[data-testid="stCaptionContainer"] {
            line-height: 1.45;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# Snowflake connection
# ---------------------------------------------------------

conn = st.connection("snowflake")
session = conn.session()

DATABASE = "RETAIL_SALES_DB"
SCHEMA = "RETAIL_ANALYTICS"

# ---------------------------------------------------------
# Data loading
# ---------------------------------------------------------

@st.cache_data(ttl=600)
def load_sales_data() -> pd.DataFrame:
    return session.sql(
        f"""
        SELECT
            SALE_DATE,
            PRODUCT,
            REGION,
            UNITS_SOLD,
            UNIT_PRICE,
            SALES,
            SALE_MONTH,
            CALCULATED_SALES,
            SALES_VARIANCE
        FROM {DATABASE}.{SCHEMA}.SALES_ENRICHED
        ORDER BY SALE_DATE
        """
    ).to_pandas()


@st.cache_data(ttl=600)
def load_product_summary() -> pd.DataFrame:
    return session.sql(
        f"""
        SELECT
            PRODUCT,
            TOTAL_UNITS,
            TOTAL_SALES,
            AVERAGE_UNIT_PRICE
        FROM {DATABASE}.{SCHEMA}.PRODUCT_SUMMARY
        ORDER BY TOTAL_SALES DESC
        """
    ).to_pandas()


@st.cache_data(ttl=600)
def load_regional_summary() -> pd.DataFrame:
    return session.sql(
        f"""
        SELECT
            REGION,
            TOTAL_UNITS,
            TOTAL_SALES,
            SALES_RECORD_COUNT,
            REVENUE_PER_UNIT
        FROM {DATABASE}.{SCHEMA}.REGIONAL_SUMMARY
        ORDER BY TOTAL_SALES DESC
        """
    ).to_pandas()


@st.cache_data(ttl=600)
def load_monthly_summary() -> pd.DataFrame:
    return session.sql(
        f"""
        SELECT
            SALE_MONTH,
            TOTAL_UNITS,
            TOTAL_SALES,
            SALES_RECORD_COUNT,
            FIRST_SALE_DATE,
            LAST_SALE_DATE,
            REVENUE_PER_UNIT
        FROM {DATABASE}.{SCHEMA}.MONTHLY_SUMMARY
        ORDER BY SALE_MONTH
        """
    ).to_pandas()


try:
    sales = load_sales_data()
    product_summary = load_product_summary()
    regional_summary = load_regional_summary()
    monthly_summary = load_monthly_summary()

except Exception as exc:
    st.error("The dashboard could not load data from Snowflake.")
    st.exception(exc)
    st.stop()

# ---------------------------------------------------------
# Date conversion
# ---------------------------------------------------------

sales["SALE_DATE"] = pd.to_datetime(sales["SALE_DATE"])
sales["SALE_MONTH"] = pd.to_datetime(sales["SALE_MONTH"])

monthly_summary["SALE_MONTH"] = pd.to_datetime(
    monthly_summary["SALE_MONTH"]
)
monthly_summary["FIRST_SALE_DATE"] = pd.to_datetime(
    monthly_summary["FIRST_SALE_DATE"]
)
monthly_summary["LAST_SALE_DATE"] = pd.to_datetime(
    monthly_summary["LAST_SALE_DATE"]
)

# ---------------------------------------------------------
# Header
# ---------------------------------------------------------

st.title("Retail Sales Analytics Dashboard")

st.markdown(
    """
    **Cloud-native retail performance analysis using Amazon S3,  
    Snowflake, Snowpark for Python, and Streamlit in Snowflake.**
    """
)

st.caption(
    "Validated sales data from January 1 through April 10, 2023. "
    "Use the sidebar to filter the full dashboard by product and region."
)

st.divider()

# ---------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------

st.sidebar.header("Dashboard Filters")

st.sidebar.caption(
    "Selections update every KPI, chart, summary table, and sales record."
)

product_options = sorted(
    sales["PRODUCT"].dropna().unique().tolist()
)

region_options = sorted(
    sales["REGION"].dropna().unique().tolist()
)

selected_products = st.sidebar.multiselect(
    "Product",
    options=product_options,
    default=product_options,
)

selected_regions = st.sidebar.multiselect(
    "Region",
    options=region_options,
    default=region_options,
)

filtered_sales = sales[
    sales["PRODUCT"].isin(selected_products)
    & sales["REGION"].isin(selected_regions)
].copy()

if filtered_sales.empty:
    st.warning("No records match the selected filters.")
    st.stop()

# ---------------------------------------------------------
# KPI calculations
# ---------------------------------------------------------

total_revenue = filtered_sales["SALES"].sum()
total_units = filtered_sales["UNITS_SOLD"].sum()
sales_record_count = len(filtered_sales)

revenue_per_unit = (
    total_revenue / total_units
    if total_units > 0
    else 0
)

date_min = filtered_sales["SALE_DATE"].min()
date_max = filtered_sales["SALE_DATE"].max()

kpi1, kpi2, kpi3, kpi4 = st.columns(4)

kpi1.metric(
    label="Revenue",
    value=f"${total_revenue:,.2f}",
    help="Total sales revenue for the selected filters.",
)

kpi2.metric(
    label="Units Sold",
    value=f"{total_units:,.0f}",
    help="Total units sold for the selected filters.",
)

kpi3.metric(
    label="Revenue per Unit",
    value=f"${revenue_per_unit:,.2f}",
    help="Total revenue divided by total units sold.",
)

kpi4.metric(
    label="Sales Records",
    value=f"{sales_record_count:,}",
    help=(
        "Number of source records represented by the current filters. "
        "This is not necessarily the number of customer orders."
    ),
)

st.caption(
    f"Reporting period represented by the current filters: "
    f"**{date_min:%B %d, %Y} through {date_max:%B %d, %Y}**"
)

st.divider()

# ---------------------------------------------------------
# Filter-aware summaries
# ---------------------------------------------------------

filtered_product = (
    filtered_sales
    .groupby("PRODUCT", as_index=False)
    .agg(
        TOTAL_UNITS=("UNITS_SOLD", "sum"),
        TOTAL_SALES=("SALES", "sum"),
    )
    .sort_values("TOTAL_SALES", ascending=False)
)

filtered_product["REVENUE_PER_UNIT"] = (
    filtered_product["TOTAL_SALES"]
    / filtered_product["TOTAL_UNITS"]
)

filtered_region = (
    filtered_sales
    .groupby("REGION", as_index=False)
    .agg(
        TOTAL_UNITS=("UNITS_SOLD", "sum"),
        TOTAL_SALES=("SALES", "sum"),
        SALES_RECORDS=("SALES", "count"),
    )
    .sort_values("TOTAL_SALES", ascending=False)
)

filtered_region["REVENUE_PER_UNIT"] = (
    filtered_region["TOTAL_SALES"]
    / filtered_region["TOTAL_UNITS"]
)

filtered_monthly = (
    filtered_sales
    .groupby("SALE_MONTH", as_index=False)
    .agg(
        TOTAL_UNITS=("UNITS_SOLD", "sum"),
        TOTAL_SALES=("SALES", "sum"),
        SALES_RECORDS=("SALES", "count"),
    )
    .sort_values("SALE_MONTH")
)

filtered_monthly["REVENUE_PER_UNIT"] = (
    filtered_monthly["TOTAL_SALES"]
    / filtered_monthly["TOTAL_UNITS"]
)

# ---------------------------------------------------------
# Key findings
# ---------------------------------------------------------

top_product = filtered_product.iloc[0]
top_region = filtered_region.iloc[0]

with st.container(border=True):
    st.subheader("Key Findings")

    finding1, finding2, finding3 = st.columns(3)

    finding1.markdown(
        f"""
        **Top Product**

        {top_product["PRODUCT"]} generated  
        **${top_product["TOTAL_SALES"]:,.2f}** in revenue.
        """
    )

    finding2.markdown(
        f"""
        **Top Region**

        {top_region["REGION"]} generated  
        **${top_region["TOTAL_SALES"]:,.2f}** in revenue.
        """
    )

    finding3.markdown(
        f"""
        **Current Scope**

        **{len(filtered_product):,}** product(s) and  
        **{len(filtered_region):,}** region(s) are selected.
        """
    )

st.divider()

# ---------------------------------------------------------
# Product performance
# ---------------------------------------------------------

st.subheader("Product Sales Performance")

product_chart_column, product_table_column = st.columns(
    [2, 1]
)

with product_chart_column:
    st.markdown("**Revenue by Product**")

    product_chart = (
        alt.Chart(filtered_product)
        .mark_bar(cornerRadiusEnd=5)
        .encode(
            x=alt.X(
                "PRODUCT:N",
                title="Product",
                sort="-y",
                axis=alt.Axis(labelAngle=0),
            ),
            y=alt.Y(
                "TOTAL_SALES:Q",
                title="Revenue",
                axis=alt.Axis(format="$,.0f"),
            ),
            tooltip=[
                alt.Tooltip(
                    "PRODUCT:N",
                    title="Product",
                ),
                alt.Tooltip(
                    "TOTAL_UNITS:Q",
                    title="Units Sold",
                    format=",.0f",
                ),
                alt.Tooltip(
                    "TOTAL_SALES:Q",
                    title="Revenue",
                    format="$,.2f",
                ),
                alt.Tooltip(
                    "REVENUE_PER_UNIT:Q",
                    title="Revenue per Unit",
                    format="$,.2f",
                ),
            ],
        )
        .properties(height=350)
    )

    st.altair_chart(
        product_chart,
        use_container_width=True,
    )

with product_table_column:
    st.markdown("**Product Summary**")

    product_display = filtered_product.copy()

    product_display["TOTAL_UNITS"] = (
        product_display["TOTAL_UNITS"]
        .map(lambda value: f"{value:,.0f}")
    )

    product_display["TOTAL_SALES"] = (
        product_display["TOTAL_SALES"]
        .map(lambda value: f"${value:,.2f}")
    )

    product_display["REVENUE_PER_UNIT"] = (
        product_display["REVENUE_PER_UNIT"]
        .map(lambda value: f"${value:,.2f}")
    )

    product_display = product_display.rename(
        columns={
            "PRODUCT": "Product",
            "TOTAL_UNITS": "Units",
            "TOTAL_SALES": "Revenue",
            "REVENUE_PER_UNIT": "Revenue per Unit",
        }
    )

    st.dataframe(
        product_display,
        hide_index=True,
        use_container_width=True,
    )

st.divider()

# ---------------------------------------------------------
# Regional performance
# ---------------------------------------------------------

st.subheader("Regional Sales Performance")

region_chart_column, region_table_column = st.columns(
    [2, 1]
)

with region_chart_column:
    st.markdown("**Revenue by Region**")

    regional_chart = (
        alt.Chart(filtered_region)
        .mark_bar(cornerRadiusEnd=5)
        .encode(
            y=alt.Y(
                "REGION:N",
                title=None,
                sort="-x",
            ),
            x=alt.X(
                "TOTAL_SALES:Q",
                title="Revenue",
                axis=alt.Axis(format="$,.0f"),
            ),
            tooltip=[
                alt.Tooltip(
                    "REGION:N",
                    title="Region",
                ),
                alt.Tooltip(
                    "TOTAL_UNITS:Q",
                    title="Units Sold",
                    format=",.0f",
                ),
                alt.Tooltip(
                    "TOTAL_SALES:Q",
                    title="Revenue",
                    format="$,.2f",
                ),
                alt.Tooltip(
                    "REVENUE_PER_UNIT:Q",
                    title="Revenue per Unit",
                    format="$,.2f",
                ),
                alt.Tooltip(
                    "SALES_RECORDS:Q",
                    title="Sales Records",
                    format=",.0f",
                ),
            ],
        )
        .properties(height=350)
    )

    st.altair_chart(
        regional_chart,
        use_container_width=True,
    )

with region_table_column:
    st.markdown("**Regional Summary**")

    region_display = filtered_region.copy()

    region_display["TOTAL_UNITS"] = (
        region_display["TOTAL_UNITS"]
        .map(lambda value: f"{value:,.0f}")
    )

    region_display["TOTAL_SALES"] = (
        region_display["TOTAL_SALES"]
        .map(lambda value: f"${value:,.2f}")
    )

    region_display["REVENUE_PER_UNIT"] = (
        region_display["REVENUE_PER_UNIT"]
        .map(lambda value: f"${value:,.2f}")
    )

    region_display = region_display.rename(
        columns={
            "REGION": "Region",
            "TOTAL_UNITS": "Units",
            "TOTAL_SALES": "Revenue",
            "SALES_RECORDS": "Sales Records",
            "REVENUE_PER_UNIT": "Revenue per Unit",
        }
    )

    st.dataframe(
        region_display,
        hide_index=True,
        use_container_width=True,
    )

st.divider()

# ---------------------------------------------------------
# Monthly trend
# ---------------------------------------------------------

st.subheader("Monthly Sales Trend")

monthly_chart_data = (
    filtered_monthly
    .sort_values("SALE_MONTH")
    .copy()
)

monthly_chart_data["MONTH_LABEL"] = (
    monthly_chart_data["SALE_MONTH"]
    .dt.strftime("%b %Y")
)

month_order = monthly_chart_data["MONTH_LABEL"].tolist()

monthly_line = (
    alt.Chart(monthly_chart_data)
    .mark_line(
        point=alt.OverlayMarkDef(size=90)
    )
    .encode(
        x=alt.X(
            "MONTH_LABEL:N",
            title="Month",
            sort=month_order,
            axis=alt.Axis(labelAngle=0),
        ),
        y=alt.Y(
            "TOTAL_SALES:Q",
            title="Revenue",
            axis=alt.Axis(format="$,.0f"),
            scale=alt.Scale(zero=False),
        ),
        tooltip=[
            alt.Tooltip(
                "MONTH_LABEL:N",
                title="Month",
            ),
            alt.Tooltip(
                "TOTAL_SALES:Q",
                title="Revenue",
                format="$,.2f",
            ),
            alt.Tooltip(
                "TOTAL_UNITS:Q",
                title="Units Sold",
                format=",.0f",
            ),
            alt.Tooltip(
                "REVENUE_PER_UNIT:Q",
                title="Revenue per Unit",
                format="$,.2f",
            ),
            alt.Tooltip(
                "SALES_RECORDS:Q",
                title="Sales Records",
                format=",.0f",
            ),
        ],
    )
    .properties(height=390)
)

st.altair_chart(
    monthly_line,
    use_container_width=True,
)

st.info(
    "**Partial reporting period:** April 2023 contains data through "
    "April 10 only. April totals are displayed as reported and are "
    "not normalized or extrapolated to a full month."
)

monthly_display = filtered_monthly.copy()

monthly_display["SALE_MONTH"] = (
    monthly_display["SALE_MONTH"]
    .dt.strftime("%B %Y")
)

monthly_display["TOTAL_UNITS"] = (
    monthly_display["TOTAL_UNITS"]
    .map(lambda value: f"{value:,.0f}")
)

monthly_display["TOTAL_SALES"] = (
    monthly_display["TOTAL_SALES"]
    .map(lambda value: f"${value:,.2f}")
)

monthly_display["REVENUE_PER_UNIT"] = (
    monthly_display["REVENUE_PER_UNIT"]
    .map(lambda value: f"${value:,.2f}")
)

monthly_display = monthly_display[
    [
        "SALE_MONTH",
        "TOTAL_UNITS",
        "TOTAL_SALES",
        "SALES_RECORDS",
        "REVENUE_PER_UNIT",
    ]
].rename(
    columns={
        "SALE_MONTH": "Month",
        "TOTAL_UNITS": "Units",
        "TOTAL_SALES": "Revenue",
        "SALES_RECORDS": "Sales Records",
        "REVENUE_PER_UNIT": "Revenue per Unit",
    }
)

st.dataframe(
    monthly_display,
    hide_index=True,
    use_container_width=True,
)

st.divider()

# ---------------------------------------------------------
# Units sold versus revenue
# ---------------------------------------------------------

st.subheader("Units Sold Versus Revenue")

units_revenue_chart = (
    alt.Chart(filtered_product)
    .mark_circle(size=220)
    .encode(
        x=alt.X(
            "TOTAL_UNITS:Q",
            title="Units Sold",
            scale=alt.Scale(zero=False),
        ),
        y=alt.Y(
            "TOTAL_SALES:Q",
            title="Revenue",
            axis=alt.Axis(format="$,.0f"),
            scale=alt.Scale(zero=False),
        ),
        tooltip=[
            alt.Tooltip(
                "PRODUCT:N",
                title="Product",
            ),
            alt.Tooltip(
                "TOTAL_UNITS:Q",
                title="Units Sold",
                format=",.0f",
            ),
            alt.Tooltip(
                "TOTAL_SALES:Q",
                title="Revenue",
                format="$,.2f",
            ),
            alt.Tooltip(
                "REVENUE_PER_UNIT:Q",
                title="Revenue per Unit",
                format="$,.2f",
            ),
        ],
    )
    .properties(height=370)
)

product_labels = (
    alt.Chart(filtered_product)
    .mark_text(
        align="left",
        baseline="middle",
        dx=10,
    )
    .encode(
        x="TOTAL_UNITS:Q",
        y="TOTAL_SALES:Q",
        text="PRODUCT:N",
    )
)

st.altair_chart(
    units_revenue_chart + product_labels,
    use_container_width=True,
)

comparison_display = filtered_product.copy()

comparison_display["TOTAL_UNITS"] = (
    comparison_display["TOTAL_UNITS"]
    .map(lambda value: f"{value:,.0f}")
)

comparison_display["TOTAL_SALES"] = (
    comparison_display["TOTAL_SALES"]
    .map(lambda value: f"${value:,.2f}")
)

comparison_display["REVENUE_PER_UNIT"] = (
    comparison_display["REVENUE_PER_UNIT"]
    .map(lambda value: f"${value:,.2f}")
)

comparison_display = comparison_display.rename(
    columns={
        "PRODUCT": "Product",
        "TOTAL_UNITS": "Total Units",
        "TOTAL_SALES": "Total Revenue",
        "REVENUE_PER_UNIT": "Revenue per Unit",
    }
)

st.dataframe(
    comparison_display,
    hide_index=True,
    use_container_width=True,
)

st.caption(
    "Revenue per Unit is calculated as total revenue divided by "
    "total units sold. It is not presented as Average Order Value "
    "because the source data does not contain an Order ID."
)

st.divider()

# ---------------------------------------------------------
# Filtered sales records
# ---------------------------------------------------------

with st.expander("View Filtered Sales Records"):
    transaction_display = filtered_sales[
        [
            "SALE_DATE",
            "PRODUCT",
            "REGION",
            "UNITS_SOLD",
            "UNIT_PRICE",
            "SALES",
        ]
    ].copy()

    transaction_display["SALE_DATE"] = (
        transaction_display["SALE_DATE"]
        .dt.strftime("%Y-%m-%d")
    )

    transaction_display = transaction_display.rename(
        columns={
            "SALE_DATE": "Date",
            "PRODUCT": "Product",
            "REGION": "Region",
            "UNITS_SOLD": "Units Sold",
            "UNIT_PRICE": "Unit Price",
            "SALES": "Sales",
        }
    )

    st.dataframe(
        transaction_display,
        hide_index=True,
        use_container_width=True,
    )

# ---------------------------------------------------------
# Engineering notes
# ---------------------------------------------------------

with st.expander("Engineering Notes"):
    st.markdown(
        """
### Data Validation

- All 100 source records were successfully loaded from Amazon S3.
- Total source revenue reconciled to **$52,725.07**.
- Sales were recalculated as `Units Sold × Unit Price`.
- All records produced a sales variance of zero.
- The original raw dataset was preserved before enrichment.

### Data Limitations

The source dataset does not include:

- Order ID or Transaction ID
- Customer ID
- Product Category
- Sales Representative

### Engineering Decisions

- Revenue per Unit is reported instead of Average Order Value.
- Transaction dates were used to create monthly summaries.
- Raw data and enriched analytics data are stored separately.
- Product, regional, and monthly summary tables were created
  to support efficient dashboard queries.
- April is treated as a partial reporting period and is not
  extrapolated or normalized to a full month.

### Metric Interpretation

Average Order Value normally requires the number of customer
orders. Because the source data does not contain an Order ID,
true AOV cannot be calculated reliably. Revenue per Unit is
directly supported by the available data and is therefore used
instead.

### Analytical Consideration

The source dataset covers January 1 through April 10, 2023.
January, February, and March represent complete calendar months,
while April contains only ten days of activity. April totals
should therefore not be compared directly with the full preceding
months without acknowledging the shorter reporting period.
        """
    )

# ---------------------------------------------------------
# Footer
# ---------------------------------------------------------

st.divider()

st.caption(
    "Retail Sales Performance Analysis · "
    "Amazon S3 → Snowflake → Snowpark → Streamlit in Snowflake"
)

st.caption(
    "Designed and developed by Peter Lachance as part of the "
    "Data Engineer Academy certification program."
)

