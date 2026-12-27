import pytest
from fastapi import HTTPException

from backend.ai.client import _extract_output_text, _parse_sse
from backend.learning.assessment import CodeGrade, TraceGrade, WrittenReview
from backend.learning.study import Evaluation, Puzzle


@pytest.mark.parametrize(
    "rubric", [CodeGrade, TraceGrade, WrittenReview, Evaluation, Puzzle]
)
def test_structured_outputs_have_closed_schemas(rubric):
    schema = rubric.model_json_schema()
    for obj in [schema, *schema.get("$defs", {}).values()]:
        assert obj["additionalProperties"] is False
        assert set(obj["required"]) == set(obj["properties"])


@pytest.mark.parametrize("ending", ["", "\n", "\r\n\r\ndata: [DONE]\r\n"])
def test_multiline_output_at_end_of_stream(ending):
    stream = (
        ': heartbeat\r\n\r\ndata: {"type":"response.completed",\r\n'
        'data: "response":{"status":"completed","output":[{"type":"message",'
        '"content":[{"type":"output_text","text":"ok"}]}]}}'
    )
    assert _extract_output_text(_parse_sse(stream + ending)) == "ok"


@pytest.mark.parametrize("stream", ["data: broken", "data: broken\n\n", "data: [DONE]"])
def test_invalid_or_missing_completion(stream):
    with pytest.raises(HTTPException) as error:
        _extract_output_text(_parse_sse(stream))
    assert error.value.status_code == 502
