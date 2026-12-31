import json

import pytest

import ai
import rubric
from catalog import ROLES, TECH, CODING

SAMPLES = [
    ("abstraction", "Explain abstraction and give an example.",
     "Abstraction hides internal implementation details and shows only essential features. For example an ATM lets us withdraw money without knowing how transactions are processed."),
    ("Hash tables", TECH[0][1],
     "A hash table stores key-value pairs by using a hash function to map each key to an index. Collisions are handled using chaining or open addressing. Searching takes O(1) time on average."),
    ("Databases", TECH[1][1],
     "I would add an index to a frequently searched column used in WHERE, JOIN or ORDER BY. I would check the execution plan and benchmark the query before and after, considering additional storage and write overhead."),
    ("HTTP", TECH[2][1],
     "I would design an idempotent API so that repeating the same request produces the same intended effect without duplicate changes. I would use idempotency keys, unique database constraints, and store the original response to handle repeated requests safely."),
    ("Testing", TECH[3][1],
     "Before releasing a new endpoint, I would test input validation, authentication, authorization, valid and invalid requests, error handling, response status codes, database integration, and performance. I would also perform unit, integration, and regression testing."),
]

def score(detail):
    return sum(detail["criteria"].values()) / 5

@pytest.mark.parametrize("topic,prompt,answer", SAMPLES)
def test_concept_rubric_reward_relevant_paraphrases(topic,prompt,answer):
    question = {"topic":topic,"prompt":prompt,"hint":"Give an example.","sample":"Short legacy sample."}
    good = rubric.assess(question, answer, "Technical")
    unrelated = rubric.assess(question, "A bicycle has two wheels and is used for transport.", "Technical")
    assert score(good) >= 7.0
    assert score(good) > score(unrelated)+4
    assert len(good["sample"]) >= 120
    assert all(0 <= value <= 10 for value in good["criteria"].values())
    assert score(rubric.assess(question, "", "Technical", True)) == 0

def test_all_topics_have_authored_rubrics():
    assert all(topic.lower() in rubric.RUBRICS for topic,_ in ROLES.values())
    assert all(topic.lower() in rubric.RUBRICS for topic,_,_ in TECH)
    assert all(topic.lower() in rubric.CODING_GROUPS for topic,_,_ in CODING)

def test_obvious_negative_and_keyword_stuffing():
    q={"topic":"Hash tables","prompt":TECH[0][1],"hint":"Example","sample":TECH[0][2]}
    negative = rubric.assess(q, "The table does not use hashing.", "Technical")
    assert "hashing" in negative["weaknesses"][0]
    stuffed = rubric.assess(q, "hashing bucket lookup collision O(1) "*10, "Technical")
    assert score(stuffed) <= 4
    assert score(rubric.assess(q, "hashing bucket lookup collision O(1)", "Technical")) <= 6

def test_legacy_or_custom_reference_not_misidentified():
    q={"topic":"abstraction","prompt":"Custom prompt","hint":"Other hint","sample":"Custom explanation about indexing."}
    d=rubric.assess(q,"Abstraction hides implementation details and exposes essential behavior.", "Technical", curated=False)
    assert d["sample"] == q["sample"]
    assert score(d) <= 6

def test_partial_feedback_rejected_and_scores_not_trusted():
    question={"topic":"abstraction","prompt":"Explain abstraction.","sample":"Hide implementation details."}
    fallback=rubric.assess({**question,"hint":"Example"},"Abstraction exposes a clear interface.","Technical")
    for text in ["Your answer is correct but you should", "Partial model response: Your answer is correct.",
                 "Hide implementation details.", "A rectangle has four sides.", "Your answer is correct. Add an example of a rectangle."]:
        assert ai.browser_coaching(json.dumps({"coaching":text}),fallback,question)[1]=="Rubric feedback"
    accepted,source=ai.browser_coaching(json.dumps({"coaching":"Your answer should mention hidden implementation details.",
        "criteria":dict.fromkeys(ai.CRITERIA, 10)}),fallback,question)
    assert source=="AI coaching + rubric score"
    assert accepted["criteria"]==fallback["criteria"]
