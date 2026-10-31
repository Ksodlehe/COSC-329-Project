from main import bloom as bloom
import pandas as pd

fileName = "test"
outAppend = ""

bl = bloom.BloomTaxonomy(
    stem="fast"
    )
df = bl.labelQuestions(
    q_path=f"data/raw/{fileName}_Q.csv",
    out_path=f"data/bloom/{fileName}{outAppend}_Q.csv", 
    stats_path=f"outputs/bloom_stats/{fileName}{outAppend}.csv",
    keepText=True, 
    chunkSize=50_000
    )

#df = pd.read_csv("csv/bloom_ds_questions.csv")