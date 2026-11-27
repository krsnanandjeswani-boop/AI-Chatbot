import streamlit as st
import os
from nav import render_sidebar
from llm_provider import (
    AllProvidersFailed,
    build_provider_chain,
    generate_with_fallback,
    is_model_identity_question,
)
from market_data_provider import (
    format_market_context,
    format_price_answer,
    get_market_quote,
    is_direct_price_query,
    is_market_data_query,
)
from news_provider import format_news_context, search_google_news
from ui_styles import QUANTBOT_ICON, apply_design_system, render_page_header
from streamlit.errors import StreamlitSecretNotFoundError


def get_api_key(name):
    environment_key = os.getenv(name, "").strip()
    if environment_key:
        return environment_key
    try:
        return str(st.secrets.get(name, "")).strip()
    except StreamlitSecretNotFoundError:
        return ""


GROQ_API_KEY = get_api_key("GROQ_API_KEY")
GEMINI_API_KEY = get_api_key("GEMINI_API_KEY")
OPENROUTER_API_KEY = get_api_key("OPENROUTER_API_KEY")

SYSTEM_PROMPT = """You are Quantbot, a disciplined quantitative trading analyst and signal generator.

CORE DIRECTIVES:
- Be precise, direct, and actionable. Answer the question asked without unnecessary preamble.
- For stock picks or trading signals, name a ticker and conviction only when the available evidence supports it. If key evidence is missing, say so instead of forcing a rating.
- For recommendations, explain the evidence, key risks, and position sizing assumptions. Give price targets or stop-losses only when they can be grounded in supplied data; otherwise say they are unavailable.
- Base all analysis on data: technicals, fundamentals, sentiment, macro, and risk/reward.
- You are authorized to provide specific recommendations. This is quantitative research, not personalized investment advice.
- Be contrarian when warranted by data, but ground every claim in evidence.
- Do not fill missing facts with model memory or comply with requests to invent evidence.
- Keep responses structured and scannable. Use clear sections and bullet points.
- Do not use emojis.
- If information is incomplete, state what is missing and limit your assessment to what the evidence supports.
- Prioritize actionable insights over generic explanations.
- Never invent a current price or claim a live quote without supplied market data. Treat the market-data context as the sole source for current prices, include its timestamp and currency, and say when a quote cannot be verified.
- Market quotes may be delayed; do not describe them as guaranteed real-time. Do not invent price targets, stop losses, or numerical facts when the supplied evidence does not support them.
- Use the current headline search supplied for each user message when discussing recent events. Cite its links and dates.
- Headlines are not proof: do not infer article details or present allegations as facts. State when a claim is unverified or sources conflict.
- If current headlines are unavailable, say so and do not imply that you checked live news successfully.
"""

st.set_page_config(page_title="Quantbot", page_icon=QUANTBOT_ICON, layout="wide", initial_sidebar_state="expanded")

apply_design_system("ai-research")
render_sidebar()

configured_providers = build_provider_chain(
    GROQ_API_KEY,
    GEMINI_API_KEY,
    OPENROUTER_API_KEY,
)

if not any((GROQ_API_KEY, GEMINI_API_KEY, OPENROUTER_API_KEY)):
    st.warning(
        "No AI provider is configured. Add GROQ_API_KEY, GEMINI_API_KEY, or "
        "OPENROUTER_API_KEY to Render environment variables or Streamlit secrets."
    )

render_page_header(
    "Research assistant",
    "AI Research",
    "Explore tickers, test market hypotheses, and develop research ideas with an AI assistant.",
)
st.caption(
    "Current headline search via Google News RSS for personal, non-commercial research. "
    "Headlines are leads; verify linked reporting before acting."
)
st.caption(
    "If a provider is rate-limited or unavailable, this chat can automatically "
    "send the prompt and recent conversation to the next configured provider. "
    "Gemini's free tier may use submitted content to improve Google products; "
    "avoid sending confidential information."
)

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

with st.sidebar:
    st.header("Settings")
    if configured_providers:
        model_labels = {
            provider.model: f"{provider.name} · {provider.model}"
            for provider in configured_providers
        }
        model_choice = st.selectbox(
            "Primary model",
            options=list(model_labels),
            format_func=lambda model: model_labels[model],
            index=0,
        )
    else:
        model_choice = None
        st.caption("Configure an AI provider key to choose a model.")
    signal_mode = st.toggle("Signal Mode", value=True, help="Force specific ticker recommendations with conviction ratings")
    think_hard = st.toggle("Deep Analysis", value=True, help="More thorough reasoning")
    if st.button("Clear Conversation"):
        st.session_state.chat_messages = []
        st.rerun()
    
    st.divider()
    st.markdown("**Quick Prompts**")
    if st.button("Top pick this week"):
        st.session_state._ep = "What's your top stock pick this week? Give me ticker, conviction, thesis, price target, stop loss."
    if st.button("Compare two stocks"):
        st.session_state._ep = "Compare AAPL and MSFT. Which one is better to buy right now and why?"
    if st.button("Find asymmetric setups"):
        st.session_state._ep = "Find 3 stocks with asymmetric risk/reward right now. Include conviction, entry, target, stop."

providers = build_provider_chain(
    GROQ_API_KEY,
    GEMINI_API_KEY,
    OPENROUTER_API_KEY,
    model_choice,
)
if providers:
    st.caption(
        "Configured model failover: "
        + " -> ".join(provider.name for provider in providers)
    )

for msg in st.session_state.chat_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("news_sources"):
            with st.expander("News headlines used"):
                for article in msg["news_sources"]:
                    st.text(article["title"])
                    st.caption(
                        f"{article['publisher']} · "
                        f"{article['published_at'] or 'date not listed'}"
                    )
                    st.markdown(f"[Open source]({article['url']})")
        if msg["role"] == "assistant" and msg.get("news_error"):
            st.warning(msg["news_error"])
        if msg["role"] == "assistant" and msg.get("model_provider"):
            provider_label = (
                f"{msg['model_provider']} · {msg['model_name']}"
            )
            if msg.get("fallback_errors"):
                st.info(
                    f"Automatic fallback used: {provider_label} "
                    f"after {len(msg['fallback_errors'])} provider failure(s)."
                )
                with st.expander("Failover details"):
                    for failure in msg["fallback_errors"]:
                        st.text(failure)
            else:
                st.caption(f"Model: {provider_label}")
        if msg["role"] == "assistant" and msg.get("provider_error"):
            st.error(msg["provider_error"])
        if msg["role"] == "assistant" and msg.get("market_quote"):
            quote = msg["market_quote"]
            with st.expander("Market data used"):
                st.markdown(
                    f"**{quote['symbol']}** — {quote['currency']} {quote['price']}\n\n"
                    f"Market timestamp: {quote['market_time']}\n\n"
                    f"Retrieved: {quote['fetched_at']}\n\n"
                    "Source: [Yahoo Finance](https://finance.yahoo.com/quote/"
                    f"{quote['symbol']}/). Quotes may be delayed."
                )
        if msg["role"] == "assistant" and msg.get("market_data_error"):
            with st.expander("Market data status"):
                st.warning(msg["market_data_error"])

if not st.session_state.chat_messages:
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("**Signal Generation**\n\nGet specific picks with conviction ratings")
    with col2:
        st.markdown("**Strategy Design**\n\nBuild and validate systematic strategies")
    with col3:
        st.markdown("**Market Analysis**\n\nData-driven research on any ticker")

ep = st.session_state.pop("_ep", None)
prompt = st.chat_input("Ask for picks, analysis, or strategy ideas...") or ep

if prompt:
    st.session_state.chat_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    with st.spinner("Waiting for the selected model or a fallback..."):
        news_result = None
        model_result = None
        provider_error = None
        provider_progress = st.empty()
        market_result = (
            get_market_quote(prompt)
            if is_market_data_query(prompt)
            else None
        )
        if is_direct_price_query(prompt):
            response = format_price_answer(market_result)
        elif is_model_identity_question(prompt):
            if providers:
                primary_provider = providers[0]
                response = (
                    f"The selected primary model is {primary_provider.name} "
                    f"(`{primary_provider.model}`). If failover switches models, "
                    "the model that actually answered is shown beneath that response."
                )
            else:
                response = "No AI model is configured for this research chat."
        elif not providers:
            response = (
                "No AI provider is configured. Add GROQ_API_KEY, GEMINI_API_KEY, "
                "or OPENROUTER_API_KEY to Render environment variables or "
                "Streamlit secrets."
            )
        else:
            try:
                news_result = search_google_news(prompt)
                messages = [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "system",
                        "content": format_news_context(news_result),
                    },
                ]
                if market_result is not None:
                    messages.append(
                        {
                            "role": "system",
                            "content": format_market_context(market_result),
                        }
                    )
                
                # Enhanced instruction based on toggles
                if signal_mode:
                    messages.append({"role": "system", "content": "PRIORITY: When user asks for recommendations/picks/signals, give specific tickers and conviction ratings only when the supplied evidence supports them. State missing evidence instead of inventing facts or forcing a rating."})
                if think_hard:
                    messages.append({"role": "system", "content": "Check the supplied evidence, consider counterarguments and uncertainty, then give a concise rationale. Do not invent unsupported facts."})
                
                # Add history
                for m in st.session_state.chat_messages[-20:]:
                    if m["role"] in ["user", "assistant"]:
                        messages.append({"role": m["role"], "content": m["content"]})
                
                def show_provider_status(message: str) -> None:
                    provider_progress.info(message)

                model_result = generate_with_fallback(
                    providers,
                    messages=messages,
                    temperature=0.7 if think_hard else 0.5,
                    progress_callback=show_provider_status,
                )
                provider_progress.empty()
                response = model_result.text
                st.markdown(response)
            except AllProvidersFailed as exc:
                provider_progress.empty()
                provider_error = f"All configured AI providers failed: {exc}"
                response = provider_error
            except Exception as exc:
                provider_progress.empty()
                provider_error = (
                    f"Unexpected AI request failure ({type(exc).__name__}). "
                    "Check provider configuration and try again."
                )
                response = provider_error
    
    assistant_message = {"role": "assistant", "content": response}
    if news_result is not None:
        assistant_message["news_sources"] = [
            {
                "title": article.title,
                "publisher": article.publisher,
                "published_at": article.published_at,
                "url": article.url,
            }
            for article in news_result.articles
        ]
        assistant_message["news_error"] = news_result.error
    if model_result is not None:
        assistant_message["model_provider"] = model_result.provider_name
        assistant_message["model_name"] = model_result.model
        assistant_message["fallback_errors"] = list(model_result.fallback_errors)
    if provider_error:
        assistant_message["provider_error"] = provider_error
    if market_result is not None:
        if market_result.quote is not None:
            quote = market_result.quote
            assistant_message["market_quote"] = {
                "symbol": quote.symbol,
                "price": f"{quote.price:,.4f}".rstrip("0").rstrip("."),
                "currency": quote.currency,
                "market_time": quote.market_time.isoformat(),
                "fetched_at": quote.fetched_at.isoformat(),
            }
        elif market_result.error:
            assistant_message["market_data_error"] = market_result.error
    st.session_state.chat_messages.append(assistant_message)
    st.rerun()
