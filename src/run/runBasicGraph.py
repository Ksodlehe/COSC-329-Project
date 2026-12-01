import main.basicGraph as basicGraph

bloom_levels = [None, "Remembering", "Understanding", "Applying", "Analyzing", "Evaluating", "Creating"]    

fileName = "python_10k"
numQ = "10_000"

users = 25
links_all = 40
links_blm = 40

tag = "python"

titlepars = [numQ, tag]

def run(bloom, links):
    g = basicGraph.BasicGraph(
            q_path=f"data/raw/{fileName}_Q.csv" if bloom is None else f"data/bloom/{fileName}_Q.csv", 
            a_path=f"data/raw/{fileName}_A.csv",
            bloom_level=bloom,
            nodes=users, 
            edges=links
        )
    g.run(
        graphpath=f"outputs/images/basic_graph/{fileName}/Default.png" if bloom is None else f"outputs/images/basic_graph/{fileName}/{bloom}.png", 
        metricpath=f"outputs/graph_metrics/{fileName}/Default.csv" if bloom is None else f"outputs/graph_metrics/{fileName}/{bloom}.csv",
        show=False, 
        titlepars=titlepars
    )
    
run("all", links_all)

for b in bloom_levels:
    run(b, links_blm)
