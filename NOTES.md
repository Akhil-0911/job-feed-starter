**Broke:** `min_years` took the last number ("0-2 yrs" -> 2, "1-3 years" -> 3), so real fresher posts were dropped; city aliases and dedupe compared raw, case-sensitive text.
**Also broke (untested):** `fresher_feed` deduped before filtering/normalizing, so `bangalore` != `Bengaluru` and a non-fresher copy could hide a fresher one; `load()` only worked from the repo root.
**Changed:** min of all numbers; case-insensitive aliases; dedupe on casefolded company/title + normalized city + URL minus `utm_*`; filter -> normalize -> dedupe. Feed: 132 -> 206 posts.
**Dedupe choice:** URL is in the key because 69 *different* posts (other id/date/experience) share company+title+city; keying on those 3 alone deletes real jobs. Removes exactly the 25 utm copies (J301-J325).
**Backend:** `search()` cleans input, matches city via aliases and role case-insensitively, newest first. `python -m jobfeed.server` serves `GET /jobs?city=Pune&q=analyst` (stdlib, no deps).
**Frontend (did both tracks):** static page in `web/`, live at https://akhil-0911.github.io/job-feed-starter/; `feed.js` ports the Python logic and a test asserts JS and Python return identical results on the real data.
**Data oddities kept:** 9 "Senior Software Engineer" posts say Fresher, 43 "...Intern" posts want 2+ years. I filter on `experience` as specified, not the title.
**Threw away:** dedupe on company+title+city only (deletes real jobs); Flask/FastAPI (stdlib is enough); pre-cleaning JSON for the page (kept the raw data so the page does the filtering).
**Limits:** `web/jobs.json` is a manual copy of the data (a test catches drift); light mode not checked visually; the API reloads data only on restart; no pagination.
**AI use:** built with Claude Code; I reviewed and ran every change. Tests: original 3 untouched, 15 total pass.
