"""
Part 8 - THE NUMBERS BEHIND THE COMPARISON DASHBOARD.

Every number the dashboard shows comes from a real run. The game calls one of
ALGOS[name] (bfs / dfs / best_first("ucs") / best_first("greedy") /
best_first("astar")) and stores what came back, in maze_search_panda3d.py:

    self.results[name] = (cost, steps, nodes, ms)

    cost   path_cost(path)   sum of TERRAIN_COST over the path, start excluded
    steps  len(path) - 1     moves from the start to the exit
    nodes  len(order)        cells the algorithm took out of its frontier
    ms     wall-clock time of that algorithm call (perf_counter, milliseconds)

Nothing here runs a search and nothing here draws: this module turns that
dictionary into a comparison - best value per metric, ranks, optimality and the
winner - and compare/dashboard.py only presents it. The rules are the ones the
winner banner already used (extras/winner.py imports them from here):

    optimality % = best cost / the algorithm's cost * 100
    winner       = lowest cost first, then the fewest explored nodes
"""
from .colors import ALGO_ORDER, STRUCTURE

# short names for the narrow columns of the dashboard table
SHORT_STRUCTURE = {"BFS": "Queue", "DFS": "Stack", "UCS": "PQ g",
                   "Greedy": "PQ h", "A*": "PQ g+h"}


class Metric:
    """One measured value of a run: where it sits in the result tuple, which
    direction is better, and how it is printed."""

    def __init__(self, key, title, unit, index, fmt="{}", better="low"):
        self.key = key
        self.title = title
        self.unit = unit
        self.index = index
        self.fmt = fmt
        self.better = better          # every metric here: lower is better

    def text(self, value):
        return self.fmt.format(value)

    @property
    def label(self):
        return f"{self.title} ({self.unit})" if self.unit else self.title


# the four metrics of Part 8, in table order
METRICS = [
    Metric("cost", "Path cost", "cost", 0),
    Metric("steps", "Path length", "steps", 1),
    Metric("nodes", "Explored nodes", "nodes", 2),
    Metric("time", "Execution time", "ms", 3, fmt="{:.2f}"),
]
BY_KEY = {m.key: m for m in METRICS}

# the charts are drawn in this order (Part 8 lists the time first)
CHART_ORDER = ["time", "nodes", "steps", "cost"]


# ---------------------------------------------------------------- the shared rules
def optimality(results):
    """results: {name: (cost, steps, nodes, ms)} -> {name: percent 0-100}."""
    if not results:
        return {}
    best = min(r[0] for r in results.values())
    return {n: (100.0 * best / r[0] if r[0] > 0 else 100.0) for n, r in results.items()}


def pick_winner(results):
    """Lowest cost first, then the fewest nodes."""
    best = min(r[0] for r in results.values())
    return min(results, key=lambda n: (results[n][0] != best, results[n][2]))


def fmt_pct(p):
    return "100%" if p >= 99.995 else f"{p:.1f}%"


# ---------------------------------------------------------------- the comparison
class Comparison:
    """A read-only view of one set of results (two to five algorithms).

        cmp = Comparison(app.results, source="race", maze="level 2: Medium")
        cmp.rows                  the table rows, best first
        cmp.best["cost"]          the algorithm(s) with the cheapest path
        cmp.rank("DFS", "nodes")  1 = fewest explored nodes
        cmp.value("BFS", "time")  the milliseconds BFS really took
    """

    def __init__(self, results, source="", maze=""):
        self.results = {n: tuple(v) for n, v in (results or {}).items()}
        self.source = source                    # "race" / "single" / ""
        self.maze = maze                        # what was compared
        self.names = [n for n in ALGO_ORDER if n in self.results]
        self.names += [n for n in self.results if n not in ALGO_ORDER]
        self.optimality = optimality(self.results)
        self.winner = pick_winner(self.results) if self.results else None
        # best value of every metric (a tie lists every algorithm that reached it)
        self.best = {}
        for m in METRICS:
            vals = [self.value(n, m) for n in self.names]
            if not vals:
                self.best[m.key] = []
                continue
            lo = min(vals)
            eps = 1e-9 if isinstance(lo, float) else 0
            self.best[m.key] = [n for n in self.names if self.value(n, m) <= lo + eps]
        # table order: the winner first, then by cost, then by explored nodes
        self.rows = sorted(self.names, key=lambda n: (n != self.winner,
                                                      self.value(n, "cost"),
                                                      self.value(n, "nodes")))

    # ---- values
    def value(self, name, metric):
        """The value of `metric` (a Metric or its key) for one algorithm."""
        m = BY_KEY[metric] if isinstance(metric, str) else metric
        return self.results[name][m.index]

    def is_best(self, name, metric):
        key = metric if isinstance(metric, str) else metric.key
        return name in self.best.get(key, [])

    def rank(self, name, metric):
        """1 = best. Algorithms that share a value share a rank."""
        m = BY_KEY[metric] if isinstance(metric, str) else metric
        v = self.value(name, m)
        eps = 1e-9 if isinstance(v, float) else 0
        return 1 + sum(1 for n in self.names if self.value(n, m) < v - eps)

    def optimal_pct(self, name):
        return self.optimality.get(name, 0.0)

    def structure(self, name):
        return SHORT_STRUCTURE.get(name, STRUCTURE.get(name, ""))

    # ---- words for the panel
    @property
    def source_text(self):
        if self.source == "race":
            return "Race all five: the same maze, one algorithm on each"
        if self.source == "single":
            return "Single runs: one algorithm at a time, on the same maze"
        return "Results of this session"

    @property
    def count_text(self):
        n = len(self.names)
        return f"{n} of 5 algorithms" if n < 5 else "all 5 algorithms"

    def headline(self):
        """One line for the foot of the panel, from the real numbers."""
        if not self.winner:
            return "No results yet."
        w = self.winner
        return (f"Winner: {w} - cost {self.value(w, 'cost')}, "
                f"{self.value(w, 'steps')} steps, {self.value(w, 'nodes')} nodes, "
                f"{BY_KEY['time'].text(self.value(w, 'time'))} ms")

    @property
    def optimal_label(self):
        """Part 16: a race uses the same maze for all five, so costs are comparable."""
        return "Optimality"

    def notes(self):
        """Short, factual remarks (never a claim the numbers do not support)."""
        out = []
        if len(self.names) < 2:
            return out
        opt = [n for n in self.names if self.optimal_pct(n) >= 99.995]
        if opt:
            out.append("Cheapest path (100% optimal): " + ", ".join(opt))
        fastest = self.best["time"]
        fewest = self.best["nodes"]
        if fastest:
            out.append("Fastest: " + ", ".join(fastest))
        if fewest:
            out.append("Fewest explored nodes: " + ", ".join(fewest))
        return out
