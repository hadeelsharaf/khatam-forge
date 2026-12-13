import json

from test_spec import VALID, spec_with

from vlm.photo_to_spec import photo_to_spec
from vlm.text_to_spec import text_to_spec


def fake_model(*replies: str):
    """A stand-in for the model: gives the replies in order and records each call."""
    calls = []

    def complete(system: str, messages: list[dict]) -> str:
        calls.append(list(messages))
        return replies[len(calls) - 1]

    return complete, calls


def test_valid_reply_needs_one_call():
    complete, calls = fake_model(json.dumps(VALID))
    spec, attempts = text_to_spec("calm khatam", complete)
    assert spec.star.points == 8
    assert attempts == len(calls) == 1


def test_json_inside_a_code_fence_is_accepted():
    complete, _ = fake_model(f"```json\n{json.dumps(VALID)}\n```")
    spec, _ = text_to_spec("calm khatam", complete)
    assert spec.tiling == "square"


def test_invalid_reply_is_retried_with_the_error():
    bad = json.dumps(spec_with(tiling="hex"))  # 8-point star on a hex grid
    complete, calls = fake_model(bad, json.dumps(VALID))
    spec, attempts = text_to_spec("calm khatam", complete)
    assert spec is not None and attempts == 2
    assert "hex allows [6, 12]" in calls[1][-1]["content"]


def test_gives_up_after_one_retry():
    complete, calls = fake_model("not json", "still not json")
    spec, attempts = text_to_spec("calm khatam", complete)
    assert spec is None
    assert attempts == len(calls) == 2


def test_photo_is_sent_as_a_base64_image(tmp_path):
    photo = tmp_path / "tile.png"
    photo.write_bytes(b"fake image")
    complete, calls = fake_model(json.dumps(VALID))
    spec, _ = photo_to_spec(photo, complete)
    image = calls[0][0]["content"][1]["image_url"]["url"]
    assert spec is not None
    assert image == "data:image/png;base64,ZmFrZSBpbWFnZQ=="
