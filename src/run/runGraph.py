import main.basicGraph as basicGraph

fileName = "test"
bloom = "all"

tag = "python"
numQ = "1000"
users, links = 25, 40

g = basicGraph.BasicGraph(
        q_path=f"data/raw/{fileName}_Q.csv" if bloom is None else f"data/bloom/{fileName}_Q.csv", 
        a_path=f"data/raw/{fileName}_A.csv",
        bloom_level=bloom,
        nodes=users, 
        edges=links
    )

g.run(
    graphpath=f"outputs/images/{fileName}/Default.png" if bloom is None else f"outputs/images/{fileName}/{bloom}.png", 
    metricpath=f"outputs/graph_metrics/{fileName}_metrics.csv",
    show=True, 
    titlepars=[numQ,tag]
)