import json

import pytest
from test_text_to_spec import fake_model

from vlm.theme_critic import CHECKS, judge


def reply(**low: int) -> str:
    return json.dumps({check: 4 for check in CHECKS} | low | {"reason": "because"})


def test_an_image_passes_when_every_check_is_high_enough():
    complete, calls = fake_model(reply())
    passed, scores, reason = judge(b"png", complete)
    assert passed and set(scores) == set(CHECKS) and reason == "because"
    assert calls[0][0]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_one_low_check_fails_the_image():
    complete, _ = fake_model(reply(calm=2))
    assert judge(b"png", complete)[0] is False


def test_an_unreadable_reply_raises():
    complete, _ = fake_model("sorry, I cannot score this")
    with pytest.raises(ValueError):
        judge(b"png", complete)
