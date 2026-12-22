from io import BytesIO
from unittest.mock import Mock

import pytest

import launcher
from tools import public_download, run_gcsim


@pytest.mark.parametrize("url", [
    "http://pypi.org/simple/", "file:///example", "https://pypi.org.invalid/",
    "https://pypi.org@other.invalid/", "https://api.github.com:443/",
])
def test_only_approved_https_sources(url):
    with pytest.raises(ValueError, match="Unexpected"):
        public_download.read_public(url, timeout=1, limit=32)


def test_public_input_limits(monkeypatch):
    opener = Mock()
    opener.open.return_value = BytesIO(b"abc")
    monkeypatch.setattr(public_download, "build_opener", lambda handler: opener)
    with pytest.raises(ValueError, match="limit"):
        public_download.read_public("https://pypi.org/", timeout=1, limit=2)
    assert public_download.NoRedirect().redirect_request(
        None, None, 302, "", {}, "https://other.invalid/"
    ) is None


@pytest.mark.parametrize("status,body,expected", [
    (200, b'{"application":"Genshin Team Lab"}', True),
    (302, b'{"application":"Genshin Team Lab"}', False),
    (200, b"[]", False),
    (200, b" " * 4097, False),
])
def test_direct_health_check(monkeypatch, status, body, expected):
    connection = Mock()
    connection.getresponse.return_value.status = status
    connection.getresponse.return_value.read.return_value = body
    factory = Mock(return_value=connection)
    monkeypatch.setattr(launcher.http.client, "HTTPConnection", factory)
    assert launcher.is_our_server() is expected
    factory.assert_called_once_with("127.0.0.1", 8000, timeout=1)
    connection.close.assert_called_once()


def test_simulator_boundary(tmp_path, monkeypatch):
    run = Mock()
    monkeypatch.setattr(run_gcsim.subprocess, "run", run)
    monkeypatch.setenv("TEAMLAB_OPENAI_API_KEY", "fixture")
    other = tmp_path / "other.exe"
    other.touch()
    with pytest.raises(ValueError):
        run_gcsim.invoke_gcsim(other)
    run.assert_not_called()
    binary = tmp_path / "gcsim.exe"
    config = tmp_path / "config with spaces.txt"
    binary.touch()
    config.touch()
    run_gcsim.invoke_gcsim(binary, config=config, timeout=10)
    args, options = run.call_args
    assert args[0] == [str(binary.resolve()), "-c", str(config.resolve())]
    assert options["shell"] is False and options["timeout"] == 10
    assert "TEAMLAB_OPENAI_API_KEY" not in options["env"]
