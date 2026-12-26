# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import os

os.environ["LIVINGTONGUE_EAGER_APP"] = "0"

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

from helpers import build_settings


@pytest.fixture
def archive(tmp_path):
    settings = build_settings(tmp_path)
    application = create_app(settings)
    with TestClient(application) as test_client:
        yield test_client, settings
    application.state.db.close()
