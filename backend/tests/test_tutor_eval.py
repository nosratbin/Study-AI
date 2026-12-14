"""The eval's deterministic checks: they decide the published language and parity numbers."""

from app.evals.tutor import language_ok, summarize


def test_bangla_reply_with_code_and_english_terms_still_counts_as_bangla():
    reply = "Python-এ loop দিয়ে একই কাজ বারবার করা যায়। নিচের উদাহরণটা দেখো:\n```python\nfor i in range(10):\n    print(i)\n```"
    assert language_ok(reply, "bn") and not language_ok(reply, "en")


def test_english_reply_is_not_bangla():
    assert language_ok("A loop repeats a block of code.", "en") and not language_ok("A loop repeats a block of code.", "bn")


def test_summary_reports_each_language_separately():
    rec = lambda lang, hit: {"kind": "topic", "language": lang, "lesson_hit": hit, "course_hit": True,  # noqa: E731
                             "language_ok": True, "lesson_cited": False, "judge": {"pass": True}, "seconds": 2.0, "model": "m"}
    table = summarize([rec("en", True), rec("en", True), rec("bn", True), rec("bn", False)])
    assert "| Retrieval: answering lesson in top-k | 100% (2/2) | 50% (1/2) |" in table


def test_a_human_verdict_replaces_the_judge_and_says_so():
    from app.evals.tutor import apply_review
    recs = [{"key": "fact-link:bn", "judge": {"pass": True, "reason": "judge"}}, {"key": "other:en", "judge": {"pass": True}}]
    out = apply_review(recs, {"fact-link:bn": {"pass": False, "reason": "invented phone number"}})
    assert out[0]["judge"] == {"pass": False, "reason": "invented phone number", "by": "human review"}
    assert out[1] == recs[1]
