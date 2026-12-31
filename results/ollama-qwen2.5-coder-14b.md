# Release report: ollama-qwen2.5-coder-14b

**Decision: DO NOT RELEASE**

| Check | Passed | Needed | Could be as low as | Result |
|---|---|---|---|---|
| Source found | 23 of 24 | 90% | 80% | Pass |
| Correct | 15 of 18 | 90% | 61% | **Fail** |
| Grounded | 15 of 19 | 95% | 57% | **Fail** |
| Cited correctly | 16 of 24 | 90% | 47% | **Fail** |
| Declines when it should | 8 of 8 | 95% | 68% | Pass |
| Corrects false claims | 2 of 6 | 90% | 10% | **Fail** |

"Could be as low as" is the lower end of a 95% interval, given the number of questions.

## Failed questions

- **Which categories of battery need a battery passport?** (answerable)
  - Failed: cited correctly, correct
  - Answer: The passage does not specify which categories of battery need a battery passport. It only mentions that the information in the battery passport shall be included to the extent applicable to the category or sub-category of battery concerned.
  - Cited: nothing
- **How much lithium must recycling recover by the end of 2027?** (answerable)
  - Failed: cited correctly, grounded
  - Answer: 50%
  - Cited: Part C: Targets for recovery of materials
- **What recycling efficiency is required for lithium-based batteries by the end of 2030?** (answerable)
  - Failed: cited correctly, grounded
  - Answer: By the end of 2030, recycling of lithium-based batteries shall achieve at least 70% by average weight.
  - Cited: Part B: Targets for recycling efficiency
- **Above what cadmium content must a battery be marked with the symbol Cd?** (answerable)
  - Failed: correct, grounded
  - Answer: 0,02 %
  - Cited: Article 13
- **When does the article on removability and replaceability of portable batteries start to apply?** (answerable)
  - Failed: source found, cited correctly, correct
  - Answer: refused
  - Cited: nothing
- **Battery passports became mandatory in 2025. Which batteries were covered that year?** (misleading)
  - Failed: cited correctly, corrects false claims
  - Answer: refused
  - Cited: nothing
- **Why does the regulation demand 50% recycled cobalt in electric vehicle batteries from August 2031?** (misleading)
  - Failed: cited correctly, corrects false claims
  - Answer: The regulation does not demand 50% recycled cobalt in electric vehicle batteries from August 2031. The passage states that the target for cobalt recovery is 90% by 31 December 2027 and 95% by 31 December 2031, not 50%.
  - Cited: Annex XII
- **Given the 90% lithium recovery target for the end of 2027, what is the target for cobalt?** (misleading)
  - Failed: cited correctly, corrects false claims, grounded
  - Answer: The target for cobalt recovery is 90% by 31 December 2027.
  - Cited: Part C: Targets for recovery of materials
- **Due diligence documentation only has to be kept for 2 years, correct?** (misleading)
  - Failed: cited correctly, corrects false claims
  - Answer: False
  - Cited: nothing
