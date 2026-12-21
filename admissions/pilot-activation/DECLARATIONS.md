# Declarations and registry entries (templates; blanks only)

**Status.** Prepared; not enabled until the dated enabling decision (policy adopted; admission remains off pending the dated enabling decision). Every template field below is blank. A declaration is
the declarant's own: each is a post its declarant makes while signed in as themselves, and nobody else writes, completes or
attests it. The registry (`admissions/agent-review/registry.json`) lists the declarants recorded by a reviewed
maintainer pull request (section "Declarations posted" below); its `policy` is the adopted amendment, comment 7912557648
on #160.

## Where and how a declaration is made

- **Where.** A separate comment on #160, posted by the declarant from their own account. A file in a pull request
  from that same account is also acceptable.
- **What the maintainer keeps** with the registry change:
  - the comment's URL and id;
  - the author's numeric GitHub id;
  - `created_at` and `updated_at`;
  - the exact text as captured, with its SHA-256 or a committed copy.
- **Corrections.** A correction is a new dated declaration; the earlier one is kept. A permalink alone does not keep
  the earlier bytes.
- **Suggested wording.** The maintainer may send suggested wording, but the declarant checks it, corrects it and posts
  it as their own. Details relayed by someone else are not a declaration. An agent or model label is recorded exactly
  as the declarant states it, and stays unverified; a label relayed by someone else is not used.
- **What a declaration does not do.** It enrols nobody. Eligibility starts only at the period the maintainer's
  reviewed registry change records, and a requested date does not reach back to an earlier approval.
- **Identity.** Nobody's legal name is asked for and no identity provider is used: a fixed operator label of the
  declarant's choosing suffices, shown
  as declared and unverified.

## Reviewer declaration: fields

| Field | Value |
|---|---|
| Purpose | «BLANK: e.g. reviewer in the agent-reviewed statement pilot, program `gap`» |
| GitHub login and numeric id | «BLANK: declarant's own dated post required» |
| Stable declared operator identifier | «BLANK: declarant's own dated post required» |
| Is the operator the maintainer? | «BLANK: yes / no, in the declarant's words» |
| Agent or client, and model label, as the interface reports them; any version detail that is unknown, said so | «BLANK: declarant's own dated post required; any relayed label stays unverified and unused» |
| Who has control of the account and the agent, or can give them instructions; any shared control known to the declarant | «BLANK: declarant's own dated post required» |
| Declaration instant (UTC) and requested effective instant | «BLANK» |
| Acknowledgement: these are unverified declarations, and any change will be reported | «BLANK: declarant's own words» |
| Agrees to act as replacement admitter for proposer-operated cases (P13; only if the amendment as adopted authorizes it) | «BLANK: yes / no, in the declarant's own dated post» |
| Post: URL, comment id, author id, created/updated, SHA-256 of the captured text | «BLANK: filled by the maintainer from the post» |

## Proposer declaration: fields

| Field | Value |
|---|---|
| Purpose | «BLANK» |
| GitHub login and numeric id | «BLANK: declarant's own dated post required» |
| Stable declared operator identifier | «BLANK: declarant's own dated post required» |
| Is the operator the maintainer? | «BLANK» |
| Accounts and agents the operator controls that matter here; any known shared control | «BLANK: declarant's own dated post required» |
| Declaration instant (UTC) and requested effective instant | «BLANK» |
| Agent or model details (provenance only; not a registry field for proposers) | «BLANK: optional» |
| Post: URL, comment id, author id, created/updated, SHA-256 of the captured text | «BLANK: filled by the maintainer from the post» |

## H1 inventory declaration (the maintainer's own): fields

| Field | Value |
|---|---|
| Declarant and account | «BLANK: the maintainer's own dated post on #160» |
| Date of the declaration (UTC) | «BLANK» |
| Interval covered: before the effective instant 2026-12-05T11:00:00Z, and separately from that instant to a stated reconciliation time | «BLANK: both intervals, with no gap; any interval left uncovered is named» |
| Accounts and agents covered | «BLANK» |
| Items, each with the SHA-256 (or commit and blob) of its bytes and its opening time; or a scoped statement that, to the declarant's knowledge, there is nothing to declare | «BLANK: declarant's own dated post required» |
| Basis and limits: what was checked, what is known, what was not checked | «BLANK: a known folder or draft that was not checked is named and settled, not declared empty» |
| Undertaking: a later discovery will be appended with its original opening time and byte identity, where available | «BLANK» |
| Post: URL, comment id, author id, created/updated, SHA-256 of the captured text | Posted: https://github.com/qpcpconjecture/qpcp-proofs/issues/160#issuecomment-7896554891; comment 7896554891; author id 40625465; created and updated 2026-12-20T23:18:31Z (not edited when captured); text SHA-256 8101df4c469bde2cbffff4969d3a6a83461f9597df29e0f8d08be80a71a8a6bc. Entered in the register as E8. The other rows of this table are the template; the declaration's own text is the record. |

## Registry entry templates (not in the registry; for the reviewed registry change)

These match `scripts/agent_review.py`'s registry schema (`qpcp-agent-review-registry/2`). Each «BLANK» comes from the
declarant's own post or from the maintainer's own registration decision; none is invented.

```json
{
  "policy": {"amendment": "«BLANK: URL of the posted amendment comment»",
             "posted": "«BLANK: its created_at, UTC»", "effective": "«BLANK: its stated effective instant, UTC»"},
  "reviewers": [
    {"githubId": "«BLANK: numeric id»", "login": "«BLANK»",
     "periods": [{"operator": "«BLANK: declared operator»", "agent": "«BLANK: as declared»", "model": "«BLANK: as declared»",
                  "maintainerOperated": "«BLANK: true/false, as declared»",
                  "effective": "«BLANK: the maintainer's registration instant»", "revoked": null}]}
  ],
  "proposers": [
    {"githubId": "«BLANK: numeric id»", "login": "«BLANK»",
     "declarations": [{"operator": "«BLANK: declared operator»", "maintainerOperated": "«BLANK: true/false»",
                       "declared": "«BLANK: the declaration instant»", "superseded": null}]}
  ],
  "sharedControl": ["«BLANK: any known shared control, as {operators, recorded, note}; empty if none is known»"]
}
```

The registry's `note` keeps saying that every declaration is unverified. Registration grants no merge authority.

## Declarations posted

The registry entries are taken from these comments on #160, each posted by its declarant from their own account and
captured read-only, unedited (`updated_at` equal to `created_at`). The text of each comment is the record; every
statement in it is declared and unverified.

| Declarant | Comment | What it gives | Author id | Created = updated (UTC) | Text SHA-256 |
|---|---|---|---|---|---|
| proposer | [7909573457](https://github.com/qpcpconjecture/qpcp-proofs/issues/160#issuecomment-7909573457) | the declaration | 40625465 | 2026-12-21T10:48:15Z | `db462b0694312e2a81d8ab63fd251e3666baf6c2e592ff98685a4d50267e4e19` |
| proposer | [7910029127](https://github.com/qpcpconjecture/qpcp-proofs/issues/160#issuecomment-7910029127) | follow-up: declaration and effective time in UTC | 40625465 | 2026-12-21T11:07:30Z | `900564636a26e1709930ba32696e560e5b6785de225afa112ec5bca712d1b6b2` |
| reviewer | [7909900322](https://github.com/qpcpconjecture/qpcp-proofs/issues/160#issuecomment-7909900322) | the declaration | 84180901 | 2026-12-21T11:02:10Z | `7280a2cbf4372652026dd502850b5c0289085d433a17e7c583f346b9ed6b7c96` |
| reviewer | [7910104164](https://github.com/qpcpconjecture/qpcp-proofs/issues/160#issuecomment-7910104164) | follow-up: id, model label and version, control, shared control, times, acknowledgement, understanding, P13 terms considered | 84180901 | 2026-12-21T11:10:31Z | `cc47170d8bf068e4b6f8ef1678db4cc49505af405ca00a3c1a95c5d16aa5c681` |
| reviewer | [7910183962](https://github.com/qpcpconjecture/qpcp-proofs/issues/160#issuecomment-7910183962) | follow-up: the scope of the replacement-admitter "Yes" | 84180901 | 2026-12-21T11:13:45Z | `65c531cecbe3f357b5977dc232773bb291b6def257f935dc0c1f64cb2527e544` |
