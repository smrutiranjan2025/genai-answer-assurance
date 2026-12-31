# Decision memo: release the regulation assistant?

**Recommendation:** do not release. Neither version met the standard set before testing.

**Why.** The AI model answered 15 of 18 ordinary questions correctly; the standard is 90%. More
seriously, it stated a legal limit ten times too high (0.02% cadmium, not 0.002%) while citing the
correct article. A user would have had no reason to doubt it.

**What worked.** It declined all 8 questions the regulation does not answer, and the search step found
the right source for 23 of 24 questions. The weakness is mostly in the answers, not the search.

**What to fix, in order**

1. Check every number against the cited text before showing an answer. Hold it back if they differ.
2. Accept only citations that match a real article or annex. The model often named a section heading
   instead.
3. Test a stronger model, with specific instructions for questions that contain false claims.

**Before any approval.** Use a larger test set. With this few questions, a perfect score would still
not prove the 95% standard. Have a regulatory specialist review the questions and a sample of answers.

**Who decides.** The product owner sets the standards, a compliance lead approves them, and the gate
applies them the same way to every new version.
