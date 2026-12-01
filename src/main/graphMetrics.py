import os
import networkx as nx
import pandas as pd

class GraphMetrics:
    """ 
    --- BLOOM SPECIFIC STATISTICS ---\n
    These are just the basic statistics that change with bloom specification\n
    asked       : how many question this user asked of the specified bloom level
    answered    : how many questions this user answered of the specified bloom level
    activity    : asked + answered
    --- GRAPH SPECIFIC STATISTICS ---\n
    These values depend on who is in the current graph. Ie centrality only accounts for users in the graph.\n
    in_weight   : number of questions (in this graph) that this user has asked
    out_weight  : number of answers (in this graph) this user has given
    in_degree   : share of the other users (in this graph) who answered this user.
    out_degree  : share of the other users (in this graph) this user answered.
    hub         : HITS hub score. High = answers users that the best hubs also answer.
    authority   : HITS authority score. High = answered by the best hubs.
    """
    
    COLUMNS = ["id", "user", "asked", "answered", "activity", "in_weight", "out_weight", "in_degree", "out_degree", "hub", "authority"]
    
    def __init__(self, graph, users):
        self.graph = graph
        self.users = users
        self.table = None

    def compute(self):
        g = self.graph
        if g.number_of_edges() == 0:
            raise RuntimeError("The selected users have no links between them.")
 
        # HITS algorithm uses answer counts as edge weights
        in_c = nx.in_degree_centrality(g)
        out_c = nx.out_degree_centrality(g)
        hubs, auths = nx.hits(g, max_iter=1000, normalized=True)
 
        rows = []
        for n in self.graph:
            u = self.users[n]
            rows.append({
                "id": n,
                "user": u.label,
                "asked": u.questions_asked,
                "answered": u.answers_given,
                "activity": u.activity,
                "in_weight": self.graph.in_degree(n, weight="weight"),
                "out_weight": self.graph.out_degree(n, weight="weight"),
                "in_degree": in_c[n],
                "out_degree": out_c[n],
                "hub": hubs[n],
                "authority": auths[n],
            })
        self.table = pd.DataFrame(rows, columns=self.COLUMNS)
        return self

    def report(self):
        if self.table is None:
            raise RuntimeError("Call compute() first.")
        n = self.graph.number_of_nodes()
        m = self.graph.number_of_edges()
        print(f"\nNode metrics ({n} users, {m} links; edges point answerer -> asker)")
        print(self.table.drop(columns="id").to_string(index=False, float_format=lambda x: f"{x:.3f}"))
        print()
        for col in ("in_degree", "out_degree", "hub", "authority"):
            top = self.table.loc[self.table[col].idxmax()]
            print(f"Highest {col:<10}: {top['user']} ({top[col]:.3f})")
        print()

    def save(self, path="outputs/graph_metrics/node_metrics.csv"):
        if self.table is None:
            raise RuntimeError("Call compute() first.")
        folder = os.path.dirname(os.path.abspath(path))
        os.makedirs(folder, exist_ok=True)
        self.table.to_csv(path, index=False)
        return path
