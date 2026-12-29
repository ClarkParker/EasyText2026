# Comparison draft: checking for a new Easy Text release at Blender start

Built only from the six bucket reports. Citations are bucket.hit (1.4 = bucket 1, hit 4). `bl_pkg/` = `scripts/addons_core/bl_pkg/` at tag v5.2.0.

## 1. Hit statistics

| Bucket | 1 repos | 2 rules | 3 libraries | 4 releases | 5 key | 6 UX | Total |
|---|---|---|---|---|---|---|---|
| Hits | 20 | 19 | 25 | 17 | 26 | 23 | **130** |

- **Distinct hits overall: 92; duplicates: 38** (a hit is a duplicate when its main source was already counted). **Duplicates do not outnumber distinct hits, so the rule does not call for a second round.**
- Hits that share at least one source with another bucket: **68**; hits with no source in any other bucket: 62. Many hits bundle several URLs, so this is higher. Read this way, shared hits narrowly outnumber the rest; if the rule is meant this way, a second round is due.
- By single source (URL or source file): 104 distinct, 28 in two or more buckets, 76 in one only.
- B4.13 and B4.14 are "checked, empty". Grouping of "same page" is by hand.

| Duplicated source | Buckets |
|---|---|
| Manual: Get Extensions (preferences/extensions) | 1, 2, 3, 5, 6 |
| Manual: static repository (incl. the "dev" copy, 4.10) | 1, 2, 3, 4 |
| `bl_pkg/cli/blender_ext.py`; `bl_pkg/bl_extension_utils.py` (each) | 1, 2, 5, 6 |
| Manual: add-ons / internet access | 1, 2, 3, 5 |
| Manual: System preferences | 1, 2, 3, 6 |
| GitHub REST: release assets | 1, 2, 4, 5 |
| `bl_pkg/__init__.py`; `bl_pkg/bl_extension_notify.py` | 1, 2, 6 |
| `rna_userdef.cc`; `space_userpref.py` | 1, 2, 5 |
| Manual: create extensions (manifest) | 1, 2, 3 |
| CPython `urllib/request.py` | 1, 4, 5 |
| `versions.cmake` | 2, 4, 5 |
| `bl_extension_ops.py` | 1, 6 |
| `preferences.cc`; `writefile.cc` | 1, 5 |
| Manual: extension command-line arguments | 1, 6 |
| Manual: command line arguments | 1, 2 |
| Manual: dynamic repository | 1, 3 |
| `DNA_userdef_types.h` | 2, 6 |
| extensions.blender.org terms of service | 2, 5 |
| Python docs `urllib.request` | 2, 4 |
| blender-addons.org updater page; KUpdater; tracker #120613 (each) | 3, 6 |
| GitHub REST: releases; rate limits (each) | 4, 5 |

## 2. Comparison matrix

A = Blender remote repository with `index.json` next to the release zip. B = own check against the GitHub release API plus install operator. C = existing updater library (in practice the CG Cookie module or a copy).

| Criterion | A | B | C |
|---|---|---|---|
| Works in 5.2.0 and 5.3.1 | Code reading: same headers, notify file and 24 h rule (1.4, 2.9, 2.17). **Untested** in a running Blender; no release has an index yet (1 §6) | Python 3.13.13 in both (2.16, 5.9). Install operator `package_install_files` read for 5.2 (6.2, 6.3); 5.3 signature from a snippet only (6 §6). **Untested** | No: needs `bl_info`, removed for extensions (3.10, 3.23); 4.3 error open (3.2). 5.x **unverified** |
| Network permission / "Allow Online Access" | No permission of ours, since Easy Text opens no connection (1.12; 2 §5 calls it inference). Blender skips remote repos when access is off (1.7, 6.6) | `network = "..."` (64 chars max) and check `bpy.app.online_access` (2.5, 2.6, 3.11). Own updaters rejected on extensions.blender.org (2.8) | Same duties as B; the module needs patching for them (3.1, 3.7 shows a gated copy). Same platform ban (2.8, 3.16) |
| Key: where, who reads it | Public repo: none (1.1, 5.1). Else the repository "Access Token": plain text in `userpref.blend`, readable by any add-on, on a subprocess command line (5.3, 5.4, 5.8, 1.9). Token with private GitHub **untested** (1.16-1.18, 2.18) | Public: none (5.1). Else our choice: add-on preference (plain text, 5.6), env variable (5.21), Credential Manager (5.18); none protects against other add-ons (5 §3). Must strip `Authorization` on redirect (4.15, 5.9) | No GitHub token support; token header wired for GitLab only (3.1, 3.5, 3.6). Private GitHub open since 2016 (3.2) |
| Owner, first time | Allow Online Access; add repository URL (or drag link); tick "Check for Updates on Startup" (default off in the dialog, 1.10); install **from the repository**, removing the disk copy (1.2, 1.1, 6.1). Migration **unverified** (2 §6) | Install the zip once; allow online access; paste key if private (3 §5.2) | Install once; set updater preferences; "Check now" (3.4) |
| Owner, every update | Click status bar icon, then Update / Update All (1.8, 6.4). No pop-up. Restart behaviour **unverified** (6 §6) | Click our notice, then install (6 §5.3). Restart **unverified** (6 §6) | Install button, then "Restart Blender" (3.4) |
| GitHub unreachable | Blender works; startup errors demoted to status text, so 401/404 and expired token are quiet (1.7, 2.10, 6.4). Access off: offline icon (1.8); no sync, no error (6.6) | What we write: timeout, silent failure (4.16, 4.4, 4.1). Threads can crash Blender if left running (2.14) | Library retry/error behaviour (3.3, 3.8 pattern); **unverified** for our case |
| Our code | **0 add-on lines**; a few CI lines (1 §5.1) | About 100 lines (3 §5.2), plus about 10 for the redirect handler if private (4 §5.2), plus tests | Vendored module patched in three places, "costs more than B" (3 §5.3); GPL-3.0 (3.1) |
| Per release | Generate and upload `index.json` with the zip (1.3, 2.12); hash and size checked by Blender (1.3) | Attach zip; keep tag = manifest version (3.8); re-test our code on each Blender version | Attach zip and tags (3.3); maintain the patched fork |

## 3. Facts with sources

### Read in a page or source file

| # | Fact | Source | Hits |
|---|---|---|---|
| F1 | Static repo = `index.json` from `blender --command extension server-generate --repo-dir=DIR`; download URLs end in `.zip` | https://docs.blender.org/manual/en/5.2/advanced/extensions/creating_repository/static_repository.html | 1.1, 2.12 |
| F2 | "Check for Updates on Startup", "Access Token"; installs from disk get no updates | https://docs.blender.org/manual/en/5.2/editors/preferences/extensions.html | 1.2, 3.12 |
| F3 | Relative `./file` resolves next to `.../index.json`; size and SHA-256 verified | `bl_pkg/cli/blender_ext.py` | 1.3 |
| F4 | Token sent as `Authorization: Bearer`; zip request sends no `Accept` | `bl_pkg/cli/blender_ext.py` (`url_request_headers_create`) | 1.4, 5.7 |
| F5 | `platform`, `blender_version`, `python_version` appended to URLs | `bl_pkg/bl_extension_utils.py` | 1.5 |
| F6 | Startup check: not in background mode, needs "Extensions Updates", an enabled remote repo with an installed package; fetch at most every 24 h | `bl_pkg/__init__.py`, `bl_extension_utils.py` | 1.6, 2.9, 2.10 |
| F7 | Offline: only `file://` repos; startup connection and HTTP errors become status text | `bl_pkg/bl_extension_notify.py`, `cli/blender_ext.py` | 1.7, 6.6 |
| F8 | Status bar count; "outdated" means version **differs** (`!=`), not "greater" | `source/blender/editors/interface/templates/interface_template_status.cc`; `bl_pkg/bl_extension_ops.py`, `bl_extension_ui.py`, `__init__.py` | 1.8 |
| F9 | Token stored as plain string; any Python can read it | `source/blender/blenkernel/intern/preferences.cc`, `blenloader/intern/writefile.cc`, `makesrna/intern/rna_userdef.cc` | 1.9, 5.3, 5.4 |
| F10 | Token passed on the sync subprocess command line | `bl_pkg/bl_extension_utils.py` | 5.8, 6.10 |
| F11 | Startup tick is off by default in the Add-repository dialog | `source/blender/editors/space_userpref/userpref_ops.cc`, `scripts/startup/bl_ui/space_userpref.py` | 1.10 |
| F12 | Online access is off by default; add-ons must check `bpy.app.online_access` | `makesdna/DNA_userdef_types.h`; https://docs.blender.org/manual/en/5.2/advanced/extensions/addons.html | 2.4, 2.5 |
| F13 | Network permission in the manifest | https://docs.blender.org/manual/en/5.2/advanced/extensions/getting_started.html | 2.6, 3.11 |
| F14 | `package_install_files(filepath=..., repo=..., enable_on_install=True)` installs into a local repo | https://docs.blender.org/api/5.2/bpy.ops.extensions.html; `bl_pkg/bl_extension_ops.py` | 6.2, 6.3 |
| F15 | `requests` 2.32.3 is a bundled build dependency (live import not run) | `build_files/build_environment/cmake/versions.cmake` (v5.2.0, v5.3.1) | 2.16, 4.12 |
| F16 | urllib keeps `Authorization` across redirects | CPython `Lib/urllib/request.py` (v3.13.x) | 1.18, 4.15, 5.9 |
| F17 | No auto-updater in add-ons listed on extensions.blender.org | https://developer.blender.org/docs/features/extensions/moderation/guidelines/ | 2.8 |

### Search snippet only (not read)

- Startup-check feature request: https://projects.blender.org/blender/blender/issues/120613 (3.21, 6.12).
- A failed extension update removed the add-on on Windows (4.2.1): https://projects.blender.org/blender/blender/issues/128175 (3.22). Affects A and B; test on the PC with a backup.
- 5.3 `package_install_files` signature unchanged: docs.blender.org/api/5.3 (6 §6).
- Blender strips `bl_info` from extension modules: https://github.com/ahujasid/mcp-for-blender/pull/444 (3.23); the 5.2 manual's "remove bl_info" (3.10) was read.

## 4. Contradictions and gaps between the buckets

| Topic | One side | Other side |
|---|---|---|
| Is the token stored in plain text? | Yes, from the write code (1.9, 5.3) | "Unverified" (2 §6, 3 §6). Resolved by code; not checked on a saved file (5 §6) |
| Do GitHub release URLs work as a remote repo? | Public `latest/download` GET with query string returned 200; generator ran (1 §2) | Redirect and relative URL untested end to end (1 §6, 2 §6). API asset URLs unusable, inferred (1.17, 2.18) |
| Private repository | Token in the repository field, host untested (3 §5.1, 6 §5.1); raw.githubusercontent.com (1 §5.3, unverified) | Needs own gateway (1.16); own code with redirect handler (4 §5.2) |
| Where to host the index | Release asset (1 §5.1, 2 §5.1) | GitHub Pages (1.14, 4 §5.5); Pages cannot be private on a personal account (1.19) |
| Is `requests` bundled? | Yes (2.16, 4.12, 5.16) | No bucket denies it; no live import (4 §6). certifi differs: 2025.4.26 (5.2.0) vs 2026.10.19 (5.3.1) (2.16) |
| 5.3.1 behaviour | No difference found by diff (1 §4, 2.17) | "Unverified" or not checked (3 §4, 4 §6, 6 §6) |
| Offline display | Offline icon in status bar (1.8) | "No check, no error" (6.6). Compatible, but confirm live |
| Manual: "check manually" vs startup option | True only with the option off (1.2) | Open conflict (6.1); "manual by default" (3.12) |
| Refresh interval and version comparison | 24 h; `!=` (1.6, 1.8, 2.10) | "Unverified" (4 §6), read from the manual page only |
| Own updaters on the platform | Banned (2.8, 3.16) | 5.2-era add-ons still ship checkers (3.8, 3.19); binding only for listed add-ons (2 §4) |
| Is a key needed at all? | Repository is public: no (1 short answer, 5.1) | Buckets 3 and 6 assume a private token (3 §5.1, 6 §5.1) |

Gaps no bucket closes: live test in 5.2.0 and 5.3.1; upgrading an enabled add-on in a running session (6 §6); whether CI can run the generator (1.3 ran it with plain python3 locally); whether GitHub's `latest/download` skips pre-releases as the API does (4.1 covers the API only; 1 §6).

## 5. Recommendation

**Way A: Blender's own remote repository, `index.json` attached to every GitHub release, no key while the repository is public.**

1. No add-on code and no new permission (1.12, 1 §5.1).
2. Blender already checks, notifies, verifies the hash and installs (1.3, 1.6, 1.8).
3. The public repository needs no token, so nothing can leak (5.1).
4. B costs about 100 lines to keep; C does not fit extensions or GitHub tokens (3 §5).
5. Price: a status bar icon instead of a pop-up offer, and a check at most once a day (1.6, 1.8).

To build or set up:

| Item | Kind |
|---|---|
| Release job runs `server-generate` on `dist/` and uploads `index.json` with the zip | Repository/CI |
| Make the generator available in CI (Blender, or `blender_ext.py` with plain Python, 1.3) | Repository/CI |
| Publish only real releases as "latest"; test copies never (4.1) | Repository/CI (release rule) |
| README and release notes: repository URL `https://github.com/ClarkParker/EasyText2026/releases/latest/download/index.json` and the drag link (1.1) | Repository |
| Check that nothing relies on the module path, which changes on reinstall (1 §5.2) | Add-on code (check; change only if needed) |
| Back up preferences, remove the disk-installed copy (1.2) | One-time, owner's PC |
| Allow Online Access; add repository; tick "Check for Updates on Startup"; install from it (1.10) | One-time, owner's PC |
| Live test in 5.2.0 and 5.3.1: add, install, publish a higher version, see notice, update; also offline | One-time, owner's PC (local session) |

**Fallback if the first live test fails.** If only the URL fails (redirect or relative path): stay with A, host `index.json` at a stable non-redirecting address (GitHub Pages or a branch raw file) with an absolute `archive_url` to the release asset (1.14, 1.15, 4.8); still no add-on code, untested. If Blender's mechanism itself fails: way B with `urllib`, `timeout=10`, `online_access` guard, `network` permission, `package_install_files` into a local repo (4 §5, 2 §5.4, 6 §5).

## 6. Open decisions for the owner

1. **"At first only for me": what should that mean?**
   - Public, no key, only you add the repository: no cost; anyone who knows the URL can use it (1 §6, 2 §4).
   - Private repository with a read-only token: host test first (raw file, gateway or own code), token renewal (4.6, 1.16); token is readable by other add-ons (5.4).
   - Public with a local switch inside the add-on: only meaningful with way B; hides the offer, not the zip (5 §5.1).
2. **Is a status bar icon enough as the "offer"?**
   - Yes: no code.
   - A visible note or dialog at start: own add-on code (about 100 lines if it checks itself), `network` permission, not listable on extensions.blender.org as an updater (2.8, 3 §5.2).
3. **Reinstall once from the repository?**
   - Yes: updates work; one-time effort, settings carry-over unverified (2 §6).
   - No, keep the disk install: way A gives no updates (1.2); only B remains.
4. **Should test versions reach you through the same update path?**
   - Only final releases: simplest; tests stay manual installs (these then differ from the repository version and may be offered for replacement, 1.8).
   - A second test repository URL: a second index per test release and one more setup step.
5. **Is a listing on extensions.blender.org planned?**
   - Yes or maybe: stay with A; B and C would have to be removed again (2.8).
   - No: B stays an option if the icon is not enough.
