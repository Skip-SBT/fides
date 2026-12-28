# Contract extractor

A command-line tool that reads contract PDFs and returns key terms as structured data. Each term
comes with a word-for-word quote from the contract, and the code checks that the quote is really
in the document. A term the contract does not state is reported as "not found", never guessed.

This is a learning project in LLM engineering. It uses prompting, structured output, verification
and evaluation; no model is trained.

## What it extracts

| Field | Meaning |
|---|---|
| `parties` | The two or more parties who signed the contract |
| `governing_law` | The state or country whose law governs the contract |
| `notice_to_terminate_renewal` | The notice period required to stop the contract from renewing |

The third field follows the category of the same name in the CUAD dataset.

## How to run it

Requirements: Python 3.12 and a Gemini API key. Commands are for Windows PowerShell.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Put your key into `.env` as `GEMINI_API_KEY=...`, copy some contract PDFs into `data\samples\`,
then run:

```powershell
python -m extractor data/samples/
```

Each line of output is `file | field | value | verified`:

```
Liquidmetal...pdf | parties | LIQUIDMETAL TECHNOLOGIES, INC. and EUTECTIX, LLC | normalised p.1
Liquidmetal...pdf | governing_law | State of Arizona | normalised p.23
Liquidmetal...pdf | notice_to_terminate_renewal | 180 days | normalised p.2
```

The last column has four possible values:

| Value | Meaning |
|---|---|
| `exact p.4` | The quote is on page 4, character for character |
| `normalised p.3` | The quote is on page 3 once line breaks, quote style and case are ignored |
| `NOT VERIFIED` | The model gave a quote that is not in the PDF text |
| `-` | The model reported the field as not found, so there is no quote to check |

Run the tests with `python -m pytest`. They make no API calls; the model response is faked.

## How it works

| Module | Job |
|---|---|
| `extractor/pdf.py` | Reads the text of each page with pypdf. `normalise()` puts text into one canonical form for comparing quotes. |
| `extractor/schema.py` | Pydantic models for the result. A validator rejects contradictory answers, such as "found" without a quote. |
| `extractor/llm.py` | Builds the prompt, sends it with the JSON schema, validates the answer and retries on server errors. The only module that knows which LLM provider is used. |
| `extractor/verify.py` | Searches for each quote in the page texts: exact first, then normalised, then across two adjacent pages. |
| `extractor/__main__.py` | The command line: runs the steps above for every PDF in a folder. |

The model currently used is `gemini-helium` on the Gemini API's free tier.

## Results so far

One run on five CUAD contracts on 2026-12-28, three fields each. The values were checked by hand
against the contract text.

| Field | Correct | Wrong | Debatable |
|---|---|---|---|
| `parties` | 5 | 0 | 0 |
| `governing_law` | 4 | 0 | 1 |
| `notice_to_terminate_renewal` | 4 | 1 | 0 |
| Total | 13 | 1 | 1 |

All 10 quotes the model returned were found in the PDF text (2 exact, 8 normalised).

These numbers are a first look, not an accuracy figure:

- Fifteen results from five hand-picked contracts are too few to generalise from.
- Each contract was run once, and the notice field changed between repeated runs of the same contract.
- The check compared values with the reported page and a keyword search. The contracts were not
  read in full, and nothing was compared with the CUAD labels.

The failures are logged by cause in [notes/errors.md](notes/errors.md). Earlier experiments with
free-text answers are in [notes/block2.md](notes/block2.md).

## Known limits

- **A verified quote is not a correct answer.** Verification proves the quote is in the contract.
  It does not prove the quote supports the value.
- **Missed fields are not caught.** A field wrongly reported as not found has no quote to check.
  This was the one clear error in the run.
- **Results vary between runs.** The same contract, prompt and model gave "3 months" once and
  "not found" twice for the notice field.
- **Redacted terms have no state of their own.** A governing-law clause whose law is blacked out
  is reported as not found.
- **The format of `parties` is not fixed.** Names come back separated by semicolons, commas or "and".
- **Quotes across pages:** a quote that continues on the next page is found only if no header,
  footer or page number sits between the two parts. Quotes over three or more pages are not found.
- **The page number is the PDF page,** not the number printed on the page.
- **Scanned PDFs are not supported.** There is no OCR, so a page without a text layer is empty.
- **Only English contracts from US filings were tried.**
- **Free tier:** Google may use content sent on the free tier to improve its products. Do not send
  confidential contracts.

## Planned

Four more fields, a 50-contract test set scored automatically against the CUAD labels, a comparison
of two models on accuracy and cost, and a React UI that shows the PDF with the quotes highlighted.

## Data and licence

The test contracts come from the Contract Understanding Atticus Dataset (CUAD) v1 by
The Atticus Project, Inc., licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and available at
<https://www.atticusprojectai.org/cuad>. The contracts themselves are public filings from SEC EDGAR.
No contract PDFs are included in this repository.
