"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json, re
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / "jobs.json"

def load(path=DEFAULT_DATA):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def normalize_city(city):
    c = " ".join(city.split())  # trim + collapse inner whitespace
    return CITY_ALIASES.get(c.lower(), c.title())

def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = experience.lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None

def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job["experience"])
    return y is not None and y <= 1

TRACKING_PARAMS = {"gclid", "fbclid", "ref", "source"}

def canonical_url(url):
    """Lowercase scheme/host, drop utm_* and other tracking params, fragment and trailing slash."""
    p = urlsplit((url or "").strip())
    query = urlencode([(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
                       if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS])
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), query, ""))

def _norm(text):
    return " ".join(text.split()).casefold()

def dedupe_key(job):
    return (_norm(job["company"]), _norm(job["title"]),
            normalize_city(job["city"]).casefold(), canonical_url(job.get("url")))

def dedupe(jobs):
    """Remove the same post listed twice: same company + title + city (ignoring case and
    city aliases) pointing at the same URL (ignoring tracking params). Keeps the first copy.
    The URL is part of the key because different posts can share company + title + city."""
    seen, out = set(), []
    for j in jobs:
        k = dedupe_key(j)
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out

def fresher_feed(jobs):
    """Fresher posts only, cities normalized, duplicates removed.
    Filter before dedupe so a non-fresher copy can never knock out a fresher one."""
    return dedupe([dict(j, city=normalize_city(j["city"])) for j in jobs if is_fresher(j)])

def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Clean `jobs`, filter them and return them newest first.

    city          -- matched after normalizing, so "bangalore", "Bengaluru", "BENGALURU" are equal.
    role_contains -- case-insensitive substring of the title ("analyst" matches "DATA ANALYST").
    fresher_only  -- keep only posts accepting 0-1 years (default True).
    Blank strings count as "no filter". Ties on posted_on keep their input order.
    """
    if fresher_only:
        pool = fresher_feed(jobs)
    else:
        pool = dedupe([dict(j, city=normalize_city(j["city"])) for j in jobs])
    if city and city.strip():
        want = normalize_city(city).casefold()
        pool = [j for j in pool if j["city"].casefold() == want]
    if role_contains and role_contains.strip():
        needle = _norm(role_contains)
        pool = [j for j in pool if needle in _norm(j["title"])]
    return sorted(pool, key=lambda j: j["posted_on"], reverse=True)
