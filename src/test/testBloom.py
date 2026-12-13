import pandas as pd
import pytest
 
pytest.importorskip("nltk")  # main.bloom imports main.text, which needs nltk
 
from main.bloom import BloomTaxonomy, Level  # noqa: E402
 
 
@pytest.fixture
def bt(bloom_dir):
    return BloomTaxonomy(dir=bloom_dir)
 
 
def test_level_loads_and_cleans_verbs():
    data = {"Levels": {"Remembering": {"verbs": {"verbs": ["Define!"], "weight": 1.5}}}}
    assert Level("Remembering", data).VERB_SETS == [(["define"], 1.5)]
 
 
def test_scores_are_hits_times_weight(bt):
    score = bt.getScores("Define define the term", weight=2.0)
    assert score["Remembering"] == 4.0
    assert sum(score.values()) == 4.0
 
 
def test_classify_picks_highest_scoring_level(bt):
    assert bt.classifyQuestion("How do I create a function", "").name == "Creating"
 
 
def test_title_counts_more_than_body(bt):
    # title "define" = 2.0 vs body "evaluate" = 1.0
    assert bt.classifyQuestion("define", "evaluate").name == "Remembering"
 
 
def test_no_matching_verbs_gives_default_level(bt):
    assert bt.classifyQuestion("Why is this slow", "").name == "Understanding"
 
 
def test_label_questions_writes_labelled_csv_and_stats(bt, tmp_path):
    src, out, stats = tmp_path / "q.csv", tmp_path / "bq.csv", tmp_path / "s.csv"
    pd.DataFrame([
        {"question_id": 1, "title": "create a function", "body": ""},
        {"question_id": 2, "title": "define recursion", "body": ""},
        {"question_id": 3, "title": "why is this slow", "body": ""},
    ]).to_csv(src, index=False)
 
    bt.labelQuestions(str(src), str(out), stats_path=str(stats))
 
    assert pd.read_csv(out)["bloom_level"].tolist() == ["Creating", "Remembering", "Understanding"]
    assert pd.read_csv(stats)["questions"].sum() == 3
 
 
def test_label_questions_stats_cover_every_chunk(bt, tmp_path):
    # 5 rows read 2 at a time -> three chunks; the stats must count all 5, not just the last chunk
    src, stats = tmp_path / "q.csv", tmp_path / "s.csv"
    pd.DataFrame([{"question_id": i, "title": "define it", "body": ""} for i in range(5)]).to_csv(src, index=False)
 
    bt.labelQuestions(str(src), str(tmp_path / "bq.csv"), chunkSize=2, stats_path=str(stats))
 
    s = pd.read_csv(stats).set_index("levels")
    assert s["questions"].sum() == 5
    assert s.loc["Remembering", "questions"] == 5
    assert s.loc["Remembering", "share"] == pytest.approx(1.0)
    assert len(pd.read_csv(tmp_path / "bq.csv")) == 5
 
 
if __name__ == "__main__":      # lets you press Run on this file directly
    pytest.main([__file__, "-v"])
 