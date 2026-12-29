#!/usr/bin/env python3
"""Render self-hosted Attack on Titan themed GitHub telemetry SVG."""
import json
import os
import urllib.request
from pathlib import Path

USER = os.environ.get("GITHUB_USER", "Suryansh7174")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = Path(__file__).resolve().parent.parent / "assets" / "telemetry.svg"


def gh_graphql(query: str, variables: dict) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Suryansh7174-telemetry",
            **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode())
    if "errors" in payload:
        raise RuntimeError(payload["errors"])
    return payload["data"]


def gh_rest(path: str) -> dict | list:
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "Suryansh7174-telemetry",
            **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode())


def collect_metrics() -> dict:
    metrics = {
        "repos": 0,
        "active_repos": 0,
        "stars": 0,
        "followers": 0,
        "commits": "—",
        "contributions": "—",
        "languages": [],
    }

    repos = gh_rest(f"/users/{USER}/repos?per_page=100&type=owner")
    user = gh_rest(f"/users/{USER}")

    non_fork = [r for r in repos if not r.get("fork")]
    active = [r for r in non_fork if not r.get("archived")]
    metrics["repos"] = len(non_fork)
    metrics["active_repos"] = len(active)
    metrics["stars"] = sum(r.get("stargazers_count", 0) for r in non_fork)
    metrics["followers"] = user.get("followers", 0)

    lang_bytes: dict[str, int] = {}
    for r in active:
        try:
            langs = gh_rest(f"/repos/{USER}/{r['name']}/languages")
            for k, v in langs.items():
                lang_bytes[k] = lang_bytes.get(k, 0) + v
        except Exception:
            pass

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:5]
    metrics["languages"] = [
        (name, round((val / total_bytes) * 100, 1)) for name, val in sorted_langs
    ]

    if TOKEN:
        try:
            gql = gh_graphql(
                """
                query ($login: String!) {
                  user(login: $login) {
                    contributionsCollection {
                      totalCommitContributions
                      contributionCalendar { totalContributions }
                    }
                  }
                }
                """,
                {"login": USER},
            )
            cc = gql["user"]["contributionsCollection"]
            metrics["commits"] = cc["totalCommitContributions"]
            metrics["contributions"] = cc["contributionCalendar"]["totalContributions"]
        except Exception:
            pass
    else:
        import shutil, subprocess
        if shutil.which("gh"):
            try:
                out = subprocess.check_output(
                    [
                        "gh", "api", "graphql", "-F", f"login={USER}",
                        "-f", "query=query($login: String!){ user(login:$login){ contributionsCollection { totalCommitContributions contributionCalendar { totalContributions } } } }",
                    ],
                    text=True,
                )
                cc = json.loads(out)["data"]["user"]["contributionsCollection"]
                metrics["commits"] = cc["totalCommitContributions"]
                metrics["contributions"] = cc["contributionCalendar"]["totalContributions"]
            except Exception:
                pass

    return metrics


def fmt(val) -> str:
    return f"{val:,}" if isinstance(val, int) else str(val)


def render_svg(m: dict) -> str:
    palette = ["#c9a66b", "#b91c1c", "#64748b", "#94a3b8", "#475569"]
    lang_rows = []
    bar_segments = []
    x_cursor = 0.0
    bar_width = 360.0

    for idx, (lang, pct) in enumerate(m["languages"]):
        color = palette[idx % len(palette)]
        seg_w = max(2.0, bar_width * (pct / 100.0))
        bar_segments.append(
            f'<rect x="{x_cursor:.1f}" y="0" width="{seg_w:.1f}" height="8" fill="{color}"/>'
        )
        x_cursor += seg_w
        row_y = 104 + idx * 19
        lang_rows.append(
            f'<circle cx="486" cy="{row_y - 4}" r="4" fill="{color}"/>'
            f'<text x="498" y="{row_y}" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12" fill="#e5e7eb">{lang}</text>'
            f'<text x="838" y="{row_y}" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12" fill="#94a3b8">{pct:.1f}%</text>'
        )

    def tile(x: int, y: int, label: str, value) -> str:
        return f"""
        <g transform="translate({x}, {y})">
          <rect width="190" height="62" rx="6" fill="#10151f" stroke="#21262d"/>
          <text x="14" y="29" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="20" font-weight="700" fill="#f8fafc">{fmt(value)}</text>
          <text x="14" y="49" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="10" fill="#94a3b8" letter-spacing="1.4">{label}</text>
        </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="252" viewBox="0 0 880 252" role="img" aria-label="Survey Corps Dossier Telemetry for {USER}">
  <rect x="1" y="1" width="878" height="250" rx="10" fill="#0d1117" stroke="#21262d"/>
  <rect x="24" y="20" width="4" height="18" rx="1" fill="#9b1c1c"/>
  <text x="38" y="34" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="13" font-weight="700" fill="#c9a66b" letter-spacing="1.8">DOSSIER TELEMETRY // @{USER.upper()}</text>
  <text x="856" y="34" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" fill="#64748b">LIVE GITHUB METRICS</text>
  <line x1="24" y1="48" x2="856" y2="48" stroke="#1e2532"/>

  {tile(24, 64, "ACTIVE FLAGSHIPS", m["active_repos"])}
  {tile(226, 64, "TOTAL REPOS", m["repos"])}
  {tile(24, 148, "COMMITS (YR)", m["commits"])}
  {tile(226, 148, "CONTRIBUTIONS (YR)", m["contributions"])}

  <rect x="462" y="64" width="394" height="156" rx="6" fill="#10151f" stroke="#21262d"/>
  <text x="480" y="84" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="10" fill="#c9a66b" letter-spacing="1.5">ACTIVE STACK DISTRIBUTION</text>
  <g transform="translate(480, 210)">
    <rect x="0" y="-12" width="360" height="8" rx="4" fill="#161b22"/>
    <g transform="translate(0, -12)" clip-path="inset(0 round 4px)">
      {''.join(bar_segments)}
    </g>
  </g>
  {''.join(lang_rows)}
</svg>
"""


def main() -> None:
    metrics = collect_metrics()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(render_svg(metrics), encoding="utf-8")
    print(f"Wrote {OUT_PATH} with metrics: {metrics}")


if __name__ == "__main__":
    main()
