# Firm Memory security and deployment

## Deployment boundary

Firm Memory is designed for a firm-controlled workstation or server under a trusted operating-system account. Keep firms under separate accounts or isolated environments, each with its own private store, private working directory and access-controlled backups. Use encrypted storage managed by the firm. The CLI does not provide independent user authentication, matter-level access controls, application-level encryption, or an immutable audit trail. Anyone able to write the entire store can change local metadata. Firm names and review hashes help detect mistakes. They do not establish who approved an export.

A single firm standard can reflect multiple engagements. Only combine matters that the same audience is authorized to learn from. Keep restricted matters in separate stores and serve them to separate approved clients. Before a confidential deployment, have the firm review the data flows, access controls, retention schedule and restore process.

## Where information goes

| Operation | Information and boundary |
| --- | --- |
| Ingest | Reads local Office documents. Raw files, author names, comments, edits, dates, values and file paths may be sensitive. Extracted records remain in the local store. |
| Standard draft | Local rules are the default. With explicit external drafting, the CLI sends fixed edit categories and aggregate support counts **before human approval**. It omits example text, reviewer comments and free-form chart labels. Counts can still disclose firm practices. Do not enable it where external processing is prohibited. |
| Review and approval | The local review includes the firm name, store path and draft material. Inspect it in a trusted environment. The approval ledger keeps the supplied reviewer label, time and export information. The reviewer label is self-reported. |
| Landscape | Use trusted local CSV, PowerPoint and authorized PNG inputs. The slide includes company names, source text and selected images. PNG ancillary metadata such as ICC profiles is stripped, which may affect color. The style sample supplies a color only. Protect inputs, command history and rendered outputs. |
| MCP | The local stdio server returns the verified approved standard, rules and exemplars to its host. The host can forward or retain those results. Use an authorized host and provider. The optional visual library is separate and must contain only approved public material. |
| SharePoint sync | Microsoft authentication and Graph requests use the network. Sync creates a local copy of files and version history. Removed remote versions may be removed from the local mirror during sync. Other derived artifacts and backups have independent lifetimes. |
| Benchmark and research | Designed for public or synthetic inputs. Keep client data out of benchmark folders, model caches, experiments, source control and public issue reports. |

For minimum disclosure through MCP, use `serve --rules-only`. It restricts tool discovery and responses to built-in rules and work briefs. Rule selection and order can still convey practices. The full approved export and examples remain on disk. The default server still exposes approved examples. The restriction does not protect clients that also have direct file access. See the [synthetic controls](docs/research/audit-repairs.md).

## Operator checklist

1. Choose a dedicated, direct store path outside the repository. Confirm its ownership and the firm mapping before writing to a legacy store. A store without a marker or summary cannot establish its historic owner. The first binding write records the supplied firm. An existing summary must agree. Use the same exact firm label thereafter.
2. Run `firm-memory check-store --firm NAME --store DIR` on POSIX systems. This is a read-only check of identity metadata, ownership, group or other mode bits, symbolic links and special files. It prints only category counts or a generic error. Review ACLs, parent directories, network shares, backups and device security separately. The command cannot certify effective access or detect every form of sharing.
3. New store roots, draft and export directories request mode 0700. Newly created private files request 0600. Existing files and folders are not automatically migrated. The shared atomic writer also produces owner-only files for public research outputs. Plan explicit transfers when another service account needs approved material.
4. Maintain a complete client and codename list outside the repository. Review placeholders, names, financial facts, contextual clues, examples and reviewer text. A clean automated scan does not establish anonymity. New named drafts record a salted digest to detect changes to the names list. Rebuild legacy drafts for that check.
5. Approve only after review. The generated command uses POSIX shell quoting. Replace NAME and NAMES_FILE with the reviewer's label and the original list path when shown. Keep review files private. Regenerate older noncanonical exports if their heading does not identify the firm. The server checks the store identity, approval record and approved heading again on each firm-content request.
6. Define retention for raw records, mirrors, drafts, approvals, MCP host logs and backup copies. There is no automatic expiry of the full store. If exposure is suspected, stop affected sync and serving processes, restrict access and follow the firm's incident procedure. Report issues privately with synthetic reproduction data only.

## Evidence and limits

The regression suite uses fictitious records, including an end-to-end test with model calls, sockets and subprocesses disabled. Tests cover wrong-firm requests, changed name lists, approval checks, permission modes, local-only drafting and sanitized MCP failures. These are functional controls under a trusted host assumption. They do not constitute independent assurance, a compliance assessment or a production security certification.

The design follows the principles of [least privilege and access checks per request](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) and [excluding sensitive material from diagnostics](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html).
