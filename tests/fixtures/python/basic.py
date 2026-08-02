"""Fixture module for symbol extraction tests."""


def top_level_function(a, b):
    """A top-level function."""

    def inner_helper(x):
        return x * 2

    return inner_helper(a) + b


class Greeter:
    """A simple greeter class."""

    def __init__(self, name):
        self.name = name

    def greet(self, punctuation="!"):
        return f"Hello, {self.name}{punctuation}"
