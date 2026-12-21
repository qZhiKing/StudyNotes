from app.schemas.tool_schemas import Operation


def calculate(a: float, b: float, operation: Operation) -> float:
    if operation == "add":
        return a + b

    if operation == "subtract":
        return a - b

    if operation == "multiply":
        return a * b

    if operation == "divide":
        if b == 0:
            raise ValueError("除数不能为零")
        return a / b

    raise ValueError("不支持的运算类型")
