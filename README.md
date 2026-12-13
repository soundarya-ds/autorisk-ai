# 🚗 AutoRisk AI: Supplier Risk Monitoring

A supplier risk monitoring dashboard for automotive manufacturing, with an AI assistant that answers questions in plain English.

## Screenshots

### Dashboard
![AutoRisk AI dashboard](Screenshots/autorisk-dashboard.png)

### AI assistant: why is a supplier High risk?
![AutoRisk AI assistant](Screenshots/autorisk-ai-assistant.png)

## What it does
- Monitors 400 suppliers and calculates an overall risk score for each
- Shows the risk distribution and the top 10 high-risk suppliers
- Lets users search suppliers and filter by risk category
- Answers questions through a Snowflake Cortex Agent and explains what drives a score

## Risk scoring

Each supplier has five component scores (0–100, higher is riskier). The overall score is their weighted sum.

| Component | Weight |
|---|---:|
| Delivery risk | 25% |
| Defect rate risk | 25% |
| Quality risk | 20% |
| Critical defect risk | 20% |
| Unresolved defect risk | 10% |

| Category | Risk score | Suppliers |
|---|---|---:|
| High | 70 and above | 90 |
| Medium | 40 to below 70 | 162 |
| Low | Below 40 | 148 |

## Example questions
- Who are the top 5 highest-risk suppliers?
- Why is Supplier 94 classified as High risk?

## How it works
1. Supplier risk data is stored in Snowflake.
2. The semantic view `SUPPLIER_RISK_SV` describes the supplier metrics and scores.
3. A Cortex Agent uses Cortex Analyst to turn questions into SQL.
4. A Streamlit app shows the dashboard and chat.

## Built with
Snowflake, Cortex Agent, Cortex Analyst, semantic views, Streamlit, Python and SQL

## Files
- `streamlit_app.py`: dashboard and chat interface
- `AUTORISK_SUPPLIER_RISK_ASSISTANT.agent.yaml`: agent configuration
- `cortex-project.yaml`, `snowflake.yml`, `pyproject.toml`: project settings
- `AutoRisk_AI_*.sql`: analysis and validation queries

## Author
**Soundarya Rajendran**, M.S. Data Science, University of Michigan–Dearborn
