import csv
import time
import requests
import re
import html
import os
import pickle

# ---------- config ----------
class ParseSE:
    TAG = "python"
    MAX_QUESTIONS = 100
    API_KEY = None
    SITE = "stackoverflow"
    BASE = "https://api.stackexchange.com/2.3"
    START_PAGE = 1
    PAGE_SIZE = MAX_QUESTIONS if MAX_QUESTIONS < 100 else 100
    END_PAGE = 0
    PRINT_FREQUENCY = 100
    SAVE_FREQUENCY = 25
    MIN_INTERVAL = 0.15
    TEMP_FILE_DIR = "temp"
        
    def __init__(self,  key, tag=None, max_questions=None, start_page=None, print_freq=100, save_freq=25):
        self.API_KEY = key
        self._next_ok = 0.0
        if not tag is None:
            self.TAG = tag
        if not max_questions is None:
            self.MAX_QUESTIONS = max_questions  
        if not start_page is None:
            self.START_PAGE = start_page 
        self.PRINT_FREQUENCY = print_freq
        self.SAVE_FREQUENCY = save_freq
    

    def __apiGet(self, endpoint, params, retries=6):
        params = dict(params)
        if not endpoint.startswith("/filters"):
            params["site"] = self.SITE
        if self.API_KEY:
            params["key"] = self.API_KEY

        for attempt in range(retries):
            wait = self._next_ok - time.time()
            if wait > 0:
                time.sleep(wait)

            r = requests.get(f"{self.BASE}{endpoint}", params=params, timeout=60)
            try:
                data = r.json()
            except ValueError:
                data = {}

            # honour the API's own wait if it sent one, and never go faster than MIN_INTERVAL
            self._next_ok = time.time() + max(self.MIN_INTERVAL, data.get("backoff", 0))
            if r.ok:
                return data

            if data.get("error_name") == "throttle_violation":
                message = data.get("error_message", "")
                if "more requests available in" in message:      # a daily limit: waiting here is pointless
                    raise RuntimeError(message)
                delay = min(30 * 2 ** attempt, 600)              # 30s, 60s, 120s ... capped at 10 min
                print(f"throttled ({message}); waiting {delay}s before retrying")
                self._next_ok = time.time() + delay
                continue

            print(r.text)
            r.raise_for_status()
        raise RuntimeError(f"Gave up on {endpoint}: still throttled after {retries} attempts")

    def __cleanText(self, text):
        if not text:
            return ""
        text = re.sub(r"<[^>]+>", " ", text) 
        text = html.unescape(text)
        text = text.replace(",", "") 
        return re.sub(r"\s+", " ", text).strip()

    def __makeFilter(self,):
        data = self.__apiGet("/filters/create", {
            "base": "default",
            "include": "question.answers;question.body",
            "unsafe": "false",
        })
        return data["items"][0]["filter"]

    def __getData(self,tag, page):
        filt = self.__makeFilter()
        data = self.__apiGet("/questions", {
                "tagged": tag,
                "sort": "votes",
                "order": "desc",
                "pagesize": self.PAGE_SIZE,
                "page": page,
                "filter": filt,
            })
        return data

    def __getQuestion(self,q):
        owner = q.get("owner") or {}

        asker_id = owner.get("user_id")
        asker_name = owner.get("display_name", "")
        accepted_id = q.get("accepted_answer_id") if not q.get("accepted_answer_id") is None else -1
        if asker_id is None:
            return None

        question = {
            "question_id": q["question_id"],
            "asker_id": asker_id,
            "asker_name": asker_name,
            "title": html.unescape(q.get("title", "")),
            "body": self.__cleanText(q.get("body", "")),
            "score": q["score"],
            "answer_count": q["answer_count"],
            "accepted_answer_id": accepted_id,
            "creation_date": q["creation_date"],
        }   
        return question

    def __getAnswer(self,q,a):
        qowner = q.get("owner") or {}
        
        asker_id = qowner.get("user_id")
        asker_name = qowner.get("display_name", "")

        aowner = a.get("owner") or {}
                
        answerer_id = aowner.get("user_id")
        answerer_name = aowner.get("display_name", "")

        if answerer_id is None:
            return None

        answer = {
            "answer_id": a["answer_id"],
            "question_id": q["question_id"],
            "answerer_id": answerer_id,
            "answerer_name": answerer_name,
            "asker_id": asker_id,
            "asker_name": asker_name,
            "score": a["score"],
            "is_accepted": a["is_accepted"],
        }
        return answer

    def __parsePost(self,q):
        question = self.__getQuestion(q)

        answers = []
        for a in q.get("answers", []):
            answer = self.__getAnswer(q,a)

            if answer is None:
                continue
            
            answers.append(answer)
        return (question, answers)
    
    def __save(self, questions, answers, page):
        path = f"{self.TEMP_FILE_DIR}/checkpoint_{self.TAG}.pkl"

        os.makedirs(self.TEMP_FILE_DIR, exist_ok=True)
        
        with open(path + ".tmp", "wb") as f:
            pickle.dump((questions, answers, page), f)
        os.replace(path + ".tmp", path)          # never leaves a half-written file

    def fetchPosts(self):
        questions = []
        answers = []
        page = self.START_PAGE

        path = f"{self.TEMP_FILE_DIR}/checkpoint_{self.TAG}.pkl"

        if os.path.exists(path):
            with open(path, "rb") as f:
                questions, answers, page = pickle.load(f)
            print(f"resuming at page {page} with {len(questions)} questions")

        try:
            while len(questions) < self.MAX_QUESTIONS:
                data = self.__getData(self.TAG, page)

                for item in data["items"]:
                    if len(questions) % self.PRINT_FREQUENCY == 0:
                        print("Current Question:", len(questions))

                    if len(questions) >= self.MAX_QUESTIONS:
                        break
                    question, q_answers = self.__parsePost(item)
                    if question is None:
                        continue
                    questions.append(question)
                    answers.extend(q_answers)
                
                if not data.get("has_more"):
                    break
                page += 1
                if page % self.SAVE_FREQUENCY == 0:
                    self.__save(questions, answers, page)
                    print(f"checkpoint made at page {page} with {len(questions)} questions")

            self.END_PAGE = page
        finally:
            self.__save(questions, answers, page)
            print(f"checkpoint made at page {page} with {len(questions)} questions")
        return questions, answers

class CSV:
    QUESTION_FIELDS = ["question_id", "asker_id", "asker_name", "title", "body",
                   "score", "answer_count", "accepted_answer_id", "creation_date"]

    ANSWER_FIELDS = ["answer_id", "question_id", "answerer_id", "answerer_name",
                    "asker_id", "asker_name", "score", "is_accepted"]

    def __init__(self):
        return
    
    def __writeCsv(self, path, rows, fieldnames):
        bad = [(i, r) for i, r in enumerate(rows) if not isinstance(r, dict)]
        
        saveDir = os.path.dirname(os.path.abspath(path))
        if not os.path.exists(saveDir):
            os.makedirs(saveDir)

        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)

    def writeQuestions(self, questions, path="questions.csv"):
        self.__writeCsv(path, questions, self.QUESTION_FIELDS)

    def writeAnswers(self, answers, path="answers.csv"):
        self.__writeCsv(path, answers, self.ANSWER_FIELDS)

