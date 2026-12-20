# First HMDA data audit

December 20, 2026. These counts describe the local download identified in [the data notes](../data/README.md). The cohort below is a proposed analysis scope, checked for feasibility during planning.

## Download checks

| Check | Result |
| --- | ---: |
| Data records, excluding the header | 31,163 |
| Columns | 99 |
| Records with activity year 2024 | 31,163 |
| Records with county code 55079 | 31,163 |
| Records with state code WI | 31,152 |
| Records with state code NA | 11 |
| Records with a missing tract identifier | 3 |

The original file remains unchanged. The state field should not be used to discard the 11 records whose county field still identifies Milwaukee County.

## Outcomes in the whole download

The code meanings come from the [HMDA schema](https://ffiec.cfpb.gov/documentation/publications/modified-lar/modified-lar-schema). These are records of different kinds, so their combined count is not a denial-rate denominator.

| Action code | Outcome | Records |
| --- | --- | ---: |
| 1 | Originated | 17,577 |
| 2 | Approved, not accepted | 994 |
| 3 | Denied | 5,943 |
| 4 | Withdrawn | 3,376 |
| 5 | Closed as incomplete | 1,031 |
| 6 | Purchased | 2,110 |
| 7 | Preapproval denied | 51 |
| 8 | Preapproval approved, not accepted | 81 |
| | Total | 31,163 |

## Proposed home-purchase cohort

Apply the conditions cumulatively in this order. Each removal count is relative to the preceding row. The conditions and denominator are explained in [the methods plan](methods.md).

| Step | Condition added | Remaining | Removed at this step |
| --- | --- | ---: | ---: |
| Start | Whole county download | 31,163 | — |
| 1 | Action 1, 2, or 3 | 24,514 | 6,649 |
| 2 | Home purchase | 9,962 | 14,552 |
| 3 | Principal residence | 8,428 | 1,534 |
| 4 | First lien | 8,017 | 411 |
| 5 | Site-built, one to four units | 7,971 | 46 |
| 6 | Affirmatively not reverse | 7,903 | 68 |
| 7 | Affirmatively closed-end | 7,797 | 106 |
| 8 | Affirmatively not business purpose | 7,783 | 14 |

The final candidate cohort contains 6,846 originations, 225 approvals that were not accepted, and 712 denials. Its conditional denial rate is 712 / 7,783, approximately 9.15%. This is a feasibility check under one definition, not a finding about historical redlining.

The 68 records removed at step 6 have exemption code `1111`, rather than a reported reverse-mortgage classification. Excluding them changes lender coverage. A later sensitivity check should show what changes when otherwise eligible records with exempt product flags are retained as an uncertain category.

## Tract coverage before a boundary join

One denied record in the candidate cohort has a missing tract identifier. Keep it in the county total and in a separate count of records that cannot be located. The remaining 7,782 records have 295 distinct identifiers that are syntactically valid Milwaukee County tract codes. Matching these identifiers to actual boundary features is a later check.

| Minimum eligible decisions per tract | Tract identifiers meeting the threshold |
| --- | ---: |
| 10 | 237 |
| 20 | 174 |
| 30 | 107 |

Counts range from 1 to 97 decisions per tract identifier. At a proposed threshold of 20, 121 of the 295 identifiers would not receive a displayed rate. The map must show this coverage limitation rather than making those areas look like they have no applications.

## Details the first scripts must handle

- The downloaded column name is exactly `open-end_line_of_credit`, with a hyphen.
- Each of the reverse-mortgage, credit-line, and business-purpose fields has 367 exempt values coded `1111`; this is a category, not a numeric measurement.
- Tract and county identifiers should remain strings.
- The public file contains credit-score model types, not applicants' actual credit scores.
- Repeated-looking rows should not be automatically deleted. Public fields can be rounded or modified, and the file does not provide a person identifier for counting unique applicants.

Use these counts as reference values when writing the exploration and cohort scripts.
