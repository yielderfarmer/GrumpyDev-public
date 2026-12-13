from datetime import datetime, timezone
import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from eval_persona import make_generator, retry_delay


def provider_error(status, error_type, *, retry_after=None):
    body = {"error": {"type": error_type, "code": "invalid_api_key", "message": "secret example"}}
    headers = {"Retry-After": retry_after} if retry_after is not None else {}
    return HTTPError("https://example.test", status, "raw provider reason", headers,
                     io.BytesIO(json.dumps(body).encode()))


class RetryTest(unittest.TestCase):
    def setUp(self):
        self.opener = self.enterContext(patch("eval_persona.build_opener")).return_value
        self.sleep = self.enterContext(patch("time.sleep"))
        self.generate = make_generator("local", "stub")

    def test_rate_limit_and_server_error_retry(self):
        success = {"choices": [{"message": {"content": "reply"}}]}
        self.opener.open.side_effect = [
            provider_error(429, "rate_limit_error", retry_after="4"),
            provider_error(503, "overloaded_error"),
            io.BytesIO(json.dumps(success).encode()),
        ]
        self.assertEqual(self.generate("persona", []), "reply")
        self.assertEqual([call.args for call in self.sleep.call_args_list], [(4,), (2,)])
        self.assertEqual(self.opener.open.call_count, 3)

    def test_retries_are_bounded_and_keep_safe_error_details(self):
        self.opener.open.side_effect = [
            provider_error(503, "overloaded_error", retry_after="10") for _ in range(3)
        ]
        with self.assertRaisesRegex(ValueError, "HTTP 503.*overloaded_error") as raised:
            self.generate("persona", [])
        self.assertNotIn("secret example", str(raised.exception))
        self.assertEqual([call.args for call in self.sleep.call_args_list], [(10,), (10,)])
        self.assertEqual(self.opener.open.call_count, 3)

    def test_excessive_retry_after_is_not_retried_early(self):
        self.opener.open.side_effect = provider_error(429, "rate_limit_error", retry_after="120")
        with self.assertRaisesRegex(ValueError, "HTTP 429"):
            self.generate("persona", [])
        self.sleep.assert_not_called()
        self.assertEqual(self.opener.open.call_count, 1)

    def test_retry_after_accepts_an_http_date(self):
        error = provider_error(429, "rate_limit_error", retry_after="Wed, 21 Oct 2015 07:28:00 GMT")
        with error, patch("eval_persona.datetime") as clock:
            clock.now.return_value = datetime(2015, 10, 21, 7, 27, 56, tzinfo=timezone.utc)
            self.assertEqual(retry_delay(error, 0), 4)

    def test_auth_failure_does_not_retry_or_expose_raw_details(self):
        key = "test-key-not-for-logs"
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": key}):
            generate = make_generator("anthropic", "stub")
            self.opener.open.side_effect = provider_error(401, key)
            with self.assertRaisesRegex(ValueError, "HTTP 401.*invalid_api_key") as raised:
                generate("persona", [])
        self.assertNotIn(key, str(raised.exception))
        self.assertNotIn("raw provider reason", str(raised.exception))
        self.sleep.assert_not_called()


class SummaryTest(unittest.TestCase):
    def test_diff_only_shows_safe_case_statuses(self):
        from summarize_eval import markdown

        config = {"provider": "anthropic", "model": "fixture", "judge_model": "judge"}
        report = {**config, "results": [
            {"id": "T-01", "status": "passed", "checks": [{"met": True, "reason": "hidden transcript"}]},
            {"id": "T-02", "status": "error", "error": "<img src=secret>"},
        ]}
        baseline = {**config, "results": [{"id": "T-01", "status": "failed"}]}
        summary = markdown(report, baseline)
        self.assertIn("| T-01 | passed | 1/1 | failed | changed |", summary)
        self.assertIn("| T-02 | error | — | — | new |", summary)
        self.assertNotIn("hidden transcript", summary)
        self.assertNotIn("<img", summary)

    def test_mismatched_selector_does_not_compare(self):
        from summarize_eval import markdown

        report = {"provider": "local", "model": "candidate", "judge_model": "judge",
                  "results": [{"id": "T-01", "status": "passed"}]}
        baseline = {**report, "judge_model": "different"}
        self.assertIn("different provider, model or judge", markdown(report, baseline))
