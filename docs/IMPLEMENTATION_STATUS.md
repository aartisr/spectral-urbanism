# Implementation Status

This is the living source of truth for what is done, what is in progress, and what remains.

Update this file whenever we complete a meaningful milestone or decide to change direction.

## Done

- City boundary-backed analysis is working.
- Cheeger bottleneck and cooling-access overlays are generated and visualized.
- The Results page explains the layers in plain language.
- Street/address lookup via OpenStreetMap is available for the active city.
- Mitigation recommendations are exported as `mitigation_recommendations.json`.
- Verified cost-source anchors are loaded into the repo.
- Verified cost sources are shown in the Results page.
- Verified cost sources are included in the exported PDF/DOCX report.
- A structured mitigation planner now ranks actions, estimates quantities, and builds a budget-aware plan from the recommendation set.
- A source-anchored intervention unit-cost catalog is now stored in `data/intervention_unit_costs.json`.
- The Results page now shows a budget plan and an exhaustive mitigation estimate alongside the recommendation list.
- The planning flow now accepts a city profile and applies a transparent city-specific cost multiplier.
- The Data and Model pages now carry the selected city profile into the analysis pipeline.
- Custom city boundary upload is now supported in the Data flow and used by the pipeline when provided.
- The Results page now prefers the active boundary upload when rendering the city outline.
- The Results page now shows the active city, boundary path, and planning multiplier at the top of the page.
- The Data and Results pages now use a shared city onboarding summary card for consistent UI.
- Street/address lookup now uses the active city instead of a hard-coded city default.
- The Data page demo toggle now refers to bundled demo rasters instead of city-specific wording.
- The Results overlay helper now uses a neutral city prompt instead of a fixed city default.
- The Results overlay helper now resolves the city deterministically without asking for manual input.
- The Data and Results page map headers and legend titles now include the active city name.
- The Data page no longer hard-codes a single city as the fallback boundary path for non-demo cities.
- The active city profile now drives the default map center and preferred overlay choice.
- The active city profile now drives the initial zoom level and a city-specific intro blurb on the Data and Results pages.
- The active city profile now drives the legend palette on the Data preview map and Results overlay legend.
- The active city profile now drives a city-specific "what to look for" hint on the Data and Results pages.
- The active city profile now places a compact map-focus callout directly beside the visualizations on the Data and Results pages.
- The active pages now share a premium visual shell with a common hero, card, and layout system.
- The Results page now uses a tighter split-pane control-and-map layout so the overlay selector stays closer to the visualization.
- The Results page figures now render as a compact two-column gallery with premium cards instead of a long stacked appendix.
- The Theory and Comparison pages now use the same card-driven premium spacing and section rhythm as the Results page.
- The Home and Export pages now match the same premium card, hero, and gallery language as the rest of the app.
- Run history is now persisted to `data/run_history.jsonl` and surfaced on the Home and History pages.
- A city calibration page now exposes map defaults, overlays, and planning multipliers for every bundled city.
- A procurement page now explains the source-anchored unit costs and city multiplier logic in a reusable, city-agnostic way.
- The generated PDF and DOCX report now include procurement and budget interpretation alongside verified cost sources.
- The benchmark suite now compares bundled cities and mitigation strategies from the latest planning payload.
- The Comparison page now shows charted benchmark tradeoffs, city efficiency bars, and a normalized comparison matrix.
- The Comparison page now supports a city-vs-strategy benchmark lens and downloadable benchmark PDF/DOCX/JSON outputs.
- The Comparison page now supports budget tiers, bundled-city subset selection, and a downloadable benchmark ZIP package.
- The benchmark share package now includes a manifest and an executive summary for forwarding outside the app.
- The Comparison page now includes a compact share preview before the benchmark download controls.

## In Progress

- No active partials remain in the main app flow.

## Not Yet Done

- Scenario backtesting against historical city outcomes and observed temperature change.

## Update Rules

- Mark items done only when the repo has a working implementation, not just a concept.
- Keep "In Progress" for work that exists but is incomplete or still conservative by design.
- Put anything we are not actively building into "Not Yet Done".
- If a new limitation appears, add it here instead of hiding it in a chat reply.
