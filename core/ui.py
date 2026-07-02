from __future__ import annotations

from textwrap import dedent

import streamlit as st


def configure_premium_page(page_title: str, *, page_icon: str = "🌡️") -> None:
    st.set_page_config(
        page_title=page_title,
        page_icon=page_icon,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(
        dedent(
            """
            <style>
            :root {
                --su-ink: #0f172a;
                --su-muted: #475569;
                --su-bg: #f6f7fb;
                --su-card: rgba(255, 255, 255, 0.78);
                --su-border: rgba(15, 23, 42, 0.10);
                --su-accent: linear-gradient(135deg, #0f172a 0%, #1d4ed8 50%, #14b8a6 100%);
                --su-shadow: 0 20px 60px rgba(15, 23, 42, 0.12);
            }

            .stApp {
                background:
                    radial-gradient(circle at top right, rgba(20, 184, 166, 0.10), transparent 28%),
                    radial-gradient(circle at bottom left, rgba(29, 78, 216, 0.08), transparent 26%),
                    linear-gradient(180deg, #f8fafc 0%, #eef2ff 100%);
                color: var(--su-ink);
            }

            section.main > div {
                padding-top: 1.5rem;
                padding-bottom: 2.5rem;
                max-width: 1320px;
            }

            h1, h2, h3, h4 {
                letter-spacing: -0.03em;
            }

            .premium-hero {
                background: var(--su-accent);
                color: white;
                border-radius: 28px;
                padding: 1.5rem 1.75rem;
                box-shadow: var(--su-shadow);
                position: relative;
                overflow: hidden;
                border: 1px solid rgba(255, 255, 255, 0.14);
            }

            .premium-hero::after {
                content: "";
                position: absolute;
                inset: auto -15% -35% auto;
                width: 220px;
                height: 220px;
                background: radial-gradient(circle, rgba(255,255,255,0.24), transparent 72%);
                pointer-events: none;
            }

            .premium-kicker {
                display: inline-flex;
                align-items: center;
                gap: 0.4rem;
                font-size: 0.78rem;
                letter-spacing: 0.16em;
                text-transform: uppercase;
                opacity: 0.84;
                margin-bottom: 0.75rem;
            }

            .premium-hero h1 {
                font-size: clamp(2rem, 4vw, 3.4rem);
                line-height: 1.02;
                margin: 0 0 0.5rem 0;
            }

            .premium-hero p {
                max-width: 78ch;
                margin: 0;
                color: rgba(255, 255, 255, 0.90);
                font-size: 1.03rem;
                line-height: 1.6;
            }

            .premium-card {
                background: var(--su-card);
                border: 1px solid var(--su-border);
                border-radius: 24px;
                padding: 1.15rem 1.2rem;
                box-shadow: 0 14px 40px rgba(15, 23, 42, 0.08);
                backdrop-filter: blur(10px);
            }

            .premium-card h3 {
                margin: 0 0 0.4rem 0;
                font-size: 1.05rem;
            }

            .premium-card p {
                margin: 0;
                color: var(--su-muted);
            }

            div[data-testid="stAlert"] {
                border-radius: 18px;
                border: 1px solid rgba(15, 23, 42, 0.08);
                box-shadow: 0 10px 30px rgba(15, 23, 42, 0.05);
            }

            div[data-testid="stMetric"] {
                background: rgba(255,255,255,0.74);
                border-radius: 20px;
                padding: 0.9rem 1rem;
                border: 1px solid rgba(15, 23, 42, 0.08);
                box-shadow: 0 10px 30px rgba(15, 23, 42, 0.06);
            }

            div[data-testid="stButton"] > button {
                border-radius: 999px;
                border: 1px solid rgba(15, 23, 42, 0.08);
                padding: 0.65rem 1rem;
                font-weight: 600;
                box-shadow: 0 12px 24px rgba(15, 23, 42, 0.10);
                transition: transform 140ms ease, box-shadow 140ms ease;
            }

            div[data-testid="stButton"] > button:hover {
                transform: translateY(-1px);
                box-shadow: 0 16px 28px rgba(15, 23, 42, 0.14);
            }

            .premium-divider {
                height: 1px;
                background: linear-gradient(90deg, transparent, rgba(15, 23, 42, 0.18), transparent);
                margin: 1.25rem 0;
            }

            [data-testid="stSidebar"] {
                background: linear-gradient(180deg, rgba(15,23,42,0.04), rgba(20,184,166,0.03));
            }

            </style>
            """
        ),
        unsafe_allow_html=True,
    )


def render_hero(title: str, subtitle: str, *, kicker: str = "Spectral Urbanism", accent: str | None = None) -> None:
    accent_html = accent or kicker
    st.markdown(
        dedent(
            f"""
            <div class="premium-hero">
              <div class="premium-kicker">{accent_html}</div>
              <h1>{title}</h1>
              <p>{subtitle}</p>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


def render_card(title: str, body: str) -> None:
    st.markdown(
        dedent(
            f"""
            <div class="premium-card">
              <h3>{title}</h3>
              <p>{body}</p>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )
