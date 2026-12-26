# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Seed curriculum for safe day-one deployment.

Texts here are deliberately marked for community review. The application does
not present unverified language as canonical Obolo text.
"""

from __future__ import annotations

from pathlib import Path

import json

SEED_PATH = Path(__file__).with_name("obolo_seed.json")


def load_seed() -> dict:
    with SEED_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)

