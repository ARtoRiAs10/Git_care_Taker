#!/usr/bin/env python3
"""Insert 3D showcase + auto Top Repositories into the GitHub profile README.

Idempotent (marker-delimited blocks). Top repos are fetched live via gh api
(sorted by stars, then forks, then recently pushed). Art: original GIFs from
make_profile_art.py (racing / golden-ring / blue-flame-knight inspired, no
game assets). Run: GH_TOKEN=... python3 scripts/update_profile_readme.py
"""
import json, subprocess, sys
from pathlib import Path

PROFILE = Path("/workspaces/ARtoRiAs10-profile/README.md")

def top_repos():
    repos = []
    for page in (1, 2):
        out = subprocess.run(["gh", "api", f"user/repos?per_page=100&page={page}&sort=pushed"],
                             capture_output=True, text=True, check=True).stdout
        repos += json.loads(out)
    repos = [r for r in repos if r["name"] != "ARtoRiAs10"]
    repos.sort(key=lambda r: (r.get("stargazers_count", 0), r.get("forks_count", 0), r.get("pushed_at", "")), reverse=True)
    return repos[:10]

def block3d():
    return """<!-- 3D SHOWCASE START -->
## 🏎️ 3D design & motion — racing, rings and blue flames

Original animated studies drawn in code (Python + PIL — every frame generated, no game assets):

<p align="center">
  <img src="./assets/racing-3d.gif" alt="Animated midnight racing car speeding along a dusk road" width="31%">
  <img src="./assets/elden-ring-3d.gif" alt="Animated golden ring glowing above a dark landscape" width="31%">
  <img src="./assets/artorias-3d.gif" alt="Animated blue-flame knight silhouette among ruined pillars" width="31%">
</p>

| Study | Craft notes |
|---|---|
| 🏁 **Midnight GP** (`assets/racing-3d.gif`) | Parallax mountains, dashed-road scroll, rotating wheel spokes, speed lines, dusk gradient sky |
| 💍 **The Golden Ring** (`assets/elden-ring-3d.gif`) | Rotating arc segments, rising ember motes, silhouetted tree of light |
| ⚔️ **The Blue-Flame Knight** (`assets/artorias-3d.gif`) | Flickering greatsword flames, drifting mist wisps, ruined-pillar scene |

Related builds: [**2dTo3D**](https://github.com/ARtoRiAs10/2dTo3D) (2D→3D generation) · [**space-invaders**](https://github.com/ARtoRiAs10/space-invaders) (arcade shooter from scratch) · [**Webots-obstacle-fsm-**](https://github.com/ARtoRiAs10/Webots-obstacle-fsm-) (robot FSM in a 3D simulator) · [**Real-Time_Control_System**](https://github.com/ARtoRiAs10/Real-Time_Control_System) (3D-ish control simulations with dashboards)

> Fan-inspired original art made for fun \u2014 not game assets, not affiliated with any studio.
<!-- 3D SHOWCASE END -->"""

def blocktop(repos):
    rows = []
    for r in repos:
        desc = (r.get("description") or "—").replace("|", "/")[:95]
        rows.append(f"| [**{r['name']}**]({r['html_url']}) | ⭐ {r.get('stargazers_count',0)} · 🍴 {r.get('forks_count',0)} | {r.get('language') or '—'} | {r.get('pushed_at','')[:10]} | {desc} |")
    return ("<!-- TOP REPOS START -->\n## ⭐ Top repositories — by community signal\n\n"
      "Auto-ranked from the GitHub API (stars → forks → most recently pushed), refreshed by `scripts/update_profile_readme.py`:\n\n"
      "| Repository | Signal | Language | Last push | What it is |\n|---|---|---|---|---|\n"
      + "\n".join(rows) +
      "\n\n_More in [Featured Projects](#-featured-projects) above — hands-on, test-gated builds across systems, AI and the web._\n"
      "<!-- TOP REPOS END -->")

def replace_block(text, start, end, new):
    import re
    if start in text:
        return re.sub(re.escape(start) + r".*?" + re.escape(end), new, text, flags=re.S)
    return text  # caller inserts when missing

def main():
    txt = PROFILE.read_text()
    repos = top_repos()
    b3, bt = block3d(), blocktop(repos)
    if "<!-- 3D SHOWCASE START -->" in txt:
        txt = replace_block(txt, "<!-- 3D SHOWCASE START -->", "<!-- 3D SHOWCASE END -->", b3)
    else:
        anchor = "## 🎮 Games & simulations"
        txt = txt.replace(anchor, b3 + "\n\n" + anchor, 1) if anchor in txt else txt + "\n\n" + b3
    if "<!-- TOP REPOS START -->" in txt:
        txt = replace_block(txt, "<!-- TOP REPOS START -->", "<!-- TOP REPOS END -->", bt)
    else:
        anchor = "## 🎮 Games & simulations"
        txt = txt.replace(anchor, bt + "\n\n" + anchor, 1) if anchor in txt else txt + "\n\n" + bt
    PROFILE.write_text(txt)
    print(f"profile updated: 3D showcase + top {len(repos)} repos ({', '.join(r['name'] for r in repos[:3])}…)")

if __name__ == "__main__":
    main()
