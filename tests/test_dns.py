import pytest

from curl_solve.utils.network.dns import (
    build_curl_resolve,
    default_port_for_url,
    validate_dns_overrides,
)


class TestValidateDns:
    def test_empty(self):
        assert validate_dns_overrides(None) == {}
        assert validate_dns_overrides({}) == {}

    def test_normalizes_host(self):
        assert validate_dns_overrides({"Example.COM.": "203.0.113.10"}) == {
            "example.com": "203.0.113.10"
        }

    def test_ipv6(self):
        assert validate_dns_overrides({"cdn.example.com": "2001:db8::1"}) == {
            "cdn.example.com": "2001:db8::1"
        }

    def test_rejects_url_host(self):
        with pytest.raises(ValueError, match="bare hostname"):
            validate_dns_overrides({"https://example.com": "203.0.113.10"})

    def test_rejects_bad_ip(self):
        with pytest.raises(ValueError, match="not a valid"):
            validate_dns_overrides({"example.com": "not-an-ip"})

    def test_rejects_empty_host(self):
        with pytest.raises(ValueError, match="empty hostname"):
            validate_dns_overrides({"  ": "203.0.113.10"})


class TestBuildCurlResolve:
    def test_https_includes_both_ports(self):
        entries = build_curl_resolve(
            {"example.com": "203.0.113.10"}, "https://example.com/path"
        )
        assert "example.com:443:203.0.113.10" in entries
        assert "example.com:80:203.0.113.10" in entries

    def test_custom_port(self):
        entries = build_curl_resolve(
            {"example.com": "203.0.113.10"}, "https://example.com:8443/"
        )
        assert "example.com:8443:203.0.113.10" in entries
        assert "example.com:443:203.0.113.10" in entries
        assert "example.com:80:203.0.113.10" in entries

    def test_empty(self):
        assert build_curl_resolve({}, "https://example.com") == []

    def test_default_port(self):
        assert default_port_for_url("https://example.com") == 443
        assert default_port_for_url("http://example.com") == 80
        assert default_port_for_url("http://example.com:8080") == 8080
