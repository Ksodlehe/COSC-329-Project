import heapq
import os
 
import networkx as nx
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize, to_rgba
from .userNode import UserNode 
from matplotlib.patches import FancyArrowPatch

def _inward_rad(p, q, strength):
    dx, dy = q[0] - p[0], q[1] - p[1]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    return strength if (-dy * mx + dx * my) > 0 else -strength
 
class BasicGraph:
    pool=200
    size_range=(120, 1300)
    
    def __init__(self, q_path, a_path, nodes=20, edges=50, bloom_level=None):
        self.q_path = q_path
        self.a_path = a_path
        self.n_nodes = nodes
        self.n_edges = edges
        self.bloom_level = bloom_level
 
        self.G = nx.DiGraph()            # every user in the data
        self.users = {}                  # user id -> UserNode
        self.H = None                    # the selected subgraph that gets drawn
 
    # ---------- loading ----------
    def load(self):
        q = pd.read_csv(self.q_path).dropna(subset=["asker_id"])
        a = pd.read_csv(self.a_path).dropna(subset=["answerer_id", "asker_id"])
        q = q.astype({"asker_id": int})
        a = a.astype({"question_id": int, "answerer_id": int, "asker_id": int})

        if not self.bloom_level is None:
            q = q.loc[q['bloom_level'] == self.bloom_level]
        
        names = {}
        for ids, labels in ((q["asker_id"], q["asker_name"]),
                            (a["answerer_id"], a["answerer_name"]),
                            (a["asker_id"], a["asker_name"])):
            for uid, name in zip(ids, labels):
                if isinstance(name, str) and name:
                    names.setdefault(uid, name)
 
        asked = q.groupby("asker_id").size()
        given = a.groupby("answerer_id").size()      # self-answers count as activity
 
        # edge weight = distinct questions one user answered for another (no self-loops)
        pairs = (a[a["answerer_id"] != a["asker_id"]]
                 .drop_duplicates(["question_id", "answerer_id"])
                 .groupby(["answerer_id", "asker_id"]).size().reset_index(name="weight"))
        self.G = nx.from_pandas_edgelist(pairs, "answerer_id", "asker_id",
                                         edge_attr="weight", create_using=nx.DiGraph)
        self.G.add_nodes_from(asked.index)           # users nobody answered still get a node
        self.G.add_nodes_from(given.index)
 
        self.users = {uid: UserNode(uid, names.get(uid, ""), int(asked.get(uid, 0)),
                                    int(given.get(uid, 0)), self.G)
                      for uid in self.G}
        return self
 
    def select(self):
        activity = {uid: u.activity for uid, u in self.users.items()}
        pool = heapq.nlargest(self.pool, activity, key=activity.get)
        sub = self.G.subgraph(pool).copy()
 
        while sub.number_of_nodes() > self.n_nodes:      # drop the least-connected user
            worst = min(sub, key=lambda n: (sub.degree(n, weight="weight"), activity[n]))
            sub.remove_node(worst)
 
        order = sorted(sub, key=lambda n: (-activity[n], n))   # most active first
        kept = self._trim(list(sub.edges(data="weight")))
 
        self.H = nx.DiGraph()
        self.H.add_nodes_from((n, {"label": self.users[n].label, "activity": activity[n]})
                              for n in order)
        self.H.add_weighted_edges_from(kept)
        return self
 
    def _trim(self, Edges):
        edges = sorted(Edges, key=lambda e: (-e[2], e[0], e[1]))
        keep = []
        covered = set()
        for u, v, w in edges:
            if u not in covered or v not in covered:
                keep.append((u, v, w))
                covered.update((u, v))
        for e in edges:
            if len(keep) >= self.n_edges:
                break
            if e not in keep:
                keep.append(e)
        return keep
 
    def layout(self):
        def size(): return lo + (hi - lo) * np.sqrt((H.nodes[n]["activity"] - act.min()) / span)

        H = self.H
        pos = nx.circular_layout(H)
 
        act = np.array([H.nodes[n]["activity"] for n in H], dtype=float)
        span = (act.max() - act.min()) or 1

        lo, hi = self.size_range
        tab = plt.get_cmap("tab20").colors
        palette = list(tab[0::2]) + list(tab[1::2])
        
        for rank, n in enumerate(H):
            H.nodes[n].update(
                rank=rank,
                pos=pos[n],
                size=size(),
                color=palette[rank] if len(H) <= len(palette) else plt.get_cmap("hsv")(rank / len(H)),
            )
        return self

    def __getNodeAttributes(self, H):
        order = list(H)
        pos = nx.get_node_attributes(H, "pos")
        size = nx.get_node_attributes(H, "size")
        color = nx.get_node_attributes(H, "color")
        rank = nx.get_node_attributes(H, "rank")
        sizes = [size[n] for n in order]

        return (order, pos, color, rank, size, sizes)

    def __drawArrow(self, H, ax, edges, rad, t, order, pos, color, size, sizes):
        # ------------------ Parameters ------------------
        def alpha(x):       return 0.35 + 0.55 * x
        def arrowsize(x):   return 10 + 6 * x
        def width(x):       return 0.8 + 5 * np.sqrt(x)
        def min_margin(x):  return size[x] ** 0.5 / 2 + 3
        BLOOM_ARROWS = {
            "Remembering": "",
            "Understanding": "",
            "Applying": "",
            "Analyzing": "",
            "Evaluating": "",
            "Creating": ""
        }
        # ------------------------------------------------
        arrow = nx.draw_networkx_edges(
                H, 
                pos,
                ax=ax,
                edgelist=[(u, v) for u, v, _ in edges],
                nodelist=order, 
                node_size=sizes,
                width=[width(x) for x in t],
                edge_color=[to_rgba(color[u], alpha(x)) for (u, _, _), x in zip(edges, t)],
                arrows=True, 
                arrowstyle="-|>",
                arrowsize=[arrowsize(x) for x in t],
                min_target_margin=[min_margin(v) for _, v, _ in edges],
                connectionstyle=f"arc3,rad={rad}",
            )
        return arrow

    def __drawNodes(self, H, ax, order, pos, color, sizes):
        nodes = nx.draw_networkx_nodes( H, 
                                pos,
                                ax=ax,
                                nodelist=order, 
                                node_size=sizes,
                                node_color=[color[n] for n in order],
                                edgecolors="black", 
                                linewidths=1.2
                                )
        return nodes

    def __drawLabels(self, H, ax,  order, pos):
        # --- Parameters ---
        labelSpacing = 1.12
        fontSize = 10
        # ------------------
        
        for side, align in (([n for n in order if pos[n][0] >= 0], "left"), 
                            ([n for n in order if pos[n][0] < 0], "right")):
            nx.draw_networkx_labels(H, 
                                   {n: labelSpacing * pos[n] for n in side},
                                   ax=ax,
                                   labels={n: H.nodes[n]["label"] for n in side},
                                   font_size=fontSize, 
                                   horizontalalignment=align
                                   )
        return
    
    def draw(self, path="graph.png", show=True, title=""):
        # ------------ Parameters -------------
        xlim = 1.85
        ylim = 1.3
        def zorder(x,y): return 1 + 0.9 * x / y
        # -------------------------------------

        H = self.H

        if H is None or "pos" not in next(iter(H.nodes.values()), {}):
            raise RuntimeError("Call select() and layout() first.")
        if H.number_of_edges() == 0:
            raise RuntimeError("The selected users have no links between them.")

        # GET ATTRIBUTES AND PARAMETERS
        # Required parameters for drawing the nodes, arrows and labels.
        fig, ax = plt.subplots(figsize=(14, 10.5))
        (order, pos, color, rank, size, sizes) = self.__getNodeAttributes(H)
        weights = [w for _, _, w in H.edges(data="weight")]
        norm = Normalize(vmin=min(weights),
                         vmax=max(weights) if max(weights) > min(weights) else min(weights) + 1)
        groups = {}
        for u, v, w in H.edges(data="weight"):
            second_of_pair = H.has_edge(v, u) and rank[u] > rank[v]
            rad = _inward_rad(pos[u], pos[v], 0.5 if second_of_pair else 0.25)
            groups.setdefault(rad, []).append((u, v, w))

        # DRAW ARROWS
        # Draw arrows using a shit ton of parameters.
        for rad, edges in groups.items():
            t = [norm(w) for _, _, w in edges]
            arrows = self.__drawArrow(H, ax, edges, rad, t, order, pos, color, size, sizes)

        # STACK ARROWS
        # Stacks the arrows so that the thicker ones appear on top.
        arrows = [p for p in ax.patches if isinstance(p, FancyArrowPatch)]
        widest = max((p.get_linewidth() for p in arrows), default=1) or 1
        for p in arrows:
            p.set_zorder(zorder(p.get_linewidth(), widest))

        # DRAW NODES
        # Draws the nodes (users) in the pattern defined in layout.
        self.__drawNodes(H, ax, order, pos, color, sizes)
 
        # DRAW NODE LABELS
        # Draws the labels (user names) in the pattern defined in layout. 
        self.__drawLabels(H, ax, order, pos)

        # PLOT SETTINGS
        # Set parameters for the plot.
        ax.set_xlim(-xlim, xlim)
        ax.set_ylim(-ylim, ylim)
        ax.set_aspect("equal")
        ax.axis("off")
        fig.suptitle(title, fontsize=14, y=0.97)
        fig.subplots_adjust(top=0.92, bottom=0.03, left=0.03, right=0.97)
        fig.savefig(path, dpi=200)
        if show:
            plt.show()
        plt.close(fig)

 
    def run(self, path="graph.png", show=True, title="NO TITLE"):
        self.load().select().layout().draw(path, show, title)
        return self
