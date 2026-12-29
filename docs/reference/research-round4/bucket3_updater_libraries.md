# Bucket 3: Existing updater libraries and patterns for Blender add-ons

Scope: which existing updater library or pattern could check GitHub for a newer Easy Text release at Blender start, offer it, install the release zip, and take a token, for Blender 5.2.0 and 5.3.1 (extension system).

## 1. Question of this bucket

Is there an existing updater library or built-in Blender mechanism that gives Easy Text an update check and zip install with the least of our own code? Criteria: works in 5.2.0 and 5.3.1; extension rules (manifest `permissions.network`, "Allow Online Access"); where the token lives and who can read it; what the owner clicks; behaviour offline; effort.

## 2. Method

WebSearch (standard, then extended where results were thin), about 14 searches, plus WebFetch where it worked.
Read via `curl` plus local text extraction where WebFetch returned 403 (docs.blender.org 5.2 manual pages, github.com HTML). Source files of third-party updaters were downloaded to a scratch folder, grepped and read, never executed.

Queries (short list):
- "blender-addon-updater CGCookie GitHub"; "Blender extension updater GitHub release check add-on 2025"
- "Blender add-on auto updater bl_ext extension system private repository token"
- "Blender extensions platform add-on updater bl_ext addon updater broken 4.2" (extended)
- "blenderartists addon updater after extensions 4.2 release check github zip install"
- "blender.stackexchange add-on update check from GitHub releases extension"
- "Magic UV remove online updater developer.blender.org"; "fast64 updater documentation"
- "Blender add-on online access update check preference extension github release 2025"
- "Blender extension auto update private GitHub repository token add-on updater tutorial 2025" (extended)
- "Auto-Rig Pro updater ..."; "MACHIN3tools updater ..."; "Animation Nodes auto update extension ..."; "devtalk self-hosted extension repository auto update token private"

Not reachable or not useful: superhivemarket.com pages (403 to both WebFetch and curl; only search snippets used); github.com HTML pages (403 to curl; raw.githubusercontent.com works); blender.org "Automatic Updates" page (403); developer.blender.org (403, read via the lists.blender.org mirror instead); wiki.blender.org/wiki/Process/Addons (fetched, but the text extraction returned no matching lines, so not cited for content); GitHub API (403).

## 3. Hits

Relevance: A = directly decides the choice; B = useful pattern or context; C = weak or only a snippet.

1. **CGCookie/blender-addon-updater, README and source** (GPL-3.0). https://github.com/CGCookie/blender-addon-updater (README read via https://raw.githubusercontent.com/CGCookie/blender-addon-updater/master/README.md; source read via .../master/addon_updater.py). Last release/commit date not visible on the captured page. GitHub engine: `api.github.com/repos/{user}/{repo}/tags` or `/releases` (switch `use_releases`), downloads `zipball`; `token` is set to None for GitHub; the private-token header (`PRIVATE-TOKEN`) is only wired for GitLab. Version comes from `bl_info["version"]`. Relevance: A.

2. **CGCookie/blender-addon-updater, issues** (17 open). https://github.com/CGCookie/blender-addon-updater/issues. #93 "Blender 4.3: 'NoneType' object has no attribute 'addons'" (opened Mar 27 2025); #13 "Support for Private Repositories" (Nov 2016, still open); #84 "Signed Releases" (2023). No open issue about extensions or `bl_ext`, and no 5.x mention in the list. Relevance: A.

3. **Blender Addon Updater, product page** (CG Cookie). https://blender-addons.org/blender-addon-updater/ . Describes the module as a developer library: background checks at a user-set interval, one-click install, install of older or dev versions; requires the code in GitHub, GitLab or Bitbucket with versions as tags or releases. No mention of extensions or 4.2+. Relevance: B.

4. **Fast64 updater documentation** (uses the CG module). https://fast64.readthedocs.io/en/latest/common/updater/updater.html . Shows the end-user flow of a shipped CG-module updater: "Check now" button in the add-on preferences, install a chosen version, then a red "Restart Blender to complete update" button; failure is usually file permissions, fallback is a manual zip download. Relevance: B (what the owner would click in this pattern).

5. **Darkblader24 fork of the CG module, README** (fork). https://raw.githubusercontent.com/Darkblader24/blender-addon-updater/master/README.md . Same security section as upstream: private repositories "still a work in progress for Bitbucket and GitHub"; token only for GitLab; a personal token is "effectively an alternate to a password" and is user-scoped, not repo-scoped. Relevance: B (confirms the private-GitHub gap is shared by forks).

6. **BlenderKit's bundled copy of the CG module** (`addon_updater.py`, `__version__ = "1.1.1"`). https://raw.githubusercontent.com/BlenderKit/blenderkit/main/addon_updater.py . Same engine code as the CG module (GitHub engine token None; `PRIVATE-TOKEN` only for GitLab). Shows the module is vendored into large add-ons rather than used as a package. Relevance: B.

7. **polygoniq engon, `addon_updater_ops.py`** (GPL-2.0-or-later header, vendored CG-module derivative). https://raw.githubusercontent.com/polygoniq/engon/master/addon_updater_ops.py . For Blender 4.2+ the update poll and the update operators return early unless `bpy.app.online_access` is true; prefs are looked up with `context.preferences.addons.get(__package__)`; a "Defer" choice exists. This is the one read example in the bucket that follows the extension online-access rule. Relevance: A (pattern to copy).

8. **nekoclinic/addon-updater, README** (Japanese). https://raw.githubusercontent.com/nekoclinic/addon-updater/main/README.md . Explicitly targets Blender 5.2+, GitHub Releases only, `updater.py` inside the add-on package, `updater.register(repo="owner/name")`, "Extensions format (`blender_manifest.toml`) add-ons are out of scope". Stores settings and check time in `{addon}_updater/updater.json` next to the module; retries after ~15 min on network error; restores the previous version on failed install; a restart is needed; no private repo or token mentioned. License not stated in the README (unverified). Relevance: A for the design pattern (5.2 target, release tag = manifest version, rollback), and as a counter-example because it skips extensions.

9. **KUpdater (kents00)**, a GitHub updater for classic add-ons. https://github.com/kents00/KUpdater . Page shows GPL-3.0, 3 stars, classic layout (`__init__.py`, `Updater.py`, `Updater_OP.py`, `version_info.json`), "GitHub code APIs"; no extension or token support mentioned; last push not visible in the capture (a search snippet says March 2024, unverified). Relevance: C.

10. **Blender 5.2 manual: Add-ons (Internet Access, Local Storage, bl_info removal)**. https://docs.blender.org/manual/en/5.2/advanced/extensions/addons.html . Quotes: "If the add-on needs to use internet, it must check for the (read-only) property `bpy.app.online_access`", "Add-ons that follow this setting will only connect to the internet if enabled. However, Blender cannot prevent third-party add-ons from violating this rule." Local storage: use `bpy.utils.extension_path_user(__package__, ...)`, because the add-on folder is wiped on upgrade and the user folder is removed only on uninstall. Conversion list: "Remove the bl_info information (this is now in the manifest)" and "Replace all references to the module name to `__package__`". Says conversion enables "updating from the extensions platform". Relevance: A.

11. **Blender 5.2 manual: How to Create Extensions (manifest)**. https://docs.blender.org/manual/en/5.2/advanced/extensions/getting_started.html . Permissions available: files, network, clipboard, camera, microphone; each needs a one-sentence reason, up to 64 characters, no end punctuation. Example `network = "Need to sync motion-capture data to server"`. Comment in the manifest template: "If using network, remember to also check `bpy.app.online_access`". Relevance: A.

12. **Blender 5.2 manual: Get Extensions (Remote Repository options)**. https://docs.blender.org/manual/en/5.2/editors/preferences/extensions.html . Remote repository options: "Check for Updates on Startup — Allows Blender to check for updates upon launch. When updates are available a notification will be visible on the status bar."; "Access Token — Personal access token, may be required by some repositories."; "Refresh Remote — manually check"; "Install Available Updates — update all extensions that have an update available". Also: "You need to manually check for available updates" (default), and "Install from Disk ... This is installed to a Local Repository and no updates will be available." Relevance: A (the built-in update path).

13. **Blender 5.2 manual: Creating a Dynamic Extensions Repository (access token)**. https://docs.blender.org/manual/en/5.2/advanced/extensions/creating_repository/dynamic_repository.html . Access token: "passed to the servers via an Authorization header", example `Authorization: Bearer ...`; the listing is a query URL with `blender_version` and `platform`. (The quoted sentences were read from the 4.5 page; the 5.2 page has the same heading.) Relevance: A.

14. **Blender 5.2 manual: Creating a Static Extensions Repository**. https://docs.blender.org/manual/en/5.2/advanced/extensions/creating_repository/static_repository.html . "To host your own extensions and leverage Blender update system all that is required is to host a static JSON file that is generated by Blender": `blender --command extension server-generate --repo-dir=/path/to/packages` creates `index.json` from all `.zip` extensions in that folder; test with `file:///.../index.json` added as a Remote Repository. Relevance: A.

15. **Blender 5.2 manual: System preferences, Allow Online Access**. https://docs.blender.org/manual/en/5.2/editors/preferences/system.html . "Allow Online Access: Allow Blender to access the internet. Add-ons that follow this setting will only connect to the internet if enabled." Relevance: A.

16. **Magic UV: Remove online updater** (commit 69c817b8, Blender 2.93 LTS branch, Thomas Dinges). https://lists.blender.org/pipermail/bf-extensions-cvs/2021-December/010642.html (commit page on developer.blender.org was not readable). Commit message: "Add-ons should not connect to external services outside of blender.org. See new key requirements: wiki.blender.org/wiki/Process/Addons". It deleted `magic_uv/updater.py` and `addon_updater.py`. Date: authored Nov 24 2021, mailed Dec 7 2021. Relevance: B (policy precedent; the rule was for add-ons shipped by Blender's own process).

17. **devtalk: Changes to add-on bundling 4.2 onwards** (Blender developer forum). https://devtalk.blender.org/t/changes-to-add-on-bundling-4-2-onwards/34593 (undated in the capture; about 2023). Add-ons leaving the Blender repository "will either move into their own repository and shared on the extensions website", and maintainers must rebuild and upload versions themselves. Relevance: B.

18. **extensions.blender.org review thread (DevAddonsSync)**. https://extensions.blender.org/approval-queue/dev-addons-synchronizer . Contains a platform announcement: all add-ons using the bpy API must be released as GPL 3.0 (SPDX GPL-3.0-or-later) from then on; existing versions unaffected. Also a reviewer comment that an external "AutoAddonsUpdater" was asked to be removed as redundant with Blender (community member, "not an official representative"). Relevance: B (the GPL rule matters for our licence; the reviewer remark is only an anecdote; the licence announcement should be checked on the official page before we rely on it).

19. **BlendAI documentation, Update page** (BlendAI 1.1.1). https://blendai.readthedocs.io/en/latest/update.html . Two paths documented: (a) Preferences > Get Extensions > "Install Available Updates"; (b) an add-on-internal "Versions" panel with "Check for Updates", confirm, then restart popup. Shows the owner-clicks pattern of an in-add-on checker on 4.2+. Whether path (b) is a CG module or own code is not stated (unverified). Relevance: B.

20. **BlenderArtists forum: "Best way to manage/update blender plugins?"** (BlenderArtists). https://blenderartists.org/t/best-way-to-manage-update-blender-plugins/1225858 (undated in the capture). Community warns that an updater that opens a network socket at start adds start time and can time out; most developers do not add one. Anecdotal, not measured. Relevance: C.

21. **Blender Projects issue #120613 "Extensions: Repository option to 'Check for Updates on Startup'"**. https://projects.blender.org/blender/blender/issues/120613 (search snippet only, not read). Shows the startup-check option was a requested feature in 2024. Relevance: C.

22. **Blender Projects issue #128175 "WIN32: Extension update failed and removed the addon instead"** (snippet only, not read). https://projects.blender.org/blender/blender/issues/128175 . Reported on 4.2.1 LTS: a failed extension update on Windows removed the add-on folder ("Failed to remove existing directory"). Risk for any install-from-zip path on Windows. Relevance: B (snippet).

23. **mcp-for-blender PR #444 "read the version from a module constant so extension installs don't crash"** (snippet only, not read). https://github.com/ahujasid/mcp-for-blender/pull/444 . States Blender removes `bl_info` from modules loaded as extensions, which broke a version read. Matches the CATS updater's `mod.bl_info['name']` dependency (read from https://raw.githubusercontent.com/absolute-quantum/cats-blender-plugin/master/updater.py). Relevance: B.

24. **Fetch: Add-on Updater (Superhive, paid)**. https://superhivemarket.com/products/fetch/versions (page refused; search snippet only). Claims Blender 5.0–5.3 support, GitHub release check on "Check" when the add-on lists a GitHub page, asks before installing, and shows a notice when Online Access is off. Closed source, paid; not usable as a library for us. Relevance: C.

25. **Project LEUC (Superhive, paid)**. https://superhivemarket.com/products/projectleuc (refused; snippet only). Claims it respects Allow Online Access and can be set to "Never" for checks; not clear whether it reads GitHub. Relevance: C.

Negative results (searched, nothing usable): Auto-Rig Pro (Superhive product page; updater code not public), MACHIN3tools (no GitHub updater found; distribution via Gumroad per one article), Animation Nodes (no updater found), Sprytile and AI-Render (both carry the CG module copy, `__package__` and `PRIVATE-TOKEN` for GitLab; not further read). Also not found: a 2025 tutorial for a private-GitHub token updater.

## 4. Patterns

- **Every GitHub updater library found is the CG Cookie module or a copy of it** (hits 1, 5, 6, 7; Sprytile and AI-Render also carry it). None of them handles a private GitHub repo: the token header is only written for GitLab (hit 1 source, hit 5 README). The CG issue list asks for private repos since 2016 (hit 2).
- **Every library reads `bl_info["version"]` or the module name and needs a rewrite for extensions.** The 5.2 manual says to remove `bl_info` and use `__package__` (hit 10). Legacy updaters therefore break on the `bl_info` removal, which is why the 2025 fork (hit 8) excludes `blender_manifest` add-ons and the CG issue #93 error appears on 4.3 (hit 2).
- **Blender's own extension system already covers "check, offer, install from zip" for a remote repository, with an access token** (hits 12, 13, 14). It is manual by default; startup check and token are options; the notification is a status-bar item, not a dialog. Blender 5.2 docs describe it; no source found that it differs in 5.3.1 (unverified).
- **Online access is enforced by convention only.** Blender's docs say the add-on must check `bpy.app.online_access` and that Blender cannot stop third-party code (hits 10, 15); polygoniq follows it (hit 7). Blender's own project removed an updater in 2021 for the rule "no external services outside blender.org" (hit 16), so a GitHub check is a policy risk if we ever publish on the platform, though not a technical one for a private tool.
- **Disagreement:** hit 18 and hit 16 point to a stricter climate for updaters; hits 8 and 19 show 5.2-era add-ons still shipping their own checkers. The sources do not settle whether a self-written checker is accepted on the platform; this matters only if the add-on is listed there.

## 5. Best ideas for Easy Text

1. **Use Blender's built-in remote repository instead of any updater library (least code).** Build a static repo folder with the release zip(s) and an `index.json` produced by `blender --command extension server-generate`, host it on GitHub (release asset or Pages-style raw file), and let the owner add it once as a Remote Repository with the token in its Access Token field. Turn on "Check for Updates on Startup" and let "Install Available Updates" do the install. No updater code in the add-on at all. Rests on hits 12, 13, 14. Open: whether the token is sent for the zip downloads too, and what a private GitHub URL needs (see section 6).

2. **If the owner wants a dialog "offer at start", write a small own checker (about 100 lines) instead of vendoring the CG module.** Check gated by `bpy.app.online_access` (hit 10, 15), manifest `permissions.network` with a short reason (hit 11), GitHub Releases API for the newest tag, compare with the manifest version, token from the add-on preferences (not from the zip), state in `bpy.utils.extension_path_user(__package__)` (hit 10). Use hit 7's gating code and hit 8's design (release tag = manifest version, state file, retry after failure, rollback on failed install) as the reference. Rests on hits 7, 8, 10, 11.

3. **Do not adopt the CG Cookie module (or its forks) for Easy Text.** Reasons: no GitHub token support (hits 1, 5, 6), `bl_info` dependency (hits 1, 23), 17 open issues including a 4.3 error (hit 2), private-token risk documented by its own authors (hit 5). It would need patching in three places, which costs more than idea 2. Rests on hits 1, 2, 5, 23.

4. **Keep the check behind the owner's own gate and a clear one-line network reason.** Add `network = "..."` to the manifest (single short sentence, ≤64 characters, no final period, hit 11), check `bpy.app.online_access` before any request (hit 10), and treat the Blender "Allow Online Access" switch as the off-switch when GitHub is unreachable: a failed check should log quietly and retry later (hit 8 pattern). Rests on hits 8, 10, 11, 15.

5. **Watch the licence and platform rules before any public listing.** If the add-on is ever submitted to extensions.blender.org, the GPL-3.0-or-later rule (hit 18) applies; a GitHub-only release does not need it. Rests on hits 16, 18.

## 6. Open questions / what could not be verified

- **Token scope for static repositories:** the manual says the token is sent "with the API request from Blender" (hits 13, 12). It is not verified whether the static `index.json` fetch and the zip download both send it. Test in 5.2.0 and 5.3.1 on the owner's PC with a private release asset. Not verified in 5.3.1 at all: all manual pages read are 5.2 (and one 4.5 page).
- **Private GitHub release assets as a Blender remote repository:** no source found; GitHub's own rules for release-asset downloads with a token are not read here (GitHub pages were not readable from this environment). Open.
- **Where Blender stores the repository token:** the manual says only "personal access token" (hit 12). Whether it is stored in plain text in the user preferences file was not verified. The `bpy.props` PASSWORD subtype exists per the Blender API docs, but the subtype list was collapsed in the page text, so the 5.2 spelling and behaviour are unverified.
- **Extension zip install from code:** how a self-written checker installs a downloaded zip in 5.2/5.3 (operator name, or `Install from Disk` equivalent) is not verified in this bucket. Look it up with the blender-source skill at tag v5.2.0 before writing any code.
- **Startup behaviour and delay:** the startup check in hit 12 is documented; the time it adds at start is not measured.
- **Offline behaviour of Blender's own check:** the manual says a notification appears when updates exist; what happens when GitHub is unreachable (error message, retry) is not documented in the pages read.
- **Licences:** CG module GPL-3.0 (stated on the GitHub page, hit 1). KUpdater GPL-3.0 (stated on its page, hit 9). polygoniq copy GPL-2.0-or-later header (hit 7). Not verified: nekoclinic (no licence line, hit 8), Darkblader24, BlenderKit copy (licence of BlenderKit itself not read), nutti Blender Add-on Manager, Fetch, Project LEUC.
- **Dates:** the CG repo's last commit and release date were not visible on the captured pages; KUpdater last push not visible. The forum threads (hits 17, 20) are undated in the capture.
- **Superhive products (hits 24, 25) and Auto-Rig Pro:** pages refused; claims are from search snippets only.
- **The status-bar notice versus an "offer" dialog:** the owner asked for an offer at start; Blender's built-in check shows a status-bar notification (hit 12), not a dialog. Whether that is enough is for the owner to decide.
