import os
import main.stackExchange as SE

API_KEY = os.getenv("SE_API_KEY")

fileName = "python_1m"

pse = SE.ParseSE(
    API_KEY, 
    tag="python", 
    max_questions=1_000_000, 
    start_page=1, 
    print_freq=10_000, 
    save_freq=50_000
)

questions, answers = pse.fetchPosts()

csv = SE.CSV()
csv.writeQuestions(
    questions, 
    f"data/raw/{fileName}_Q.csv"
)
csv.writeAnswers(
    answers, 
    f"data/raw/{fileName}_A.csv"
)
