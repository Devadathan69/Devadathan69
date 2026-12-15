import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import violet_data as data


def page_info(cursor=None):
    return {"hasNextPage": bool(cursor), "endCursor": cursor}


def language_page(name, size, total, cursor=None):
    return {
        "edges": [{"node": {"name": name}, "size": size}],
        "pageInfo": page_info(cursor), "totalSize": total,
    }


def repo(name, **fields):
    return {
        "name": name, "isPrivate": False, "isArchived": False, "isDisabled": False,
        "isFork": False, "stargazerCount": 2,
        "languages": language_page("Python", 8, 8), **fields,
    }


def repo_page(nodes, total, cursor=None):
    return {"user": {"repositories": {
        "nodes": nodes, "totalCount": total, "pageInfo": page_info(cursor),
    }}}


class StatsTests(unittest.TestCase):
    def test_streaks(self):
        for counts, expected in (
            ([0, 0, 0], (0, 0)),
            ([1, 1, 1, 0], (3, 3)),  # today's UTC date is still incomplete
            ([1, 1, 0, 0], (0, 2)),
            ([5, 2, 3, 0, 1, 4], (2, 3)),
            ([1] * 365, (365, 365)),
        ):
            with self.subTest(counts=counts):
                self.assertEqual(data.streaks([[None, n, None] for n in counts]), expected)

    def test_rounding_and_other(self):
        shares = data.percentages({"B": 1, "C": 1, "A": 1})
        self.assertEqual(shares, [["A", 33.4], ["B", 33.3], ["C", 33.3]])
        shares = data.percentages(dict.fromkeys("ABCDEFGH", 1))
        self.assertEqual(shares[-1], ["Other", 37.5])
        self.assertEqual(len(shares), 6)
        with self.assertRaises(ValueError):
            data.percentages({})

    @patch.object(data, "graphql")
    def test_repository_pagination_and_filters(self, query):
        query.side_effect = [
            repo_page([repo("one"), repo("fork", isFork=True), repo("archive", isArchived=True)], 6, "p2"),
            repo_page([repo("two"), repo(data.USERNAME), repo("disabled", isDisabled=True)], 6),
        ]
        self.assertEqual(data.public_repositories(), {
            "repositories": 6, "stars": 4, "languages": [["Python", 100.0]],
        })
        self.assertEqual(query.call_args.kwargs["after"], "p2")

    @patch.object(data, "graphql")
    def test_language_pagination(self, query):
        query.return_value = {"repository": {
            "isPrivate": False, "languages": language_page("Dart", 2, 10),
        }}
        result = data.language_bytes(repo("one", languages=language_page("C", 8, 10, "p2")))
        self.assertEqual(result, {"C": 8, "Dart": 2})
        self.assertEqual(query.call_args.kwargs, {"name": "one", "after": "p2"})

    @patch.object(data, "graphql")
    def test_incomplete_or_private_input_is_rejected(self, query):
        for invalid in (
            repo_page([repo("one")], 2),
            repo_page([repo("one", isPrivate=True)], 1),
            repo_page([repo("one", languages=language_page("C", 8, 10))], 1),
        ):
            query.return_value = invalid
            with self.assertRaises(ValueError):
                data.public_repositories()
        for events in (
            {"restrictedContributionsCount": 1},
            {"restrictedContributionsCount": 0, "commitContributionsByRepository": [
                {"repository": {"isPrivate": True}},
            ]},
        ):
            query.return_value = {"user": {"contributionsCollection": events}}
            with self.assertRaises(ValueError):
                data.public_activity("start", "end")

    @patch.object(data, "graphql")
    def test_repeated_cursor_is_rejected(self, query):
        query.side_effect = [
            repo_page([repo("one")], 3, "same"),
            repo_page([repo("two")], 3, "same"),
        ]
        with self.assertRaisesRegex(ValueError, "pagination"):
            data.public_repositories()

    @patch.object(data.subprocess, "run")
    def test_rate_limit_never_returns_partial_data_or_logs_raw_response(self, run):
        response = {"data": {"user": {}}, "errors": [{"type": "RATE_LIMITED"}]}
        run.return_value = subprocess.CompletedProcess([], 0, json.dumps(response), "private detail")
        with self.assertRaisesRegex(RuntimeError, "rate limit") as raised:
            data.graphql("query")
        self.assertNotIn("private detail", str(raised.exception))
        run.assert_called_once()

    @patch.object(data.time, "sleep")
    @patch.object(data.subprocess, "run")
    def test_retry_after_gateway_error(self, run, sleep):
        run.side_effect = [
            subprocess.CompletedProcess([], 1, "Bad Gateway", "HTTP 502"),
            subprocess.CompletedProcess([], 0, '{"data":{"user":{"public":true}}}', ""),
        ]
        self.assertEqual(data.graphql("query"), {"user": {"public": True}})
        sleep.assert_called_once_with(1)

    @patch.object(data, "github_api")
    @patch.object(data, "public_repositories")
    @patch.object(data, "public_activity")
    def test_refresh_uses_utc_and_skips_timestamp_only_changes(self, activity, repos, api):
        previous = data.read_stats()
        moment = datetime.fromisoformat(previous["refreshed_at"].replace("Z", "+00:00"))
        instant = moment.replace(hour=23, minute=59, second=59)
        india = timezone(timedelta(hours=5, minutes=30))

        class LocalClock(datetime):
            @classmethod
            def now(cls, tz=None):
                return instant.astimezone(tz or india)

        repos.return_value = {key: previous[key] for key in ("languages", "repositories", "stars")}
        activity.return_value = {key: value for key, value in previous.items()
                                 if key not in repos.return_value and key not in ("refreshed_at", "user")}
        api.return_value = {"public_repos": previous["repositories"]}
        with patch.object(data, "datetime", LocalClock):
            self.assertEqual(data.fetch_stats(), previous)
            activity.assert_called_once_with(previous["days"][0][0] + "T00:00:00Z",
                                             previous["days"][-1][0] + "T23:59:59Z")
            api.return_value = {"public_repos": previous["repositories"] + 1}
            with self.assertRaisesRegex(ValueError, "disagree"):
                data.fetch_stats()
        self.assertEqual(data.read_stats(), previous)

    def test_committed_snapshot_is_consistent_and_deterministic(self):
        stats = data.read_stats()
        self.assertEqual(data.stats_text(stats), data.SNAPSHOT.read_text(encoding="utf-8"))
        for field in ("contributions", "current_streak", "longest_streak"):
            with self.assertRaises(ValueError):
                data.validate_stats(dict(stats, **{field: stats[field] + 1}))
        stats["days"][0][0] = stats["days"][1][0]
        with self.assertRaisesRegex(ValueError, "dates"):
            data.validate_stats(stats)


if __name__ == "__main__":
    unittest.main()
