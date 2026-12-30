import pytest

@pytest.fixture(autouse=True)
def no_live_meaning_checks(monkeypatch):
    # Provider-specific tests opt in with a stub. The suite never sends live paid requests.
    monkeypatch.setenv('LINGUAFORGE_MEANING_CHECK','none')
