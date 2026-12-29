# Bucket 4: Reading release data from GitHub with minimal code

## 1. Question of this bucket

When Blender starts, Easy Text checks whether a newer release is on GitHub and offers it, installed from the release zip.
This bucket asks how to read release data and download the asset with the least code: which REST endpoints, which
fields, how a private repository is reached with a fine-grained token, rate limits and conditional requests, static
alternatives, what Python in Blender 5.2 offers for HTTP, timeouts and error handling, and what happens when GitHub is down.

## 2. Method

WebSearch (standard mode) and WebFetch on the pages that matter; curl in Bash where WebFetch was refused (403) and for
source files. Every fact below was read on the page or in the source, unless marked "unverified".

Queries (standard mode):
- GitHub REST API get the latest release endpoint releases/latest
- GitHub REST API rate limits unauthenticated 60 requests per hour conditional requests ETag 304
- GitHub fine-grained personal access token Contents read-only permission create expiration
- Blender 5.2 Python bundled requests module urllib
- GitHub REST API download release asset Accept application/octet-stream redirect
- Blender 5.2 release notes Python version bundled
- Blender extensions platform index.json remote repository update check blender_manifest.toml
- requests library drops Authorization header on redirect to different host

Pages read: GitHub REST docs (releases, release assets, rate limits, troubleshooting, best practices), GitHub
docs on personal access tokens, GitHub Pages limits, GitHub blog, GitHub status API, Blender manual (static extension
repository), Blender developer release notes 5.1 and 5.2 (Python API), Blender 5.2.0 build file (versions.cmake),
CPython 3.13 urllib/request.py, Python docs for urllib.request.

Not reachable through WebFetch or curl: github.com issue pages (403), the Blender 5.2 manual extensions "update" text
(not found on the static page).

## 3. Hits

1. **Releases REST API (Get the latest release, Get a release asset)**
   https://docs.github.com/en/rest/releases/releases (no date on page)
   - `GET /repos/{owner}/{repo}/releases/latest`: "View the latest published full release". Latest = "the most recent
     non-prerelease, non-draft release, sorted by the created_at attribute". Relevance A.
   - Response fields: `tag_name`, `name` (string or null), `published_at` (date-time, may be null), `assets[].name`,
     `assets[].browser_download_url`, `assets[].url`. Relevance A.
   - Pitfall: a prerelease is never returned by `/latest`, so a tag must be used for betas (`/releases/tags/{tag}`).

2. **Releases assets REST API**
   https://docs.github.com/en/rest/releases/assets (no date)
   - Asset object: required `name`, `url`, `browser_download_url`, `size` (integer), `content_type`. Relevance A.
   - Binary download: set `Accept: application/octet-stream` on the asset `url`. "The API will either redirect the
     client to the location, or stream it directly if possible." "API clients should handle both a 200 or 302
     response." Relevance A.
   - The doc's own curl example omits the Authorization header "for brevity"; the page says most endpoints take
     `Authorization: Bearer <token>`. Relevance B.

3. **GitHub REST rate limits**
   https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api (no date)
   - "The primary rate limit for unauthenticated requests is 60 requests per hour." Authenticated personal tokens:
     5,000 requests per hour. Secondary limits exist, "subject to change without notice". Relevance A.
   - The page itself does not mention conditional requests and their effect on the limit.

4. **Troubleshooting the REST API (403/429, retry headers)**
   https://docs.github.com/en/rest/using-the-rest-api/troubleshooting-the-rest-api (no date)
   - Over the limit: `403 Forbidden` or `429 Too Many Requests`, with `x-ratelimit-remaining: 0`.
   - Order of handling: honour `retry-after` first; else wait until `x-ratelimit-reset` (UTC epoch seconds); else wait
     at least one minute and back off exponentially. "Continuing to make requests while you are rate limited may
     result in the banning of your integration." Relevance A.

5. **Best practices for using the REST API (ETag, 304)**
   https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api (no date)
   - Most endpoints return `ETag`; send it back in `If-None-Match`; many return `Last-Modified` / `If-Modified-Since`.
     A 304 means unchanged. Relevance A.
   - "does not count against your primary rate limit if a 304 response is returned" BUT only when "the request was made
     while correctly authorized with an Authorization header". So the free 304 is not granted to unauthenticated
     requests. Relevance A (this decides the design: a token or no conditional savings).

6. **Managing personal access tokens (fine-grained vs classic, expiry, permissions)**
   https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens
   - GitHub "recommends that you use fine-grained personal access tokens instead of personal access tokens (classic)".
   - Permission levels are `read`, `write`, `admin`; "write always includes read". Repository permission "Contents"
     offers `read` and `write`. Relevance A.
   - Default expiry 30 days if none is given; `expires_in` accepts 1 to 366 or `none`; an owner's lifetime policy can
     block infinite lifetimes. Tokens unused for a year are removed automatically. Relevance A.
   - Each token can be limited to specific repositories. Relevance A.
   - Not stated on the page: whether a read-only Contents token can download release assets (see section 6).

7. **GitHub blog: introducing fine-grained personal access tokens**
   https://github.blog/security/application-security/introducing-fine-grained-personal-access-tokens-for-github/
   (2022-10-18, updated 2022-10-20)
   - Purpose: each token gets the least access needed, limited to chosen repositories and owners. Background only.
     Relevance B.

8. **GitHub Pages limits**
   https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits (no date)
   - Published site up to 1 GB; soft bandwidth limit 100 GB per month; soft limit 10 builds per hour. Relevance B
     (a static `index.json` on Pages is viable, but has its own soft limits, and Pages is not the place for the
     zip itself).

9. **GitHub status API**
   https://www.githubstatus.com/api/v2/status.json (status page https://www.githubstatus.com/)
   - Machine-readable status: `status.indicator` (e.g. `none` = all systems operational) and `page.updated_at`.
     Fetched 2026-12-29 with indicator `none`. Relevance B (for a diagnostics line, not for the update check itself).

10. **Blender extensions: static extensions repository (manual)**
    https://docs.blender.org/manual/en/dev/advanced/extensions/creating_repository/static_repository.html
    (manual "dev" version, page footer "Last updated on 2026-12-29")
    - A static JSON index can be generated with `blender --command extension server-generate --repo-dir <dir>`, which
      lists all `.zip` extensions as `index.json`. Remote repository added via Get Extensions > Repositories > Add
      Remote Repository. Relevance A (a static index is an option, instead of our own parsing of the release API).
    - Archive URLs in the index carry query parameters (`repository`, `blender_version_min`, `platforms`); the
      official platform uses a `sha256:` path. Static JSON files do not get the platform/version filtering.
      Relevance B.
    - The page does not describe a polling interval or how Blender compares versions (unverified).

11. **Blender 5.1 Python API release notes (Python version)**
    https://developer.blender.org/docs/release_notes/5.1/python_api/
    - "Python has been upgraded to version 3.13, matching the VFX platform 2026." Relevance B (context: the 5.2 line
      uses the same Python line, see 12).

12. **Blender 5.2.0 build configuration, `versions.cmake` (tag v5.2.0)**
    https://raw.githubusercontent.com/blender/blender/v5.2.0/build_files/build_environment/cmake/versions.cmake
    - `PYTHON_VERSION 3.13.13`, `PYTHON_SHORT_VERSION 3.13`.
    - Bundled `requests` stack with comments "Needed by Python's `requests` module (so add-ons can authenticate against
      trusted certificates)": `REQUESTS_VERSION 2.32.3`, `CERTIFI_VERSION 2025.4.26`, `URLLIB3_VERSION 2.4.0`,
      `IDNA_VERSION 3.10`, `CHARSET_NORMALIZER_VERSION 3.4.1`. Relevance A. This is the source for "requests is
      bundled in 5.2.0 builds" (build dependency list; a live `import requests` in Blender still needs to be run
      on the PC).

13. **Blender 5.2 Python API release notes**
    https://developer.blender.org/docs/release_notes/5.2/python_api/
    - Fetched; no statement on the Python interpreter version and no mention of urllib or requests. C (checked, empty
      for our question).

14. **Blender API change log 5.2**
    https://docs.blender.org/api/5.2/change_log.html
    - Fetched; no HTTP or requests statements. C.

15. **CPython 3.13 `Lib/urllib/request.py` (source, tag v3.13.0)**
    https://raw.githubusercontent.com/python/cpython/v3.13.0/Lib/urllib/request.py
    - `redirect_request` copies all request headers except `content-length` and `content-type`
      (`CONTENT_HEADERS = ("content-length", "content-type")`). So `Authorization` IS forwarded by urllib on a redirect,
      also to another host. Relevance A (this is the token-leak risk for the asset download, see section 5).

16. **Python docs: urllib.request**
    https://docs.python.org/3/library/urllib.request.html
    - `urlopen(url, data=None, [timeout, ]*, context=None)`; the timeout applies to HTTP/HTTPS (default: global socket
      timeout). Redirects followed automatically. Exceptions from reading the response (`TimeoutError`,
      `RemoteDisconnected`) are not wrapped in `URLError`; HTTP error codes become `HTTPError` (subclass of `URLError`
      in `urllib.error`). Relevance A.

17. **requests: Authorization stripped on off-host redirect (search hit, issue text not fetchable)**
    https://github.com/psf/requests/issues/2949 (403 via curl; seen in search result only)
    - Search snippets: requests drops `Authorization` on host change by design (CVE-2014-1829 and CVE-2018-18074
      follow-ups). Relevance C (not fetched; only relevant if requests is used).

## 4. Patterns

- **The API is enough, no scraping:** all hits agree that `releases/latest` plus `assets[]` gives the zip URL with one
  request, and that `Accept: application/octet-stream` (or the `browser_download_url`) gets the bytes (hits 1, 2).
- **Authentication changes the math:** the free 304 for conditional requests (hit 5) and the 5000/h budget (hit 3)
  both need `Authorization`. Without a token the budget is 60 per hour per IP, which is plenty for one check per
  Blender start, but not for many users behind one NAT.
- **Redirect handling is where the token can leak:** GitHub documents a 302 for asset downloads (hit 2) and the
  target is a pre-signed storage URL. urllib forwards `Authorization` on redirects (hit 15), requests strips it on
  off-host redirects (hit 17). The two libraries disagree, and the reply has to be designed for urllib.
- **Blender ships the HTTP stack:** the 5.2.0 build lists requests 2.32.3 with its certifi chain (hit 12), while
  urllib is in every Python (hit 16). The 2017 mailing-list statement (search only, not fetched) said the same
  for earlier versions.
- **Static files as an alternative are supported by Blender itself:** the manual describes index.json repositories
  with `server-generate` (hit 10). The docs do not say how often Blender refreshes them (unverified).

Contradictions and gaps: none between the official sources. The main gap is the token on the asset redirect
(documented behaviour for private assets is not on the page, see section 6).

## 5. Best ideas for Easy Text

1. **Public repository: no token at all, one request for the check and one for the zip.** Call
   `GET https://api.github.com/repos/<owner>/<repo>/releases/latest` with `User-Agent` and
   `Accept: application/vnd.github+json` (hits 1, 2); pick the asset whose `name` ends in `.zip`; download
   `browser_download_url` (public, no redirect API step). Budget: 60 per hour per IP is enough for one check per
   start. Fallback when rate limited (403/429, hit 4): show "update check skipped", do not retry.

2. **Private phase (owner only): a fine-grained token with Contents read-only on that one repository, stored on the PC
   outside the repository and the zip** (hit 6: repository selection, default expiry 30 days, up to 366, owner
   policy). For the asset: call the asset `url` with `Accept: application/octet-stream` and the token, and follow the
   302 WITHOUT forwarding `Authorization` (hit 15 shows urllib forwards it; a 10-line `HTTPRedirectHandler` subclass
   removes it). Keep the token out of `browser_download_url`. Put a 30-day expiry in the reminder list (hit 6).

3. **Conditional request to save the budget, only with the token** (hit 5): store the `ETag` of the last
   `releases/latest` answer in the add-on preferences and send `If-None-Match`; a 304 costs nothing against the limit
   when authorized. Without a token skip this (no benefit).

4. **Reuse the outage-safe Blender stack: `urllib.request` with `timeout=10`, catch `HTTPError`, `URLError`,
   `TimeoutError`, `OSError` (hit 16)**, and treat every error as "no update info, start normally". No retry loop at
   start-up. Optional: the GitHub status API (hit 9) only to phrase the message, not to decide. Requests is bundled
   (hit 12) but adds nothing that urllib cannot do for two calls; using it would only add a dependency to test on 5.3.

5. **Static index as the fallback for a public release (only if the API is not wanted):** generate an `index.json`
   with `extension server-generate` (hit 10) and publish it on GitHub Pages (hit 8, 1 GB, 100 GB/month soft). This
   removes the rate-limit question for public readers but needs a Pages build step and does not solve the private
   zip. Owner-only use does not need it.

## 6. Open questions / what could not be verified

- Whether a fine-grained token with only Contents read can download release assets of a private repo: the page says
  "read" is enough for Contents but does not say which endpoints it covers. Verify with a test token on the PC
  (unverified).
- Whether a 302 from the asset API gets a pre-signed URL that rejects an extra Authorization header, or simply
  ignores it: not stated on any fetched page. Our design (strip the header on redirect) is safe either way (unverified
  behaviour).
- Bundled `requests` in Blender 5.2: confirmed as a build dependency in the v5.2.0 tag (hit 12), not as a live
  import. `import requests` in Blender 5.2 and 5.3 has to be run on the PC. Blender 5.2's exact Python patch version
  is 3.13.13 from the build file; the 5.2 release notes do not state it (hit 13).
- Blender 5.3: no source was checked; the 5.2.0 tag is the only one used here.
- How Blender polls a remote repository (interval, version comparison): not on the static repository page
  (unverified). Needed only if the static index route is chosen.
- GitHub 304 exemption for unauthenticated requests: the page explicitly requires the Authorization header
  (hit 5), so no savings without a token.
- The 2017 statement that requests is shipped with Blender (mailing list, search result only) is not used as a fact.
- Exact `Accept` header rules for the asset endpoint: the doc says `application/octet-stream` (hit 2) and also
  shows `application/vnd.github+json` in the example; both work, the first is required for the binary.
- Outage behaviour beyond "errors": no GitHub page lists typical error codes during an incident; the status API
  (hit 9) reports the state only. Treat any non-200 or timeout as "offline" (design choice, not a source).
