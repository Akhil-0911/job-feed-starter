import json, threading
from urllib.request import urlopen
from urllib.error import HTTPError

import pytest

from jobfeed.feed import load, search, fresher_feed, min_years
from jobfeed.server import make_server

J = lambda id, title, city, exp, day, company="Acme Labs": {
    "id": id, "title": title, "company": company, "city": city, "experience": exp,
    "posted_on": f"2026-11-{day:02d}", "url": f"https://x/{id}"}

JOBS = [
    J("a", "Data Analyst", "bangalore", "0-2 yrs", 5),
    J("b", "DATA ANALYST", "Pune", "Fresher", 20),
    J("c", "Backend Engineer", "PUNE", "1-3 years", 12),
    J("d", "Data Analyst", "Pune", "3-5 years", 28),
    J("e", "Marketing Intern", "Gurgaon", "Internship", 1),
]
ids = lambda rows: [r["id"] for r in rows]


def test_search_defaults_to_fresher_newest_first():
    assert ids(search(JOBS)) == ["b", "c", "a", "e"]


def test_search_city_uses_aliases_and_ignores_case():
    assert ids(search(JOBS, city="Bengaluru")) == ["a"]
    assert ids(search(JOBS, city=" pune ")) == ["b", "c"]
    assert ids(search(JOBS, city="gurugram")) == ["e"]


def test_search_role_contains_ignores_case():
    assert ids(search(JOBS, role_contains="analyst")) == ["b", "a"]
    assert ids(search(JOBS, city="Pune", role_contains="ANALYST")) == ["b"]


def test_search_fresher_only_false_includes_experienced():
    assert ids(search(JOBS, city="Pune", role_contains="analyst", fresher_only=False)) == ["d", "b"]


def test_search_blank_filters_mean_no_filter_and_empty_result_is_list():
    assert ids(search(JOBS, city="", role_contains="  ")) == ids(search(JOBS))
    assert search(JOBS, city="Atlantis") == []


def test_search_does_not_mutate_input():
    before = json.dumps(JOBS)
    search(JOBS, city="bangalore")
    assert json.dumps(JOBS) == before


def test_real_data_feed_is_clean():
    jobs = load()
    feed = fresher_feed(jobs)
    assert all(min_years(j["experience"]) <= 1 for j in feed)
    assert {j["city"] for j in feed} == {"Bengaluru", "New Delhi", "Pune", "Gurugram",
                                         "Mumbai", "Hyderabad", "Remote"}
    assert "J301" not in ids(feed)  # utm copy of J169


@pytest.fixture(scope="module")
def base_url():
    srv = make_server(port=0, jobs=JOBS)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def get(url):
    with urlopen(url) as r:
        return r.status, r.headers["Content-Type"], json.loads(r.read())


def test_http_jobs_endpoint(base_url):
    status, ctype, body = get(f"{base_url}/jobs?city=Pune&q=analyst")
    assert status == 200 and ctype.startswith("application/json")
    assert ids(body) == ["b"]
    assert ids(get(f"{base_url}/jobs")[2]) == ["b", "c", "a", "e"]
    assert ids(get(f"{base_url}/jobs?city=pune&q=analyst&fresher=false")[2]) == ["d", "b"]


def test_http_root_points_to_jobs(base_url):
    assert get(f"{base_url}/")[2]["try"] == "/jobs?city=Pune&q=analyst"


def test_http_unknown_path_is_404(base_url):
    with pytest.raises(HTTPError) as e:
        urlopen(f"{base_url}/nope")
    assert e.value.code == 404
