# Bucket 6: owner's experience and failure modes (update notice and install from GitHub)

## 1. Question of this bucket

When Blender starts, how should Easy Text tell the owner that a newer release exists on GitHub, offer the install
from the release zip, and keep the key on the PC? This bucket covers the UX and failure side: what Blender's own
extension system shows, how other tools announce updates, the code flow for installing a zip, non-blocking startup,
offline behaviour, and notice rules. Target: Blender 5.2.0 (source tag v5.2.0, checked locally) and 5.3.1 (docs only).

## 2. Method

- Tools: WebSearch (standard mode, 9 queries); WebFetch returned HTTP 403 for every page tried, so pages were read
  with `curl -sL` into the scratchpad and stripped to text. Blender source read at `/home/user/blender/blender`
  (`git describe` = `v5.2.0`).
- Queries: "Blender extensions check for updates on startup notification status bar"; "Blender manual 5.2 extensions
  Install from Disk Get Extensions updates"; "Blender human interface guidelines notifications status bar";
  "bpy.ops.extensions.package_install_files Blender python API example install zip"; "Blender add-on update notifier
  banner popup on startup GitHub releases check"; plus pages for VS Code, Unity UPM, JetBrains, and the Blender
  manual / API pages below.
- Pages fetched and read (curl): Blender manual 5.2 Get Extensions; manual 5.2 Preferences > System; manual 5.2
  Status Bar; manual 5.2 extension command-line arguments; API 5.2 Extensions operators; HIG best-practices index
  and User Feedback page; blender-addons.org updater; VS Code extension marketplace docs; Unity UPM update docs;
  JetBrains managing plugins.
- Source read (v5.2.0): `scripts/addons_core/bl_pkg/bl_extension_notify.py`, `bl_extension_ops.py`,
  `bl_extension_ui.py`, `__init__.py`, `cli/blender_ext.py`, `scripts/startup/bl_ui/space_userpref.py`,
  `source/blender/makesdna/DNA_userdef_types.h` (grep only).
- Not reached: GitHub-hosted Blender issues (projects.blender.org returned 403), the devtalk thread (404), the Medium
  and KUpdater pages (403). Those are cited from search snippets only and marked as such.

## 3. Hits

Relevance: A = decides a design choice; B = supports it; C = background or unverified.

1. **Blender manual 5.2, "Get Extensions"** — https://docs.blender.org/manual/en/5.2/editors/preferences/extensions.html (fetched, curl). Remote repository options: "Check for Updates on Startup: Allows Blender to check for updates upon launch. When updates are available a notification will be visible on the status bar." and "Access Token: Personal access token, may be required by some repositories." Local repository: "Install from Disk ... installed to a Local Repository and no updates will be available." Also says "You need to manually check for available updates", which conflicts with the startup option; treat as an open point. **A**
2. **Blender API 5.2, Extensions operators** — https://docs.blender.org/api/5.2/bpy.ops.extensions.html (fetched). Signature: `package_install_files(*, filter_glob='*.zip;*.py', directory='', files=None, filepath='', repo='', enable_on_install=True, target='', overwrite=True, url='')`, "Install extensions from files into a locally managed repository". Also `package_upgrade_all(use_active_only=False)`, `repo_sync(repo_directory, repo_index)`, `repo_sync_all`, `userpref_allow_online_popup`. **A**
3. **Blender source v5.2.0, `scripts/addons_core/bl_pkg/bl_extension_ops.py`** — class `EXTENSIONS_OT_package_install_files` at line 2457 (`bl_label = "Install from Disk"`); `repo` is an EnumProperty built by `rna_prop_repo_enum_valid_only_itemf` (line 102), so the target must be a valid local repository. `EXTENSIONS_OT_userpref_allow_online` at line 3989 sets `prefs.system.use_online_access = True`. **A**
4. **Blender source v5.2.0, `bl_extension_notify.py`** — header: notifications run "only when Online Access is allowed (off by default)", and "On startup, when the status bar is shown (with a delayed timer)". Constants `TIME_WAIT_INIT = 0.05`, `TIME_WAIT_STEP = 0.1` (line ~341). `update_non_blocking()` (line ~587) registers `bpy.app.timers` with `first_interval=0.05`, `persistent=True`. Sync is a `CommandBatch` of `repo_sync` calls run as subprocesses (`timeout=prefs.system.network_timeout`, `use_idle=False`, `demote_connection_errors_to_status=not bpy.app.debug`). Comment: connection errors "are expected when the computer is not connected to the internet". **A**
5. **Blender source v5.2.0, `scripts/addons_core/bl_pkg/__init__.py`** — `repos_to_notify()` (line ~337) only takes enabled repos with `use_remote_url`; `register()` (line ~989) starts the notifier only if `not bpy.app.background` and `prefs.view.show_extensions_updates` (the "Extensions Updates" checkbox in `space_userpref.py` line 361). **A**
6. **Blender source v5.2.0, `bl_extension_notify.py` line ~193** — `if not bpy.app.online_access:` only `file://` repositories are synced; remote ones are not contacted. So offline behaviour is "no check, no error". **A**
7. **Blender manual 5.2, Preferences > System > Network** — "Allow Online Access: Allow Blender to access the internet. Add-ons that follow this setting will only connect to the internet if enabled. However, Blender cannot prevent third-party add-ons from violating this rule." and a "Time Out" setting (seconds). Our add-on must read this flag itself. (fetched) **A**
8. **Blender manual 5.2, extension command-line arguments** — https://docs.blender.org/manual/en/5.2/advanced/command_line/extension_arguments.html (fetched). Subcommands `sync`, `update`, `install`, `install-file` ("Install a package file into a user repository", usage `extension install-file -r REPO [-e] [--no-prefs] FILE`). Useful as a scripted fallback or for a test in a child process. **B**
9. **Blender manual 5.2, Status Bar** — https://docs.blender.org/manual/en/5.2/interface/window_system/status_bar.html (fetched). "Report Message: Informational messages or warnings ... They disappear after a short time. Click them to show the full message in the Info Editor." Our one-line notice should follow that pattern (short text, details behind a click). **B**
10. **Blender source v5.2.0, `scripts/addons_core/bl_pkg/cli/blender_ext.py` lines 2590–2601** — `url_request_headers_create`: `headers["Authorization"] = "Bearer {token}"` when a token is set. The token reaches this via `--access-token` on the CLI subprocess (`bl_extension_utils.py` lines 591/618/691), i.e. on the process command line. The field is stored in user preferences (`DNA_userdef_types.h`). **A** (key handling)
11. **Blender HIG, "User Feedback" page** — https://developer.blender.org/docs/features/interface/human_interface_guidelines/user_feedback/ (fetched). The page exists ("ways to speak to users with more than just text"), but the fetched text contains no rule about notices, popups or dismissal. **C** (absence noted)
12. **Blender issue #120613, "Extensions: Repository option to 'Check for Updates on Startup'"** — https://projects.blender.org/blender/blender/issues/120613 (search snippet only; 403). Proposed tooltip "Allow Blender to check for updates upon launch"; option sets the flag on the remote repo. **B**
13. **Blender issue #120612, "Extensions: Splashscreen and Available Extensions Update"** — https://projects.blender.org/blender/blender/issues/120612 (search snippet only). Proposal to show update counts on the splash screen, which the status bar does not do when there are no updates. Proposal, not confirmed shipped. **C**
14. **Blender issue #120614, "WIP: Option to Check for Updates on Startup on new Blenders"** — https://projects.blender.org/blender/blender/issues/120614 (search snippet only). Covers first-run setup for the extensions.blender.org repo. **C**
15. **Blender issue #68448, "Reports & Warnings UI"** — https://developer.blender.org/T68448 (search snippet only). Proposes a bell-with-count (VS Code style) and a short status bar summary with details in the Info Editor; warns against making users dismiss notices constantly. Design discussion, not shipped. **B**
16. **Blender devtalk, "Extension platform update: where is the notification status"** — https://devtalk.blender.org/t/extension-plattform-update-where-is-the-notification-status/37957 (search snippet; URL returned 404 to curl). Users asked where the status bar notice shows. **C**
17. **Blender Addon Updater (CG Cookie), blender-addons.org** — https://blender-addons.org/blender-addon-updater/ (fetched). A third-party Python module: "automatic checks for updates and one-click version installs", relies on the GitHub, GitLab or Bitbucket code APIs, and needs the add-on code available there. Shows the "startup check plus button" pattern used by add-on authors. **A** (pattern)
18. **Blender Addon Updater tutorial, Medium (CG Cookie)** — https://medium.com/cg-cookie/blender-updater-tutorial-3509edfc442 (search snippet; 403). Describes a startup popup and a panel-draw hook. Used as a second source for the same module. **C**
19. **KUpdater (kents00) on GitHub** — https://github.com/kents00/KUpdater (search snippet; 403). GitHub-based updater with a single-click check and install. Not read in full. **C**
20. **AN7 Blender Check For Updates** — https://github.com/iaian7/AN7-BlenderCheckForUpdates (search snippet; 403). Checks Blender's own releases on startup or from Help. Shows the Help-menu variant. **C**
21. **VS Code, "Extension Marketplace"** — https://code.visualstudio.com/docs/editor/extension-marketplace (fetched). Auto-update is on by default for marketplace extensions; for VSIX installs "auto update for that extension is disabled by default"; an update prompts "Restart Extensions"; `extensions.autoUpdate` setting; "Disable Auto Update" per extension. **A** (pattern: opt-in auto-update for side-loaded packages, restart prompt)
22. **Unity Package Manager, "Update an installed UPM package"** — https://docs.unity3d.com/Manual/upm-ui-update.html (fetched, partial). Updates are done by hand in the Package Manager window, and only for packages from the Unity Registry, a scoped registry or a local source (not .unitypackage asset packages). Pattern: the user picks the update, never an automatic install. **B**
23. **JetBrains IDE, "Managing plugins" / "Update plugins"** — https://www.jetbrains.com/help/idea/managing-plugins.html (fetched). "Plugin updates are available for plugins with a configured update source." The Update button appears in Settings > Plugins; a manual update is also offered. Pattern: update source is configured per plugin; the button is in the settings list. **B**

Count: 23 hits; 11 read from fetched pages, 12 from search snippets (marked C or B).

## 4. Patterns

- **Blender's own update notice is passive and in two places.** A status bar text (with an icon) shows the count, and the
  Preferences → Get Extensions window has the "Install Available Updates" button (ops label in
  `bl_extension_ui.py` line 1851). No popup. Hits 1, 4, 5.
- **Everything network-related is gated and silent on failure.** Online Access off → no remote sync at all (hit 6);
  connection errors are demoted to status and shown only in debug builds (hit 4); the timer runs in a subprocess
  with a timeout (hits 4, 7). A plugin should copy this: no popup on failure, one status line at most.
- **Non-blocking start is a timer plus a subprocess.** `bpy.app.timers` with a short first interval, a persistent
  timer, and the network call in a child process that reports back by polling (hit 4). Our code can do the same with
  a thread that only sets a flag, read by a timer callback on the main thread.
- **Install from a zip is a file operator, not a URL one.** `package_install_files` into a local repository (hits 2, 3);
  a remote repository updates only through its `index.json` (hit 4 `PKG_REPO_LIST_FILENAME = "index.json"`,
  `bl_extension_utils.py` line 85). Local-repository installs get no updates (hit 1).
- **Good tools offer, the user installs.** VS Code only auto-updates extensions it installed from the marketplace and
  says so; side-loaded VSIX updates are off by default (hit 21). JetBrains and Unity show an update button and leave
  the choice to the user (hits 22, 23). Matches the owner's wish: offer, do not install silently.

## 5. Best ideas for Easy Text

1. **Use Blender's remote-repository mechanism instead of custom checking code (least own code).** Publish a small
   `index.json` (the `PKG_REPO_LIST_FILENAME` format) next to each release zip, add the repository once in
   Preferences → Get Extensions with "Check for Updates on Startup" on and an Access Token. Blender then does the
   check, the status bar notice, "Install Available Updates" and the key handling (hits 1, 4, 5, 10). Costs: a
   build step that writes `index.json` on each release; the index format must be verified (open question 1). The
   owner-only goal needs a private repository or a private index (hits 1, 10).
2. **If our own code is needed (for example, to show a banner in the add-on panel), copy Blender's pattern.** A
   `bpy.app.timers` timer with a short first interval, a background thread that calls the GitHub Releases API with a
   timeout, a result flag read on the main thread, and no popup (hits 4, 17). Respect `bpy.app.online_access` and
   `preferences.system.network_timeout` (hits 6, 7).
3. **Install the zip with `bpy.ops.extensions.package_install_files(filepath=..., repo=<a local repository>,
   enable_on_install=True)`, and make the repository a Local Repository the add-on creates or asks for (hits 2, 3, 1).**
   Offer the download, let the owner click; do not auto-install (hits 21–23). Open question 2 covers restart.
4. **Keep the key out of argv and out of plain logs.** Blender passes the token as a CLI argument to a subprocess and
   stores it in user preferences (hit 10). For our own code, keep it in the add-on preferences (password field) or the OS
   keyring, send it only as `Authorization: Bearer` in the HTTPS request, and never print it (hit 10).
5. **Notice text: one line in the status bar, details on click, no popup, and silent on failure** (hits 9, 15, 4).
   Text example for the owner: "Easy Text 3.0.3 is available - Install". Offline: nothing, or one line in the
   Info Editor on the next manual check.

## 6. Open questions / what could not be verified

- **index.json schema.** The file name is verified (`bl_extension_utils.py` line 85) and the archive URL is resolved
  relative to it (`bl_extension_utils.py` line ~793), but the full JSON schema was not read. Next step: read the
  `repo_stats`/`repo_index` code and the extension index writer in `scripts/addons_core/bl_pkg/cli/blender_ext.py`
  (5.2.0) before building one.
- **Restart after install.** The source enables through `addon_utils` (`bl_extension_ops.py` line ~754), but I did not
  verify what happens when an enabled add-on with the same ID is upgraded in a running session. Needs a live test on
  the owner's PC (5.2 and 5.3).
- **5.3.1.** The 5.3 API page shows the same `package_install_files` signature (search snippet from
  `docs.blender.org/api/5.3`); the 5.3 source was not read.
- **Manual wording conflict.** The 5.2 manual says "You need to manually check for available updates" and also describes
  the startup option. Source behaviour (hit 5) is the reliable reference; confirm in the live app.
- **HIG notice rules.** The HIG "User Feedback" page exists but the fetched text had no rule on notices or
  dismissal. The Reports & Warnings discussion (hit 15) is a proposal. No verified Blender HIG rule on notices yet.
- **Private-repo access.** Whether the GitHub release zip download accepts `Authorization: Bearer` for a private
  repository was not checked; the owner-only requirement depends on it.
- **Unreached pages.** Issues #120612/#120613/#120614, the devtalk thread, the Medium and KUpdater pages, and the AN7
  page were cited from search snippets only (403 or 404 for curl and WebFetch).
- **Figma plugin pattern** was not searched; three other tools (VS Code, Unity, JetBrains) cover the bucket's
  examples.
