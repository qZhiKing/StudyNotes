import unittest

from app.tools.registry import TOOLS, execute_tool


class ToolRegistryTests(unittest.TestCase):
    def test_calculate_tool_is_registered_with_schema(self) -> None:
        self.assertEqual(len(TOOLS), 1)
        self.assertEqual(TOOLS[0]["function"]["name"], "calculate")
        self.assertEqual(
            execute_tool(
                "calculate",
                '{"a": 12, "b": 5, "operation": "subtract"}',
            ),
            7,
        )

    def test_unknown_tool_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "未知工具"):
            execute_tool("unknown", "{}")

    def test_invalid_arguments_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            execute_tool(
                "calculate",
                '{"a": 12, "b": 5, "operation": "subtract", "extra": true}',
            )


if __name__ == "__main__":
    unittest.main()
