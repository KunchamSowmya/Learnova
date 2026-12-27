
import os
import json
import time
import re

from pathlib import Path
from dotenv import load_dotenv


# --------------------------------------------------
# ENVIRONMENT CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

MODEL_NAME = "gemini-3.5-flash-lite"

AI_DEMO_FALLBACK = (
    os.getenv("AI_DEMO_FALLBACK", "true").strip().lower()
    in ("true", "1", "yes")
)


# --------------------------------------------------
# CUSTOM ERROR
# --------------------------------------------------

class AIServiceError(Exception):
    """Raised when AI question generation fails safely."""
    pass


# --------------------------------------------------
# GEMINI CLIENT
# --------------------------------------------------

def get_gemini_client():

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise AIServiceError(
            "Gemini API key is not configured."
        )

    from google import genai
    return genai.Client(api_key=api_key)


# --------------------------------------------------
# VALIDATE AI QUESTIONS
# --------------------------------------------------

def validate_questions(data, expected_count):

    if not isinstance(data, dict):
        raise AIServiceError("Invalid AI response format.")

    questions = data.get("questions")

    if not isinstance(questions, list):
        raise AIServiceError(
            "AI response does not contain a valid question list."
        )

    if len(questions) != expected_count:
        raise AIServiceError(
            "AI generated an unexpected number of questions."
        )

    required_fields = [
        "topic",
        "question_text",
        "options",
        "correct_answer",
        "explanation",
        "difficulty",
        "marks"
    ]

    for question in questions:

        if not isinstance(question, dict):
            raise AIServiceError("Invalid question format.")

        for field in required_fields:
            if field not in question:
                raise AIServiceError(
                    f"AI question is missing the {field} field."
                )

        options = question["options"]

        if not isinstance(options, list) or len(options) != 4:
            raise AIServiceError(
                "Each question must have exactly four options."
            )

        if not all(
            isinstance(option, str) and option.strip()
            for option in options
        ):
            raise AIServiceError(
                "Question options must be non-empty strings."
            )

        if len(set(options)) != 4:
            raise AIServiceError(
                "Question options must be unique."
            )

        if question["correct_answer"] not in options:
            raise AIServiceError(
                "Correct answer must match one of the four options."
            )

        if (
            not isinstance(question["question_text"], str)
            or not question["question_text"].strip()
        ):
            raise AIServiceError(
                "Question text cannot be empty."
            )

        if (
            not isinstance(question["marks"], (int, float))
            or isinstance(question["marks"], bool)
            or question["marks"] <= 0
        ):
            raise AIServiceError(
                "Question marks must be greater than zero."
            )

        if not isinstance(question["topic"], str):
            raise AIServiceError("Invalid question topic.")

        if not isinstance(question["difficulty"], str):
            raise AIServiceError("Invalid question difficulty.")

        if not isinstance(question["explanation"], str):
            raise AIServiceError("Invalid question explanation.")

    return data


# --------------------------------------------------
# CHECK WHETHER AN ERROR IS TEMPORARY
# --------------------------------------------------

def is_temporary_error(error):

    error_name = type(error).__name__.lower()
    error_message = str(error).lower()

    temporary_indicators = [
        "timeout",
        "connection",
        "unavailable",
        "resourceexhausted",
        "ratelimit",
        "429",
        "500",
        "502",
        "503",
        "504",
        "internalservererror",
        "serviceunavailable"
    ]

    return any(
        indicator in error_name or indicator in error_message
        for indicator in temporary_indicators
    )


# --------------------------------------------------
# DEMO FALLBACK QUESTION GENERATOR
# --------------------------------------------------

def generate_demo_questions(
    topic: str,
    difficulty: str,
    number_of_questions: int
):

    templates = [
        {
            "question_text": (
                f"What is the main purpose of learning {topic}?"
            ),
            "correct_answer": (
                "To understand and apply its core concepts"
            ),
            "explanation": (
                "Understanding core concepts helps learners "
                "study and apply a subject."
            )
        },
        {
            "question_text": (
                f"Which approach is most useful when studying {topic}?"
            ),
            "correct_answer": (
                "Learn the fundamentals and practice regularly"
            ),
            "explanation": (
                "Learning fundamentals and practicing regularly "
                "helps build understanding."
            )
        },
        {
            "question_text": (
                f"What should a learner do when facing a problem "
                f"related to {topic}?"
            ),
            "correct_answer": (
                "Analyze the problem and apply relevant concepts"
            ),
            "explanation": (
                "Analyzing a problem helps identify the relevant "
                "concepts and an appropriate solution."
            )
        },
        {
            "question_text": (
                f"How can understanding of {topic} be improved?"
            ),
            "correct_answer": (
                "By combining theory with practical exercises"
            ),
            "explanation": (
                "Practical exercises reinforce theoretical knowledge."
            )
        },
        {
            "question_text": (
                f"Why is it important to understand the fundamentals "
                f"of {topic}?"
            ),
            "correct_answer": (
                "They provide a foundation for advanced concepts"
            ),
            "explanation": (
                "Fundamentals provide the foundation needed "
                "to understand more advanced concepts."
            )
        }
    ]

    questions = []

    for index in range(number_of_questions):

        template = templates[index % len(templates)]

        correct_answer = template["correct_answer"]

        questions.append({
            "topic": topic,
            "question_text": template["question_text"],
            "options": [
                correct_answer,
                "Ignore the underlying concepts",
                "Avoid practicing or reviewing",
                "Use unrelated information"
            ],
            "correct_answer": correct_answer,
            "explanation": (
                "DEMO FALLBACK QUESTION: "
                + template["explanation"]
                + " This question was created by the local demo "
                  "fallback, not by Gemini. Instructor review is required."
            ),
            "difficulty": difficulty,
            "marks": 1
        })

    return {
        "questions": questions,
        "generation_source": "demo_fallback",
        "is_demo_fallback": True
    }


# --------------------------------------------------
# MAIN AI QUESTION GENERATION FUNCTION
# --------------------------------------------------

def generate_questions(
    topic: str,
    difficulty: str,
    number_of_questions: int
):

    # Validate input
    if not isinstance(number_of_questions, int) or isinstance(
        number_of_questions, bool
    ):
        raise AIServiceError(
            "Question count must be a valid integer."
        )

    if not 1 <= number_of_questions <= 20:
        raise AIServiceError(
            "Question count must be between 1 and 20."
        )

    if not isinstance(topic, str) or not topic.strip():
        raise AIServiceError("Topic cannot be empty.")

    if len(topic.strip()) > 100:
        raise AIServiceError(
            "Topic must not exceed 100 characters."
        )

    if not isinstance(difficulty, str) or not difficulty.strip():
        raise AIServiceError("Difficulty cannot be empty.")

    if len(difficulty.strip()) > 30:
        raise AIServiceError(
            "Difficulty must not exceed 30 characters."
        )

    topic = topic.strip()
    difficulty = difficulty.strip()

    # Safe fallback when API key is unavailable
    if not os.getenv("GEMINI_API_KEY"):

        if AI_DEMO_FALLBACK:
            return generate_demo_questions(
                topic,
                difficulty,
                number_of_questions
            )

        raise AIServiceError(
            "Gemini API is not configured."
        )

    # AI prompt
    prompt = f"""
    Generate exactly {number_of_questions} multiple-choice questions.

    Topic: {topic}
    Difficulty: {difficulty}

    Requirements:
    - Generate educational questions relevant to the topic.
    - Each question must have exactly 4 unique options.
    - Only one option must be correct.
    - The correct_answer must exactly match one option.
    - Include a short explanation.
    - Each question must have 1 mark.
    - Return valid JSON only.

    Required JSON format:

    {{
        "questions": [
            {{
                "topic": "{topic}",
                "question_text": "Question here",
                "options": ["A", "B", "C", "D"],
                "correct_answer": "A",
                "explanation": "Explanation",
                "difficulty": "{difficulty}",
                "marks": 1
            }}
        ]
    }}
    """

    last_error = None

    # Retry temporary failures at most three times
    for attempt in range(3):

        try:

            client = get_gemini_client()

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config={
                    "response_mime_type": "application/json"
                }
            )

            if not response or not response.text:
                raise AIServiceError(
                    "Gemini returned an empty response."
                )

            response_text = response.text.strip()

            # Remove optional Markdown JSON code fences
            response_text = re.sub(
                r"^```(?:json)?\s*|\s*```$",
                "",
                response_text,
                flags=re.IGNORECASE
            ).strip()

            data = json.loads(response_text)

            validated_data = validate_questions(
                data,
                number_of_questions
            )

            return {
                "questions": validated_data["questions"],
                "generation_source": "gemini",
                "is_demo_fallback": False
            }

        except AIServiceError as error:
            last_error = error
            break

        except json.JSONDecodeError as error:
            last_error = error

        except Exception as error:
            last_error = error

            # Do not retry permanent errors
            if not is_temporary_error(error):
                break

        # Wait before retrying temporary failures
        if attempt < 2 and is_temporary_error(last_error):
            time.sleep(attempt + 1)

        else:
            break

    # Use demo fallback only when explicitly enabled
    if AI_DEMO_FALLBACK:

        return generate_demo_questions(
            topic,
            difficulty,
            number_of_questions
        )

    raise AIServiceError(
        "Question generation is temporarily unavailable. "
        "Please try again later."
    ) from last_error
