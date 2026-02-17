import streamlit as st

st.title("Comparison — Heat Island Theories & Solutions")
import streamlit as st

st.title("Comparison — Heat Island Theories & Solutions")

st.markdown("""
## Heat Islands: Traditional vs Spectral Urbanism
st.subheader("Pictorial Comparison")
c1, c2 = st.columns(2)
with c1:
	st.markdown("**Traditional Approach**")
	st.image("fig_traditional.png", caption="Surface Temperature Map (Traditional)", width=350)
	st.image("fig_ndvi.png", caption="NDVI/Green Index Map", width=350)
	st.image("fig_stats.png", caption="Spatial Statistics/Regression", width=350)
with c2:
	st.markdown("**Spectral Urbanism**")
	st.image("fig3.png", caption="Cheeger Bottleneck (Spectral Urbanism)", width=350)
	st.image("fig4.png", caption="Resistance Proxy (Spectral Urbanism)", width=350)
	st.image("fig1.png", caption="Pareto: λ₂ vs Reliability (Spectral Urbanism)", width=350)

st.info("If you don't see the traditional images, add 'fig_traditional.png', 'fig_ndvi.png', and 'fig_stats.png' to your project for full comparison.")

| Approach                | What It Shows                | Limitations                        | Spectral Urbanism Advantage           |
|-------------------------|------------------------------|------------------------------------|---------------------------------------|
| Surface Temperature Map | Hot/cool spots               | Misses connectivity, resilience    | Models network, finds bottlenecks     |
| NDVI/Green Index        | Vegetation distribution      | Doesn't show cooling effectiveness | Quantifies cooling reach & reliability |
| Spatial Statistics      | Mean/variance of heat        | Ignores spatial structure          | Uses graph theory for deep structure   |
| Regression/Correlation  | Links heat to land use       | No insight on intervention impact  | Simulates interventions, predicts shift|
| Percolation Theory      | Fragmentation under failure  | Rarely applied to cities           | Reveals critical thresholds, resilience|
| Spectral Urbanism (Paper)| Bottlenecks, resistance, reliability | Integrates all above, actionable | Designs robust, equitable cooling     |

---

### What if we didn't use Spectral Urbanism?
- **Maps would show hot spots, but not why or how to fix them.**
- **No insight on which areas are most vulnerable to fragmentation or loss of cooling.**
- **Interventions would be less targeted, less effective, and less equitable.**
- **No quantification of resilience or reliability under random failures.**

### With Spectral Urbanism:
- **We find the weakest links (Cheeger bottleneck) and target them for maximum impact.**
- **We measure how easily cooling can reach every part of the city (resistance proxy).**
- **We simulate random failures and optimize for reliability, ensuring robust cooling for all.**
- **We design interventions that shift the city's resilience, not just its average temperature.**

---

**Best Defence:**
- Spectral Urbanism is the only approach that combines probability, combinatorics, and spectral theory to design cities that are robust, equitable, and cool for everyone.
- It moves beyond mapping to actionable, mathematical urban design.
- It is transparent, reproducible, and scalable to any city.

**Explore the Results and Theory pages to see these comparisons in action!**
""")
