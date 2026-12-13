# 🚗 AutoRisk AI

A supplier risk monitoring dashboard for automotive manufacturing, with an AI assistant that answers questions in plain English.

## What it does
- Scores 400 suppliers and groups them into High (90), Medium (162) and Low (148) risk
- Shows the risk distribution and the top 10 high-risk suppliers
- Lets users search suppliers and filter by risk category
- Answers questions through a Snowflake Cortex Agent

## Risk categories
| Category | Risk score |
|---|---|
| High | 70–100 |
| Medium | 40–69.99 |
| Low | Below 40 |

The score considers delivery performance, quality, defect rate, critical defects and unresolved defects.

## Built with
Snowflake, Cortex Agent, semantic views, Streamlit, Python and SQL

## Files
- `streamlit_app.py`: dashboard and chat interface
- `AUTORISK_SUPPLIER_RISK_ASSISTANT.agent.yaml`: agent configuration
- `*.sql`: analysis and validation queries
