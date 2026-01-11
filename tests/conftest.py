"""Pytest 픽스처 및 설정"""
import pytest
from infra.hira_client.csrf import CsrfSessionManager
from infra.hira_client.hira_api import HiraClient


@pytest.fixture
def csrf_manager() -> CsrfSessionManager:
    """CsrfSessionManager 픽스처"""
    return CsrfSessionManager()


@pytest.fixture
def hira_client(csrf_manager: CsrfSessionManager) -> HiraClient:
    """HiraClient 픽스처"""
    return HiraClient(csrf_manager=csrf_manager)
