from interview_practice.backend.features.question_bank.store import BankQuestion, QuestionBank


def test_add_skips_duplicates_and_find_matches(tmp_path):
    bank = QuestionBank(tmp_path)
    q = BankQuestion("How does SwiftUI redraw?", role="Technical interviewer", job_keywords=["ios"])
    assert bank.add([q, q]) == 1
    assert bank.add([q]) == 0
    assert bank.find("Technical interviewer", "Mid", "Hard", "iOS / iOS Engineer") == [q]
    assert bank.find("HR", "Mid", "Hard", "iOS") == []


def test_seed_bank_loads():
    assert len(QuestionBank().all()) >= 40
