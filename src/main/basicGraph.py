import os
import heapq
import networkx as nx
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.colors import Normalize, to_rgba
from main.userNode import UserNode 
from main.graphMetrics import GraphMetrics

def _inward_rad(p, q, strength):
    # p: start point
    # q: end point
    # strength: how "curved" the line will be.
    dx, dy = q[0] - p[0], q[1] - p[1]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    return strength if (-dy * mx + dx * my) > 0 else -strength
 
class BasicGraph:
    pool=200
    size_range=(120, 1300)

    ALL = "all"
    BLOOM_ARROWS = {
        # level:        (arrow head,                                   line style)
        "Remembering":   ("-|>", "solid"),                                              # solid
        "Understanding": ("-|>", (0, (6, 3))),                                          # long dashes
        "Applying":      ("-|>", (0, (2, 1.5))),                                         # short dashes
        "Analyzing":     ("-|>,widthB=1.2", (0, (6, 2, 1, 2, 1, 2))),                    # dash-dot-dot
        "Evaluating":    ("-|>,head_length=1.0,head_width=0.25", (0, (5, 2, 1, 2))),    # dash-dot
        "Creating":      ("-|>,head_length=0.4,head_width=0.6", (0, (1, 3))),           # dots
    }
    DEFAULT_ARROW = ("-|>", "solid")

    @staticmethod
    def _linealpha(x):  return 0.45 + 0.55 * x

    @staticmethod
    def _linewidth(x):  return 1.4 + 4.5 * np.sqrt(x)

    def __init__(self, q_path, a_path, nodes=20, edges=50, bloom_level=None):
        self.q_path = q_path
        self.a_path = a_path
        self.n_nodes = nodes
        self.n_edges = edges
        self.n_users = nodes            # Different than nodes. This is how many users are acutally USED in the final drawing.  
        self.n_links = edges            # Different than edges. This is how many links are actually USED in the final drawing.
        self.bloom_level = bloom_level
        self.mode = self.__getMode(bloom_level)

    def __getMode(self, bloom_level):
        if bloom_level is None:
            mode = "none"
        elif str(bloom_level).lower() == self.ALL:
            mode = "all"
        elif bloom_level in self.BLOOM_ARROWS:
            mode = "one"
        else:
            raise ValueError(f"bloom_level must be None, 'all', or one of {list(self.BLOOM_ARROWS)}")
        return mode

    def getTitle(self, titlepars):
        main = f"Results from the top {titlepars[0]} most popular #{titlepars[1]} questions."
        sub = f"top {self.H.number_of_nodes()} users, {self.H.number_of_edges()} strongest links"
        if self.mode == "all":
            sub += f" ({len(self.__edge_items(self.H))} Arrows)"
        return main,sub
                    
    # --------------- analysis ---------------
    def load(self):
        self.G = nx.DiGraph()            # every user in the data
        self.users = {}                  # user id -> UserNode
        self.H = None                    # the selected subgraph that gets drawn
        self.metrics = None              # the graph metrics

        q = pd.read_csv(self.q_path).dropna(subset=["asker_id"])
        a = pd.read_csv(self.a_path).dropna(subset=["answerer_id", "asker_id"])
        q = q.astype({"asker_id": int})
        a = a.astype({"question_id": int, "answerer_id": int, "asker_id": int})

        if self.mode != "none":
            if "bloom_level" not in q.columns:
                raise ValueError("This question file has no bloom_level column.")

            # Get the subset of a and q that match the bloom level.
            if self.mode == "one":
                q = q[q["bloom_level"] == self.bloom_level]
                a = a[a["question_id"].isin(q["question_id"])]
    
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
        base = (a[a["answerer_id"] != a["asker_id"]]                # Subset of answers where the accepted answerer isnt the asker.
                .drop_duplicates(["question_id", "answerer_id"]))   # Remove duplicate rows.
        
        pairs = (base.groupby(["answerer_id", "asker_id"]).size()   # 
                 .reset_index(name="weight"))                       #

        self.levels = {}
        if self.mode == "all":
            lookup = q[["question_id", "bloom_level"]].drop_duplicates("question_id")   
            counts = (base.merge(lookup, on="question_id")
                          .groupby(["answerer_id", "asker_id", "bloom_level"])
                          .size())
            for (u, v, b), w in counts.items():
                if (u, v) not in self.levels:
                    self.levels[(u, v)] = {}
                self.levels[(u, v)][b] = int(w)

        self.G = nx.from_pandas_edgelist(pairs, "answerer_id", "asker_id", edge_attr="weight", create_using=nx.DiGraph)
        self.G.add_nodes_from(asked.index)
        self.G.add_nodes_from(given.index)
 
        self.users = {uid: UserNode(uid, names.get(uid, ""), int(asked.get(uid, 0)),
                                    int(given.get(uid, 0)), self.G)
                      for uid in self.G}
        return self
 
    def select(self):
        activity = {uid: u.activity for uid, u in self.users.items()}
        pool = heapq.nlargest(self.pool, activity, key=activity.get)
        sub = self.G.subgraph(pool).copy()
 
        # Drop the least-connected user
        while sub.number_of_nodes() > self.n_nodes:             
            worst = min(sub, key=lambda n: (sub.degree(n, weight="weight"), activity[n]))
            sub.remove_node(worst)

        # Most active first
        order = sorted(sub, key=lambda n: (-activity[n], n))
        kept = self.__trim(list(sub.edges(data="weight")))
 
        self.H = nx.DiGraph()
        self.H.add_nodes_from((n, {"label": self.users[n].label, "activity": activity[n]})
                              for n in order)
        self.H.add_weighted_edges_from(kept)

        if self.mode == "all":
            for u, v in self.H.edges:
                self.H.edges[u, v]["levels"] = self.levels[(u, v)]
        return self

    def analyze(self, path="outputs/graph_metrics/node_metrics.csv"):
        graph = self.H
        self.metrics = GraphMetrics(graph, self.users).compute()
        self.metrics.report()
        if path:
            self.metrics.save(path)
        return self

    # ---------- node / edge editing ----------
    def __trim(self, Edges):
        edges = sorted(Edges, key=lambda e: (-e[2], e[0], e[1]))
        keep = []
        covered = set()
        for u, v, w in edges:
            if u not in covered or v not in covered:
                keep.append((u, v, w))
                covered.update((u, v))
        
        keep = keep[:self.n_edges]               # the cap now wins over coverage

        kept = set(keep)
        for e in edges:
            if len(keep) >= self.n_edges:
                break
            if e not in keep:
                keep.append(e)
                kept.add(e)
        return keep
 
    def __getNodeAttributes(self, H):
        order = list(H)
        pos = nx.get_node_attributes(H, "pos")
        size = nx.get_node_attributes(H, "size")
        color = nx.get_node_attributes(H, "color")
        rank = nx.get_node_attributes(H, "rank")
        sizes = [size[n] for n in order]

        return (order, pos, color, rank, size, sizes)

    def __edge_items(self, H):
        if self.mode != "all":
            return [(u, v, w, self.bloom_level, 0) for u, v, w in H.edges(data="weight")]
        
        items = []
        for u, v, d in H.edges(data=True):
            present = [b for b in self.BLOOM_ARROWS if b in d["levels"]]   # taxonomy order
            for k, b in enumerate(present):
                items.append((u, v, d["levels"][b], b, k))
        return items

    # ---------------- visuals ----------------
    def layout(self):
            def size(): return lo + (hi - lo) * np.sqrt((H.nodes[n]["activity"] - act.min()) / span)
    
            H = self.H
            pos = nx.circular_layout(H)
     
            act = np.array([H.nodes[n]["activity"] for n in H], dtype=float)
            span = (act.max() - act.min()) or 1
            self.act_range = (act.min(), act.max())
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
    
    def __drawArrow(self, H, ax, edges, rad, t, order, pos, color, size, sizes, style):
        # ------------------ Parameters ------------------
        arrowstyle, linestyle = style
        def alpha(x):       return self._linealpha(x)
        def arrowsize(x):   return 5 + 6 * x
        def width(x):       return self._linewidth(x)
        def min_margin(x):  return size[x] ** 0.5 / 2 + 3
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
                style=linestyle,
                arrows=True, 
                arrowstyle=arrowstyle,
                arrowsize=[arrowsize(x) for x in t],
                min_target_margin=[min_margin(v) for _, v, _ in edges],
                connectionstyle=f"arc3,rad={rad}",
            )
        return arrow

    def __drawArrows(self, H, ax, order, pos, color, rank, size, sizes):
        # -------------------------------------------------------------
        strength_lo = 0.25      #
        strength_hi = 0.50      # 
        strength_factor = 0.1   # Increase the strength (curvature) of arrows per level
        def zorder(x,y): return 1 + 0.9 * x / y
        # -------------------------------------------------------------

        # ----- WIDTHS / WEIGHTS ----- 
        # Get the respective widths / weights for each arrow / connection in the graph.
        items = self.__edge_items(H)
        weights = [w for *_, w, _, _ in [(i[0], i[1], i[2], i[3], i[4]) for i in items]]
        # Get a normalised weight value. This gets used for arrow sizing later.
        lo, hi = min(weights), max(weights)
        self.weight_range = (lo,hi)
        self.norm = Normalize(vmin=lo, vmax=hi if hi > lo else lo + 1)

        # ----- GROUP ARROWS -----
        # Get the respective curvature, bloom level, and edges for an item.
        groups = {}
        for u, v, w, b, k in items:
            strength = strength_hi if (H.has_edge(v, u) and rank[u] > rank[v]) else strength_lo
            strength += strength_factor * k 

            rad = _inward_rad(pos[u], pos[v], strength)
            
            if (rad, b) not in groups:
                groups[(rad,b)] = []
            groups[(rad,b)].append((u, v, w))

        # ----- DRAW ARROWS ----- 
        # Draw each arrow using __drawArrow() and the values we have found.
        with plt.rc_context({"lines.scale_dashes": True}):
            for (rad, b), edges in groups.items():
                t = [self.norm(w) for _, _, w in edges]
                style = self.BLOOM_ARROWS.get(b, self.DEFAULT_ARROW) if self.mode == "all" else self.DEFAULT_ARROW
                self.__drawArrow(H, ax, edges, rad, t, order, pos, color, size, sizes, style)

        # ----- STACK ARROWS ----- 
        # Stacks the arrows so that the thicker ones appear on top.
        arrows = [p for p in ax.patches if isinstance(p, FancyArrowPatch)]
        widest = max((p.get_linewidth() for p in arrows), default=1) or 1
        for p in arrows:
            p.set_zorder(zorder(p.get_linewidth(), widest))

    def __drawNodes(self, H, ax, order, pos, color, sizes):
        nodes = nx.draw_networkx_nodes(
                H, 
                pos,
                ax=ax,
                nodelist=order, 
                node_size=sizes,
                node_color=[color[n] for n in order],
                edgecolors="black", 
                linewidths=1.2
        )
        return nodes

    def __drawLabels(self, H, ax, order, pos):
        # --- Parameters ---
        labelSpacing = 1.12
        fontSize = 12
        # ------------------

        texts = {}
        for side, align in (([n for n in order if pos[n][0] >= 0], "left"),
                            ([n for n in order if pos[n][0] < 0], "right")):
            if side:
                texts.update(nx.draw_networkx_labels(
                    H,
                    {n: labelSpacing * pos[n] for n in side},
                    ax=ax,
                    labels={n: H.nodes[n]["label"] for n in side},
                    font_size=fontSize,
                    horizontalalignment=align,
                ))
        return texts
   
    def __drawLegends(self, lax):
        # --- Parameters ---
        fontSize = 10
        titleFontSize = 12
        rowSpacing = 0.5        # gap between the rows of one legend (in font heights)
        legendGap = 0.125        # gap between two legends (inches)
        boxPad = 0.125          # space between the border and the legends inside it (inches)
        boxRound = 0.12         # how rounded the corners of the border are (inches). 0 = square corners
        boxColor = "0.25"       # border colour
        boxWidth = 1.2          # border line width (points)
        maxNumEdges = 5
        maxNumNodes = 5
        # ------------------
        fig = lax.figure
        figW, figH = fig.get_size_inches()

        # Every legend is created first, then measured, and then moved into a stack inside the border.
        # Their positions are in inches from the bottom left corner of the figure.
        legends = []
        def add(handles, title, **kwargs):
            leg = lax.legend(
                    handles=handles,
                    title=title,
                    title_fontsize=titleFontSize,
                    loc="upper left",
                    bbox_to_anchor=(0, 0),
                    bbox_transform=fig.dpi_scale_trans,
                    borderaxespad=0,
                    borderpad=0,
                    frameon=False,
                    fontsize=fontSize,
                    alignment="left",
                    **kwargs
                )
            lax.add_artist(leg)     # legend() replaces the previous legend, so keep this one as a plain artist
            lax.legend_ = None      # ...and don't let it be drawn a second time as the axes' own legend
            legends.append(leg)

        # ----- NODE SIZE -----
        #   Represents user activity
        amin, amax = self.act_range
        lo_s, hi_s = self.size_range
        span = (amax - amin) or 1
        # Values chosen so the *marker sizes* are evenly spaced (the size scale is a sqrt).
        fracs = np.linspace(0, 1, maxNumNodes)
        acts = np.unique(np.round(amin + span * fracs ** 2).astype(int))
        node_handles = [
            Line2D(
                [0], 
                [0],
                marker="o",
                linestyle="", 
                markerfacecolor="lightgray",
                markeredgecolor="black", 
                markeredgewidth=1.2,
                markersize=np.sqrt(lo_s + (hi_s - lo_s) * np.sqrt((a - amin) / span)),
                label=str(a)
            )
            for a in acts]
        max_marker = np.sqrt(hi_s)
        add(
            node_handles,
            "Activity: q + a\n(node size)",
            handlelength=max_marker / fontSize + 0.3,
            handleheight=max_marker / fontSize + 0.2,
            handletextpad=0.8,
            labelspacing=rowSpacing
        )

        # ----- EDGE WIDTH -----
        #   Number of questions answered
        lo, hi = self.weight_range
        ws = np.unique(np.round(np.geomspace(lo, hi, maxNumEdges)).astype(int))
        edge_handles = [
            Line2D(
                [0],
                [0],
                color="dimgray", 
                linestyle="solid",
                alpha=self._linealpha(self.norm(w)),
                lw=self._linewidth(self.norm(w)),
                label=str(w)
            )
            for w in ws]
        add(
            edge_handles,
            "Answers b/n users\n(arrow width)",
            handlelength=3,
            labelspacing=rowSpacing + 0.3
        )

        # ----- BLOOM LEVEL -----
        #   Shows the line representation of each bloom level (only if 'all' is selected)
        if self.mode == "all":
            bloom_handles = [
                Line2D(
                    [0], 
                    [0], 
                    color="black", 
                    lw=2, 
                    linestyle=ls,
                    label=f"{lvl}"
                )
                for lvl, (ah, ls) in self.BLOOM_ARROWS.items()]
            add(
                bloom_handles,
                "Bloom level",
                handlelength=3,
                labelspacing=rowSpacing + 0.3
            )

        # ----- BORDER + STACK -----
        #   Measure each legend (inches). The border is sized to fit around however many legends there are, so it
        #   shrinks when the bloom legend isn't shown. It is centred in the legend column, with the legends inside it.
        renderer = fig.canvas.get_renderer()
        sizes = [(bb.width / fig.dpi, bb.height / fig.dpi)
                 for bb in (leg.get_window_extent(renderer) for leg in legends)]
        boxW = max(w for w, h in sizes) + 2 * boxPad
        boxH = sum(h for w, h in sizes) + legendGap * (len(sizes) - 1) + 2 * boxPad

        col = lax.get_position()                                    # the legend column (figure fractions)
        boxX = (col.x0 + col.width / 2) * figW - boxW / 2
        boxY = (col.y0 + col.height / 2) * figH - boxH / 2

        y = boxY + boxH - boxPad
        for leg, (w, h) in zip(legends, sizes):
            leg.set_bbox_to_anchor((boxX + boxPad, y), transform=fig.dpi_scale_trans)
            y -= h + legendGap

        border = FancyBboxPatch(
            (boxX, boxY),
            boxW, 
            boxH,
            boxstyle=f"round,pad=0,rounding_size={boxRound}",
            transform=fig.dpi_scale_trans,
            facecolor="none",
            edgecolor=boxColor,
            linewidth=boxWidth,
            clip_on=False
        )
        lax.add_patch(border)

    # NOTE: This method is completely AI.
    #   The graph not being autofit / centered was pissing me off and I couldnt
    #   figure it out, so I just used AI to do it :P.
    def __autoFit(self, ax, pos, size, texts, ylim, pad_px=10.0, min_font=6.5):
        fig = ax.figure
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        ax_bb = ax.get_window_extent(renderer)
        W_px, H_px = ax_bb.width, ax_bb.height
        s0 = H_px / (2.0 * ylim)

        W_use = max(W_px - 2.0 * pad_px, 1.0)
        H_use = max(H_px - 2.0 * pad_px, 1.0)

        def measure():
            items = []
            for txt in texts.values():
                x_d, y_d = txt.get_position()
                x_anc, y_anc = ax.transData.transform((x_d, y_d))
                t_bb = txt.get_window_extent(renderer)
                items.append((
                    x_d, y_d,
                    t_bb.x0 - x_anc, t_bb.x1 - x_anc,
                    t_bb.y0 - y_anc, t_bb.y1 - y_anc,
                ))
            for n, (x_d, y_d) in pos.items():
                r_px = (0.5 * np.sqrt(size[n]) + 1.2) * fig.dpi / 72.0
                items.append((x_d, y_d, -r_px, r_px, -r_px, r_px))
            return items

        items = measure()

        def fits_with_shift(s, pts):
            x_span = max(s * x + dxr for x, _, _, dxr, _, _ in pts) - min(s * x + dxl for x, _, dxl, _, _, _ in pts)
            y_span = max(s * y + dyt for _, y, _, _, _, dyt in pts) - min(s * y + dyb for _, y, _, _, dyb, _ in pts)
            return x_span <= W_use and y_span <= H_use

        # 1. Keep the circle at full size s0 by shrinking only labels that exceed horizontal room
        if not fits_with_shift(s0, items):
            x_all_min = min(s0 * x + dxl for x, _, dxl, _, _, _ in items)
            x_all_max = max(s0 * x + dxr for x, _, _, dxr, _, _ in items)
            cx_px = 0.5 * (x_all_min + x_all_max)

            changed = False
            for txt in texts.values():
                x_d, _ = txt.get_position()
                x_anc, _ = ax.transData.transform((x_d, 0.0))
                t_bb = txt.get_window_extent(renderer)
                dxl, dxr = t_bb.x0 - x_anc, t_bb.x1 - x_anc
                x_px = s0 * x_d - cx_px

                if x_px + dxr > 0.5 * W_use and dxr > 0:
                    scale_f = max(0.5 * W_use - x_px, 1.0) / dxr
                elif x_px + dxl < -0.5 * W_use and dxl < 0:
                    scale_f = max(0.5 * W_use + x_px, 1.0) / (-dxl)
                else:
                    continue

                new_fs = max(min_font, txt.get_fontsize() * scale_f)
                if new_fs < txt.get_fontsize():
                    txt.set_fontsize(new_fs)
                    changed = True

            if changed:
                fig.canvas.draw()
                renderer = fig.canvas.get_renderer()
                items = measure()

        # 2. If everything fits centered at origin, keep default limits
        if (
            min(s0 * x + dxl for x, _, dxl, _, _, _ in items) >= -0.5 * W_use
            and max(s0 * x + dxr for x, _, _, dxr, _, _ in items) <= 0.5 * W_use
            and min(s0 * y + dyb for _, y, _, _, dyb, _ in items) >= -0.5 * H_use
            and max(s0 * y + dyt for _, y, _, _, _, dyt in items) <= 0.5 * H_use
        ):
            return

        # 3. Shift (and only zoom out if a label still overflows at min_font)
        if fits_with_shift(s0, items):
            s = s0
        else:
            lo_s, hi_s = 1e-3, s0
            for _ in range(30):
                mid = 0.5 * (lo_s + hi_s)
                if fits_with_shift(mid, items):
                    lo_s = mid
                else:
                    hi_s = mid
            s = lo_s

        x_min = min(x + dxl / s for x, _, dxl, _, _, _ in items)
        x_max = max(x + dxr / s for x, _, _, dxr, _, _ in items)
        y_min = min(y + dyb / s for _, y, _, _, dyb, _ in items)
        y_max = max(y + dyt / s for _, y, _, _, _, dyt in items)

        cx = 0.5 * (x_min + x_max)
        cy = 0.5 * (y_min + y_max)
        w = W_px / (2.0 * s)
        h = H_px / (2.0 * s)
        ax.set_xlim(cx - w, cx + w)
        ax.set_ylim(cy - h, cy + h)
      
    def draw(self, path="outputs/images/basic_graph/graph.png", show=True, title=None, titlepars=[]):
        # ---------- Parameters ----------
        figsize = (11, 8)
        titleFontSize = 14
        subtitleFontSize = 14
        legendWidth = 1.8
        ylim = 1.2
        padding = 17.0
        margins = dict(
            left=0.00, 
            right=0.99,
            bottom=0.00, 
            top=0.89
        )
        # --------------------------------

        H = self.H

        if H is None or "pos" not in next(iter(H.nodes.values()), {}):
            raise RuntimeError("Call select() and layout() first.")
        if H.number_of_edges() == 0:
            raise RuntimeError("The selected users have no links between them.")

        # --- FIGURE LAYOUT
        #   Two columns: the graph on the left and a narrow column holding all of the legends on the right.
        #   The legend column has a fixed width, so the graph gets all of the remaining space.
        fig = plt.figure(figsize=figsize)
        usableWidth = figsize[0] * (margins["right"] - margins["left"])
        gs = fig.add_gridspec(1, 2, width_ratios=[usableWidth - legendWidth, legendWidth], wspace=0, **margins)
        ax = fig.add_subplot(gs[0])
        lax = fig.add_subplot(gs[1])
        lax.axis("off")

        # --- GET ATTRIBUTES AND PARAMETERS
        #   Required parameters for drawing the nodes, arrows and labels.
        (order, pos, color, rank, size, sizes) = self.__getNodeAttributes(H)

        # ----- DRAW THINGS -----
        # --- DRAW ARROWS
        #   Draw arrows using a shit ton of parameters.
        self.__drawArrows(H, ax, order, pos, color, rank, size, sizes)
        
        # --- DRAW NODES
        #   Draws the nodes (users) in the pattern defined in layout.
        self.__drawNodes(H, ax, order, pos, color, sizes)
 
        # --- DRAW NODE LABELS
        #   Draws the labels (user names) in the pattern defined in layout. 
        texts = self.__drawLabels(H, ax, order, pos)

        # ----- PLOT STUFF -----
        # --- INITIAL SETTINGS
        box = ax.get_position()
        xlim = ylim * (box.width * figsize[0]) / (box.height * figsize[1])
        ax.set_xlim(-xlim, xlim)
        ax.set_ylim(-ylim, ylim)
        ax.set_aspect("equal")
        ax.axis("off")

        # --- AUTOFIT
        self.__autoFit(ax, pos, size, texts, ylim, padding)

        # --- TITLE
        #   Print the title along with an automatic label that specifies if we are showing bloom levels or not.
        self.n_users = H.number_of_nodes()
        self.n_links = H.number_of_edges()
        ttl,sub = self.getTitle(titlepars)
        ttl = ttl if title is None else title
        bloom_label = {"none": "", "one": f"\nBloom level: {self.bloom_level}", "all": "\nall Bloom levels"}[self.mode]
    
        box = ax.get_position()
        cx = 0.5
        renderer = getattr(fig.canvas, "get_renderer", fig._get_renderer)()

        subtitle = fig.text(cx, box.y1 + 0.0075, f"{sub}{bloom_label}", ha="center", va="bottom", fontsize=subtitleFontSize)
        sub_top = subtitle.get_window_extent(renderer).y1 / fig.bbox.height
        fig.suptitle(ttl, fontsize=titleFontSize, fontweight="bold", x=cx, y=sub_top + 0.0075, va="bottom")

        # --- LEGENDS
        #   Draw all of the necessary legends, stacked in the column to the right of the graph. 
        #   This includes Node sizes, arrow widths, and bloom level representation (if applicable)
        self.__drawLegends(lax)

        saveDir = os.path.dirname(os.path.abspath(path))
        if not os.path.exists(saveDir):
            os.makedirs(saveDir)
        fig.savefig(path, dpi=200)
        if show:
            plt.show()
        plt.close(fig)

    # ------------------ run ------------------ 
    def run(self, graphpath="graph.png", metricpath="node_metrics.csv", show=True, title=None, titlepars=[]):
        self = self.load().select().analyze(path=metricpath)
        self.layout().draw(graphpath, show, title, titlepars)
        return self