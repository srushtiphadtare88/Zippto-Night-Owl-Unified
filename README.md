# Zippto Night Owl

## Night Delivery Profitability Analysis

An end-to-end data analytics project investigating whether Zippto's midnight-to-4 AM grocery delivery service creates profitable growth or financial losses.

## Business Problem

Zippto introduced late-night delivery across four cities and tested free delivery for a randomly assigned group of users.

This project evaluates night-time unit economics, customer behaviour, city-level profitability and the impact of the free-delivery experiment.

## Key Findings

- **29,343** delivered night orders after launch.
- Night orders represented **16.89%** of post-launch delivered orders.
- Night average order value was **₹475.08**, compared with **₹575.30** during the day.
- Night final contribution margin was **−₹24.36 per order**, compared with **₹94.88** during the day.
- Night repeat-buyer rate was **85.72%**.
- Free delivery increased night-order frequency by **14.85%**, but reduced variable contribution margin per assigned user.

**Business recommendation:** Avoid blanket free-delivery subsidies. Focus on targeted experiments and city-specific improvements that demonstrate profitable incremental growth.

## Technology Stack

- Python
- Pandas
- DuckDB
- SQL
- SQLGlot
- Streamlit
- Plotly
- SciPy
- Gemini API

## Project Features

1. Data cleaning and validation.
2. Night-time and daytime unit economics analysis.
3. City-level profitability comparison.
4. Free-delivery experiment analysis.
5. Answers to all 12 official business questions.
6. Interactive Streamlit dashboard.
7. Natural-language data assistant.
8. PDF analytical report.
9. SQL-based result validation.

## Repository Structure

- `app.py` — Main Streamlit dashboard application.
- `dashboard/charts.py` — Dashboard visualizations.
- `dashboard/chatbot.py` — Gemini-powered data assistant.
- `data/zippto_clean.duckdb` — Main cleaned analytical database.
- `src/` — Data cleaning, analysis, experiment and validation scripts.
- `sql/` — SQL queries used for report validation.
- `reports/final_report.pdf` — Final analytical report.
- `requirements.txt` — Python dependencies.

## Database

The project uses one cleaned DuckDB database as its source of truth.

Both the dashboard and chatbot access the same database. This ensures consistent analytical results.

The database contains the cleaned order data, customer information, store and rider information, cost data and experiment assignments.

## Running the Project Locally

Install the dependencies:

```bash
pip install -r requirements.txt
```

Configure the Gemini API key in `.streamlit/secrets.toml`:

```toml
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
```

Run the application:

```bash
streamlit run app.py
```

Never commit API keys or secrets to GitHub.

## Deployment

The application is designed for deployment using Streamlit Community Cloud.

Configure `GEMINI_API_KEY` separately in the Streamlit Cloud application secrets.

## Project Status

The analytical report and SQL validation have been completed. The unified dashboard and chatbot are being prepared for public deployment.