# The register update that follows the declarations (prepared; not yet a record)

**Status.** Prepared; not enabled until the dated enabling decision. These are the rows a later reviewed maintainer
pull request would append to `admissions/register.md`. Two conditions come first:
- the maintainer has posted their own dated inventory declaration on #160;
- the amendment (`AMENDMENT.md`) has been posted.

Until then they are **not records**, and the register's holds H1, H3 and H4 stay `open`. Every «BLANK» is filled from
a real post or a real read, never on anyone's behalf.

## Rows for section 3 (Entries)

| Entry | Written (UTC) | Kind | Summary |
|---|---|---|---|
| E7 | «BLANK: UTC time written» | `inventory` | The maintainer's own inventory declaration, comment «BLANK: id» on #160 (author id «BLANK», created «BLANK», text SHA-256 «BLANK»). Intervals covered: before 2026-12-05T11:00:00Z, and from then to «BLANK: reconciliation time»; accounts and agents covered: «BLANK»; items: «BLANK: each with its SHA-256 or commit and blob, and opening time; or the declarant's scoped none-declaration with its stated basis and limits». Any uncovered interval: «BLANK». |
| E8 | «BLANK» | `scan` | The twenty unread items of E5 (eighteen replaced heads; two comments' earlier versions), read «BLANK: how and when»; result «BLANK». An item that cannot be read is named, with the failed read. |
| E9 | «BLANK» | `policy` | The pilot amendment's historical rule (P11), comment «BLANK: id» on #160, posted «BLANK», effective «BLANK». It treats the genuinely unavailable categories named in E5 (deleted comments, review comments and reviews; commit objects no longer served) as giving no provisional counted opening for the interval before 2026-12-20T16:59:00Z. It resolves H3 and H4 by that treatment, not by evidence. |
| E10 | «BLANK» | `scan` | Closing update from 2026-12-20T16:59:00Z to «BLANK: the time immediately before the enabling decision»: openings in that interval, entered as attempts if any. |
| E11 | «BLANK» | `hold` | Hold status: H1 resolved by E7; H2 by E2; H3 and H4 by E9 (by treatment, uncertainty kept). |

## Section 6 (Holds): the view after those rows

| Hold | What it covers | Status | Entry | What would resolve it, or how it was resolved |
|---|---|---|---|---|
| H1 | (unchanged) | `resolved` | E7 | Resolved by the maintainer's own dated declaration (E7), within its stated knowledge and basis. A later discovery is appended with its discovery time and original opening time (P11). |
| H3 | (unchanged) | `resolved` | E9 | Resolved by the treatment of P11, not by evidence. Residual uncertainty kept: deleted items and events are not shown to be absent; contiguous numbering 1–339 is evidence, not proof. |
| H4 | (unchanged) | `resolved` | E9 | Resolved by the treatment of P11 once E8 has read the twenty unread items. Residual uncertainty kept: deleted comments and reviews are returned by no interface. |

## Section 7 (Count): the text after those rows

> Accounted openings under the pilot amendment's historical rule (P11), through «BLANK: E10's end»:
> «BLANK: 0 found by E5, plus any item E7, E8 or E10 adds». Remaining slots: «BLANK: 10 minus that number».
> This is an accounted total under that rule, not a verified total of everything ever opened. The ten do not
> refill: refused, withdrawn, archival and over-cap attempts keep their slots.

On the reads so far (E5), the figure is **0 accounted openings and 10 remaining slots**. It becomes the register's
figure only when E7–E11 are records. A declared item, a newly read item or a later discovery changes it, by
appending, never by editing.
