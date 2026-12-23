# Make a current public design library

Start with local public board books and their page readings. Use a new working directory under the ignored corpus. This mode is for public design references. It does not process a firm's private store, change the firm's approved standard or supply financial inputs.

```sh
uv run firm-memory library review --root corpus --out corpus/review/current.jsonl
```

The checklist includes the source filing, exhibit, image, all co-filers and the proposed role. It binds the cover image, selected image and normalized reading to three digests. The earlier [adviser and benchmark exclusions](research/reference-firms.md) apply before the checklist. Joint filings produce one row per page. An eligible record starts as `pending`.

1. Verify the filing and original image. Check that the institution produced this exhibit and the page role is correct. Treat an issuer's results, a sector survey and an adviser's transaction work as separate products. Hold a mislabeled or incomplete reading for repair. Regenerate the checklist when a source changes.
2. Find the document date on the original cover and check the filing description. Enter `book_date` as `YYYY-MM-DD` or `YYYY-MM`. Keep the same precision throughout an exhibit. A month clears a cutoff only if the month starts on or after it. Never infer an unknown day. Leave ambiguous issues pending.
3. Look for an analytical exhibit that answers the requested question. Check the hierarchy, labels, units, footnotes, spacing and legibility against the source. Exclude redundant revisions, unresolved visual defects and boilerplate when selecting analytical precedents. Keep one useful representative per repeated role and transaction unless distinct alternatives have a reason to coexist. Exact image hashes remove identical images. Near duplicates require review.
4. Set `decision` to `include` or `exclude`. Leave identity and digests unchanged. A decision records a local review, with no authentication of who made it. Keep the checklist local. The edited file and the original source are trusted inputs to the publisher.

For example, to use documents since July 2026 that were available by the end of November, after checking the records, run the following command.

```sh
uv run firm-memory library build --root corpus --reviews corpus/review/current.jsonl \
  --since 2026-07-01 --as-of 2026-11-30 --out corpus/review/second-half.json
```

Both dates are inclusive. The default upper bound is today. The filter applies before counts, chart choices, title and note shares, word counts and layout suggestions. A file can have a recent filing and an older cover. Both conditions must pass. Known design series retain their template boundaries. Older pages remain available in the archive. Reviewed builds reject external packs because those recipes have no equivalent page verification. Use a fresh output name for every reviewed build.

Pass the output to the existing `serve --library` option. If a type has fewer than five approved pages or fewer than two advisers it has no entry. A library with no approvals is empty. The thresholds do not establish independent deals or stylistic quality. The exported library has no review metadata beyond its time window. Scrubbing adviser names is insufficient to de-identify a private document.

For historical comparison, `library build` without `--reviews` and `--since` keeps the earlier behavior. It can rank by filing date without excluding old observations from every statistic.
