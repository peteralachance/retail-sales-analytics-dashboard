"""
Retail Sales Analytics Dashboard
Snowpark Transformation Pipeline

Author:
    Peter Lachance

Purpose:
    Transform validated raw retail sales data into an enriched
    transaction table and three dashboard-ready summary tables.

Source table:
    RETAIL_SALES_DB.RETAIL_ANALYTICS.RAW_SALES

Output tables:
    SALES_ENRICHED
    PRODUCT_SUMMARY
    REGIONAL_SUMMARY
    MONTHLY_SUMMARY

Execution environment:
    Snowflake Workspace Python file using an active Snowpark session.
"""

from snowflake.snowpark import DataFrame, Session
from snowflake.snowpark.context import get_active_session
from snowflake.snowpark.functions import (
    avg,
    col,
    count,
    date_trunc,
    max as sf_max,
    min as sf_min,
    round as sf_round,
    sum as sf_sum,
)

# ==========================================================
# Configuration
# ==========================================================

DATABASE = "RETAIL_SALES_DB"
SCHEMA = "RETAIL_ANALYTICS"

RAW_SALES_TABLE = f"{DATABASE}.{SCHEMA}.RAW_SALES"
SALES_ENRICHED_TABLE = f"{DATABASE}.{SCHEMA}.SALES_ENRICHED"
PRODUCT_SUMMARY_TABLE = f"{DATABASE}.{SCHEMA}.PRODUCT_SUMMARY"
REGIONAL_SUMMARY_TABLE = f"{DATABASE}.{SCHEMA}.REGIONAL_SUMMARY"
MONTHLY_SUMMARY_TABLE = f"{DATABASE}.{SCHEMA}.MONTHLY_SUMMARY"

EXPECTED_SOURCE_ROWS = 100
EXPECTED_TOTAL_SALES = 52725.07


# ==========================================================
# Utility functions
# ==========================================================

def save_table(dataframe: DataFrame, table_name: str) -> None:
    """Overwrite a Snowflake table with the supplied Snowpark DataFrame."""
    dataframe.write.mode("overwrite").save_as_table(table_name)
    print(f"Created {table_name}.")


def validate_source_data(raw_sales: DataFrame) -> None:
    """Validate row count, revenue total, nulls, and basic business rules."""

    source_row_count = raw_sales.count()

    source_totals = raw_sales.agg(
        sf_sum("SALES").alias("TOTAL_SALES")
    ).collect()[0]

    total_sales = float(source_totals["TOTAL_SALES"])

    null_record_count = raw_sales.filter(
        col("SALE_DATE").is_null()
        | col("PRODUCT").is_null()
        | col("REGION").is_null()
        | col("UNITS_SOLD").is_null()
        | col("UNIT_PRICE").is_null()
        | col("SALES").is_null()
    ).count()

    invalid_value_count = raw_sales.filter(
        (col("UNITS_SOLD") <= 0)
        | (col("UNIT_PRICE") <= 0)
        | (col("SALES") < 0)
    ).count()

    if source_row_count != EXPECTED_SOURCE_ROWS:
        raise ValueError(
            f"Expected {EXPECTED_SOURCE_ROWS} source rows, "
            f"but found {source_row_count}."
        )

    if round(total_sales, 2) != EXPECTED_TOTAL_SALES:
        raise ValueError(
            f"Expected total sales of ${EXPECTED_TOTAL_SALES:,.2f}, "
            f"but found ${total_sales:,.2f}."
        )

    if null_record_count != 0:
        raise ValueError(
            f"Found {null_record_count} record(s) with required null values."
        )

    if invalid_value_count != 0:
        raise ValueError(
            f"Found {invalid_value_count} record(s) with invalid "
            "units, price, or sales values."
        )

    print(
        "Source validation passed: "
        f"{source_row_count} rows and ${total_sales:,.2f} in revenue."
    )


# ==========================================================
# Transformation functions
# ==========================================================

def create_enriched_sales(raw_sales: DataFrame) -> DataFrame:
    """
    Add reporting month and independently calculated sales values.

    SALES_VARIANCE validates that:

        SALES = UNITS_SOLD × UNIT_PRICE
    """

    enriched_sales = (
        raw_sales
        .with_column(
            "SALE_MONTH",
            date_trunc("MONTH", col("SALE_DATE")),
        )
        .with_column(
            "CALCULATED_SALES",
            sf_round(
                col("UNITS_SOLD") * col("UNIT_PRICE"),
                2,
            ),
        )
        .with_column(
            "SALES_VARIANCE",
            sf_round(
                col("SALES")
                - (col("UNITS_SOLD") * col("UNIT_PRICE")),
                2,
            ),
        )
    )

    discrepancy_count = enriched_sales.filter(
        col("SALES_VARIANCE") != 0
    ).count()

    if discrepancy_count != 0:
        raise ValueError(
            f"Found {discrepancy_count} sales-calculation discrepancies."
        )

    print("Sales calculation validation passed with zero discrepancies.")

    return enriched_sales


def create_product_summary(sales: DataFrame) -> DataFrame:
    """Create product-level revenue, unit, and pricing metrics."""

    return (
        sales
        .group_by("PRODUCT")
        .agg(
            sf_sum("UNITS_SOLD").alias("TOTAL_UNITS"),
            sf_sum("SALES").alias("TOTAL_SALES"),
            avg("UNIT_PRICE").alias("AVERAGE_UNIT_PRICE"),
        )
        .with_column(
            "AVERAGE_UNIT_PRICE",
            sf_round(col("AVERAGE_UNIT_PRICE"), 2),
        )
        .with_column(
            "REVENUE_PER_UNIT",
            sf_round(
                col("TOTAL_SALES") / col("TOTAL_UNITS"),
                2,
            ),
        )
        .sort(col("TOTAL_SALES").desc())
    )


def create_regional_summary(sales: DataFrame) -> DataFrame:
    """Create regional revenue, unit, and record-count metrics."""

    return (
        sales
        .group_by("REGION")
        .agg(
            sf_sum("UNITS_SOLD").alias("TOTAL_UNITS"),
            sf_sum("SALES").alias("TOTAL_SALES"),
            count("*").alias("SALES_RECORD_COUNT"),
        )
        .with_column(
            "REVENUE_PER_UNIT",
            sf_round(
                col("TOTAL_SALES") / col("TOTAL_UNITS"),
                2,
            ),
        )
        .sort(col("TOTAL_SALES").desc())
    )


def create_monthly_summary(sales: DataFrame) -> DataFrame:
    """Create monthly trend metrics and reporting-period boundaries."""

    return (
        sales
        .group_by("SALE_MONTH")
        .agg(
            sf_sum("UNITS_SOLD").alias("TOTAL_UNITS"),
            sf_sum("SALES").alias("TOTAL_SALES"),
            count("*").alias("SALES_RECORD_COUNT"),
            sf_min("SALE_DATE").alias("FIRST_SALE_DATE"),
            sf_max("SALE_DATE").alias("LAST_SALE_DATE"),
        )
        .with_column(
            "REVENUE_PER_UNIT",
            sf_round(
                col("TOTAL_SALES") / col("TOTAL_UNITS"),
                2,
            ),
        )
        .sort("SALE_MONTH")
    )


def validate_output_tables(
    enriched_sales: DataFrame,
    product_summary: DataFrame,
    regional_summary: DataFrame,
    monthly_summary: DataFrame,
) -> None:
    """Confirm expected record counts and reconciled summary totals."""

    expected_counts = {
        "SALES_ENRICHED": 100,
        "PRODUCT_SUMMARY": 3,
        "REGIONAL_SUMMARY": 4,
        "MONTHLY_SUMMARY": 4,
    }

    actual_counts = {
        "SALES_ENRICHED": enriched_sales.count(),
        "PRODUCT_SUMMARY": product_summary.count(),
        "REGIONAL_SUMMARY": regional_summary.count(),
        "MONTHLY_SUMMARY": monthly_summary.count(),
    }

    for table_name, expected_count in expected_counts.items():
        actual_count = actual_counts[table_name]

        if actual_count != expected_count:
            raise ValueError(
                f"{table_name} expected {expected_count} rows, "
                f"but contains {actual_count}."
            )

    for table_name, dataframe in {
        "PRODUCT_SUMMARY": product_summary,
        "REGIONAL_SUMMARY": regional_summary,
        "MONTHLY_SUMMARY": monthly_summary,
    }.items():
        summary_total = float(
            dataframe.agg(
                sf_sum("TOTAL_SALES").alias("TOTAL_SALES")
            ).collect()[0]["TOTAL_SALES"]
        )

        if round(summary_total, 2) != EXPECTED_TOTAL_SALES:
            raise ValueError(
                f"{table_name} revenue does not reconcile. "
                f"Found ${summary_total:,.2f}."
            )

    print("Output validation passed for all analytics tables.")


# ==========================================================
# Pipeline
# ==========================================================

def run_pipeline(session: Session) -> None:
    """Execute the complete retail-sales transformation pipeline."""

    print("Starting retail sales Snowpark pipeline.")

    raw_sales = session.table(RAW_SALES_TABLE)

    validate_source_data(raw_sales)

    enriched_sales = create_enriched_sales(raw_sales)
    save_table(enriched_sales, SALES_ENRICHED_TABLE)

    # Read the persisted enriched table so all summaries are built
    # from the same permanent analytics layer used by the dashboard.
    persisted_sales = session.table(SALES_ENRICHED_TABLE)

    product_summary = create_product_summary(persisted_sales)
    regional_summary = create_regional_summary(persisted_sales)
    monthly_summary = create_monthly_summary(persisted_sales)

    save_table(product_summary, PRODUCT_SUMMARY_TABLE)
    save_table(regional_summary, REGIONAL_SUMMARY_TABLE)
    save_table(monthly_summary, MONTHLY_SUMMARY_TABLE)

    validate_output_tables(
        enriched_sales=persisted_sales,
        product_summary=product_summary,
        regional_summary=regional_summary,
        monthly_summary=monthly_summary,
    )

    print("Retail sales Snowpark pipeline completed successfully.")


# ==========================================================
# Entry point
# ==========================================================

session = get_active_session()
run_pipeline(session)
