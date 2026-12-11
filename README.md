# Grounded Answer Checker

A local, conservative Python 3.11 project that extracts answer sentences and compares them with a reference document. It uses only Python's standard library at runtime. pytest is used for development tests.

## Clean install (Windows PowerShell)

```powershell
git clone <repository-url>
Set-Location <repository-directory>
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
python -m pytest -v
```

Replace the two placeholders with the repository URL and directory name. If PowerShell blocks virtual-environment activation, skip activation and run each project command through the environment's executable:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m pytest -v
```

## Use the public function

```python
from grounded_checker import check_answer

result = check_answer(reference_text, answer_text)
for item in result.results:
    print(item.verdict.value, item.claim, item.explanation)
    for evidence in item.evidence:
        print(evidence.relation.value, evidence.location, evidence.passage)
```

Each candidate claim has a `Verdict`, source evidence when a relevant passage is found, and a concise explanation. Missing evidence yields `UNCERTAIN` with an empty evidence tuple; no synthetic placeholder is presented as a source citation.

## Verification approach

Answers are split into sentences, semicolons, and selected comma/`and`/`but` boundaries when both sides look like complete subject/verb clauses. Reference sentences are divided into comparison propositions while the cited evidence remains the original sentence. The retriever ranks candidates by content-word overlap; overlap only finds evidence candidates and never establishes support by itself. Exception terms such as `except`, `excluding`, `unless`, and `other than` make the relevant match uncertain because this small checker does not resolve exception scope. A matching content-word set in a different order is also insufficient for support, which avoids some subject/object reversal errors.

Verification compares negation and values within each proposition. It recognizes numeric values, percentages (`50%` and `50 percent`), common time units, ISO dates, and explicit month-name dates. Different units are distinct values. Slash-form dates are treated as ambiguous and yield `UNCERTAIN`. All relevant evidence is collected before a verdict: supporting and contradicting evidence together yields `UNCERTAIN`; a single clear match can yield `SUPPORTED`, and a directly conflicting value or polarity can yield `NOT_SUPPORTED`.

## Examples

`examples/cases.py` defines self-written supported, unsupported, and mixed answer cases. The tests cover those examples plus missing evidence, paraphrase abstention, number and unit mismatch, equivalent percentage formats, ambiguous dates, negation scope, independent clauses, and conflicting reference passages.

## Limitations

- Clause splitting recognizes only a limited set of subjects and auxiliary verbs. It may leave multiple claims joined by other constructions unsplit; it intentionally avoids splitting ordinary coordinated phrases.
- Exception and exclusion language causes abstention; the checker does not determine which group an exception applies to.
- Content-token order is a conservative safeguard, not a grammatical role parser. It may abstain on valid paraphrases and cannot reliably verify all subject/object or preposition changes.
- Token overlap cannot understand paraphrases, coreference, semantic roles, or implied meaning. Written-out numbers and many date formats are not normalized.
- Negation detection is clause-level but still rule-based; double negation, exceptions, and complex scope can be misread.
- Unit normalization distinguishes supported unit words but does not convert quantities, handle every unit, or parse ranges and currencies.
- Numeric comparison is conservative when a clause contains unmatched or extra values. Dates are normalized only for ISO and common month-name forms; slash dates remain ambiguous.
- Evidence is cited at the original sentence level, even when clause-level text drove the comparison.
- `SUPPORTED` means a narrow textual/value match under these rules, not proof of semantic entailment or policy correctness. Human review is needed for consequential decisions.
