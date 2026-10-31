 
class UserNode:
    """A single user. Connection details come from the graph, so they never go out of date."""
 
    def __init__(self, user_id, name, questions_asked, answers_given, graph):
        self.id = user_id
        self.name = name
        self.questions_asked = questions_asked
        self.answers_given = answers_given      # includes answers to their own questions
        self.graph = graph                      # the full networkx DiGraph
 
    # ---------- identity ----------
    @property
    def activity(self):
        """Questioning plus answering activity; drives node size and ranking."""
        return self.questions_asked + self.answers_given
 
    @property
    def label(self):
        return self.name or str(self.id)
 
    # ---------- connections ----------
    @property
    def partners(self):
        """Ids of every user this one has answered or been answered by."""
        return set(self.graph.successors(self.id)) | set(self.graph.predecessors(self.id))
 
    @property
    def out_weight(self):
        """Total questions this user answered for others."""
        return self.graph.out_degree(self.id, weight="weight")
 
    @property
    def in_weight(self):
        """Total of this user's questions that others answered."""
        return self.graph.in_degree(self.id, weight="weight")
 
    @property
    def strength(self):
        return self.graph.degree(self.id, weight="weight")
 
    def weight_to(self, other_id):
        """Questions this user answered for other_id."""
        return self.graph.get_edge_data(self.id, other_id, default={}).get("weight", 0)
 
    def weight_from(self, other_id):
        """Questions other_id answered for this user."""
        return self.graph.get_edge_data(other_id, self.id, default={}).get("weight", 0)
 
    def top_partners(self, k=5):
        """The k users this one interacts with most: (id, answered for them, answered by them)."""
        rows = [(p, self.weight_to(p), self.weight_from(p)) for p in self.partners]
        return sorted(rows, key=lambda r: r[1] + r[2], reverse=True)[:k]
 
    def __repr__(self):
        return (f"UserNode(id={self.id}, name={self.name!r}, asked={self.questions_asked}, "
                f"answered={self.answers_given}, partners={len(self.partners)})")