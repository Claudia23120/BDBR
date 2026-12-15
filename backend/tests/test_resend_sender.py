import httpx
import pytest

from app.core.settings import get_settings
from app.services import email as email_module
from app.services.email import Message, NullSender, ResendSender, get_email_sender


@pytest.fixture
def resend_env(monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "re_test_key")
    monkeypatch.setenv("EMAIL_FROM", "Colla <avisos@example.org>")
    get_settings.cache_clear()
    monkeypatch.setattr(email_module.time, "sleep", lambda _seconds: None)
    yield
    get_settings.cache_clear()


def messages(n):
    return [Message(f"user{i}@example.org", f"Assumpte {i}", "<p>hola</p>") for i in range(n)]


def test_sender_is_chosen_from_the_configuration(resend_env, monkeypatch):
    assert isinstance(get_email_sender(), ResendSender)
    monkeypatch.setenv("RESEND_API_KEY", "")
    get_settings.cache_clear()
    assert isinstance(get_email_sender(), NullSender)


def test_each_recipient_gets_their_own_email(resend_env, monkeypatch):
    calls = []

    def fake_post(url, headers, json, timeout):
        calls.append((url, headers, json))
        return httpx.Response(200, request=httpx.Request("POST", url))

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    ResendSender().send(messages(3))

    (url, headers, payload) = calls[0]
    assert url == "https://api.resend.com/emails/batch"
    assert headers["Authorization"] == "Bearer re_test_key"
    assert [m["to"] for m in payload] == [[f"user{i}@example.org"] for i in range(3)]
    assert all(m["from"] == "Colla <avisos@example.org>" for m in payload)


def test_large_lists_are_split_into_batches_of_100(resend_env, monkeypatch):
    sizes = []

    def fake_post(url, headers, json, timeout):
        sizes.append(len(json))
        return httpx.Response(200, request=httpx.Request("POST", url))

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    ResendSender().send(messages(250))
    assert sizes == [100, 100, 50]


def test_a_provider_failure_never_raises_into_the_request(resend_env, monkeypatch):
    def failing_post(url, headers, json, timeout):
        raise httpx.ConnectError("network down")

    monkeypatch.setattr(email_module.httpx, "post", failing_post)
    ResendSender().send(messages(2))  # must not raise


def test_an_error_status_does_not_stop_later_batches(resend_env, monkeypatch):
    attempts = []

    def flaky_post(url, headers, json, timeout):
        attempts.append(len(json))
        status = 500 if len(attempts) == 1 else 200
        return httpx.Response(status, request=httpx.Request("POST", url))

    monkeypatch.setattr(email_module.httpx, "post", flaky_post)
    ResendSender().send(messages(150))
    assert attempts == [100, 50]


def test_the_reason_resend_gives_is_logged(resend_env, monkeypatch, caplog):
    body = '{"name":"validation_error","message":"The domain is not verified."}'

    def rejecting_post(url, headers, json, timeout):
        return httpx.Response(403, text=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(email_module.httpx, "post", rejecting_post)
    with caplog.at_level("ERROR"):
        ResendSender().send(messages(2))
    assert "403" in caplog.text and "domain is not verified" in caplog.text
    assert "re_test_key" not in caplog.text  # the key never reaches the logs


def test_one_bad_address_does_not_silence_the_valid_ones(resend_env, monkeypatch, caplog):
    singles = []

    def post(url, headers, json, timeout):
        request = httpx.Request("POST", url)
        if url.endswith("/emails/batch"):
            return httpx.Response(422, text='{"message":"Invalid `to` field."}', request=request)
        singles.append(json["to"][0])
        if json["to"][0].startswith("user1@"):
            return httpx.Response(422, text='{"message":"Invalid `to` field."}', request=request)
        return httpx.Response(200, request=request)

    monkeypatch.setattr(email_module.httpx, "post", post)
    with caplog.at_level("ERROR"):
        ResendSender().send(messages(3))

    assert singles == ["user0@example.org", "user1@example.org", "user2@example.org"]
    # The rejected address is identifiable in the log, but not written out in full
    assert "u***@example.org" in caplog.text and "user1@example.org" not in caplog.text


def test_account_level_errors_are_not_retried_one_by_one(resend_env, monkeypatch):
    calls = []

    def post(url, headers, json, timeout):
        calls.append(url)
        return httpx.Response(403, text='{"message":"Domain not verified"}',
                              request=httpx.Request("POST", url))

    monkeypatch.setattr(email_module.httpx, "post", post)
    ResendSender().send(messages(3))
    assert calls == ["https://api.resend.com/emails/batch"]  # no pointless retries
