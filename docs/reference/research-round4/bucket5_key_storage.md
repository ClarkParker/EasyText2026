# Bucket 5: where the GitHub key can live on the owner's Windows PC, and who can read it

## 1. Question of this bucket

Where can a GitHub token be kept on the owner's PC (Windows 11, Blender 5.2.0 / 5.3.1)? For each place: who can read it, how the owner enters it, whether it survives 5.2 -> 5.3, and how it could leak.

## 2. Method

- Blender source: local sparse clone at tag v5.2.0; files missing there (blenloader, blenkernel, versions.cmake) fetched from raw.githubusercontent.com/blender/blender at v5.2.0; two of them also at v5.3.1.
- Manual 5.2, GitHub docs, Microsoft Learn, extension platform terms, Git, GCM and keyring docs (read with curl; WebFetch got 403 on docs.blender.org).
- Searches: GitHub token storage; extension guidelines and secrets; keyring / CredRead; Git Credential Manager; Credential Manager same-user access; profile permissions; environment variables; API keys in add-on preferences.
- Nothing was run on Windows or in Blender. All statements about runtime behaviour come from reading source and docs.

## 3. Hits

1. **The Release REST API needs no token for public data** - https://docs.github.com/en/rest/releases/releases and https://docs.github.com/en/rest/releases/assets (read 2026-12-29). "Get the latest release" and "Get a release asset" work without authentication for public resources. The Easy Text repository is public, so checking and downloading need no key at all. **A**
2. **Unauthenticated rate limit** - https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api . 60 requests per hour per IP. One check per Blender start stays far below this in normal use. **A**
3. **Repository token is saved as a plain string** - `source/blender/blenkernel/intern/preferences.cc` (`BKE_preferences_extension_repo_write_data`, `writer->write_string(repo->access_token)`) and `blenloader/intern/writefile.cc` (`write_userdef`), v5.2.0; same function in v5.3.1. `BKE_blendfile_userdef_write` (blendfile.cc) writes with flags 0. So the token is readable text inside userpref.blend: no encryption, no OS store. **A**
4. **Any Python code can read the repository token** - `source/blender/makesrna/intern/rna_userdef.cc`, v5.2.0. `access_token` is `PROP_STRING, PROP_PASSWORD` with a getter that copies the real value. Any add-on can read `bpy.context.preferences.extensions.repos[i].access_token`. **A**
5. **PASSWORD only hides the display** - `makesrna/intern/rna_rna.cc`, v5.2.0: "A string that is displayed hidden ('********')". It is a UI subtype, not protection. **A**
6. **Add-on preferences are ID properties written into userpref.blend** - `writefile.cc`, v5.2.0: `IDP_BlendWrite(writer, bext.prop)` for each `userdef->addons` entry. No special path for passwords. So (a) is plain text too, and reachable through `preferences.addons[<name>].preferences` by any add-on (inference from the shared Python API; no access control found). **A**
7. **How bl_pkg sends the token** - `scripts/addons_core/bl_pkg/cli/blender_ext.py` (`url_request_headers_create`: `Authorization: Bearer <token>`), v5.2.0. Used for index.json and for the archive download, including when `archive_url` is a full URL. The archive request has `accept_json=False`, so no `Accept` header is set. **A**
8. **The token travels on a subprocess command line** - `bl_pkg/bl_extension_utils.py` (`"--access-token", access_token` passed to `subprocess.Popen`), v5.2.0. Same-user processes can read command lines (Win32_Process `CommandLine`, https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-process ; that page does not spell out the access rule). **A**
9. **urllib copies Authorization across redirects** - CPython v3.13.13 `Lib/urllib/request.py`, `redirect_request` drops only content-length and content-type. Blender 5.2/5.3 build with Python 3.13.13 (`versions.cmake`). A token sent to github.com/api.github.com would be forwarded to the redirect target unless own code strips it. **A**
10. **Manual: repositories** - https://docs.blender.org/manual/en/5.2/editors/preferences/extensions.html . Remote repository has "Check for Updates on Startup" and "Access Token: Personal access token, may be required by some repositories". The UI shows the field after "Requires Access Token" (Advanced > Authentication; `space_userpref.py`). **A**
11. **Manual: add-on guidelines** - https://docs.blender.org/manual/en/5.2/advanced/extensions/addons.html . Must honour `bpy.app.online_access`; dependencies must be bundled; own files go to `bpy.utils.extension_path_user(__package__)`, kept between upgrades, removed on uninstall. Nothing about secrets. **B**
12. **Extension platform terms** - https://extensions.blender.org/terms-of-service/ (updated 2026-08-10). Permission for internet declared in the manifest, respect online access, no data sent without authorization, self-contained; 3.10 no required keys that block functionality; 6.3 no use of Blender UI to promote own updates. I found no rule on how to store secrets. These apply to uploads to the platform, not to a zip from GitHub. **B**
13. **Manual: directories** - https://docs.blender.org/manual/en/5.2/advanced/blender_directory_layout.html . `%USERPROFILE%\AppData\Roaming\Blender Foundation\Blender\5.2\`, preferences in `config\userpref.blend`. The folder is per version and per user. **B**
14. **Version upgrade copies the whole old folder** - `scripts/startup/bl_operators/userpref.py`, `preferences.copy_prev`, v5.2.0: `shutil.copytree` of the previous version's user folder. So preferences, both kinds of token and a config file move to 5.3 when the owner imports previous settings; not if a fresh start is chosen or the config path is overridden. **A**
15. **Auto-Save Preferences** - https://docs.blender.org/manual/en/5.2/editors/preferences/introduction.html . Saved on exit by default; if off, an entered token needs "Save Preferences". **C**
16. **keyring is not bundled** - `build_files/build_environment/cmake/versions.cmake` and `python_site_packages.cmake`, v5.2.0 and v5.3.1: no keyring, no pywin32 listed (requests is). Manual https://docs.blender.org/manual/en/5.2/advanced/extensions/python_wheels.html : wheels ship in the zip, unmodified, with all dependencies, per platform. **A**
17. **keyring library** - https://github.com/jaraco/keyring (README). Uses Windows Credential Locker. Its Windows backend relies on pywin32-style calls (https://sources.debian.org/src/python-keyring/25.7.0-1/keyring/backends/Windows.py, search snippet). The README notes that on macOS other Python code from the same executable reads keyring secrets without a prompt. **B**
18. **CredRead reads the logon session's credential set** - https://learn.microsoft.com/en-us/windows/win32/api/wincred/nf-wincred-credreadw , and ns-wincred-credentialw: generic credentials are "defined by the application"; `CRED_PERSIST_LOCAL_MACHINE` stays on this PC. No per-application restriction is documented. Public dump tools confirm same-user, non-admin reads (https://github.com/peewpw/Invoke-WCMDump, search snippet). **A**
19. **cmdkey** - https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/cmdkey . `cmdkey /generic:<name> /user:<u> /pass` prompts and stores; passwords are not displayed afterwards. It cannot hand the value back to a script; reading needs CredRead (ctypes would do; inference). **B**
20. **DPAPI** - https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata . Encrypted data is normally only decryptable by the same user on the same PC. It protects a copied file, not against code running as that user. **B**
21. **Environment variables** - https://learn.microsoft.com/en-us/windows/win32/procthread/environment-variables and .../windows-commands/setx . Children inherit the parent's block, so every program the user starts (and every add-on via `os.environ`) sees it. `setx` writes it to the registry permanently; only newly started processes get it. **A**
22. **git credential fill** - https://git-scm.com/docs/git-credential . Scripts can ask the configured helper for `protocol=https host=github.com` and get username and password back on stdout; it may prompt if nothing is stored. Any program running as the user can do the same. **B**
23. **GCM stores** - https://github.com/git-ecosystem/git-credential-manager/blob/main/docs/credstores.md . Default on Windows is Credential Manager. **B**
24. **GitHub: credential security** - https://docs.github.com/en/rest/authentication/keeping-your-api-credentials-secure . Treat like passwords; fine-grained, minimal scope, short expiry; never hardcode or push; no plain-text token on a command line (compare hit 8); password manager or vault preferred, an encrypted `.env` only as last resort. **A**
25. **GitHub: leaked and unused tokens** - https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/token-expiration-and-revocation and https://docs.github.com/en/code-security/concepts/secret-security/push-protection . A token pushed to a public repo or gist is revoked automatically; unused for a year too; push protection for users is on by default. This does not cover a userpref.blend sent by mail or chat. **B**
26. **Community reports** - https://github.com/TMHSDigital/Blender-Developer-Tools/issues/577 and https://github.com/ahujasid/mcp-for-blender/pull/469 (pages blocked here; search snippets only). PASSWORD preferences are unencrypted; keys kept on Scene properties ended up in shared .blend files. **C**

### Comparison

| Place | At rest | Who can read | Owner does | 5.2 -> 5.3 | Leak risk | Own code |
|---|---|---|---|---|---|---|
| (a) add-on preference, PASSWORD | plain text in userpref.blend | any add-on/script; same user; admins | paste in add-on preferences | yes, with "import settings" | sharing userpref.blend or the config folder, backups | about 5 lines |
| (b) repository "Access Token" | plain text in userpref.blend; on command line while syncing | same, plus process listing | Preferences > Get Extensions > Repositories > Advanced > Requires Access Token, paste | yes, same | same; sent to every URL of that repo | none |
| (c) file in CONFIG | plain text (or DPAPI, own code) | same user, any add-on; admins | paste via an operator, or create the file | copied with the folder | zipping the config folder | 15-30 lines; DPAPI more |
| (d) env variable | plain text in HKCU registry | every process of the user | Windows "Edit environment variables", restart Blender | independent of Blender | printed by diagnostics that dump the environment | 1 line |
| (e) Credential Manager | encrypted by Windows | any process of the user (hit 18) | Credential Manager > add generic credential, or cmdkey | independent of Blender | low for files; not against add-ons | ctypes about 40 lines, or wheels |
| (f) git credential helper | the helper's store | any process of the user | nothing if already signed in | independent of Blender | the credential may be far broader than needed | about 20 lines; needs git |

For (c): `bpy.utils.user_resource('CONFIG')` is the per-version config folder (`scripts/modules/bpy/utils/__init__.py`, v5.2.0); `BLENDER_USER_CONFIG` can move it (`appdir.cc`). `extension_path_user` is the better spot (hit 11) but uninstall deletes it. That other standard Windows users cannot read `AppData` by default is the usual Windows ACL setup, not confirmed by a Learn page here.

No place in (a)-(f) keeps the key from another add-on running inside the same Blender or process user. The choice only changes how easily it leaks by file copy.

None of (a)-(f) puts the key into a normal .blend: userdef is written only for preference files (`write_userdef` under `use_userdef`, writefile.cc). A Scene or object property would, so never use one. None puts it into the repository unless code or a test fixture writes it there.

## 4. Patterns

- Blender has no secret store: both of its password fields are display masking over plain text in userpref.blend (hits 3-6).
- Inside one Windows user there is no isolation; OS stores only protect copies of files and other users (hits 18-22).
- The strongest protection is a weak token: fine-grained, one repository, Contents read-only, with expiry; for a public repository, no token (hits 1, 24).
- The token's route matters as much as its place: command line and redirect forwarding (hits 7-9).
- Anything kept by Blender migrates with "import previous settings"; OS stores are version-independent (hit 14).

## 5. Best ideas for Easy Text

1. **Store no key.** The repository is public, so read releases anonymously. "Only for the owner" is then a local switch (a preference checkbox, or adding the source only on the owner's PC). A client-side key would not protect a public zip anyway. Nothing to leak, nothing to type. (Hits 1, 2, 12.)
2. **If a key is wanted and the extension system does the updating, use its own repository "Access Token" field.** No storage code, standard UI, follows the settings import. Accept plain text; use a fine-grained read-only token with expiry, and only on a repository URL the project controls. Do not copy it into an Easy Text preference. (Hits 3, 4, 7, 10, 14, 24.)
3. **If own updater code needs a key, read an environment variable** such as `EASYTEXT_GITHUB_TOKEN`, and do nothing when it is absent. One line, never in any Blender file or zip. Strip `Authorization` on redirects. If at-rest encryption matters, use Windows Credential Manager through ctypes `CredReadW` instead; avoid shipping keyring wheels for one secret. (Hits 9, 16, 18, 21.)
4. **Do not borrow the Git Credential Manager login** by default: it needs no typing, but it hands an add-on a credential made for pushing code. (Hits 22-24; its exact scope unverified.)

## 6. Open questions / not verified

- Whether the extension system can install a private GitHub release asset at all: the archive request sets no `Accept: application/octet-stream` (hit 7), and what GitHub does with a forwarded Bearer header after the redirect (hit 9) was not tested. Belongs to the transport bucket.
- Plain text in userpref.blend was derived from the write code, not checked by saving a preference file and searching it (a 1-minute test on the PC with a dummy string).
- Default NTFS permissions of `%APPDATA%` and command-line visibility across users: no authoritative page read.
- Whether preferences are compressed by any later step: none seen; only `write_flags = 0` checked.
- Scope of the token GCM obtains on the owner's PC.
