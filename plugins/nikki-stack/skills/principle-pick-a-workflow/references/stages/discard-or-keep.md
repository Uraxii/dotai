# Discard or keep

**Agent:** you

**What it does:** Record the question and the answer in `decisions.md`. Then follow "Discard" or "Keep". Throwaway code never goes into a commit of product code.

## Discard

The `builder` removes the marked code that is next to the real code. The files in `prototype/` can stay in the run directory. The run ends.

## Keep

"Keep" does not move the code to the product.

1. Capture the prototype itself as a **primary source**: commit it to a throwaway branch, out of main, and leave a context pointer to that branch on the implementation issue. Capture the answer too (the verdict and the question it settled) in the issue or a commit. The main branch keeps only the validated decision.
2. If there is marked code next to the real code, the `builder` then removes it from the real code.
3. Show the plan of a new `add-feature` run by `pipeline`. When the user confirms it, start the run. Name the throwaway branch and the path of this run in its `request.md`. Its Ground and Design read `decisions.md` and `prototype/`. The test policy and the gates apply there.

**Leaves:** the result that [prototype](../prototype.md) names.
