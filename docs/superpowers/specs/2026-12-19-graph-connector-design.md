# Step 7: Microsoft Graph connector

## Why
Firms keep their deliverables, and the version history behind them, in SharePoint and OneDrive. Step 4 learns from a local folder. Step 7 fills such a folder from SharePoint, read-only, version by version, so ingestion, grading, anonymising and approval stay exactly as they are.

## Goals
- **`firm-memory graph sync --firm N --tenant T --client-id C --site HOST:/sites/NAME --folder "Path/To/Matters" [--store D] [--ingest]`**
  - Signs in with the OAuth **device code flow**, as a public client: the user opens the URL, types the code and consents. The app needs no client secret.
  - It requests the delegated scopes `Files.Read.All Sites.Read.All`.
  - The token is held **in memory only** and never written to disk.
  - It resolves the site (`GET /sites/{host}:/sites/{name}`) and the default drive (`/sites/{id}/drive`), then the folder (`/drives/{d}/root:/{path}`). Each first-level subfolder of that folder is one **matter**; files directly in the folder form the matter `_root`. `--folder` is relative to the site's default document library; folder and site names are URL-encoded.
  - It walks every subfolder of each matter, paging with `@odata.nextLink`. For every `.pptx`, it lists the versions (`/drives/{d}/items/{i}/versions`) and downloads each one (`/versions/{v}/content`; the current version from `/items/{i}/content`) into `store/graph/<matter>/<relative dirs>/<stem> v<k>.pptx`. Here k = 1..n, oldest first, by `lastModifiedDateTime`.
  - A manifest `store/graph-manifest.jsonl` (outside the mirror, so no matter folder can collide with it; passed to `ingest` via its `manifest` parameter) records `{matter, path, item_id, version_id, k, modified, modified_by}` per downloaded file.
  - A re-run downloads only versions that are not yet in the manifest, and deletes local files whose versions or items are gone from SharePoint (inside the mirror only, never through symlinks).
  - The manifest is rewritten after the rename phase and after each download, so a crash resumes cleanly; a rename whose source is missing is downloaded again.
  - Names keep Unicode letters and digits (NFC) and are cut to 150 bytes. If two items in one directory map to the same name (case-insensitively), the later one by item id gets ` [<first 6 chars of id>]` before ` v<k>`.
  - `--ingest` then runs `ingest(store/graph, firm, store, manifest=store/graph-manifest.jsonl)`.
  - It prints counts only.
- **Authors:** a SharePoint version's `lastModifiedBy.user.displayName` is more reliable than the core properties inside the file. `ingest` uses the manifest's `modified_by` and `modified` when a manifest row exists for the file. This is a small change to ingest.py: a dict from path to author and date, looked up before falling back to the file's core properties.
- **Network allowlist:** the HTTP helper refuses any URL that is not https on `login.microsoftonline.com` or `graph.microsoft.com`. Exception: version content downloads may follow a redirect to a `*.sharepoint.com` host. Requests use `urllib.request` only.
- **Rate limits:** retry on 429 and 503, honouring `Retry-After` (capped at 60 seconds), at most 5 tries per request. Retry 5xx and network errors (URLError, timeouts, resets) with backoff. URLs with userinfo or an explicit port are refused.
- The README explains the Entra app registration: a single-tenant public client with the device code flow enabled, the delegated permissions above, and admin consent where the tenant requires it.

## Non-goals
- Writing anything back to SharePoint, and webhooks or delta sync. Word and Excel. Permission-aware exemplar serving (later).
- Application permissions and client secrets.

## Anti-goals
- A token, code or secret on disk, in logs or in the repo.
- Any host outside the allowlist.
- File names, titles or people in printed output.

## Design
- `graph.py`:
  - `Graph(token, opener=urllib.request.urlopen)` with `get_json(url)`, `paged(url)`, `download(url, dest)` and the allowlist and retry behaviour;
  - `device_login(tenant, client_id, scopes, opener, out=sys.stderr, sleep=time.sleep) -> str` (access token).
- `sync.py`: `sync(graph, site, folder, store) -> dict` (counts).
- `ingest.py`: optional manifest author override.
- CLI.
- Tests inject a fake opener. No real network in tests.

## Left to the builder
The backoff schedule, the device-code polling interval (use the server's `interval`, honour `slow_down`), and filename sanitising for local paths (no `..`, no absolute paths, and the same character set on any OS).
