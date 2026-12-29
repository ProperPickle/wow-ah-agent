"""Simple Streamlit frontend for the auction-house agent."""

import contextlib
import io

import pandas as pd
import streamlit as st

import chat as agent_chat
import config
import market
import model_client
import strategies


st.set_page_config(page_title="WoW AH Agent", layout="wide")
st.title("WoW: Forever Auction House Agent")
st.caption(f"Market: {config.MARKET}")


def candidate_rows(ranked: list[dict]) -> list[dict]:
    rows = []
    for deal in ranked:
        item = deal.get("item") or {}
        rows.append(
            {
                "Verdict": strategies.classify(deal),
                "Item": item.get("name"),
                "ID": item.get("id"),
                "Buy": strategies.copper_to_gold(deal.get("minBuyout")),
                "Median": strategies.copper_to_gold(deal.get("median")),
                "Median 30d": strategies.copper_to_gold(
                    deal.get("median30d")
                ),
                "Margin %": round(strategies.deal_margin(deal) * 100, 1),
                "Sales/day": round(deal.get("salesPerDay") or 0, 1),
                "Quantity": deal.get("quantity"),
                "Expected profit/day": strategies.copper_to_gold(
                    strategies.expected_daily_profit_copper(deal)
                ),
            }
        )
    return rows


def chart_frame(series: list[dict]) -> pd.DataFrame:
    rows = []
    for point in series:
        rows.append(
            {
                "time": point.get("t"),
                "median_gold": (point.get("median") or 0) / 10_000,
                "min_gold": (point.get("min") or 0) / 10_000,
                "quantity": point.get("quantity") or 0,
            }
        )
    frame = pd.DataFrame(rows)
    if not frame.empty:
        frame["time"] = pd.to_datetime(frame["time"])
    return frame

st.subheader("Ask the model")

if "agent_history" not in st.session_state:
    st.session_state["agent_history"] = []
if "display_messages" not in st.session_state:
    st.session_state["display_messages"] = []

provider_options = ["ollama", "openrouter"]
default_provider = (
    config.MODEL_PROVIDER
    if config.MODEL_PROVIDER in provider_options
    else "ollama"
)
default_models = {
    "ollama": config.OLLAMA_MODEL,
    "openrouter": config.OPENROUTER_MODEL,
}

with st.sidebar:
    st.header("Model")
    selected_provider = st.selectbox(
        "Provider",
        provider_options,
        index=provider_options.index(default_provider),
    )
    selected_model = st.text_input(
        "Model",
        value=default_models[selected_provider],
        key=f"model_name_{selected_provider}",
    ).strip()
    st.caption(
        f"Active: {selected_provider} / {selected_model}"
    )

selection = (selected_provider, selected_model)
if st.session_state.get("model_selection") != selection:
    try:
        st.session_state["model_client"] = (
            model_client.get_model_client(
                provider=selected_provider,
                model=selected_model,
            )
        )
    except ValueError as error:
        st.error(str(error))
        st.stop()
    if "model_selection" in st.session_state:
        st.session_state["agent_history"] = []
        st.session_state["display_messages"] = []
    st.session_state["model_selection"] = selection

if st.button("Clear chat"):
    st.session_state["agent_history"] = []
    st.session_state["display_messages"] = []
    st.rerun()

for message in st.session_state["display_messages"]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("tool_facts"):
            with st.expander("Tool calls and packet facts"):
                st.code(message["tool_facts"])

user_text = st.chat_input(
    "Ask about an item, e.g. Judge Dreamfoil for me"
)

if user_text:
    st.session_state["display_messages"].append(
        {"role": "user", "content": user_text}
    )
    with st.chat_message("user"):
        st.markdown(user_text)

    tool_output = io.StringIO()
    try:
        with st.spinner("Model is thinking..."):
            with contextlib.redirect_stdout(tool_output):
                answer = agent_chat.run_agent_turn(
                    st.session_state["model_client"],
                    st.session_state["agent_history"],
                    user_text,
                )
    except Exception as error:
        st.error(
            "The model request failed. "
            "For Ollama, check it is running; "
            "for OpenRouter, check the key and credits. "
            f"Details: {error}"
        )
    else:
        st.session_state["display_messages"].append(
            {
                "role": "assistant",
                "content": answer,
                "tool_facts": tool_output.getvalue().strip(),
            }
        )
        st.rerun()

if st.button("Scan market", type="primary"):
    with st.spinner("Scanning auction house..."):
        st.session_state["scan"] = market.scan_market()
        st.session_state["packets"] = {}

scan = st.session_state.get("scan")

if scan is None:
    st.info("Click Scan market to load current candidates.")
    st.stop()

ranked = scan["ranked"]
qualified = scan["qualified"]
watch = scan["watch"]
verify = scan["verify"]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Candidates scanned", len(ranked))
col2.metric("PASS", len(qualified))
col3.metric("WATCH", len(watch))
col4.metric("VERIFY", len(verify))

st.subheader("Candidates")
st.dataframe(candidate_rows(ranked), width="stretch")

labels = [
    f"{deal['item']['name']} ({deal['item']['id']}) — "
    f"{strategies.classify(deal)}"
    for deal in ranked
]

selected_index = st.selectbox(
    "Inspect item",
    range(len(ranked)),
    format_func=lambda index: labels[index],
)
selected_deal = ranked[selected_index]
selected_id = selected_deal["item"]["id"]

packets = st.session_state.setdefault("packets", {})
if selected_id not in packets:
    with st.spinner(f"Loading packet for {selected_deal['item']['name']}..."):
        packets[selected_id] = market.build_packet_for_deal(
            selected_deal,
            prices_as_of=scan["data"].get("pricesAsOf"),
        )

result = packets[selected_id]
packet = result["packet"]
snapshot = packet["snapshot"]
trend = packet["trend"]
signal = packet["signal"]

st.subheader(
    f"{packet['item']['name']} — {snapshot['rule_verdict']}"
)

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Buy",
    strategies.copper_to_gold(snapshot.get("buy_copper")),
)
col2.metric(
    "Median",
    strategies.copper_to_gold(snapshot.get("median_copper")),
)
col3.metric("Margin", f"{snapshot.get('margin', 0):.1%}")
col4.metric(
    "Sales/day",
    f"{snapshot.get('sales_per_day', 0):,.1f}",
)

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Breakeven sell",
    strategies.copper_to_gold(
        snapshot.get("breakeven_sell_copper")
    ),
)
col2.metric(
    "Max buy for 15%",
    strategies.copper_to_gold(
        snapshot.get("max_buy_copper_for_15pct_margin")
    ),
)
col3.metric(
    "Median vs 30d",
    f"{snapshot.get('median_vs_30d', 0):.1%}",
)
col4.metric("Quantity", f"{snapshot.get('quantity', 0):,}")

st.write(
    f"**Trend:** {trend.get('verdict')} | "
    f"7-day median {trend.get('median_change', 0):.1%} | "
    f"recent vs prior {trend.get('recent_vs_prior_median', 0):.1%} | "
    f"quantity {trend.get('quantity_change', 0):.1%}"
)

if signal.get("present"):
    st.write(
        f"**Signal:** {signal.get('state')} | "
        f"fires {signal.get('fires')} | "
        f"wins {signal.get('wins')} | "
        f"hit rate {signal.get('hit_rate')}"
    )
else:
    st.write("**Signal:** not present in returned signal rows")

frame = chart_frame(result["series"])

if frame.empty:
    st.warning("No price-history points returned for this item.")
else:
    st.subheader("Price history, gold")
    st.line_chart(
        frame,
        x="time",
        y=["median_gold", "min_gold"],
        width="stretch",
    )

    st.subheader("Listed quantity")
    st.bar_chart(
        frame,
        x="time",
        y="quantity",
        width="stretch",
    )

with st.expander("Raw opportunity packet"):
    st.json(packet)