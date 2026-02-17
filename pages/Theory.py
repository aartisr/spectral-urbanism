import streamlit as st

st.title("Theory — Probability, Combinatorics & Spectral Urbanism")

st.markdown("""
## Paradigm Shift: Spectral Urbanism for Heat Islands

**Traditional approaches** to urban heat islands focus on surface temperature mapping and simple spatial statistics. They often miss the complex connectivity and resilience of urban landscapes.

**Spectral Urbanism** uses graph theory, probability, and combinatorics to model the city as a network:

- **Probability & Percolation:** We simulate random failures (e.g., loss of green space) and measure how the city's connectivity changes. This reveals critical thresholds where the city becomes fragmented or vulnerable.
- **Combinatorics:** By analyzing all possible paths and connections, we identify bottlenecks and optimal routes for cooling flows (air, water, people).
- **Spectral Theory:** The spectral gap (λ₂) quantifies how well-connected the city is. A larger gap means more resilience to heat and fragmentation.

### Unique Solution for Heat Islands
- **Cheeger Bottleneck:** Finds the weakest links in the urban network, showing where interventions (parks, green corridors) will have the biggest impact.
- **Resistance Proxy:** Measures how easily cooling can reach every part of the city, highlighting areas most at risk.
- **Reliability:** Uses probability to estimate the chance that any location can connect to a cooling sink, even under random failures.

### Demonstration
- The app models Boston as a grid graph, overlays LST and NDVI, and computes spectral metrics.
- It simulates random failures and optimizations, showing how targeted interventions shift the city's resilience.
- Results are visualized as bottleneck maps, resistance overlays, and reliability scores.

---

**This is a paradigm shift:** Instead of just mapping heat, we use deep mathematical tools to design cities that are robust, equitable, and cool for everyone.
""")

st.success("Explore the Results page to see these theories in action!")
