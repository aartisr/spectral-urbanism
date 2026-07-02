import json
from pathlib import Path
import tempfile

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.benchmark import (
    benchmark_report_lines,
    benchmark_budget_options,
    benchmark_executive_summary,
    benchmark_manifest,
    build_benchmark_suite,
    choose_best_value_row,
    load_latest_planning_payload,
)
from core.cities import list_city_profiles
from core.report import generate_benchmark_docx, generate_benchmark_pdf, generate_zip
from core.ui import configure_premium_page, render_card, render_hero

configure_premium_page("Comparison — Heat Island Theories & Solutions", page_icon="🆚")

render_hero(
    "Traditional heat mapping vs spectral urbanism",
    "Both approaches can be useful, but they answer different questions. This page makes the contrast easy to scan so the value of the spectral approach is obvious without technical overload.",
    kicker="Side-by-side comparison",
)

st.markdown("## Pictorial comparison")
st.caption("The left side is descriptive. The right side is structural.")
left, right = st.columns(2, gap="large")

with left:
    render_card(
        "Traditional approach",
        "Focuses on surface temperature, green cover, and statistical summaries. Helpful, but it can miss the structure of cooling access and network fragility.",
    )
    for image_path, caption in [
        ("fig_traditional.png", "Surface temperature map"),
        ("fig_ndvi.png", "Vegetation / NDVI map"),
        ("fig_stats.png", "Spatial statistics / regression"),
    ]:
        if Path(image_path).exists():
            st.image(image_path, caption=caption, use_container_width=True)
        else:
            st.info(f"{caption} will appear here when the image is available.")

with right:
    render_card(
        "Spectral urbanism",
        "Focuses on bottlenecks, cooling access, and resilience. It answers where intervention has leverage, not just where the city is hot.",
    )
    for image_path, caption in [
        ("fig3.png", "Cheeger bottleneck"),
        ("fig4.png", "Resistance proxy"),
        ("fig1.png", "Spectral tradeoff curve"),
    ]:
        if Path(image_path).exists():
            st.image(image_path, caption=caption, use_container_width=True)
        else:
            st.info(f"{caption} will appear here when the image is available.")

st.markdown("<div class='premium-divider'></div>", unsafe_allow_html=True)

st.markdown("## What changes in practice")
comparison_rows = [
    ("Surface temperature map", "Shows hot and cool spots", "Misses connectivity and resilience", "Adds structural bottleneck analysis"),
    ("NDVI / green index", "Shows vegetation", "Does not show cooling effectiveness", "Quantifies cooling reach"),
    ("Spatial statistics", "Summarizes heat", "Ignores network structure", "Uses graph structure directly"),
    ("Regression models", "Explains correlation", "Weak on intervention design", "Supports what-if scenarios"),
    ("Percolation theory", "Shows fragmentation under stress", "Often detached from urban planning", "Ties fragmentation to interventions"),
]

st.table(
    {
        "Approach": [row[0] for row in comparison_rows],
        "What it shows": [row[1] for row in comparison_rows],
        "Limitation": [row[2] for row in comparison_rows],
        "Spectral advantage": [row[3] for row in comparison_rows],
    }
)

st.markdown("## Benchmark suite")
planning_payload = load_latest_planning_payload()
recommendations = planning_payload.get("recommendations") if isinstance(planning_payload, dict) else []
city_onboarding = planning_payload.get("city_onboarding", {}) if isinstance(planning_payload, dict) else {}
budget_plan = planning_payload.get("budget_plan", {}) if isinstance(planning_payload, dict) else {}

if recommendations:
    current_city = None
    if isinstance(city_onboarding, dict):
        city_card = city_onboarding.get("city", {})
        if isinstance(city_card, dict):
            current_city = city_card.get("key")

    city_profiles = [profile for profile in list_city_profiles() if profile.key != "custom"]
    budget_tiers = benchmark_budget_options(float(budget_plan.get("budget_usd") or max(25000.0, float(len(recommendations)) * 50000.0)))
    controls = st.columns([1.0, 1.0, 1.3], gap="large")
    with controls[0]:
        benchmark_lens = st.radio("Benchmark lens", ["Strategies", "Cities"], horizontal=True)
    with controls[1]:
        chosen_tier = st.select_slider(
            "Budget tier",
            options=[tier["label"] for tier in budget_tiers],
            value="Standard" if any(tier["label"] == "Standard" for tier in budget_tiers) else budget_tiers[0]["label"],
        )
    with controls[2]:
        selected_city_keys = st.multiselect(
            "Bundled cities",
            options=[profile.key for profile in city_profiles],
            default=[profile.key for profile in city_profiles],
            format_func=lambda key: next((profile.name for profile in city_profiles if profile.key == key), key),
        )

    selected_budget = next((tier["budget_usd"] for tier in budget_tiers if tier["label"] == chosen_tier), budget_tiers[1]["budget_usd"] if len(budget_tiers) > 1 else budget_tiers[0]["budget_usd"])
    benchmark = build_benchmark_suite(
        recommendations,
        city=current_city,
        budget_usd=selected_budget,
        city_keys=selected_city_keys or None,
    )
    strategy_df = pd.DataFrame(benchmark.get("strategy_rows", []))
    city_df = pd.DataFrame(benchmark.get("city_rows", []))

    bench_cols = st.columns(4, gap="large")
    with bench_cols[0]:
        render_card("Strategies compared", str(benchmark["strategy_count"]))
    with bench_cols[1]:
        render_card("Bundled cities compared", str(benchmark["city_count"]))
    with bench_cols[2]:
        best_strategy = benchmark.get("best_strategy") or {}
        render_card("Top strategy", best_strategy.get("strategy_label", "n/a"))
    with bench_cols[3]:
        best_city = benchmark.get("best_city") or {}
        render_card("Top city", best_city.get("city_name", "n/a"))

    st.caption("The benchmark reuses the latest real mitigation recommendations and compares consistent scenario families across cities and intervention styles.")

    active_df = strategy_df if benchmark_lens == "Strategies" else city_df
    active_label = "strategy_label" if benchmark_lens == "Strategies" else "city_name"
    active_title = "Strategy" if benchmark_lens == "Strategies" else "City"
    active_best = choose_best_value_row(active_df.to_dict("records"), float(benchmark.get("budget_usd") or 0.0))

    if active_best:
        lead_cols = st.columns(5, gap="large")
        with lead_cols[0]:
            render_card("Best value", str(active_best.get(active_label, "n/a")))
        with lead_cols[1]:
            render_card("Benefit / $", f"{float(active_best.get('benefit_per_dollar') or 0.0):.4f}")
        with lead_cols[2]:
            render_card("Modeled cost", f"${float(active_best.get('estimated_total_cost_usd') or 0.0):,.0f}")
        with lead_cols[3]:
            render_card("Selected actions", str(int(active_best.get('selected_action_count') or 0)))
        with lead_cols[4]:
            render_card("Budget tier", f"{chosen_tier} (${float(selected_budget):,.0f})")

    tabs = st.tabs(["Charts", "Rankings", "Report", "Method"])

    with tabs[0]:
        chart_cols = st.columns([1.1, 0.9], gap="large")
        with chart_cols[0]:
            if not active_df.empty:
                plot_df = active_df.copy().sort_values("benefit_per_dollar", ascending=True)
                fig = px.scatter(
                    plot_df,
                    x="estimated_total_cost_usd",
                    y="estimated_total_benefit",
                    size="selected_action_count",
                    color="benefit_per_dollar",
                    color_continuous_scale="Viridis",
                    hover_data=[
                        "selected_action_count",
                        "remaining_budget_usd",
                        "benefit_per_dollar",
                        "estimated_total_cost_usd",
                        "estimated_total_benefit",
                    ],
                    text=active_label,
                    title=f"{active_title} tradeoff frontier",
                    labels={
                        "estimated_total_cost_usd": "Modeled cost (USD)",
                        "estimated_total_benefit": "Total modeled benefit",
                        "selected_action_count": "Selected actions",
                        "benefit_per_dollar": "Benefit / $",
                    },
                )
                fig.update_traces(textposition="top center", marker=dict(opacity=0.84, line=dict(width=1, color="white")))
                fig.update_layout(
                    height=460,
                    margin=dict(l=20, r=20, t=60, b=20),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(255,255,255,0.38)",
                )
                st.plotly_chart(fig, use_container_width=True, theme=None)
            else:
                st.info("No benchmark data is available yet.")

        with chart_cols[1]:
            if not active_df.empty:
                top_df = active_df.copy().sort_values("benefit_per_dollar", ascending=False).head(8)
                fig = px.bar(
                    top_df,
                    x="benefit_per_dollar",
                    y=active_label,
                    orientation="h",
                    color="benefit_per_dollar",
                    color_continuous_scale="Teal",
                    hover_data=[
                        "selected_action_count",
                        "remaining_budget_usd",
                        "estimated_total_cost_usd",
                        "estimated_total_benefit",
                    ],
                    title=f"Best value under budget - {benchmark_lens.lower()}",
                    labels={"benefit_per_dollar": "Benefit / $", active_label: active_title},
                )
                fig.update_layout(
                    height=460,
                    margin=dict(l=20, r=20, t=60, b=20),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(255,255,255,0.38)",
                    coloraxis_showscale=False,
                )
                st.plotly_chart(fig, use_container_width=True, theme=None)
            else:
                st.info("No benchmark data is available yet.")

        if not strategy_df.empty and not city_df.empty:
            combined = pd.concat(
                [
                    strategy_df[["strategy_label", "benefit_per_dollar", "estimated_total_benefit", "estimated_total_cost_usd"]]
                    .rename(columns={"strategy_label": "label"})
                    .assign(kind="strategy"),
                    city_df[["city_name", "benefit_per_dollar", "estimated_total_benefit", "estimated_total_cost_usd"]]
                    .rename(columns={"city_name": "label"})
                    .assign(kind="city"),
                ],
                ignore_index=True,
            )
            norm = combined.copy()
            for col in ["benefit_per_dollar", "estimated_total_benefit", "estimated_total_cost_usd"]:
                col_min = float(norm[col].min())
                col_max = float(norm[col].max())
                if col_max > col_min:
                    norm[col] = (norm[col] - col_min) / (col_max - col_min)
                else:
                    norm[col] = 0.0
            norm["label_kind"] = norm["kind"].str.title() + ": " + norm["label"].astype(str)
            heat = norm.set_index("label_kind")[["benefit_per_dollar", "estimated_total_benefit", "estimated_total_cost_usd"]]
            fig = go.Figure(
                data=go.Heatmap(
                    z=heat.values,
                    x=["Benefit / $", "Benefit", "Cost"],
                    y=heat.index.tolist(),
                    colorscale="Tealrose",
                    zmin=0,
                    zmax=1,
                    hovertemplate="%{y}<br>%{x}: %{z:.2f}<extra></extra>",
                )
            )
            fig.update_layout(
                title="Normalized benchmark matrix",
                height=max(340, 120 + 26 * len(heat.index)),
                margin=dict(l=20, r=20, t=60, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(255,255,255,0.38)",
            )
            st.plotly_chart(fig, use_container_width=True, theme=None)

    with tabs[1]:
        left_suite, right_suite = st.columns(2, gap="large")
        with left_suite:
            st.markdown("### Strategy ranking")
            st.dataframe(
                strategy_df[
                    [
                        "strategy_label",
                        "selected_action_count",
                        "estimated_total_cost_usd",
                        "remaining_budget_usd",
                        "estimated_total_benefit",
                        "benefit_per_dollar",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )
        with right_suite:
            st.markdown("### City ranking")
            st.dataframe(
                city_df[
                    [
                        "city_name",
                        "planning_multiplier",
                        "selected_action_count",
                        "estimated_total_cost_usd",
                        "remaining_budget_usd",
                        "benefit_per_dollar",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )

    with tabs[2]:
        report_lines = benchmark_report_lines(benchmark)
        manifest = benchmark_manifest(
            benchmark,
            budget_tier_label=chosen_tier,
            selected_city_keys=selected_city_keys or None,
        )
        executive_summary = benchmark_executive_summary(benchmark, budget_tier_label=chosen_tier)
        preview_cols = st.columns(3, gap="large")
        with preview_cols[0]:
            render_card("Share preview", executive_summary)
        with preview_cols[1]:
            render_card(
                "What the package contains",
                f"PDF, DOCX, JSON, manifest, and ZIP for {len(selected_city_keys) if selected_city_keys else len(city_profiles)} cities.",
            )
        with preview_cols[2]:
            render_card(
                "Current lens",
                f"{benchmark_lens} view at the {chosen_tier.lower()} budget tier.",
            )

        report_cols = st.columns(3, gap="large")
        with report_cols[0]:
            render_card("Summary", executive_summary)
        with report_cols[1]:
            render_card("Best strategy", report_lines["strategy"][0])
        with report_cols[2]:
            render_card("Best city", report_lines["city"][0])

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            report_pdf = tmp / "spectral_benchmark_report.pdf"
            report_docx = tmp / "spectral_benchmark_report.docx"
            report_json = tmp / "spectral_benchmark_report.json"
            manifest_json = tmp / "spectral_benchmark_manifest.json"
            package_zip = tmp / "spectral_benchmark_package.zip"
            report_json.write_text(json.dumps(benchmark, default=str, indent=2), encoding="utf-8")
            manifest_json.write_text(json.dumps(manifest, default=str, indent=2), encoding="utf-8")
            generate_benchmark_pdf(
                report_pdf,
                summary_lines=report_lines["summary"],
                strategy_lines=report_lines["strategy"],
                city_lines=report_lines["city"],
                manifest_lines=[f"{key}: {value}" for key, value in manifest.items()],
                executive_summary=executive_summary,
            )
            generate_benchmark_docx(
                report_docx,
                summary_lines=report_lines["summary"],
                strategy_lines=report_lines["strategy"],
                city_lines=report_lines["city"],
                manifest_lines=[f"{key}: {value}" for key, value in manifest.items()],
                executive_summary=executive_summary,
            )

            st.download_button(
                "Download benchmark PDF",
                report_pdf.read_bytes(),
                file_name="spectral_benchmark_report.pdf",
            )
            st.download_button(
                "Download benchmark DOCX",
                report_docx.read_bytes(),
                file_name="spectral_benchmark_report.docx",
            )
            st.download_button(
                "Download benchmark JSON",
                report_json.read_bytes(),
                file_name="spectral_benchmark_report.json",
            )
            st.download_button(
                "Download benchmark manifest",
                manifest_json.read_bytes(),
                file_name="spectral_benchmark_manifest.json",
            )
            generate_zip(package_zip, [report_pdf, report_docx, report_json, manifest_json])
            st.download_button(
                "Download benchmark package ZIP",
                package_zip.read_bytes(),
                file_name="spectral_benchmark_package.zip",
            )

    with tabs[3]:
        method_cols = st.columns(3, gap="large")
        with method_cols[0]:
            render_card(
                "Tradeoff frontier",
                "The scatter chart shows whether a strategy buys more modeled benefit for the same budget.",
            )
        with method_cols[1]:
            render_card(
                "Normalized matrix",
                "The heatmap compresses cost, benefit, and efficiency into one comparison surface.",
            )
        with method_cols[2]:
            render_card(
                "City efficiency",
                "The city lens compares how the same recommendation set behaves under different planning multipliers.",
            )

    if benchmark.get("best_strategy"):
        st.success(
            f"Best strategy in this benchmark: {benchmark['best_strategy']['strategy_label']} "
            f"with {benchmark['best_strategy']['selected_action_count']} selected actions."
        )
    if benchmark.get("best_city"):
        st.info(
            f"Best city profile in this benchmark: {benchmark['best_city']['city_name']} "
            f"(multiplier {benchmark['best_city']['planning_multiplier']:.2f})."
        )
else:
    st.info(
        "Run the Model page once to generate a planning payload. Then this benchmark suite will compare the latest recommendations across city profiles and mitigation strategies."
    )

st.markdown("## Bottom line")
bot_cols = st.columns(2, gap="large")
with bot_cols[0]:
    render_card(
        "Traditional maps are descriptive",
        "They tell you where the heat is, but not where the cooling network is most vulnerable.",
    )
with bot_cols[1]:
    render_card(
        "Spectral urbanism is prescriptive",
        "It identifies leverage points, helps prioritize investment, and supports evidence-based mitigation planning.",
    )

st.info("If the reference images are missing, add them and the page will automatically render the comparison gallery.")
