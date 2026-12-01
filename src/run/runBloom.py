import main.bloom as bloom

fileName = "python_10k"

bl = bloom.BloomTaxonomy(
    stem="fast"
    )
df = bl.labelQuestions(
    q_path=f"data/raw/{fileName}_Q.csv",
    out_path=f"data/bloom/{fileName}_Q.csv", 
    stats_path=f"outputs/bloom_stats/{fileName}.csv",
    keepText=True, 
    chunkSize=50_000
    )

#df = pd.read_csv("csv/bloom_ds_questions.csv")