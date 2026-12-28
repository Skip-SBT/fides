# Block 2: free-text extraction experiments

Model: gemini-helium. Contract: Healthcare Integrated Technologies (5 pages).

## 1. Variance (same prompt, three runs, default temperature)

- Same content each time?
    - content is the same
- Same wording each time?
    - wording differs slightly
```
Parties: Vayyar Imaging Ltd. (Supplier) and Inde Living Holdings, Inc. (Reseller)

Governing law: Laws of the State of New York

Notice period: At least 3 months written notice to terminate without cause following the Initial Term (Section 12.1). Additionally, for a material breach, the breaching party has 30 days to remedy the breach after receiving a written request before the Agreement may be terminated (Section 12.2). For a Force Majeure event exceeding 1 month, either party may terminate upon giving written notice (Section 14.3).
```
```
Parties: Vayyar Imaging Ltd. (Supplier) and Inde Living Holdings, Inc. (Reseller)

Governing law: Laws of the State of New York

Notice period: At least 3 months written notice to terminate without cause following the Initial Term (Section 12.1). In addition, Section 12.2 provides a 30-day cure period after written request to remedy a material breach before termination, and Section 14.3 allows either party to terminate on written notice if a Force Majeure persists for more than 1 month.
```
```
google.genai.errors.ServerError: 503 UNAVAILABLE. {'error': {'code': 503, 'message': 'This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.', 'status': 'UNAVAILABLE'}}
```
## 2. Temperature (0 vs 1.5)

- Accepted by the model, or an error?
    - Accepted at both 0 and 1.5.
- Difference observed:
    - Same content and structure; a few words changed in the last sentence.
    - One run per setting. The two default-temperature runs in section 1 differ by about as much,
      so this difference cannot be separated from normal run-to-run variation.
    - Not tested: whether two runs at 0 are identical to each other.

## 3. Missing field (asked for "liquidated damages amount")

- Without an instruction for missing fields:
    - No invented amount. Answer: "Not specified in the text."
    - Added an unrequested note pointing to a related clause (Section 4.2, shortfall payment)
      and said it is not designated as liquidated damages. Correct, but free prose that code
      cannot reliably tell apart from a found value.
    - Mentioned that quantity and price are redacted as "***" in the filing.
- With an instruction ("say NOT FOUND if the contract does not state it"):
    - Exactly `NOT FOUND` for the missing field.
    - Side effects on the other fields: labels turned lowercase, and the notice period shrank
      from three periods to one (cure period and force majeure notice dropped).
- One contract, one field, one run each. This does not show the model never guesses.

## Takeaways

- Content is stable across runs, wording is not. Compare values, never whole strings;
  this is the reason for structured output in Block 3.
- "Notice period" is ambiguous: the model returned up to three periods (termination without
  cause, cure period for breach, force majeure). The field needs a precise definition in the prompt.
- A missing field needs an explicit, fixed answer the code can check for.
- Prompt changes are not local: one sentence about missing fields changed the other answers too.
  Re-run all cases after every prompt change.
- A third state exists besides found and not found: present but redacted ("***").
- The API fails transiently (503 on the third variance run). A run over many contracts needs
  a retry with a pause.
- Do not credit a difference to a setting before measuring variation with nothing changed.

## Decision for Block 3

- The notice field follows CUAD's "Notice to Terminate Renewal": the notice period required to
  stop the contract from renewing. Answer format: number of days/months/years.
- Not included: cure periods for breach, force majeure notice, general termination for convenience.
- Reason: it maps to an existing CUAD label, so the 50-contract set can be scored automatically.
