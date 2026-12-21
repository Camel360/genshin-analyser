from unittest.mock import Mock

import launcher


def test_already_running_server_opens_browser_without_starting_another(monkeypatch):
    monkeypatch.setattr(launcher, 'is_our_server', lambda: True)
    browser = Mock()
    monkeypatch.setattr(launcher.webbrowser, 'open', browser)
    launcher.main()
    browser.assert_called_once_with(launcher.URL)


def test_ready_browser_wait(monkeypatch):
    checks = iter([False, True])
    monkeypatch.setattr(launcher, 'is_our_server', lambda: next(checks))
    monkeypatch.setattr(launcher.time, 'sleep', lambda _: None)
    browser = Mock()
    monkeypatch.setattr(launcher.webbrowser, 'open', browser)
    launcher.open_when_ready()
    browser.assert_called_once_with(launcher.URL)


def test_unrelated_port_owner_is_not_stopped(monkeypatch):
    import pytest
    monkeypatch.setattr(launcher, 'is_our_server', lambda: False)
    probe = Mock()
    probe.__enter__ = Mock(return_value=probe)
    probe.__exit__ = Mock(return_value=False)
    probe.connect_ex.return_value = 0
    monkeypatch.setattr(launcher.socket, 'socket', lambda: probe)
    with pytest.raises(SystemExit, match='another application'):
        launcher.main()
