import pytest
from backend.storage import AccountStore


@pytest.fixture(autouse=True)
def isolated_account_store(tmp_path, monkeypatch):
    monkeypatch.setattr('backend.main.store', AccountStore(tmp_path / 'test-account.sqlite3'))
