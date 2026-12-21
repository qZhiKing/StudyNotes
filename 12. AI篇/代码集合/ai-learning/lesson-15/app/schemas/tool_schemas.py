from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict

Operation = Literal["add", "subtract", "multiply", "divide"]


def _validate_number(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("值必须为数字")
    return float(value)


JsonNumber = Annotated[float, BeforeValidator(_validate_number)]


class CalculateArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    a: JsonNumber
    b: JsonNumber
    operation: Operation
