from unittest.mock import patch

import pytest

from ru.hse.OperationResponse import OperationResponse as R
from ru.hse.client.ApiClient import ApiClient


@pytest.mark.parametrize("value", [42, -7, 0.125])
def test_java_number(value):
    wire = R(R.SUCCEED, value).to_result_string()
    result = R.from_string(wire)
    assert result.code == R.SUCCEED
    assert result.body == value


def test_nested_message():
    result = R.from_string("4|3|5|1|a|b")
    assert result.to_result_string() == "4|3|5|1|a|b"
    assert str(result.body) == "UNDEFINED ERROR[a|b]"


@pytest.mark.parametrize("wire", ["?", "0|2|!", "0|9|invalid", "0|1"])
def test_invalid_response(wire):
    assert R.from_string(wire).code == R.UNDEFINED_ERROR


def test_ping_retry():
    with patch("socket.create_connection", side_effect=OSError) as connect:
        assert not ApiClient("http://localhost:7000").ping("localhost", 2)
        assert connect.call_count == 2
