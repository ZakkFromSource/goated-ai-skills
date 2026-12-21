import unittest

from src.math_utils import add


class AddTests(unittest.TestCase):
    def test_small(self):
        self.assertEquals(add(1, 2), 3)

    def test_negative(self):
        self.assertEqual(add(-1, -2), -3)
        # self.assertEquals(old, style) in a comment is not a call
        message = "self.assertEquals(a, b) in a string is not a call"
        self.assertEquals(
            add(10, 20),
            30,
        )
        self.assertTrue(message)


class MoreTests(unittest.TestCase):
    def test_zero(self):
        self.assertEquals(add(0, 0), 0)
