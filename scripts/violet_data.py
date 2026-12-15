"""Fetch and validate the public data used by the Violet Terminal graphics."""

from collections import Counter
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import time


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data/public-stats.json"
USERNAME = json.loads((ROOT / "config/profile.json").read_text(encoding="utf-8"))["username"]
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
WINDOW = 365

ACTIVITY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      restrictedContributionsCount
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      totalRepositoryContributions
      commitContributionsByRepository(maxRepositories: 100) {
        repository { isPrivate }
        contributions { totalCount }
      }
      issueContributionsByRepository(maxRepositories: 100) {
        repository { isPrivate }
        contributions { totalCount }
      }
      pullRequestContributionsByRepository(maxRepositories: 100) {
        repository { isPrivate }
        contributions { totalCount }
      }
      pullRequestReviewContributionsByRepository(maxRepositories: 100) {
        repository { isPrivate }
        contributions { totalCount }
      }
      repositoryContributions(first: 100) {
        pageInfo { hasNextPage endCursor }
        nodes { repository { isPrivate } }
      }
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""

MORE_CREATED = """
query($login: String!, $from: DateTime!, $to: DateTime!, $after: String!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      repositoryContributions(first: 100, after: $after) {
        pageInfo { hasNextPage endCursor }
        nodes { repository { isPrivate } }
      }
    }
  }
}
"""

REPOSITORIES = """
query($login: String!, $after: String) {
  user(login: $login) {
    repositories(first: 50, after: $after, ownerAffiliations: [OWNER], privacy: PUBLIC,
                 orderBy: {field: NAME, direction: ASC}) {
      pageInfo { hasNextPage endCursor }
      totalCount
      nodes {
        name isPrivate isFork isArchived isDisabled stargazerCount
        languages(first: 100) {
          totalSize
          pageInfo { hasNextPage endCursor }
          edges { size node { name } }
        }
      }
    }
  }
}
"""

MORE_LANGUAGES = """
query($login: String!, $name: String!, $after: String!) {
  repository(owner: $login, name: $name) {
    isPrivate
    languages(first: 100, after: $after) {
      totalSize
      pageInfo { hasNextPage endCursor }
      edges { size node { name } }
    }
  }
}
"""


def github_api(endpoint, payload=None):
    command = ["gh", "api", endpoint]
    if payload is not None:
        command.extend(["--input", "-"])
    for attempt in range(3):
        try:
            result = subprocess.run(
                command, input=payload,
                capture_output=True, encoding="utf-8", timeout=40, check=False,
            )
        except subprocess.TimeoutExpired:
            if attempt == 2:
                raise RuntimeError("GitHub timed out three times. Retry the refresh later.") from None
        else:
            # GraphQL can return HTTP 200 with errors and incomplete data. Avoid
            # logging raw responses, which can contain personal account details.
            try:
                response = json.loads(result.stdout or "{}")
            except json.JSONDecodeError:
                response = {}
            errors = response.get("errors")
            if not result.returncode and not errors and response:
                return response
            diagnostic = (result.stderr + json.dumps(errors) + str(response.get("message", ""))).lower()
            if any(marker in diagnostic for marker in ("rate_limit", "rate limit", "http 429")):
                raise RuntimeError("GitHub rate limit reached. Retry after the quota resets.")
            if attempt == 2 or not any(f"http {status}" in diagnostic for status in (502, 503, 504)):
                raise RuntimeError("GitHub query failed. Check gh authentication and public API access.")
        time.sleep(2 ** attempt)


def graphql(query, **variables):
    payload = json.dumps({"query": query, "variables": {"login": USERNAME, **variables}})
    return github_api("graphql", payload)["data"]


def next_cursor(page, seen):
    info = page["pageInfo"]
    if not info["hasNextPage"]:
        return None
    cursor = info["endCursor"]
    if not cursor or cursor in seen:
        raise ValueError("GitHub pagination stopped progressing")
    seen.add(cursor)
    return cursor


def require_public(repo):
    if not repo or repo["isPrivate"] is not False:
        raise ValueError("Activity visibility could not be verified. Use a public-only GitHub token.")


def public_activity(start, end):
    args = {"from": start, "to": end}
    events = graphql(ACTIVITY, **args)["user"]["contributionsCollection"]
    if events["restrictedContributionsCount"]:
        raise ValueError("GitHub included restricted contributions. Keeping the previous public snapshot.")

    # A locally authenticated owner can see more than a repository-scoped
    # workflow token. Reject that wider calendar before recording any dates.
    for key in ("commit", "issue", "pullRequest", "pullRequestReview"):
        groups = events[f"{key}ContributionsByRepository"]
        for group in groups:
            require_public(group["repository"])
        kind = key[0].upper() + key[1:]
        if sum(group["contributions"]["totalCount"] for group in groups) != events[f"total{kind}Contributions"]:
            raise ValueError(f"Could not verify all {kind} contributions against public repositories")

    page = events["repositoryContributions"]
    cursors = set()
    created = 0
    while True:
        for item in page["nodes"]:
            require_public(item["repository"])
            created += 1
        cursor = next_cursor(page, cursors)
        if not cursor:
            break
        more = graphql(MORE_CREATED, **args, after=cursor)["user"]["contributionsCollection"]
        page = more["repositoryContributions"]
    if created != events["totalRepositoryContributions"]:
        raise ValueError("GitHub returned incomplete repository creation activity")

    calendar = events["contributionCalendar"]
    days = [
        [item["date"], item["contributionCount"], LEVELS.index(item["contributionLevel"])]
        for week in calendar["weeks"] for item in week["contributionDays"]
    ]
    current, longest = streaks(days)
    return {
        "days": days, "contributions": calendar["totalContributions"],
        "commits": events["totalCommitContributions"],
        "pull_requests": events["totalPullRequestContributions"],
        "issues": events["totalIssueContributions"],
        "current_streak": current, "longest_streak": longest,
    }


def streaks(days):
    """Count runs inside the window, allowing the final UTC day to be unfinished."""
    run = longest = 0
    for index, (_, count, _) in enumerate(days):
        if count:
            run += 1
            longest = max(longest, run)
        elif index < len(days) - 1:
            run = 0
    return run, longest


def language_bytes(repo):
    page = repo["languages"]
    total = page["totalSize"]
    sizes = {}
    cursors = set()
    while True:
        for edge in page["edges"]:
            name, size = edge["node"]["name"], edge["size"]
            if name in sizes or type(size) is not int or size < 0:
                raise ValueError("GitHub returned duplicate or invalid language data")
            sizes[name] = size
        cursor = next_cursor(page, cursors)
        if not cursor:
            break
        result = graphql(MORE_LANGUAGES, name=repo["name"], after=cursor)["repository"]
        require_public(result)
        page = result["languages"]
    if sum(sizes.values()) != total:
        raise ValueError("GitHub returned incomplete language byte counts")
    return sizes


def percentages(sizes):
    """Apportion 1,000 tenths of a percent, breaking ties alphabetically."""
    ordered = sorted(sizes.items(), key=lambda item: (-item[1], item[0]))
    total = sum(sizes.values())
    if not total:
        raise ValueError("No eligible language bytes returned by GitHub")
    groups = ordered[:5]
    if len(ordered) > 5:
        groups.append(("Other", sum(size for _, size in ordered[5:])))
    parts = [divmod(1000 * size, total) for _, size in groups]
    remaining = 1000 - sum(whole for whole, _ in parts)
    order = sorted(range(len(groups)), key=lambda i: (-parts[i][1], groups[i][0]))
    extra = set(order[:remaining])
    return [[name, (parts[i][0] + int(i in extra)) / 10] for i, (name, _) in enumerate(groups)]


def public_repositories():
    cursor = None
    cursors = set()
    names = set()
    languages = Counter()
    stars = 0
    while True:
        page = graphql(REPOSITORIES, after=cursor)["user"]["repositories"]
        for repo in page["nodes"]:
            require_public(repo)
            name = repo["name"].casefold()
            if name in names:
                raise ValueError("Duplicate repository during pagination")
            names.add(name)
            if repo["isFork"] or repo["isArchived"] or repo["isDisabled"] or name == USERNAME.casefold():
                continue
            stars += repo["stargazerCount"]
            languages.update(language_bytes(repo))
        cursor = next_cursor(page, cursors)
        if not cursor:
            break
    if len(names) != page["totalCount"]:
        raise ValueError("Public repository count changed during refresh. Retry the workflow.")
    return {"repositories": len(names), "stars": stars, "languages": percentages(languages)}


def validate_stats(data):
    if data["user"] != USERNAME:
        raise ValueError("Snapshot belongs to a different GitHub account")
    for field in ("contributions", "commits", "pull_requests", "issues", "stars", "repositories",
                  "current_streak", "longest_streak"):
        if type(data[field]) is not int or data[field] < 0:
            raise ValueError(f"Invalid {field} count")
    end = datetime.strptime(data["refreshed_at"], "%Y-%m-%dT%H:%M:%SZ").date()
    days = data["days"]
    if len(days) != WINDOW:
        raise ValueError(f"Expected {WINDOW} calendar days")
    for index, (day, count, level) in enumerate(days):
        if date.fromisoformat(day) != end - timedelta(days=WINDOW - 1 - index):
            raise ValueError("Contribution dates are incomplete or out of order")
        if type(count) is not int or count < 0 or type(level) is not int or level not in range(len(LEVELS)):
            raise ValueError(f"Invalid contribution count or level on {day}")
        if bool(count) != bool(level):
            raise ValueError(f"Contribution count does not match its intensity on {day}")
    if sum(count for _, count, _ in days) != data["contributions"]:
        raise ValueError("The daily counts differ from GitHub’s contribution total")
    if streaks(days) != (data["current_streak"], data["longest_streak"]):
        raise ValueError("Streak summary differs from calendar")
    languages = data["languages"]
    if any(not name or not 0 <= share <= 100 for name, share in languages):
        raise ValueError("Invalid language data")
    if abs(sum(share for _, share in languages) - 100) > 1e-6:
        raise ValueError("Language shares do not sum to 100%")


def fetch_stats():
    now = datetime.now(timezone.utc).replace(microsecond=0)
    start = now.date() - timedelta(days=WINDOW - 1)
    instant = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    data = {
        "user": USERNAME, "refreshed_at": instant,
        **public_activity(f"{start}T00:00:00Z", instant),
        **public_repositories(),
    }
    public_count = github_api(f"users/{USERNAME}")["public_repos"]
    if public_count != data["repositories"]:
        raise ValueError("GitHub REST and GraphQL disagree on public repository count. Retry the refresh.")
    validate_stats(data)
    if SNAPSHOT.exists():
        previous = read_stats()
        if dict(previous, refreshed_at=instant) == data:
            return previous
    return data


def read_stats(path=SNAPSHOT):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_stats(data)
    return data


def stats_text(data):
    validate_stats(data)
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
