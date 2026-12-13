
import streamlit as st
import pandas as pd
import altair as alt
import json
import os
import requests


# ============================================================
# AUTO RISK AI DASHBOARD
# ============================================================

st.set_page_config(
    page_title="AutoRisk AI",
    page_icon="🚗",
    layout="wide"
)

st.title("🚗 AutoRisk AI")
st.subheader("Supplier Risk Monitoring Dashboard")


# ============================================================
# CONNECT TO SNOWFLAKE
# ============================================================

conn = st.connection("snowflake")
session = conn.session()


@st.cache_data(ttl=600)
def load_data():
    query = """
        SELECT *
        FROM AUTO_MFG_DW.PUBLIC.SUPPLIER_RISK_SCORES
    """
    return session.sql(query).to_pandas()


df = load_data()


# ============================================================
# DASHBOARD KPIs
# ============================================================

total_suppliers = len(df)
high_risk = (df["RISK_CATEGORY"] == "High").sum()
medium_risk = (df["RISK_CATEGORY"] == "Medium").sum()
low_risk = (df["RISK_CATEGORY"] == "Low").sum()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Suppliers", total_suppliers)
col2.metric("High Risk", high_risk)
col3.metric("Medium Risk", medium_risk)
col4.metric("Low Risk", low_risk)

st.divider()


# ============================================================
# SUPPLIER RISK DISTRIBUTION
# ============================================================

st.subheader("Supplier Risk Distribution")

risk_counts = (
    df["RISK_CATEGORY"]
    .value_counts()
    .reindex(["High", "Medium", "Low"], fill_value=0)
)

risk_chart_df = pd.DataFrame({
    "Risk Category": risk_counts.index,
    "Number of Suppliers": risk_counts.values
})

risk_chart = alt.Chart(risk_chart_df).mark_bar().encode(
    x=alt.X(
        "Number of Suppliers:Q",
        title="Number of Suppliers"
    ),
    y=alt.Y(
        "Risk Category:N",
        sort=["High", "Medium", "Low"],
        title="Risk Category"
    ),
    color=alt.Color(
        "Risk Category:N",
        scale=alt.Scale(
            domain=["High", "Medium", "Low"],
            range=["#DC5555", "#E6B800", "#2E9D62"]
        ),
        legend=None
    ),
    tooltip=[
        "Risk Category",
        "Number of Suppliers"
    ]
).properties(height=220)

st.altair_chart(
    risk_chart,
    use_container_width=True
)


# ============================================================
# TOP 10 HIGH-RISK SUPPLIERS
# ============================================================

st.subheader("Top 10 High-Risk Suppliers")

top_suppliers = df.sort_values(
    by="RISK_SCORE",
    ascending=False
).head(10)

st.dataframe(
    top_suppliers,
    use_container_width=True
)


# ============================================================
# SUPPLIER SEARCH
# ============================================================

st.divider()
st.subheader("🔎 Search Supplier")

supplier_names = sorted(
    df["SUPPLIER_NAME"].dropna().unique()
)

selected_supplier = st.selectbox(
    "Select a supplier",
    ["Choose a supplier"] + supplier_names
)

if selected_supplier != "Choose a supplier":

    supplier_data = df[
        df["SUPPLIER_NAME"] == selected_supplier
    ]

    supplier = supplier_data.iloc[0]

    st.write("### Supplier Risk Summary")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Risk Score",
        f"{supplier['RISK_SCORE']:.2f}"
    )

    col2.metric(
        "Risk Category",
        supplier["RISK_CATEGORY"]
    )

    col3.metric(
        "Quality Rating",
        f"{supplier['QUALITY_RATING']:.2f}"
    )

    col4.metric(
        "Delivery Performance",
        f"{supplier['CLEANED_DELIVERY_PCT']:.2f}%"
    )

    st.write("### Defect Information")

    defect_col1, defect_col2, defect_col3 = st.columns(3)

    defect_col1.metric(
        "Total Defects",
        int(supplier["TOTAL_DEFECTS"])
    )

    defect_col2.metric(
        "Critical Defects",
        int(supplier["CRITICAL_DEFECTS"])
    )

    defect_col3.metric(
        "Unresolved Defects",
        int(supplier["UNRESOLVED_DEFECTS"])
    )


# ============================================================
# COMPLETE SUPPLIER DATA
# ============================================================

st.divider()
st.subheader("Supplier Risk Details")

selected_risk = st.selectbox(
    "Filter by Risk Category",
    ["All Suppliers", "High", "Medium", "Low"]
)

if selected_risk == "All Suppliers":
    filtered_df = df
else:
    filtered_df = df[
        df["RISK_CATEGORY"] == selected_risk
    ]

st.caption(
    f"Showing {len(filtered_df)} suppliers"
)

st.dataframe(
    filtered_df.sort_values(
        "RISK_SCORE",
        ascending=False
    ),
    use_container_width=True
)


# ============================================================
# UNDERSTANDING SUPPLIER RISK SCORES
# ============================================================

st.divider()
st.subheader("📊 Understanding Supplier Risk Scores")

st.markdown("""
AutoRisk AI classifies suppliers into three risk categories
based on their overall risk score.

| Risk Category | Risk Score | Meaning |
|---|---:|---|
| 🔴 High Risk | 70–100 | Requires immediate attention |
| 🟡 Medium Risk | 40–69.99 | Requires monitoring |
| 🟢 Low Risk | Below 40 | Lower risk level |

The overall risk score considers:

- Delivery performance
- Supplier quality
- Defect rate
- Critical defects
- Unresolved defects
""")


# ============================================================
# AUTORISK AI - CORTEX AGENT CONFIGURATION
# ============================================================

AGENT_PATH = (
    "/api/v2/databases/AUTO_MFG_DW/schemas/PUBLIC/agents/"
    "AUTORISK_SUPPLIER_RISK_ASSISTANT/versions/LIVE:run"
)

TOKEN_PATH = "/snowflake/session/token"

REQUEST_TIMEOUT = (10, 300)


# ============================================================
# CHAT HEADER STYLING
# ============================================================

st.markdown(
    """
    <style>
    .autorisk-chat-header {
        background: linear-gradient(
            90deg,
            #0A1A33 0%,
            #12284D 60%,
            #1E90FF 100%
        );
        padding: 0.9rem 1.2rem;
        border-radius: 10px;
        margin-bottom: 0.8rem;
        border: 1px solid #1E90FF;
    }

    .autorisk-chat-header h3 {
        color: #FFFFFF;
        margin: 0;
    }

    .autorisk-chat-header p {
        color: #BFD7FF;
        margin: 0.2rem 0 0 0;
        font-size: 0.9rem;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# CORTEX AGENT HELPER FUNCTIONS
# ============================================================

def _agent_url():

    host = os.getenv("SNOWFLAKE_HOST")

    if not host:
        return None

    return f"https://{host}{AGENT_PATH}"


def _read_token():

    # Container session token.
    # Never display or log this token.

    with open(TOKEN_PATH, "r") as f:
        return f.read().strip()


def _build_messages(history, prompt):

    messages = [
        {
            "role": m["role"],
            "content": [
                {
                    "type": "text",
                    "text": m["content"]
                }
            ]
        }
        for m in history
        if m.get("content")
    ]

    messages.append({
        "role": "user",
        "content": [
            {
                "type": "text",
                "text": prompt
            }
        ]
    })

    return messages


def _to_text(raw):

    if isinstance(raw, bytes):
        return raw.decode(
            "utf-8",
            errors="replace"
        )

    return raw


def _fix_text_encoding(text):

    if not isinstance(text, str):
        return text

    try:
        fixed = text.encode("latin-1").decode("utf-8")

        if "\ufffd" not in fixed:
            return fixed

    except (
        UnicodeEncodeError,
        UnicodeDecodeError
    ):
        pass

    return text


# ============================================================
# SERVER-SENT EVENTS PARSER
# ============================================================

def _iter_sse(response):

    event_name = None
    data_lines = []

    for raw in response.iter_lines(
        decode_unicode=True
    ):

        if raw is None:
            continue

        line = _to_text(raw).rstrip("\r")

        if line == "":

            if data_lines:

                payload = "\n".join(data_lines)

                try:
                    data = json.loads(payload)

                except json.JSONDecodeError:
                    data = {"raw": payload}

                yield event_name or "message", data

            event_name = None
            data_lines = []

        elif line.startswith("event:"):

            event_name = line[
                len("event:"):
            ].strip()

        elif line.startswith("data:"):

            data_lines.append(
                line[len("data:"):].lstrip()
            )

    if data_lines:

        try:
            yield (
                event_name or "message",
                json.loads("\n".join(data_lines))
            )

        except json.JSONDecodeError:
            pass


# ============================================================
# TOOL RESULTS COLLECTION
# ============================================================

class _ToolResults:

    def __init__(self):

        self._by_key = {}
        self._order = []

    def _get(self, key):

        if key not in self._by_key:

            self._by_key[key] = {
                "sql": None,
                "explanation": None,
                "query_id": None,
                "rows": None,
                "columns": None,
                "truncated": None
            }

            self._order.append(key)

        return self._by_key[key]

    def add(self, payload, key_hint=None):

        if not isinstance(payload, dict):
            return

        sql = payload.get("sql")

        rs = (
            payload.get("result_set")
            if isinstance(
                payload.get("result_set"),
                dict
            )
            else None
        )

        if not sql and rs is None:
            return

        key = (
            payload.get("query_id")
            or key_hint
            or sql
        )

        if key is None:
            return

        rec = self._get(key)

        if sql:
            rec["sql"] = sql

        if payload.get("sql_explanation"):
            rec["explanation"] = payload[
                "sql_explanation"
            ]

        if payload.get("query_id"):
            rec["query_id"] = payload[
                "query_id"
            ]

        if rs is not None and rs.get("data") is not None:

            rec["rows"] = rs["data"]

            rec["columns"] = [
                c.get("name")
                for c in rs.get(
                    "resultSetMetaData", {}
                ).get("rowType", [])
            ]

        truncated = payload.get(
            "result_set_truncated"
        )

        if truncated is None and rs is not None:
            truncated = rs.get(
                "result_set_truncated"
            )

        if truncated is not None:

            rec["truncated"] = (
                bool(rec["truncated"])
                or bool(truncated)
            )

    def add_tool_result_content(
        self,
        content,
        key_hint=None
    ):

        for item in content or []:

            if (
                isinstance(item, dict)
                and isinstance(item.get("json"), dict)
            ):

                self.add(
                    item["json"],
                    key_hint
                )

    def records(self):

        return [
            self._by_key[k]
            for k in self._order
            if self._by_key[k]["sql"]
        ]


# ============================================================
# FINAL AGENT RESPONSE EXTRACTION
# ============================================================

def _final_response_text(data, tools):

    texts = []

    for item in data.get("content", []) or []:

        if not isinstance(item, dict):
            continue

        if (
            item.get("type") == "text"
            and isinstance(item.get("text"), str)
        ):

            texts.append(item["text"])

        elif item.get("type") == "tool_result":

            tr = (
                item.get("tool_result")
                if isinstance(
                    item.get("tool_result"),
                    dict
                )
                else item
            )

            tools.add_tool_result_content(
                tr.get("content"),
                tr.get("tool_use_id")
            )

    return "\n\n".join(
        t for t in texts if t.strip()
    ) or None


def _add_warning(warnings, w):

    if isinstance(w, dict):

        msg = w.get("message")

        if msg:

            code = w.get("code")

            text = (
                f"{msg} (code {code})"
                if code
                else msg
            )

            if text not in warnings:
                warnings.append(text)


# ============================================================
# ASK CORTEX AGENT
# ============================================================

def _ask_agent(
    history,
    prompt,
    text_placeholder,
    status_placeholder
):

    url = _agent_url()

    if not url:

        return {
            "error": (
                "SNOWFLAKE_HOST is not set "
                "in this runtime."
            )
        }

    try:
        token = _read_token()

    except OSError:

        return {
            "error": (
                "Session token is not available "
                "in this runtime."
            )
        }

    headers = {
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
        "Authorization": f"Bearer {token}",
        "X-Snowflake-Authorization-Token-Type": "OAUTH"
    }

    body = {
        "messages": _build_messages(
            history,
            prompt
        )
    }

    streamed = ""
    text_event = None
    final_text = None

    tools = _ToolResults()
    warnings = []
    error = None

    try:

        with requests.post(
            url,
            headers=headers,
            json=body,
            stream=True,
            timeout=REQUEST_TIMEOUT
        ) as resp:

            if resp.status_code != 200:

                try:

                    err = resp.json()

                    msg = err.get(
                        "message",
                        "Request failed."
                    )

                    rid = err.get("request_id")

                except ValueError:

                    msg = "Request failed."
                    rid = None

                return {
                    "error": (
                        f"Agent API error {resp.status_code}: {msg}"
                        + (
                            f" (request_id: {rid})"
                            if rid
                            else ""
                        )
                    )
                }

            for event, data in _iter_sse(resp):

                if not isinstance(data, dict):
                    continue

                if event in (
                    "response.status",
                    "response.tool_result.status"
                ):

                    msg = (
                        data.get("message")
                        or data.get("status")
                    )

                    if msg:
                        status_placeholder.caption(
                            f"⏳ {msg}"
                        )

                elif event == "response.text.delta":

                    piece = data.get("text")

                    if piece is None:
                        piece = data.get("delta", "")

                    if isinstance(piece, str):

                        streamed += piece

                        text_placeholder.markdown(
                            streamed + "▌"
                        )

                elif event == "response.text":

                    text_event = data.get(
                        "text",
                        text_event
                    )

                elif event == "response.tool_result.analyst.delta":

                    tools.add(
                        data.get("delta"),
                        data.get("tool_use_id")
                    )

                elif event == "response.tool_result":

                    tools.add_tool_result_content(
                        data.get("content"),
                        data.get("tool_use_id")
                    )

                elif event == "response.warning":

                    _add_warning(
                        warnings,
                        data
                    )

                elif event == "response":

                    final_text = _final_response_text(
                        data,
                        tools
                    )

                    for w in data.get(
                        "warnings",
                        []
                    ) or []:

                        _add_warning(
                            warnings,
                            w
                        )

                    status = data.get("status")

                    if status in (
                        "cancelled",
                        "timed_out"
                    ):

                        _add_warning(
                            warnings,
                            {
                                "message": (
                                    "The agent run was "
                                    f"{status.replace('_', ' ')}; "
                                    "the answer may be incomplete."
                                )
                            }
                        )

                elif event == "error":

                    msg = data.get(
                        "message",
                        "The agent returned an error."
                    )

                    rid = data.get("request_id")

                    error = (
                        msg
                        + (
                            f" (request_id: {rid})"
                            if rid
                            else ""
                        )
                    )

    except requests.exceptions.Timeout:

        return {
            "error": (
                "The agent took too long to respond. "
                "Please try again."
            )
        }

    except requests.exceptions.RequestException:

        return {
            "error": (
                "Could not reach the Cortex Agent API."
            )
        }

    finally:

        status_placeholder.empty()

    # Prefer the final response event.
    text = (
        final_text
        or text_event
        or streamed
    )

    text = _fix_text_encoding(text)

    if error and not text:
        return {"error": error}

    return {
        "text": text or "_The agent returned no text._",
        "details": tools.records(),
        "warnings": warnings,
        "error": error
    }


# ============================================================
# DISPLAY WARNINGS
# ============================================================

def _render_warnings(warnings):

    for w in warnings or []:
        st.warning(f"⚠️ {w}")


# ============================================================
# DISPLAY SQL AND RESULTS
# ============================================================

def _render_details(details):

    if not details:
        return

    with st.expander(
        "Details: generated SQL and results"
    ):

        for i, d in enumerate(details, 1):

            st.markdown(f"**Query {i}**")

            if d.get("explanation"):
                st.caption(d["explanation"])

            st.code(
                d["sql"],
                language="sql"
            )

            if d.get("rows") is not None:

                if d.get("truncated"):

                    st.warning(
                        "Partial result: the API reported "
                        "this result set as truncated, "
                        f"so only {len(d['rows'])} rows are shown"
                        + (
                            f" (query ID {d['query_id']})."
                            if d.get("query_id")
                            else "."
                        )
                    )

                st.dataframe(
                    pd.DataFrame(
                        d["rows"],
                        columns=d.get("columns") or None
                    ),
                    use_container_width=True
                )

                if d.get("truncated") is None:

                    st.caption(
                        "Completeness not reported "
                        "by the API for this result."
                    )


# ============================================================
# ASK AUTORISK AI - CHAT INTERFACE
# ============================================================

st.divider()

st.markdown(
    """
    <div class="autorisk-chat-header">
      <h3>🤖 Ask AutoRisk AI</h3>
      <p>Ask questions about supplier risk. Answers come from the AutoRisk Supplier Risk
      Assistant using the SUPPLIER_RISK_SV semantic view.</p>
    </div>
    """,
    unsafe_allow_html=True
)


# Initialize chat history
if "autorisk_chat" not in st.session_state:
    st.session_state.autorisk_chat = []


# ============================================================
# SUBMIT QUESTION CALLBACK
# ============================================================

def submit_autorisk_question():

    question = st.session_state.get(
        "autorisk_chat_input",
        ""
    ).strip()

    if question:

        st.session_state["autorisk_pending_prompt"] = question

        # Clear the input box immediately
        st.session_state["autorisk_chat_input"] = ""


# ============================================================
# DISPLAY PREVIOUS CONVERSATION
# ============================================================

for msg in st.session_state.autorisk_chat:

    with st.chat_message(msg["role"]):

        st.markdown(msg["content"])

        if msg["role"] == "assistant":

            _render_warnings(
                msg.get("warnings")
            )

            _render_details(
                msg.get("details")
            )

# ============================================================
# QUESTION INPUT - NO ENTER TO SUBMIT MESSAGE
# ============================================================

st.text_area(
    "Ask AutoRisk AI",
    placeholder="Type your question here...",
    label_visibility="collapsed",
    key="autorisk_chat_input",
    height=70
)

# ============================================================
# SEND BUTTON
# ============================================================

st.button(
    "➤ Send",
    use_container_width=True,
    on_click=submit_autorisk_question
)

# ============================================================
# PROCESS SUBMITTED QUESTION
# ============================================================a

pending_prompt = st.session_state.pop(
    "autorisk_pending_prompt",
    None
)

if pending_prompt:
    history = list(st.session_state.autorisk_chat)

    # Display and save the user's question immediately
    st.session_state.autorisk_chat.append({
        "role": "user",
        "content": pending_prompt
    })

    with st.chat_message("user"):
        st.markdown(pending_prompt)

    # Process the question and display the answer
    with st.chat_message("assistant"):
        status_ph = st.empty()
        text_ph = st.empty()

        result = _ask_agent(
            history,
            pending_prompt,
            text_ph,
            status_ph
        )

    if "text" in result:
        st.session_state.autorisk_chat.append({
            "role": "assistant",
            "content": result["text"],
            "warnings": result.get("warnings", []),
            "details": result.get("details", [])
        })
        st.rerun()
    else:
        st.error(
            result.get("error", "Something went wrong. Please try again.")
        )



# ============================================================
# CLEAR CHAT BUTTON
# ============================================================

if st.button(
    "🗑️ Clear chat",
    key="autorisk_clear_chat",
    disabled=not st.session_state.autorisk_chat,
    use_container_width=True
):

    st.session_state.autorisk_chat = []

    st.rerun()
