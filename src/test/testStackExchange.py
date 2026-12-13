import csv
import json
 
import pytest
 
requests = pytest.importorskip("requests")
 
from main.stackExchange import CSV, ParseSE  # noqa: E402
 
 
def make_question(question_id=1, owner=None):
    """A question shaped like the Stack Exchange API's JSON, with one good and one deleted-user answer."""
    return {
        "question_id": question_id,
        "owner": {"user_id": 10, "display_name": "Alice"} if owner is None else owner,
        "title": "What&#39;s a decorator?",
        "body": "<p>Hi, <b>there</b></p>",
        "score": 5,
        "answer_count": 2,
        "creation_date": 1700000000,
        "answers": [
            {"answer_id": 1, "score": 3, "is_accepted": True,
             "owner": {"user_id": 20, "display_name": "Bob"}},
            {"answer_id": 2, "score": 1, "is_accepted": False,
             "owner": {"display_name": "deleted user"}},
        ],
    }
 
 
@pytest.fixture
def se():
    return ParseSE(key=None)
 
 
def test_clean_text_removes_tags_entities_and_commas(se):
    assert se._ParseSE__cleanText("<p>Hello,&nbsp;world &amp; <b>co</b></p>") == "Hello world & co"
 
 
def test_get_question_extracts_and_cleans_fields(se):
    q = se._ParseSE__getQuestion(make_question())
    assert q["asker_id"] == 10
    assert q["title"] == "What's a decorator?"
    assert q["body"] == "Hi there"
    assert q["accepted_answer_id"] == -1          # default when nothing was accepted
 
 
def test_posts_by_deleted_users_are_skipped(se):
    assert se._ParseSE__getQuestion(make_question(owner={"display_name": "gone"})) is None
    question, answers = se._ParseSE__parsePost(make_question())
    assert [a["answerer_id"] for a in answers] == [20]    # the deleted answerer is dropped
 
 
@pytest.mark.xfail(reason="Known bug from the README: display names keep their HTML entities.")
def test_display_names_are_decoded(se):
    q = se._ParseSE__getQuestion(make_question(owner={"user_id": 1, "display_name": "Tom &amp; Jerry"}))
    assert q["asker_name"] == "Tom & Jerry"
 
 
class FakeResponse:
    def __init__(self, payload, ok=True):
        self._payload, self.ok, self.text = payload, ok, json.dumps(payload)
 
    def json(self):
        return self._payload
 
    def raise_for_status(self):
        raise requests.HTTPError("fake error")
 
 
def test_api_get_returns_json_and_adds_site_and_key(monkeypatch):
    seen = {}
 
    def fake_get(url, params, timeout):
        seen.update(params=params)
        return FakeResponse({"items": [1]})
 
    monkeypatch.setattr("time.sleep", lambda s: None)
    monkeypatch.setattr(requests, "get", fake_get)
    assert ParseSE(key="KEY")._ParseSE__apiGet("/questions", {}) == {"items": [1]}
    assert seen["params"]["site"] == "stackoverflow"
    assert seen["params"]["key"] == "KEY"
 
 
def test_api_get_stops_when_daily_limit_is_hit(monkeypatch):
    body = {"error_name": "throttle_violation", "error_message": "more requests available in 3600 seconds"}
    monkeypatch.setattr("time.sleep", lambda s: None)
    monkeypatch.setattr(requests, "get", lambda url, params, timeout: FakeResponse(body, ok=False))
    with pytest.raises(RuntimeError):
        ParseSE(key=None)._ParseSE__apiGet("/questions", {})
 
 
def test_fetch_posts_walks_pages_and_stops_at_the_limit(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "temp").mkdir()                    # where the checkpoint file is written
    pages = {
        1: {"items": [make_question(i) for i in (1, 2, 3)], "has_more": True},
        2: {"items": [make_question(i) for i in (4, 5, 6)], "has_more": False},
    }
    monkeypatch.setattr(ParseSE, "_ParseSE__getData", lambda self, tag, page: pages[page])
 
    questions, answers = ParseSE(key=None, max_questions=5).fetchPosts()
 
    assert [q["question_id"] for q in questions] == [1, 2, 3, 4, 5]
    assert len(answers) == 5
 
 
def test_csv_writer_round_trip(tmp_path):
    rows = [{"question_id": 1, "asker_id": 10, "asker_name": "Alice", "title": "Hi, there",
             "body": "b", "score": 3, "answer_count": 1, "accepted_answer_id": -1, "creation_date": 1}]
    path = tmp_path / "new_folder" / "q.csv"       # folder is created automatically
    CSV().writeQuestions(rows, str(path))
    with open(path, newline="", encoding="utf-8") as f:
        out = list(csv.DictReader(f))
    assert list(out[0]) == CSV.QUESTION_FIELDS
    assert out[0]["title"] == "Hi, there"
 
 
if __name__ == "__main__":      # lets you press Run on this file directly
    pytest.main([__file__, "-v"])
 