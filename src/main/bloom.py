import os
import re
from tkinter.font import names
import pandas as pd
import json
from main.text import Clean as cl 
from collections import Counter

_TOKEN = re.compile(r"[a-z']+")

class Level:
    VERB_SETS = []
    def __init__(self, name, json_defaults=None, stem=False):
        self.name = name
        self.cues = {}
        self.stem = stem

        if not json_defaults is None:
            self.__setVerbs(json_defaults)

    def __setVerbs(self, data):
        lvl = data["Levels"][str(self.name)]
        if self.stem is False:
            verbs = list(map(cl.cleanText, lvl["verbs"]["verbs"]))
        else:
            verbs = list(map(cl.cleanAndStem, lvl["verbs"]["verbs"]))

        verb_w = lvl["verbs"]["weight"]
        self.VERB_SETS = [(verbs, verb_w)]

    def addVerbs(self, verbs, weight):
        self.VERB_SETS.append((verbs, weight))
        return self.VERB_SETS
        
class BloomTaxonomy:

    TITLE_WEIGHT = 1.0
    BODY_WEIGHT = 0.5

    def __init__(self, dir="", stem=False):
        self.DIR = dir
        self.stem = stem
        self.__loadDefaults()
        return

    def __loadDefaults(self):
        with open(self.DIR + "bloom.json", "r") as file:
            data = json.load(file)
        
        self.REMEMBERING = Level("Remembering", data, self.stem) # BT1
        self.UNDERSTANDING = Level("Understanding", data, self.stem) # BT2
        self.APPLYING = Level("Applying", data, self.stem) # BT3
        self.ANALYZING = Level("Analyzing", data, self.stem) # BT4
        self.EVALUATING = Level("Evaluating", data, self.stem) # BT5
        self.CREATING = Level("Creating", data, self.stem) # BT6
        
        self.LEVELS = [self.REMEMBERING, self.UNDERSTANDING, self.APPLYING, self.ANALYZING, self.EVALUATING, self.CREATING]
        
        self.DEFAULT_CLASSIFICATION = self.UNDERSTANDING

        self.TITLE_WEIGHT = data["Title"]["weight"]
        self.TITLE_LENGTH = data["Title"]["length"]
        self.BODY_WEIGHT = data["Body"]["weight"]
        self.BODY_LENGTH = data["Body"]["length"]

    def __getLevelOfToken(self, token):
        for level in self.LEVELS:
            for verb_sets in level.VERB_SETS:
                verbs, verb_w = verb_sets
                if token in verbs:
                    return (level, verb_w)
        return (None, None)

    def getScores(self, text, weight):
        text = cl.cleanText(text)
        if self.stem == "fast":
            tokens = [cl.fastLemma(token) for token in _TOKEN.findall(text)]
        else:
            if self.stem:
                text = cl.stemText(text)
            tokens = _TOKEN.findall(text)
        
        
        score = {l.name: 0.0 for l in self.LEVELS}
        for token in tokens:
            level, hit_w = self.__getLevelOfToken(token)
            if not level or not hit_w: 
                continue
            score[level.name] += weight * hit_w

        return score

    def classifyQuestion(self, title, body):
        totalScore = {l.name: 0.0 for l in self.LEVELS}

        titleScore = self.getScores(title, self.TITLE_WEIGHT)    
        bodyScore = self.getScores(body, self.BODY_WEIGHT)      
        for lvl in totalScore:
            totalScore[lvl] = bodyScore[lvl] + titleScore[lvl]
        
        best = round(max(totalScore.values()), 6)
        if best == 0:
            return self.DEFAULT_CLASSIFICATION
        winner = [lvl for lvl in self.LEVELS if round(totalScore[lvl.name], 6) == best][-1]
        return winner

    def __makeDir(self, path):
        saveDir = os.path.dirname(os.path.abspath(path))
        if not os.path.exists(saveDir):
            os.makedirs(saveDir)

    def labelQuestions(self, q_path="csv/questions.csv", out_path="csv/bloom_questions.csv", chunkSize=50_000, keepText=False, stats_path="bloom_data.csv"):
        self.__makeDir(out_path)    
        names = [level.name for level in self.LEVELS]
        counts = Counter()      # running total of questions per level, across every chunk
        total = 0
        chunk = None
        reader = pd.read_csv(q_path, chunksize=chunkSize, dtype=str, keep_default_na=False)
        for chunk in reader:
            if total == 0 and "title" not in chunk.columns:
                raise ValueError("The questions CSV needs a 'title' column (and ideally 'body'): "
                                 "re-run the fetch with the question text included.")
 
            titles = chunk["title"].str[:self.TITLE_LENGTH].tolist()
            bodies = (chunk["body"].str[:self.BODY_LENGTH].tolist() if "body" in chunk.columns
                      else [""] * len(chunk))
            
            levels = []
            for i, (title, body) in enumerate(zip(titles, bodies), start=1):
                levels.append(self.classifyQuestion(title, body).name)
                if i % 10000 == 0:
                    print(f"labelled {i} of {len(chunk)}")

            chunk["bloom_level"] = levels
            counts.update(levels)
            chunk.to_csv(out_path, mode="w" if total == 0 else "a", header=(total == 0), index=False)
            
            total += len(chunk)
            print(f"- Total labelled: {total}")

        questions = [counts[name] for name in names]    # level order; 0 for levels that never won
        shares = [round(c / total, 3) if total else 0.0 for c in questions]

        self.__makeDir(stats_path)
        pd.DataFrame({"levels": names, "questions": questions, "share": shares}).to_csv(stats_path, mode="w", index=False)

        print(f"saved {total} rows to {out_path}")
        return chunk

 

    