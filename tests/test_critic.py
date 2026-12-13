import json

from test_spec import VALID, spec_with
from test_text_to_spec import fake_model

from patterns.spec import PatternSpec
from vlm.critic import refine

START = PatternSpec.model_validate(VALID)


def reply(score: int, spec: dict | None) -> str:
    return json.dumps({"score": score, "reason": "because", "spec": spec})


def test_loop_stops_when_the_critic_keeps_the_spec():
    complete, calls = fake_model(reply(5, spec_with(density=6)), reply(8, None))
    history = refine("calm khatam", START, complete)
    assert [score for _, score, _ in history] == [5, 8]
    assert history[1][0].density == 6
    assert len(calls) == 2
    assert calls[0][0]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_loop_stops_after_three_changes():
    complete, calls = fake_model(*(reply(5, spec_with(density=d)) for d in (5, 6, 7, 8, 9)))
    history = refine("calm khatam", START, complete)
    assert len(history) == len(calls) == 4
    assert history[-1][0].density == 7


def test_invalid_suggestion_or_unreadable_reply_ends_the_loop():
    complete, _ = fake_model(reply(6, spec_with(tiling="hex")))  # 8-point star on a hex grid
    assert [score for _, score, _ in refine("calm khatam", START, complete)] == [6]
    complete, _ = fake_model("sorry, I cannot score this")
    assert refine("calm khatam", START, complete) == []


def test_the_critic_cannot_change_the_canvas():
    complete, _ = fake_model(reply(5, spec_with(density=6, canvas={"width": 50, "height": 50})), reply(7, None))
    history = refine("calm khatam", START, complete)
    assert history[1][0].canvas == START.canvas
