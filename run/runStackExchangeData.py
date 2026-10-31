import os
from main import stackExchange as SE

API_KEY = os.getenv("SE_API_KEY")

fileName = "test"

pse = SE.ParseSE(
    API_KEY, 
    tag="python", 
    max_questions=1000, 
    start_page=1, 
    print_freq=1000, 
    save_freq=50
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
