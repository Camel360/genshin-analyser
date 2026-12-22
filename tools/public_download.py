"""Bounded HTTPS reads for public build inputs. Never follow redirects."""
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_public(url: str, *, timeout: int, limit: int) -> bytes:
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc not in {
        "raw.githubusercontent.com", "api.github.com", "pypi.org"
    } or any(ord(c) <= 32 for c in url):
        raise ValueError("Unexpected public data source")
    with build_opener(NoRedirect()).open(url, timeout=timeout) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Public data exceeds the download limit")
    return data
