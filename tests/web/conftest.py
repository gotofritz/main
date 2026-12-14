"""A test client for the web app over the test instance."""

import pytest
from starlette.testclient import TestClient

from miyagi.clock import FixedClock
from miyagi.instance import Instance
from miyagi.web import create_app


@pytest.fixture
def client(instance: Instance, clock: FixedClock) -> TestClient:
    """The app, as a browser on this machine sees it."""
    return TestClient(create_app(instance, clock=clock))
