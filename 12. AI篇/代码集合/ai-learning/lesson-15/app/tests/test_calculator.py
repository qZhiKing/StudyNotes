import unittest

from app.tools.calculator import calculate


class CalculateTests(unittest.TestCase):
    def test_supports_basic_operations(self) -> None:
        self.assertEqual(calculate(8, 3, "add"), 11)
        self.assertEqual(calculate(8, 3, "subtract"), 5)
        self.assertEqual(calculate(8, 3, "multiply"), 24)
        self.assertEqual(calculate(8, 2, "divide"), 4)

    def test_division_by_zero_raises(self) -> None:
        with self.assertRaisesRegex(ValueError, "除数不能为零"):
            calculate(8, 0, "divide")

    def test_unknown_operation_raises(self) -> None:
        with self.assertRaisesRegex(ValueError, "不支持的运算类型"):
            calculate(8, 3, "modulo")  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
