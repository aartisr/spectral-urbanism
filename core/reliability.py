
import numpy as np
import networkx as nx

def reliability_to_sinks(G: nx.Graph, sinks: set[int], p_keep: float = 0.9, trials: int = 256,
                          rng: np.random.Generator | None = None) -> float:
    import time
    rng = rng or np.random.default_rng(123)
    from joblib import Parallel, delayed
    edges = list(G.edges(data=True))
    n = G.number_of_nodes()
    sink_list = list(sinks)
    print(f"[reliability_to_sinks] Graph has {n} nodes, {len(edges)} edges, {len(sink_list)} sinks, {trials} trials")
    t0 = time.time()

    def single_trial(trial_idx):
        trial_start = time.time()
        # Vectorized edge sampling
        edge_mask = rng.random(len(edges)) < p_keep
        sampled_edges = [edges[i] for i in np.flatnonzero(edge_mask)]
        # Graph creation
        H = nx.Graph()
        H.add_nodes_from(G.nodes(data=True))
        H.add_edges_from([(u, v, d) for u, v, d in sampled_edges])
        # Connected component search (optimized)
        seen = set()
        for component in nx.connected_components(H):
            if any(s in component for s in sink_list):
                seen |= component
        trial_time = time.time() - trial_start
        if trial_idx % 10 == 0:
            print(f"[reliability_to_sinks] Trial {trial_idx}/{trials} ({100*trial_idx//trials}%) elapsed: {time.time()-t0:.2f} s")
        print(f"[reliability_to_sinks]   Trial {trial_idx+1}/{trials} finished in {trial_time:.3f}s, seen nodes: {len(seen)}")
        return len(seen)/n

    # Parallel execution of trials
    results = Parallel(n_jobs=-1, prefer='threads')(
        delayed(single_trial)(i) for i in range(trials)
    )
    print(f"[reliability_to_sinks] Done {trials} trials in {time.time()-t0:.2f} s")
    return float(np.mean(results))
