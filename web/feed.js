// Browser port of jobfeed/feed.py. Keep the two in sync: tests/test_web_parity.py checks it.

export const CITY_ALIASES = {
  bangalore: "Bengaluru", gurgaon: "Gurugram", delhi: "New Delhi", "navi mumbai": "Mumbai",
};
const TRACKING_PARAMS = new Set(["gclid", "fbclid", "ref", "source"]);

const squash = (s) => String(s ?? "").split(/\s+/).filter(Boolean).join(" ");
const norm = (s) => squash(s).toLowerCase();
const titleCase = (s) => s.toLowerCase().replace(/(^|[^\p{L}])(\p{L})/gu, (_, pre, ch) => pre + ch.toUpperCase());

export function normalizeCity(city) {
  const c = squash(city);
  return CITY_ALIASES[c.toLowerCase()] ?? titleCase(c);
}

export function minYears(experience) {
  const e = String(experience ?? "").toLowerCase();
  if (e.includes("fresher") || e.includes("intern")) return 0;
  const nums = e.match(/\d+/g);
  return nums ? Math.min(...nums.map(Number)) : null;
}

export const isFresher = (job) => {
  const y = minYears(job.experience);
  return y !== null && y <= 1;
};

export function canonicalUrl(url) {
  const raw = String(url ?? "").trim();
  try {
    const u = new URL(raw);
    const kept = [...u.searchParams].filter(
      ([k]) => !k.toLowerCase().startsWith("utm_") && !TRACKING_PARAMS.has(k.toLowerCase()));
    u.search = new URLSearchParams(kept).toString();
    u.hash = "";
    return `${u.protocol}//${u.host}${u.pathname.replace(/\/+$/, "")}${u.search}`;
  } catch {
    return raw;
  }
}

const dedupeKey = (j) =>
  [norm(j.company), norm(j.title), normalizeCity(j.city).toLowerCase(), canonicalUrl(j.url)].join("\u0000");

export function dedupe(jobs) {
  const seen = new Set();
  return jobs.filter((j) => {
    const k = dedupeKey(j);
    if (seen.has(k)) return false;
    seen.add(k);
    return true;
  });
}

const withCity = (j) => ({ ...j, city: normalizeCity(j.city) });

export const fresherFeed = (jobs) => dedupe(jobs.filter(isFresher).map(withCity));

export function search(jobs, { city = null, roleContains = null, fresherOnly = true } = {}) {
  let pool = fresherOnly ? fresherFeed(jobs) : dedupe(jobs.map(withCity));
  if (city && city.trim()) {
    const want = normalizeCity(city).toLowerCase();
    pool = pool.filter((j) => j.city.toLowerCase() === want);
  }
  if (roleContains && roleContains.trim()) {
    const needle = norm(roleContains);
    pool = pool.filter((j) => norm(j.title).includes(needle));
  }
  // Array.prototype.sort is stable, so ties keep input order (same as Python's sorted).
  return [...pool].sort((a, b) => (a.posted_on < b.posted_on ? 1 : a.posted_on > b.posted_on ? -1 : 0));
}
