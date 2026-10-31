from main import basicGraph as basicGraph

fileName = "test"
bloom = "Remembering"

tag = "ds"
numQ = "100k"
users, links = 25, 45

if bloom is None:
    title = f"Who answers whom: Results from the {numQ} most popular #{tag} questions.\n(top {users} users, {links} strongest links)"
else:
     f"Who answers whom: Results from the {numQ} most popular #{tag} questions.\n(top {users} users, {links} strongest links)"

g = basicGraph.BasicGraph(
        q_path=f"data/raw/{fileName}_Q.csv" if bloom is None else f"data/bloom/{fileName}_Q.csv", 
        a_path=f"data/raw/{fileName}_A.csv",
        bloom_level=bloom,
        nodes=users, 
        edges=links
    )
g.run(
    path=f"outputs/images/{fileName}.png" if bloom is None else f"outputs/images/{fileName}_{bloom}.png", 
    show=True, 
    title=title
)