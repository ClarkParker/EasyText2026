# Bucket 1: Blender's own remote extension repositories

Researched 2026-12-29. Target Blender 5.2.0 and 5.3.1.

## 1. Question of this bucket

Can Blender's built-in remote repositories do "check at start, offer the new release, install the zip, with a
key" with little or no code of our own? How is a repository made, served and used, and where does the key live?

**Short answer.** For a public GitHub repository: yes, with zero add-on code and one CI step (attach an
`index.json` to each release). `ClarkParker/EasyText2026` is public today (GitHub API: `private: false`), so
no key is needed. A key fits only simply if the files sit on a host that accepts `Authorization: Bearer` without
a redirect to another host.

## 2. Method

- Source at tag v5.2.0: `scripts/addons_core/bl_pkg/` (CLI, notify, utils, ops, ui, `__init__.py`), `rna_userdef.cc`,
  `DNA_userdef_types.h`, `space_userpref.py`; C++ files outside the sparse clone read from
  raw.githubusercontent.com at v5.2.0. Same `bl_pkg` files at v5.3.1 compared by diff.
- Manual 5.2 pages (read with curl; WebFetch got 403).
- Searches: static repository / server-generate; GitHub Pages self-hosted repository; access token and private
  releases; redirect and Authorization header; raw.githubusercontent.com token; Blender tracker (API search).
- Practical checks: `server-generate` run with plain Python on the released `easy_text-3.0.6.zip`; GET of
  `releases/latest/download/easy_text-3.0.6.zip?platform=...&blender_version=...` returned 200.

## 3. Hits

Paths starting `bl_pkg/` mean `scripts/addons_core/bl_pkg/` at tag v5.2.0. A = decisive, B = useful, C = context.

1. **[A] Manual: Creating a Static Extensions Repository** (5.2).
   https://docs.blender.org/manual/en/5.2/advanced/extensions/creating_repository/static_repository.html
   A static `index.json` is all a repository needs: `blender --command extension server-generate --repo-dir=DIR`
   (`--html` adds a page). The URL to add is the JSON file itself. A download URL must end in `.zip`; a dragged
   link may carry `?repository=./index.json&blender_version_min=...`.
2. **[A] Manual: Get Extensions** (5.2).
   https://docs.blender.org/manual/en/5.2/editors/preferences/extensions.html
   "Check for Updates on Startup" shows a status bar notice. The token field is a "Personal access token". An
   extension installed from disk gets **no updates**. The same page also says updates must be checked manually,
   which is true only when the startup option is off.
3. **[A] Generator and archive resolution**: `bl_pkg/cli/blender_ext.py` (`generate` ~l.3748-3900, install
   ~l.4340-4440). Output is `{"version":"v1","blocklist":[],"data":[manifest + archive_url, archive_size,
   archive_hash "sha256:..."]}`. `archive_url` is written as `./<file>`; if the repository URL ends in
   `/index.json` it resolves next to it, absolute URLs are used as they are. Size and SHA-256 are verified after
   download. `blender_repo.toml` can add a blocklist. My run with plain `python3` (no Blender) worked.
4. **[A] Request headers**: `blender_ext.py` l.2590-2603. The token goes only as `Authorization: Bearer <token>`,
   never in the URL, for both the index and the zip. The index request sends `Accept: application/json`, the
   zip request sends no `Accept`. Identical at v5.3.1.
5. **[A] Query string Blender appends**: `bl_pkg/bl_extension_utils.py` l.421-475 (`url_append_query_for_blender`).
   `platform`, `blender_version`, `python_version` are added to http(s) URLs. A static host must ignore them;
   GitHub release download did in my GET test.
6. **[A] Startup check**: `bl_pkg/__init__.py` l.337-418 and l.981-991, `bl_extension_utils.py` l.401-411.
   Runs at add-on registration, not in background mode, only if the view preference "Extensions Updates" is on
   (default on in DNA). A repository counts only if it is enabled, remote and **has a package installed**. The
   network fetch happens when a startup-enabled index is older than 24 h; otherwise the cached one is compared.
7. **[A] Offline and error behaviour**: `bl_pkg/bl_extension_notify.py` (`sync_status_generator`),
   `blender_ext.py` l.1478-1514 and l.3040. Without "Allow Online Access" only `file://` repositories are
   processed. At startup `URLError`, including **HTTPError 401/403/404**, and timeouts are demoted to status
   text, so a wrong or expired token fails quietly. 403 has its own "access token may be incorrect" message.
8. **[A] What the user sees**: `source/blender/editors/interface/templates/interface_template_status.cc`
   l.450-500 (v5.2.0), `bl_pkg/bl_extension_ops.py` l.3938-3965, `bl_extension_ui.py` l.1593. Status bar icon
   with a count; click opens Preferences, Extensions, showing installed ones; then "Update" or "Update All".
   With online access off the bar shows an offline icon instead. "Outdated" means `remote.version !=
   local.version` (`__init__.py` l.237), not "greater than".
9. **[A] Where the token is stored**: `source/blender/blenkernel/intern/preferences.cc` l.556-561 and
   `blenloader/intern/writefile.cc` l.1236-1238 (v5.2.0): written as a plain string with the preferences
   (`userpref.blend`). `rna_userdef.cc` l.7061: password-masked in the UI, but its getter returns the value, so
   any add-on can read `repo.access_token`. Not encrypted and not in an OS keychain.
10. **[B] Add-repository dialog**: `source/blender/editors/space_userpref/userpref_ops.cc` l.455-545, 606-620,
    727-731 (v5.2.0); `scripts/startup/bl_ui/space_userpref.py` l.2300-2355. Fields: URL, "Check for Updates on
    Startup" (**default off** in the dialog), "Requires Access Token" plus secret.
11. **[B] Manual: command line extension arguments** (5.2).
    https://docs.blender.org/manual/en/5.2/advanced/command_line/extension_arguments.html
    `repo-add [--url] [--access-token] ID`, `sync`, `update`, `install --sync`, `server-generate`. A repository
    can be set up by script; `repo-add` has no flag for the startup check (`bl_extension_cli.py` l.771-870).
12. **[B] Manual: online access** (5.2). https://docs.blender.org/manual/en/5.2/advanced/extensions/addons.html,
    https://docs.blender.org/manual/en/5.2/editors/preferences/system.html,
    https://docs.blender.org/manual/en/5.2/advanced/command_line/arguments.html
    Add-ons must honour `bpy.app.online_access`; `--online-mode` / `--offline-mode` override the preference.
    The `network` manifest permission is for add-ons that go online themselves
    (.../advanced/extensions/getting_started.html); with Blender's repository ours does not.
13. **[B] Manual: repository kinds and dynamic repository** (5.2).
    https://docs.blender.org/manual/en/5.2/advanced/extensions/creating_repository/dynamic_repository.html
    Three kinds: static, dynamic, platform; static is recommended for small or personal ones. The token is sent
    "via an Authorization header". There are no per-user accounts in a static repository: privacy is whatever
    the web host enforces.
14. **[B] Real example, release assets + Pages**: https://github.com/kxn4t/blender-extensions (date unknown).
    `index.json` on GitHub Pages, `archive_url` points at GitHub Release assets; updated by
    `repository_dispatch` after a release. Public.
15. **[B] Real examples, same pattern**: https://github.com/matthewturk/avl-blender-extensions,
    https://github.com/danilodelucio/blender-extensions (both run Blender's `server-generate` on release zips;
    README tells users to tick "Check for Updates on Startup"). Dates unknown.
16. **[B] Real example, private products**: https://github.com/edccorp/blender-extensions (date unknown). Needs
    its **own gateway server** to stream private release assets to authenticated users, plus tokens. It shows
    that private release assets are not served directly.
17. **[B] GitHub docs**: https://docs.github.com/en/repositories/releasing-projects-on-github/linking-to-releases
    (`/releases/latest/download/<asset>` is a stable URL);
    https://docs.github.com/en/rest/releases/assets (the API gives the binary only with
    `Accept: application/octet-stream`, possibly by 302). Blender cannot send that header (hit 4), so an API
    asset URL is not usable as `archive_url`.
18. **[B] CPython `urllib/request.py`, `redirect_request`** (branch 3.13):
    https://github.com/python/cpython/blob/3.13/Lib/urllib/request.py
    A redirect keeps all headers except content-length/type, so Blender's Bearer token follows the redirect to
    GitHub's storage host. Reports that the storage host then rejects the request are community level
    (https://gist.github.com/maxim/6e15aa45ba010ab030c4).
19. **[C] GitHub Pages visibility**:
    https://docs.github.com/en/pages/getting-started-with-github-pages/changing-the-visibility-of-your-github-pages-site
    Access-controlled Pages needs Enterprise Cloud, so Pages is no private host for a personal account.
20. **[C] Blender tracker**: #121856 (2024-05, token design, Bearer) https://projects.blender.org/blender/blender/issues/121856 ;
    #149770 (UI cut long tokens at 128 chars; closed 2025-12-10) .../issues/149770 ; #148984 (open, 2025-10: a
    missing token gives only "remote data unavailable") .../issues/148984.

## 4. Patterns

- Everyone self-hosting uses the same recipe: zips on GitHub Releases, `index.json` from `server-generate`,
  public static URL, user adds the URL once. No update code in the add-on.
- Blender covers check (at most once a day), notice, download, hash check and install. The user still clicks to
  install: it never updates silently, and there is no pop-up, only the status bar icon.
- The token is designed for servers that authenticate the request themselves. GitHub releases of a private
  repository are not such a server for Blender (redirect plus API `Accept` header); examples use a gateway.
- Failures are quiet at startup by design (offline, 404, bad token). Good for offline use, bad for noticing an
  expired token.
- No difference found between 5.2.0 and 5.3.1 in headers or the 24 h rule. 5.3 adds asset-library token options;
  `bl_extension_notify.py` is unchanged.

## 5. Best ideas for Easy Text

1. **Release-attached index, no key, no add-on code** (hits 1, 3, 5, 6, 17). In the CI release job run
   `server-generate` on `dist/` and upload `index.json` with the zip. Repository URL, the same forever:
   `https://github.com/ClarkParker/EasyText2026/releases/latest/download/index.json`
   The relative `./easy_text-X.zip` resolves to `latest/download/`, so zip and index always match. No Pages, no
   branch, no `network` permission. Effort: a few workflow lines (CI needs Blender or a way to run the
   generator). Owner, once: Allow Online Access, add the repository, tick "Check for Updates on Startup",
   install. Later: click the status bar icon, click Update. GitHub unreachable: silent, Blender works normally.
2. **One-drag onboarding** (hits 1, 2). Offer in README or release notes the link
   `.../releases/latest/download/easy_text-X.zip?repository=.%2Findex.json&blender_version_min=5.2.0`.
   Dragging it into Blender offers to add the repository and install. Because the current install is from disk,
   it gets no updates: the old copy must be removed once and reinstalled from the repository (module name
   changes, so check add-on preferences and anything that relies on the module path).
3. **If the repository ever becomes private: raw files with a fine-grained token** (hits 4, 9, 13, 18). CI
   commits `index.json` and the zip to a dedicated branch; URL
   `https://raw.githubusercontent.com/<owner>/<repo>/<branch>/index.json`, "Requires Access Token", token
   limited to this repository with Contents: read, with an expiry. It stays in the owner's preferences, never in
   the repo or zip. **Must be tested first** (Bearer on raw.githubusercontent.com is not documented).
4. **Do not put a token on the public URL** (hits 4, 18). It is unnecessary and would be forwarded to the
   storage host on redirect, which may break the download.
5. **If the add-on helps at all, keep it to a hint** (hits 6, 10, 11). Blender already does the work; at most a
   short text or a button that opens the Extensions preferences. A button that adds the repository by script
   would be our own code and changes user preferences; the drag link does the same without it.

## 6. Open questions / not verified

- End to end in a real Blender 5.2.0 / 5.3.1: add the `latest/download/index.json` URL, see the notice, update.
  Only code reading, a generator run and one GET were done; no release has an `index.json` yet.
- Whether raw.githubusercontent.com accepts a fine-grained token as `Bearer`: unverified.
- Whether a private release download really fails on the redirected request: inferred from hits 17 and 18, not
  tested (no private repository available).
- Whether GitHub's `latest` skips drafts and pre-releases: unverified here.
- Whether `repos.new` / `repo-add` leaves the startup check off: unverified (only the dialog default was read).
- GitHub fine-grained token length against the UI field limit after the #149770 fix: unverified.
- "At first only for the owner": with a public repository the URL works for anyone who knows it. Real
  restriction needs a private repository (idea 3) or a gateway (hit 16). Owner's call.
