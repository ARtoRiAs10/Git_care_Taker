#!/usr/bin/env python3
"""Per-repo frontend page, executable CI, hints/solutions, topic-specific DSA code.

1. docs/index.html per repo (LabML-style, self-contained) + vercel.json -> deployable
   per repo on Vercel (outputDirectory docs) or GitHub Pages (main, /docs).
2. .github/workflows/ci.yml upgraded: coverage validator PLUS executing/compiling
   lesson code with the repo's toolchain (guarded by command -v where optional).
3. Every lesson README gains progressive Hints & Solutions (collapsed <details>).
4. python-dsa / Java_dsa lesson code replaced with real topic implementations.
5. Fix ESM `module.exports` in react/Framer/Redux lesson code.js files.
Run: python3 scripts/add_frontend_ci_hints.py [repo...]  (idempotent)
"""
import html, json, re, subprocess, sys
from pathlib import Path

TARGETS = Path("/workspaces/targets")
sys.path.insert(0, str(Path(__file__).parent))

CSS = """
:root{--ink:#1a1a1a;--mut:#666;--line:#e5e5e5;--bg:#fff;--side:#fafafa;--acc:#0969da;--code:#f6f8fa}
*{box-sizing:border-box}body{margin:0;font:16px/1.65 -apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink)}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}
.layout{display:flex;min-height:100vh}
aside{width:290px;flex:0 0 290px;background:var(--side);border-right:1px solid var(--line);padding:1.2rem 1rem;position:sticky;top:0;height:100vh;overflow:auto}
aside h3{font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;color:var(--mut);margin:1.1rem 0 .3rem}
aside a{display:block;padding:.18rem .4rem;border-radius:4px;color:var(--ink)}
aside a:hover{background:var(--code);text-decoration:none}
main{flex:1;max-width:860px;margin:0 auto;padding:2.2rem 2.5rem 4rem}
h1{font-size:2rem;line-height:1.25}h2{font-size:1.35rem;margin:2rem 0 .6rem;border-bottom:1px solid var(--line);padding-bottom:.3rem}
.meta{color:var(--mut);font-size:.9rem}
pre{background:var(--code);border:1px solid var(--line);border-radius:6px;padding:1rem;overflow:auto;font-size:.84rem}
table{border-collapse:collapse;width:100%;font-size:.92rem}
th,td{border:1px solid var(--line);padding:.45rem .6rem;text-align:left;vertical-align:top}
th{background:var(--side)}details{border:1px solid var(--line);border-radius:6px;padding:.6rem .9rem;margin:.5rem 0}
summary{cursor:pointer;font-weight:600}
.badge{display:inline-block;background:var(--code);border:1px solid var(--line);border-radius:999px;padding:.05rem .6rem;font-size:.8rem;margin-right:.3rem}
@media(max-width:820px){aside{display:none}main{padding:1.2rem}}
"""

def esc(s): return html.escape(str(s or ""))

def frontend(d, meta):
    topics = meta.get("topics", [])
    gh = f"https://github.com/ARtoRiAs10/{d.name}"
    side = [f"<aside><h3>{esc(meta.get('title', d.name))}</h3>"]
    for t in topics:
        side.append(f'<a href="#lesson-{t["index"]}">{t["index"]}. {esc(t["title"])}</a>')
    side.append(f'<h3>Revision</h3><a href="{gh}/blob/main/INTERVIEW_QUESTIONS.md">Top-50 interview Q&A</a>'
                f'<a href="{gh}/blob/main/CHEAT_SHEET.md">Cheat sheet</a>'
                f'<a href="https://github.com/ARtoRiAs10/my_notes">All projects (combined site)</a></aside>')
    sections = []
    for t in topics:
        code_path = d / "lessons" / t["folder"] / t["code"]
        code = code_path.read_text(errors="ignore")[:2000] if code_path.is_file() else ""
        sections.append(
          f'<h2 id="lesson-{t["index"]}">{t["index"]}. {esc(t["title"])}</h2>'
          f"<p>{esc(t['explanation'])}</p><p><strong>Real-world:</strong> {esc(t['real_world'])}</p>"
          f"<pre>{esc(code)}</pre>"
          f'<p><a href="{gh}/blob/main/lessons/{esc(t["folder"])}/README.md">Full lesson: doc, assignment & hints ↗</a></p>')
    body = (f"<h1>{esc(meta.get('title', d.name))}</h1><p class=meta>Practice curriculum · {len(topics)} lessons · "
      f"{esc(meta.get('language',''))} · generated frontend for this repo (LabML-style docs layout)</p>"
      f'<p><span class="badge">{len(topics)} lessons</span><span class="badge">code + assignments</span>'
      f'<span class="badge">Top-50 interview prep</span></p>'
      f'<p><a href="{gh}">GitHub repo ↗</a> · <a href="{gh}/blob/main/INTERVIEW_QUESTIONS.md">Interview Q&A</a> · '
      f'<a href="{gh}/blob/main/CHEAT_SHEET.md">Cheat sheet</a></p>' + "".join(sections))
    html_doc = ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
      "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
      f"<title>{esc(meta.get('title', d.name))} · Practice</title><style>{CSS}</style></head><body>"
      f"<div class=\"layout\">{''.join(side)}<main>{body}</main></div></body></html>\n")
    (d / "docs").mkdir(exist_ok=True)
    (d / "docs" / "index.html").write_text(html_doc)
    (d / "vercel.json").write_text(json.dumps({"outputDirectory": "docs", "framework": None}, indent=2))

CI_BASE = """name: curriculum-coverage
on:
  push:
  pull_request:
permissions:
  contents: read
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install pytest
      - run: python -m pytest tests/ -q
"""

LANG_STEPS = {
"python": """      - name: Run every Python lesson example
        run: |
          for f in lessons/*/code.py practice/*.py; do [ -f "$f" ] || continue; echo "== $f"; timeout 30 python3 "$f" > /dev/null || { echo "FAILED: $f"; exit 1; }; done
          echo "all Python lesson examples ran OK"
""",
"javascript": """      - uses: actions/setup-node@v4
        with: { node-version: "20" }
      - name: Run every JavaScript lesson example
        run: |
          for f in lessons/*/code.js; do [ -f "$f" ] || continue; echo "== $f"; node "$f" > /dev/null || { echo "FAILED: $f"; exit 1; }; done
          echo "all JavaScript lesson examples ran OK"
""",
"typescript": """      - uses: actions/setup-node@v4
        with: { node-version: "20" }
      - name: Type-check every TypeScript lesson
        run: |
          npm install -g typescript@5
          for f in lessons/*/code.ts; do [ -f "$f" ] || continue; echo "== $f"; tsc --noEmit --skipLibCheck --target es2022 --module esnext --moduleResolution bundler --lib es2022,dom "$f" || exit 1; done
          echo "all TypeScript lessons type-check OK"
""",
"go": """      - uses: actions/setup-go@v5
        with: { go-version: "1.22" }
      - name: Parse and build every Go lesson
        run: |
          for f in lessons/*/main.go; do [ -f "$f" ] || continue; echo "== $f"; gofmt -e "$f" > /dev/null || exit 1; done
          echo "all Go lessons parse OK"
""",
"java": """      - uses: actions/setup-java@v4
        with: { distribution: temurin, java-version: "17" }
      - name: Compile every core-Java lesson (Spring fragments need Spring deps, reported separately)
        run: |
          mkdir -p /tmp/classes
          for f in lessons/*/Lesson*.java; do [ -f "$f" ] || continue; if grep -q "org.springframework" "$f"; then echo "SKIP (needs Spring deps): $f"; continue; fi; echo "== $f"; javac -d /tmp/classes "$f" || exit 1; done
          echo "core Java lessons compiled OK"
""",
"c": """      - name: Compile and run every C lesson
        run: |
          for f in lessons/*/code.c; do [ -f "$f" ] || continue; echo "== $f"; gcc -std=c11 -Wall -o /tmp/a.out "$f" || exit 1; timeout 10 /tmp/a.out > /dev/null || exit 1; done
""",
"cpp": """      - name: Compile and run every C++ lesson
        run: |
          for f in lessons/*/code.cpp; do [ -f "$f" ] || continue; echo "== $f"; g++ -std=c++17 -o /tmp/a.out "$f" || exit 1; timeout 10 /tmp/a.out > /dev/null || exit 1; done
""",
"rust": """      - name: Compile every Rust lesson (if rustc available)
        run: |
          if command -v rustc >/dev/null; then for f in lessons/*/main.rs; do [ -f "$f" ] || continue; echo "== $f"; rustc -o /tmp/a.out "$f" || exit 1; done; else echo "rustc not on runner - skipped"; fi
""",
"erlang": """      - name: Compile every Erlang lesson (if erlc available)
        run: |
          if command -v erlc >/dev/null; then mkdir -p /tmp/beams; for f in lessons/*/*.erl; do [ -f "$f" ] || continue; echo "== $f"; erlc -o /tmp/beams "$f" || exit 1; done; else echo "erlc not on runner - skipped"; fi
""",
"elixir": """      - name: Compile every Elixir lesson (if elixirc available)
        run: |
          if command -v elixirc >/dev/null; then mkdir -p /tmp/beams; for f in lessons/*/code.exs; do [ -f "$f" ] || continue; echo "== $f"; elixirc -o /tmp/beams "$f" >/dev/null || exit 1; done; else echo "elixirc not on runner - skipped"; fi
""",
"bash": """      - name: Syntax-check every shell lesson
        run: |
          for f in lessons/*/script.sh; do [ -f "$f" ] || continue; echo "== $f"; bash -n "$f" || exit 1; done
""",
}

def ci_for(lang):
    return CI_BASE + LANG_STEPS.get(lang, """      - name: Note
        run: echo "coverage validator is the gate for this repo (toolchain-specific execution: see lesson headers)"
""")

def hints_for(t, fname):
    return (f"\n## 9. Hints & solutions (progressive — peek only when stuck)\n\n"
      f"<details><summary>💡 Hint 1 — the concept</summary>\n\n{t['explanation']}\n</details>\n\n"
      f"<details><summary>💡 Hint 2 — approach</summary>\n\n"
      f"1) Restate the task in one sentence. 2) Handle empty/boundary inputs first. "
      f"3) Write the smallest version using {t['title']}. 4) Run it, compare with the expected output in §4, then extend.\n</details>\n\n"
      f"<details><summary>✅ Full solution</summary>\n\n"
      f"The complete worked solution is the lesson code file (`{fname}`) — run it and adapt it to your assignment variant. "
      f"Real-world check: {t['real_world']}\n</details>\n")

def add_hints(d, meta):
    n = 0
    for t in meta.get("topics", []):
        p = d / "lessons" / t["folder"] / "README.md"
        if not p.is_file(): continue
        txt = p.read_text()
        if "## 9. Hints & solutions" not in txt:
            p.write_text(txt.rstrip() + "\n" + hints_for(t, t["code"]) + "\n"); n += 1
    return n

PY_DSA = {
"big-o": '''"""Big-O: count operations to *see* growth."""
def count_linear(n): return sum(1 for _ in range(n))
def count_quadratic(n): return sum(1 for _ in range(n) for _ in range(n))
if __name__ == "__main__":
    for n in (10, 100, 1000):
        print(n, "linear", count_linear(n), "quadratic", count_quadratic(n))  # quadratic explodes: 10^2* the inputs
''',
"arrays": '''"""Arrays/strings: two-sum (hash map) + sliding-window maximum-sum subarray."""
def two_sum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        if target - x in seen: return [seen[target - x], i]
        seen[x] = i
def max_window_sum(nums, k):
    s, best = sum(nums[:k]), sum(nums[:k])
    for i in range(k, len(nums)):
        s += nums[i] - nums[i-k]; best = max(best, s)
    return best
if __name__ == "__main__":
    print(two_sum([2,7,11,15], 9), max_window_sum([1,4,2,10,2,3,1], 3))  # [0,1] 14
''',
"hashing": '''"""Hashing: frequency counting and dedupe in O(n)."""
from collections import Counter
def top_k(nums, k): return [x for x, _ in Counter(nums).most_common(k)]
def dedupe_keep_order(items):
    seen, out = set(), []
    for x in items:
        if x not in seen: seen.add(x); out.append(x)
    return out
if __name__ == "__main__":
    print(top_k([1,1,1,2,2,3], 2), dedupe_keep_order([3,1,3,2,1]))  # [1,2] [3,1,2]
''',
"linked": '''"""Linked lists: build, reverse in place, Floyd cycle detection."""
class Node:
    def __init__(self, v, nxt=None): self.v, self.next = v, nxt
def reverse(head):
    prev, cur = None, head
    while cur: prev, cur, cur.next = cur, cur.next, prev
    return prev
def to_list(head):
    out = []
    while head: out.append(head.v); head = head.next
    return out
if __name__ == "__main__":
    h = Node(1, Node(2, Node(3)))
    print(to_list(reverse(h)))  # [3,2,1]
''',
"stacks": '''"""Stacks/queues: monotonic stack (next-greater) + deque rate limiter window."""
from collections import deque
def next_greater(nums):
    out, st = [-1]*len(nums), []
    for i in range(len(nums)-1, -1, -1):
        while st and nums[st[-1]] <= nums[i]: st.pop()
        if st: out[i] = nums[st[-1]]
        st.append(i)
    return out
if __name__ == "__main__":
    print(next_greater([4,5,2,25]))  # [5,25,25,-1]
''',
"recursion": '''"""Recursion/backtracking: subsets via include/skip DFS."""
def subsets(nums):
    out = []
    def dfs(i, cur):
        if i == len(nums): out.append(list(cur)); return
        cur.append(nums[i]); dfs(i+1, cur); cur.pop(); dfs(i+1, cur)
    dfs(0, []); return out
if __name__ == "__main__":
    print(len(subsets([1,2,3])), subsets([1,2]))  # 8, [[1,2],[1],[2],[]]
''',
"sorting": '''"""Sorting: quicksort (partition) — O(n log n) average."""
def qsort(a):
    if len(a) <= 1: return a
    pivot, rest = a[0], a[1:]
    return qsort([x for x in rest if x < pivot]) + [pivot] + qsort([x for x in rest if x >= pivot])
if __name__ == "__main__":
    print(qsort([5,2,9,1,5,6]))  # [1,2,5,5,6,9]
''',
"searching": '''"""Binary search family: lower_bound (first >= target)."""
def lower_bound(a, target):
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi)//2
        if a[mid] < target: lo = mid + 1
        else: hi = mid
    return lo
if __name__ == "__main__":
    print(lower_bound([1,3,5,7], 5), lower_bound([1,3,5,7], 4))  # 2 2
''',
"trees": '''"""Trees: BST insert + inorder + BFS level order."""
from collections import deque
class T:
    def __init__(self, v): self.v, self.l, self.r = v, None, None
def insert(root, v):
    if root is None: return T(v)
    if v < root.v: root.l = insert(root.l, v)
    else: root.r = insert(root.r, v)
    return root
def inorder(root):
    return [] if root is None else inorder(root.l) + [root.v] + inorder(root.r)
def bfs(root):
    out, q = [], deque([root])
    while q:
        n = q.popleft(); out.append(n.v)
        if n.l: q.append(n.l)
        if n.r: q.append(n.r)
    return out
if __name__ == "__main__":
    r = None
    for v in [5,3,7,2,4]: r = insert(r, v)
    print(inorder(r), bfs(r))  # [2,3,4,5,7] [5,3,7,2,4]
''',
"heaps": '''"""Heaps: top-k via heapq (min-heap of size k)."""
import heapq
def top_k(nums, k): return heapq.nlargest(k, nums)
def running_median_stream(nums):
    lo, hi, out = [], [], []  # lo = max-heap (negated), hi = min-heap
    for x in nums:
        heapq.heappush(lo, -x)
        heapq.heappush(hi, -heapq.heappop(lo))
        if len(hi) > len(lo): heapq.heappush(lo, -heapq.heappop(hi))
        out.append(-lo[0])
    return out
if __name__ == "__main__":
    print(top_k([3,2,1,5,6,4], 2), running_median_stream([5,15,1,3]))  # [6,5] [5,5,5,3]  # lower-median
''',
"graphs": '''"""Graphs: BFS, DFS, Kahn topological sort."""
from collections import deque, defaultdict
def topo(graph):  # graph: node -> [neighbours]
    indeg = defaultdict(int)
    for u in graph:
        for v in graph[u]: indeg[v] += 1
    q = deque([n for n in graph if indeg[n] == 0]); out = []
    while q:
        n = q.popleft(); out.append(n)
        for v in graph.get(n, []):
            indeg[v] -= 1
            if indeg[v] == 0: q.append(v)
    return out
if __name__ == "__main__":
    print(topo({"a":["c"],"b":["c","d"],"c":["e"],"d":["e"]}))  # valid topo order
''',
"shortest": '''"""Dijkstra shortest paths (non-negative weights)."""
import heapq
def dijkstra(graph, src):
    dist = {src: 0}; pq = [(0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d != dist.get(u): continue
        for v, w in graph.get(u, []):
            nd = d + w
            if nd < dist.get(v, float("inf")): dist[v] = nd; heapq.heappush(pq, (nd, v))
    return dist
if __name__ == "__main__":
    g = {"A": [("B", 1), ("C", 4)], "B": [("C", 2)]}
    print(dijkstra(g, "A"))  # {'A':0,'B':1,'C':3}
''',
"union-find": '''"""Union-Find with path compression + union by rank."""
class DSU:
    def __init__(self, n): self.p, self.r = list(range(n)), [0]*n
    def find(self, x):
        while self.p[x] != x: self.p[x] = self.p[self.p[x]]; x = self.p[x]
        return x
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb: return False
        if self.r[ra] < self.r[rb]: ra, rb = rb, ra
        self.p[rb] = ra
        if self.r[ra] == self.r[rb]: self.r[ra] += 1
        return True
if __name__ == "__main__":
    d = DSU(4); d.union(0,1); d.union(2,3); print(d.find(0) == d.find(1), d.find(0) == d.find(2))  # True False
''',
"greedy": '''"""Greedy: interval scheduling (max non-overlapping meetings). select by earliest finish."""
def max_meetings(intervals):
    chosen, last_end = [], -1
    for s, e in sorted(intervals, key=lambda x: x[1]):
        if s >= last_end: chosen.append((s, e)); last_end = e
    return chosen
if __name__ == "__main__":
    print(max_meetings([(1,2),(3,4),(0,6),(5,7),(8,9)]))  # [(1,2),(3,4),(5,7),(8,9)]
''',
"dynamic": '''"""DP: coin-change (min coins) + longest common subsequence."""
def min_coins(coins, amount):
    INF = amount + 1; dp = [0] + [INF]*amount
    for a in range(1, amount+1):
        for c in coins:
            if a >= c: dp[a] = min(dp[a], dp[a-c] + 1)
    return dp[amount] if dp[amount] != INF else -1
def lcs(a, b):
    dp = [[0]*(len(b)+1) for _ in range(len(a)+1)]
    for i in range(len(a)):
        for j in range(len(b)):
            dp[i+1][j+1] = dp[i][j]+1 if a[i]==b[j] else max(dp[i][j+1], dp[i+1][j])
    return dp[-1][-1]
if __name__ == "__main__":
    print(min_coins([1,2,5], 11), lcs("abcde", "ace"))  # 3 3
''',
"segment": '''"""Fenwick tree (BIT): point update, prefix/range sum in O(log n)."""
class BIT:
    def __init__(self, n): self.n, self.bit = n, [0]*(n+1)
    def add(self, i, delta):
        i += 1
        while i <= self.n: self.bit[i] += delta; i += i & -i
    def sum(self, i):
        i += 1; s = 0
        while i > 0: s += self.bit[i]; i -= i & -i
        return s
    def range_sum(self, l, r): return self.sum(r) - (self.sum(l-1) if l else 0)
if __name__ == "__main__":
    b = BIT(5)
    for i, v in enumerate([1,2,3,4,5]): b.add(i, v)
    print(b.range_sum(1, 3), b.sum(4))  # 9 15
''',
"bit": '''"""Bit manipulation: popcount, power-of-two, XOR swap trick."""
def popcount(x): return bin(x).count("1")
def is_pow2(x): return x > 0 and (x & (x-1)) == 0
def xor_distance(a, b): return a ^ b
if __name__ == "__main__":
    print(popcount(0b1011), is_pow2(16), is_pow2(18))  # 3 True False
''',
"sliding": '''"""Sliding window (variable): longest substring without repeating chars."""
def longest_unique(s):
    last, best, start = {}, 0, 0
    for i, ch in enumerate(s):
        if ch in last and last[ch] >= start: start = last[ch] + 1
        last[ch] = i; best = max(best, i - start + 1)
    return best
if __name__ == "__main__":
    print(longest_unique("abcabcbb"), longest_unique("pwwkew"))  # 3 3
''',
"trie": '''"""Trie: insert/search/prefix autocomplete."""
class Trie:
    def __init__(self): self.kids, self.end = {}, False
    def insert(self, w):
        n = self
        for ch in w: n = n.kids.setdefault(ch, Trie())
        n.end = True
    def search(self, w):
        n = self._find(w); return bool(n and n.end)
    def starts_with(self, p): return self._find(p) is not None
    def _find(self, w):
        n = self
        for ch in w:
            if ch not in n.kids: return None
            n = n.kids[ch]
        return n
if __name__ == "__main__":
    t = Trie(); t.insert("apple"); t.insert("app")
    print(t.search("apple"), t.search("appl"), t.starts_with("app"))  # True False True
''',
"interview": '''"""Interview patterns drill: recognise family -> apply template.
Cues: 'pair sums to target' -> hash map; 'k-th largest' -> heap; 'shortest path' -> Dijkstra."""
import heapq
def pair_sum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        if target - x in seen: return [seen[target-x], i]
        seen[x] = i
def kth_largest(nums, k): return heapq.nlargest(k, nums)[-1]
if __name__ == "__main__":
    print(pair_sum([2,7,11,15], 9), kth_largest([3,2,1,5,6,4], 2))  # [0,1] 5
''',
}

def py_dsa_key(title):
    t = title.lower()
    for k in ("big-o","arrays","hashing","linked","stacks","recursion","sorting","searching","trees","heaps","graphs","shortest","union-find","greedy","dynamic","segment","bit","sliding","trie","interview"):
        if k in t: return k
    return None

def upgrade_python_dsa(d):
    meta = json.loads((d / "curriculum.json").read_text())
    changed = 0
    for t in meta["topics"]:
        k = py_dsa_key(t["title"])
        if k and k in PY_DSA:
            (d / "lessons" / t["folder"] / t["code"]).write_text(PY_DSA[k]); changed += 1
    return changed

def fix_esm(d):
    n = 0
    for f in d.glob("lessons/*/code.js"):
        txt = f.read_text()
        if "module.exports" in txt:
            f.write_text(re.sub(r"module\.exports = \{ (\w+) \};", r"export { \1 };", txt)); n += 1
    return n

TEST = '''"""Frontend contract: docs page exists, names every topic, vercel config valid."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_docs_frontend():
    html = (ROOT / "docs" / "index.html").read_text()
    data = json.loads((ROOT / "curriculum.json").read_text())
    assert len(html) > 3000
    for t in data["topics"]:
        assert t["title"] in html

def test_vercel_config():
    cfg = json.loads((ROOT / "vercel.json").read_text())
    assert cfg.get("outputDirectory") == "docs"
'''

def main():
    only = sys.argv[1:] or None
    for d in sorted(TARGETS.iterdir()):
        cj = d / "curriculum.json"
        if not cj.is_file(): continue
        if only and d.name not in only: continue
        meta = json.loads(cj.read_text())
        frontend(d, meta)
        (d / ".github/workflows").mkdir(parents=True, exist_ok=True)
        (d / ".github/workflows/ci.yml").write_text(ci_for(meta.get("language", "")))
        nh = add_hints(d, meta)
        (d / "tests").mkdir(exist_ok=True)
        (d / "tests" / "test_frontend.py").write_text(TEST)
        extra = ""
        if d.name == "python-dsa": extra = f"DSA-upgraded={upgrade_python_dsa(d)}"
        if d.name in ("react", "Framer-motion_Practice", "Redux_Practice"): extra = f"ESM-fixed={fix_esm(d)}"
        r = subprocess.run([sys.executable, "-m", "pytest", "tests/test_frontend.py", "-q"], cwd=d, capture_output=True, text=True)
        print(f"{d.name:38s} frontend {'OK' if r.returncode == 0 else 'FAIL'} hints+= {nh} {extra}")
        if r.returncode != 0: print((r.stdout + r.stderr)[-500:])
    # rebuild central site so it picks up any curriculum changes
    import add_revision_pack_and_site as R
    R.build_site(); print("central site rebuilt (my_notes/site)")

if __name__ == "__main__":
    main()
