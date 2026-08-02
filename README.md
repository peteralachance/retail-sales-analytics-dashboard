# Retail Sales Analytics Dashboard

### An end-to-end cloud data engineering project using AWS S3, Snowflake, Snowpark, and Streamlit

---

## Executive Summary

This project demonstrates the design and implementation of a reproducible cloud data engineering pipeline for retail sales analytics. Raw transactional sales data is securely ingested from Amazon S3 into Snowflake using a storage integration and external stage, transformed into an analytics-ready data model with Snowpark for Python, and presented through an interactive Streamlit dashboard.

Beyond the technical implementation, the project emphasizes data quality, traceability, and sound engineering judgment. Rather than introducing unsupported assumptions, analytical results are limited to metrics that can be verified directly from the available data. Validation is performed throughout the pipeline to promote confidence in both the transformed data and the resulting business insights.

---

## Quick Links

- **GitHub Repository:** https://github.com/peteralachance/retail-sales-analytics-dashboard
- **Technical Documentation:** `/documentation`
- **Source Dataset:** `/data/sales.csv`

---

## Why This Project Matters

Many data engineering portfolio projects demonstrate individual technologies in isolation. This project instead demonstrates the complete lifecycle of a cloud-based analytical solution—from secure data ingestion through transformation, validation, and visualization.

The project illustrates several engineering practices commonly expected in production environments:

- Secure cloud data ingestion using Amazon S3 and Snowflake Storage Integration.
- Reproducible, rerunnable infrastructure and transformation pipelines.
- Separation of raw, enriched, and presentation-ready data layers.
- Validation of source data and transformed outputs.
- Interactive business intelligence reporting through Streamlit.
- Documentation of engineering assumptions and data limitations.

The objective is not simply to build a dashboard, but to demonstrate the engineering decisions required to build analytical systems that are reliable, maintainable, and trustworthy.

---

## Architecture Overview

```text
                    Retail Sales Analytics Pipeline

                        sales.csv
                            │
                            ▼
                       Amazon S3
                            │
                            ▼
              Snowflake Storage Integration
                            │
                            ▼
                     External Stage
                            │
                            ▼
                       RAW_SALES
                            │
                            ▼
                Snowpark Transformations
                            │
                            ▼
                    SALES_ENRICHED
                            │
             ┌──────────────┼──────────────┐
             ▼              ▼              ▼
      PRODUCT_SUMMARY  REGIONAL_SUMMARY  MONTHLY_SUMMARY
             └──────────────┼──────────────┘
                            ▼
                 Streamlit Analytics Dashboard
```

---

<p align="center">
  <img src="images/dashboard-overview.png" alt="Retail Sales Analytics Dashboard" width=900>
</p>

<p align="center">
<em>Figure 1. Retail Sales Analytics Dashboard presenting executive KPIs, synchronized filtering, interactive visualizations, and summary tables built on a Snowflake analytics pipeline.</em>
</p>

---

## Engineering Principles Demonstrated

This project emphasizes engineering practices that extend beyond writing functional code.

- Design reproducible cloud data pipelines.
- Preserve raw data as the immutable source of truth.
- Validate data before and after transformation.
- Separate ingestion, transformation, and presentation layers.
- Document data limitations and assumptions rather than introducing unsupported business metrics.
- Build maintainable, well-documented analytical systems.

These principles guided both the implementation and the documentation of the project, ensuring that the analytical results remain transparent, reproducible, and trustworthy.

---

## Technology Stack

| Layer | Technologies |
|-------|--------------|
| Cloud Storage | Amazon S3 |
| Cloud Data Warehouse | Snowflake |
| Data Engineering | Snowpark for Python |
| Programming Languages | Python, SQL |
| Dashboard Framework | Streamlit |
| Data Manipulation | Pandas |
| Visualization | Altair, Streamlit |
| Version Control | Git, GitHub |

---

## Repository Structure

```text
Retail Sales Analytics Dashboard/
│
├── data/
│   └── sales.csv
│
├── images/
│
├── documentation/
│
├── snowpark/
│   └── retail_sales_transformations.py
│
├── sql/
│   └── 01_environment_setup.sql
│
├── streamlit/
│   └── streamlit_app.py
│
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```

Each major component has a single, well-defined responsibility.

- **sql/** contains the infrastructure setup and raw data ingestion script.
- **snowpark/** contains the data transformation pipeline.
- **streamlit/** contains the presentation layer.
- **data/** contains the source dataset used by the project.
- **documentation/** stores supplemental project documentation.
- **images/** stores screenshots and diagrams used in this repository.

This organization separates infrastructure, transformation logic, presentation, and documentation into maintainable components.

---

## Data Pipeline

The project follows a layered cloud data engineering architecture.

### 1. Data Ingestion

Retail sales data is stored in Amazon S3 and accessed securely through a Snowflake Storage Integration. An External Stage provides controlled access to the source CSV without embedding credentials in application code.

### 2. Raw Data Layer

The **RAW_SALES** table preserves the source data exactly as received. This immutable layer provides traceability and allows downstream transformations to be reproduced consistently.

### 3. Transformation Layer

A Snowpark for Python pipeline creates an enriched analytical dataset by:

- Creating monthly reporting periods
- Validating calculated sales values
- Detecting calculation discrepancies
- Producing reusable summary tables
- Writing analytics-ready tables back into Snowflake

The transformation pipeline is modular, documented, and rerunnable.

### 4. Analytics Layer

Four analytical tables support dashboard reporting.

| Table | Purpose |
|--------|----------|
| RAW_SALES | Original source records |
| SALES_ENRICHED | Analytical working table |
| PRODUCT_SUMMARY | Product-level performance metrics |
| REGIONAL_SUMMARY | Regional performance metrics |
| MONTHLY_SUMMARY | Monthly sales trends |

### 5. Presentation Layer

The Streamlit dashboard queries only the analytical summary tables rather than the raw dataset, improving responsiveness while separating presentation logic from transformation logic.

---

## Engineering Decisions

Several implementation decisions intentionally prioritize engineering quality over unnecessary complexity.

### Preserve Raw Data

The original dataset remains unchanged throughout the project. All derived values are created in downstream tables rather than modifying source records.

### Validate Before Transforming

Source data is validated before transformation, and analytical outputs are validated after transformation. This approach increases confidence that downstream analyses accurately reflect the original data.

### Separate Responsibilities

Infrastructure setup, transformation logic, and dashboard presentation are maintained as separate components. This separation improves readability, maintainability, and testing.

### Reproducible Infrastructure

The SQL setup script uses non-destructive object creation wherever practical, allowing the project environment to be recreated safely without unintentionally replacing existing database objects.

### Cloud-Native Design

Data remains inside Snowflake throughout the transformation process. Snowpark performs processing close to the data, minimizing unnecessary data movement.

---

## Data Limitations and Assumptions

This project intentionally reports only metrics that are directly supported by the available data.

For example, although average order value is commonly included in retail dashboards, the dataset contains no Order ID or transaction identifier. Because multiple rows could represent items from the same customer transaction, calculating average order value would require unsupported assumptions.

Rather than presenting potentially misleading metrics, the dashboard limits reporting to measurements that can be verified directly from the source data.

This design reflects an engineering philosophy that values transparency and analytical integrity over producing additional but potentially inaccurate metrics.

---

## Validation and Quality Assurance

Validation is performed throughout the pipeline.

### Source Validation

- Record count verification
- Revenue total verification
- Required field validation
- Invalid value detection

### Transformation Validation

- Sales calculation verification
- Analytical table creation checks
- Summary table validation
- Pipeline completion confirmation

### Dashboard Validation

Dashboard visualizations were tested under multiple filtering scenarios to confirm that KPIs, charts, and summary tables remain synchronized across all supported filters.

The objective of these validation steps is to increase confidence in both the transformed data and the resulting analytical insights.

---

## Running the Project

### Prerequisites

To reproduce this project, you will need:

- A Snowflake account
- An AWS account
- An Amazon S3 bucket
- An AWS IAM role configured for Snowflake Storage Integration
- Python 3.11 or later
- The Python packages listed in `requirements.txt`

### Setup

1. Clone this GitHub repository.

```bash
git clone https://github.com/peteralachance/retail-sales-analytics-dashboard.git
cd retail-sales-analytics-dashboard
```

2. Install the required Python packages.

```bash
pip install -r requirements.txt
```

3. Upload `sales.csv` to your own Amazon S3 bucket.

4. Configure the AWS IAM role and Snowflake Storage Integration using your own AWS account.

5. Execute:

```text
sql/01_environment_setup.sql
```

This script creates the Snowflake environment, configures the external stage, creates the RAW_SALES table, and loads the source dataset from Amazon S3.

6. Execute:

```text
snowpark/retail_sales_transformations.py
```

This pipeline creates the following analytics tables:

- SALES_ENRICHED
- PRODUCT_SUMMARY
- REGIONAL_SUMMARY
- MONTHLY_SUMMARY

7. Launch the Streamlit dashboard.

There are two supported deployment options.

#### Option A — Streamlit in Snowflake (Recommended)

1. Open your Snowflake account.
2. Navigate to **Projects → Streamlit**.
3. Create a new Streamlit application (or open the existing one).
4. Copy the contents of:

```text
streamlit/streamlit_app.py
```

into the Streamlit editor.

5. Save the application and click **Run**.

The dashboard will query the analytical summary tables directly from Snowflake.

#### Option B — Local Streamlit Development

If you prefer to run the dashboard locally, update the connection settings as needed and execute:

```bash
streamlit run streamlit/streamlit_app.py
```
This option is useful during development and testing.

---

## Dashboard Features

The Streamlit dashboard provides interactive exploration of retail sales performance through synchronized filtering and visualization.

### Executive KPIs

- Total Sales
- Units Sold
- Average Unit Price
- Number of Products
- Number of Regions

### Interactive Visualizations

- Product sales comparison
- Regional sales comparison
- Monthly sales trend
- Units sold versus revenue analysis

### Analytical Features

- Interactive sidebar filters
- Dynamic KPI recalculation
- Downloadable summary tables
- Engineering Notes documenting analytical assumptions

The dashboard was designed to separate presentation logic from transformation logic while maintaining responsive performance through the use of analytical summary tables.

--

<p align="center">
  <img src="images/executive-summary.png" alt="Executive Summary" width=900>
</p>

<p align="center">
<em>Figure 2. Executive summary section showing synchronized KPI cards and dynamically generated business insights that update based on dashboard filters.</em>
</p>

--

<p align="center">
  <img src="images/product-performance.png" alt="Product Performance" width=900>
</p>

<p align="center">
<em>Figure 3. Product-level sales analysis combining comparative revenue visualization with summary statistics generated from Snowpark transformation tables.</em>
</p>

--

<p align="center">
  <img src="images/regional-performance.png" alt="Regional Performance" width=900>
</p>

<p align="center">
<em>Figure 4. Regional sales comparison displaying aggregated revenue, units sold, and sales records for each geographic region.</em>
</p>

--

<p align="center">
  <img src="images/monthly-sales-trend.png" alt="Monthly Sales Trend" width=900>
</p>

<p align="center">
<em>Figure 5. Monthly revenue trend with an engineering note documenting that April represents a partial reporting period and is intentionally not normalized or extrapolated.</em>
</p>

---

## Results

This project successfully demonstrates an end-to-end cloud analytics workflow spanning secure data ingestion, cloud data warehousing, transformation, validation, and interactive business intelligence reporting.

Key outcomes include:

- Secure ingestion of retail sales data from Amazon S3 into Snowflake.
- Modular Snowpark transformation pipeline producing reusable analytical tables.
- Interactive Streamlit dashboard with synchronized filtering and visualization.
- Reproducible project infrastructure through version-controlled SQL and Python scripts.
- Comprehensive validation throughout the ingestion and transformation pipeline.
- Professional documentation supporting reproducibility and maintainability.

The completed solution reflects engineering practices intended to emphasize reliability, transparency, and analytical integrity rather than simply producing visualizations.

---

## Future Enhancements

Several enhancements could further extend this project.

- Incremental data loading from Amazon S3
- Automated Snowflake Tasks for scheduled transformations
- Snowflake Streams for change data capture
- Enhanced data quality monitoring
- Additional business dimensions and fact tables
- Expanded executive dashboard reporting
- Deployment using Snowflake Native Apps or Streamlit Community Cloud

These enhancements were intentionally deferred to keep the project focused on demonstrating core cloud data engineering principles while maintaining a clear and understandable architecture.

---

## Lessons Learned

Developing this project reinforced several important principles of cloud data engineering.

- Secure infrastructure should be designed before analytical development begins.
- Validation should occur throughout the pipeline rather than only at the end.
- Reproducible infrastructure simplifies both development and maintenance.
- Clear separation between ingestion, transformation, and presentation improves maintainability.
- Sound engineering judgment includes recognizing when available data does **not** support a desired business metric.

Perhaps the most important lesson is that trustworthy analytics depend as much on disciplined engineering decisions as on technical implementation.

---

## About the Author

**Peter Lachance, Changineer**

Engineer • Process Improvement Expert • Executive Leadership Consultant • Data Engineering Professional

This project demonstrates practical experience with AWS, Snowflake, Snowpark, Streamlit, Python, SQL, and cloud-based analytical pipeline design. It reflects a commitment to building analytical systems that emphasize reproducibility, transparency, validation, and maintainability.

### Connect

- **GitHub:** https://github.com/peteralachance
- **LinkedIn:** https://www.linkedin.com/in/peteralachance/
- **Email:** peteralachance@gmail.com

---

## Portfolio Skills Demonstrated

- Cloud data engineering
- AWS S3 integration
- Snowflake administration
- Snowpark for Python
- SQL data engineering
- Streamlit application development
- Cloud ETL pipeline design
- Data validation and quality assurance
- Git version control
- Technical documentation
- Engineering decision-making
- Reproducible analytics workflows

---

## Acknowledgments

This project was developed as part of the Data Engineer Academy curriculum and significantly expanded beyond the original assignment to incorporate production-oriented engineering practices, comprehensive validation, cloud-native architecture, and professional documentation.

I welcome feedback, collaboration, and professional networking opportunities.
