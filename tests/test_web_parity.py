"""The web page re-implements the feed in JS (web/feed.js). Make sure it agrees with Python."""
import json, shutil, subprocess
from pathlib import Path

import pytest

from jobfeed.feed import load, search, normalize_city, min_years

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")
QUERIES = [
    {}, {"city": "Pune"}, {"city": "bangalore"}, {"city": "DELHI"}, {"city": "Navi Mumbai"},
    {"role_contains": "analyst"}, {"city": "Pune", "role_contains": "analyst"},
    {"role_contains": "intern", "fresher_only": False}, {"fresher_only": False},
]
CITIES = ["bangalore", "Bangalore", " PUNE ", "navi  mumbai", "Gurgaon", "remote", "new delhi"]
EXPERIENCE = ["0-2 yrs", "1-3 years", "5+ years", "Fresher", "Internship", "0 to 1 year", "n/a"]

JS = r"""
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const [feedPath, inPath] = process.argv.slice(2);
const f = await import(pathToFileURL(feedPath).href);
const { jobs, queries, cities, experience } = JSON.parse(readFileSync(inPath, "utf8"));
console.log(JSON.stringify({
  searches: queries.map((q) => f.search(jobs, {
    city: q.city ?? null, roleContains: q.role_contains ?? null, fresherOnly: q.fresher_only ?? true,
  }).map((j) => j.id + "|" + j.city)),
  cities: cities.map(f.normalizeCity),
  experience: experience.map(f.minYears),
}));
"""


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_js_feed_matches_python(tmp_path):
    jobs = load()
    inp = tmp_path / "in.json"
    inp.write_text(json.dumps({"jobs": jobs, "queries": QUERIES, "cities": CITIES,
                               "experience": EXPERIENCE}), encoding="utf-8")
    script = tmp_path / "run.mjs"
    script.write_text(JS, encoding="utf-8")
    out = subprocess.run([NODE, str(script), str(ROOT / "web" / "feed.js"), str(inp)],
                         capture_output=True, text=True, encoding="utf-8", check=True)
    js = json.loads(out.stdout)

    assert js["cities"] == [normalize_city(c) for c in CITIES]
    assert js["experience"] == [min_years(e) for e in EXPERIENCE]
    for q, got in zip(QUERIES, js["searches"]):
        assert got == [j["id"] + "|" + j["city"] for j in search(jobs, **q)], q


def test_web_data_matches_source():
    """web/jobs.json is a deploy copy of data/jobs.json -- they must not drift."""
    assert json.loads((ROOT / "web" / "jobs.json").read_text(encoding="utf-8")) == load()
