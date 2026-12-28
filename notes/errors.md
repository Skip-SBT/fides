# Error log

Failures from manual checks, grouped by cause. (Block 5)

## Run

- Date: 2026-12-28. Model: gemini-helium. Command: `python -m extractor data/samples/`
- 5 contracts, 3 fields each = 15 results. One run per contract.
- Contracts are from CUAD v1 (The Atticus Project, CC BY 4.0), sourced from SEC EDGAR.

## How it was checked

- Each value was compared with the text of the page the tool reported, plus a keyword search
  of the whole contract for governing-law and renewal wording.
- The contracts were not read in full, and the results were not compared with the CUAD labels.
- The command line prints the value and the page, not the quote. So the check covers the value,
  not whether the quote the model chose supports it.

## Result

| Contract | Field | Returned | Verified | Verdict |
|---|---|---|---|---|
| Armstrong | parties | Armstrong Flooring, Inc., AFI Licensing LLC, AHF Holding, Inc., and Armstrong Hardwood Flooring Company | normalised p.1 | correct (all four sign on p.15) |
| Armstrong | governing_law | Delaware | exact p.13 | correct |
| Armstrong | notice_to_terminate_renewal | not found | - | correct (no term or renewal clause; licences are perpetual) |
| Coherus | parties | Bioeq IP AG; Coherus BioSciences, Inc. | normalised p.3 | correct |
| Coherus | governing_law | not found | - | debatable (cause 3) |
| Coherus | notice_to_terminate_renewal | not found | - | correct as far as checked (renews for an unlimited period, p.32; Section 15.2 not read in full) |
| Garrett | parties | Honeywell International Inc. and Garrett Motion Inc. | normalised p.5 | correct |
| Garrett | governing_law | State of New York | normalised p.17 | correct |
| Garrett | notice_to_terminate_renewal | not found | - | correct (no renewal clause) |
| Healthcare | parties | Vayyar Imaging Ltd. and Inde Living Holdings, Inc. | normalised p.1 | correct |
| Healthcare | governing_law | State of New York | exact p.4 | correct |
| Healthcare | notice_to_terminate_renewal | not found | - | wrong (causes 1 and 2) |
| Liquidmetal | parties | LIQUIDMETAL TECHNOLOGIES, INC. and EUTECTIX, LLC | normalised p.1 | correct |
| Liquidmetal | governing_law | State of Arizona | normalised p.23 | correct |
| Liquidmetal | notice_to_terminate_renewal | 180 days | normalised p.2 | correct |

Summary: 13 correct, 1 wrong, 1 debatable. All 10 quotes were found in the PDF text
(2 exact, 8 normalised); none was invented.

## Failures by cause

### 1. Missed field (model said "not found", but the contract states it)

- **Healthcare, notice_to_terminate_renewal.** Returned: not found. Page 3 has an automatic renewal
  for successive 1-year terms and, in the next sentence, termination without cause on "at least
  3 months" written notice following the Initial Term. Expected: 3 months.
- Likely reason: the notice is worded as termination without cause, not as a notice of non-renewal.
  The field description excludes "general termination for convenience", which may push the model
  to reject it. Liquidmetal words it directly as stopping the extension and was found.
- Verification cannot catch this kind of error: a missed field has no quote to check.

### 2. Unstable across runs

- **Healthcare, notice_to_terminate_renewal.** Three runs with the same prompt, schema and model:
  "3 months" once, "not found" twice.
- **Healthcare, governing_law.** Same value in every run, but the quote matched exactly in two runs
  and only after normalising in one, so the model quoted a different passage.
- Consequence: one run per contract does not show how reliable a field is.

### 3. Redacted term

- **Coherus, governing_law.** Returned: not found. Page 37 has the clause, but the law is redacted:
  "governed by and construed in accordance with the laws of [***]".
- "Not found" hides that a governing-law clause exists. The tool has no way to say
  "stated, but redacted".

### 4. Format not followed (parties)

- The field description asks for names separated by semicolons. Only Coherus follows it; the other
  four use commas and "and".
- Liquidmetal returns the names in capitals as printed in the contract; the others use normal case.
- Not wrong for a reader, but automatic scoring by string comparison would fail.

## Observations that are not failures

- **Most quotes match only after normalising (8 of 10).** Line breaks in the PDF text are one
  reason. Another is PDF extraction: in several contracts pypdf returns the Greek question mark
  (U+037E) where the contract has a semicolon. It looks identical, and `normalise` maps it to ";"
  through NFKC, so the match still succeeds.
- **Coherus loses its quotation marks in extraction**: the text reads `(this Agreement)` where the
  PDF shows a defined term in quotes.
- **The reported page is the PDF page, not the printed page number.** Parties are on p.3 (Coherus)
  and p.5 (Garrett) because of cover pages and a table of contents.
- **No quote spanned two pages** in this run, so the cross-page pass was not exercised.
- **No API errors** in this run; the retry was not needed.

## What to change next, by impact

1. Decide whether termination notice after an automatically renewing term counts as
   notice_to_terminate_renewal, then reword the field description and re-run all five (cause 1).
2. Run each contract several times and report how often each field agrees (cause 2).
3. Add a way to report a redacted term, for example a third state besides found and not found (cause 3).
4. Make parties a list of names, so format no longer depends on the model (cause 4).
5. Print or save the quote with each result, so the next manual check can judge the quote itself.
