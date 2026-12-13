import base64

import javaobj
import pytest

from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse

# Produced independently by Java 17 ObjectOutputStream (Long(123), Double(12.5)).
JAVA_LONG = "aced00057372000e6a6176612e6c616e672e4c6f6e673b8be490cc8f23df0200014a000576616c7565787200106a6176612e6c616e672e4e756d62657286ac951d0b94e08b0200007870000000000000007b"
JAVA_DOUBLE = "aced0005737200106a6176612e6c616e672e446f75626c6580b3c24a296bfb0402000144000576616c7565787200106a6176612e6c616e672e4e756d62657286ac951d0b94e08b02000078704029000000000000"


@pytest.mark.parametrize("wire,value", [(JAVA_LONG, 123), (JAVA_DOUBLE, 12.5)])
def test_reads_java_generated_numbers(wire, value):
    encoded = base64.b64encode(bytes.fromhex(wire)).decode("ascii")
    response = OperationResponse.from_string(f"0|2|{encoded}")
    assert response.code == OperationResponse.SUCCEED
    assert type(response.body) is type(value)
    assert response.body == value


@pytest.mark.parametrize("value", [0, -1, 2**63 - 1, -(2**63), 0.0, -12.5, 1.25])
def test_serialisation_is_readable_by_independent_javaobj_decoder(value):
    wire = OperationResponse(0, value).to_result_string().split("|", 2)[2]
    decoded = javaobj.loads(base64.b64decode(wire))
    assert decoded.value == value


@pytest.mark.parametrize(
    "wire", ["", "-1", "bad", "0|2", "0|9|body", "0|2|invalid!", "0|2|YWJjZA=="]
)
def test_malformed_responses_are_reported(wire):
    response = OperationResponse.from_string(wire)
    assert response.code == OperationResponse.UNDEFINED_ERROR
    assert response.body == wire


@pytest.mark.parametrize("body", [None, "text|with|pipes", OperationResponse(7, 12.5)])
def test_response_round_trip(body):
    original = OperationResponse(0, body)
    restored = OperationResponse.from_string(original.to_result_string())
    assert restored.to_result_string() == original.to_result_string()


def test_exception_text_and_wire_format():
    response = OperationResponse(OperationResponse.NO_MONEY, 12.5)
    exception = OperationException(response)
    assert str(exception) == "NOT ENOUGH MONEYS ON BALANCE[12.5]"
    assert exception.to_result_string() == response.to_result_string()


@pytest.mark.parametrize("body", [True, [], {"arbitrary": "object"}])
def test_arbitrary_objects_cannot_be_serialised(body):
    with pytest.raises(ValueError):
        OperationResponse(0, body).to_result_string()
