import pytest
from app.services.ai_service import AIServiceError, validate_questions


def valid_question():
    return {
        "topic": "Python functions",
        "question_text": "Which keyword defines a function?",
        "options": ["def", "class", "return", "import"],
        "correct_answer": "def",
        "explanation": "The def keyword starts a function definition.",
        "difficulty": "easy",
        "marks": 1,
    }


def test_valid_ai_question_payload_is_accepted():
    payload = {"questions": [valid_question()]}
    assert validate_questions(payload, 1) == payload


def test_wrong_question_count_is_rejected():
    with pytest.raises(AIServiceError):
        validate_questions({"questions": []}, 1)


def test_duplicate_options_are_rejected():
    question = valid_question()
    question["options"] = ["same", "same", "other", "fourth"]
    with pytest.raises(AIServiceError):
        validate_questions({"questions": [question]}, 1)


def test_answer_not_in_options_is_rejected():
    question = valid_question()
    question["correct_answer"] = "not an option"
    with pytest.raises(AIServiceError):
        validate_questions({"questions": [question]}, 1)
