# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Small, explainable adaptive lesson engine."""

from __future__ import annotations


def next_difficulty(
    consecutive_correct: int,
    consecutive_wrong: int,
    difficulty: int,
) -> tuple[int, str]:
    if consecutive_correct >= 2:
        return min(5, difficulty + 1), "Two correct answers: increasing the challenge."
    if consecutive_wrong >= 2:
        return max(1, difficulty - 1), "Two misses: showing a hint and an easier example."
    return difficulty, "Continue at the current level."

