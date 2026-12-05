from app.graph.nodes import review
from app.services.blog_format import build_draft, find_passage, to_global_numbers

SOURCES = [{"url": f"http://s{i}.com", "title": f"S{i}"} for i in range(1, 5)]


def test_view_renumbers_but_body_keeps_original_numbers():
    d = build_draft("A [3] B [1]", SOURCES)
    assert d["draft_body"] == "A [3] B [1]"
    assert d["cited_numbers"] == [3, 1]
    assert d["draft_markdown"].startswith("A [1] B [2]")
    assert "S3" in d["draft_markdown"] and "s2.com" not in d["draft_markdown"]


def test_selection_from_view_maps_back_to_body_numbers():
    body = "Intro [3] text. Next [1] bit."
    d = build_draft(body, SOURCES)
    passage = to_global_numbers("Intro [1] text.", d["cited_numbers"])
    assert passage == "Intro [3] text."
    assert find_passage(body, passage) == (0, len(passage))


def test_find_passage_tolerates_whitespace_differences():
    assert find_passage("One  two\nthree four.", "two three") is not None


def test_good_score_goes_to_human():
    assert review.route_after_evaluation({"evaluator_score": 0.9}) == "human_review"


def test_bad_score_auto_revises_while_loops_remain():
    state = {"evaluator_score": 0.5, "review_loop_count": 1}
    assert review.route_after_evaluation(state) == "auto_revise"


def test_bad_score_after_max_loops_goes_to_human():
    state = {"evaluator_score": 0.5, "review_loop_count": 3}
    assert review.route_after_evaluation(state) == "human_review"


def test_human_actions_are_routed():
    route = review.route_after_human
    assert route({"human_feedback": {"action": "approve"}}) == "generate_images"
    assert route({"human_feedback": {"action": "edit_selection"}}) == "apply_selection_edit"
    assert route({"human_feedback": {"action": "edit_prompt"}}) == "apply_prompt_edit"
    assert route({"human_feedback": {"action": "nonsense"}}) == "human_review"


def _state(selected):
    return {
        **build_draft("Intro [3] text. Next [1] bit.", SOURCES),
        "sources": SOURCES,
        "human_feedback": {"action": "edit_selection", "selected_text": selected, "comment": "shorter"},
    }


def test_selection_edit_replaces_only_that_passage(monkeypatch):
    monkeypatch.setattr(review, "_rewrite_selection", lambda s, p, c: "Short intro [3].")
    out = review.apply_selection_edit(_state("Intro [1] text."))
    assert out["draft_body"] == "Short intro [3]. Next [1] bit."


def test_selection_not_found_asks_the_user_again():
    out = review.apply_selection_edit(_state("this text is not in the blog"))
    assert out["review_notice"] and "draft_body" not in out