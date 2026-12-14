"""PostgreSQL settings for the repository's synthetic integration test suite."""

import os

from .settings import *  # noqa: F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("FETCH_GUARD_TEST_PG_DATABASE", "fetch_guard"),
        "USER": os.environ.get("FETCH_GUARD_TEST_PG_USER", "fetch_guard"),
        "PASSWORD": os.environ.get("FETCH_GUARD_TEST_PG_PASSWORD", "fetch_guard"),
        "HOST": os.environ.get("FETCH_GUARD_TEST_PG_HOST", "127.0.0.1"),
        "PORT": os.environ.get("FETCH_GUARD_TEST_PG_PORT", "5432"),
    }
}
