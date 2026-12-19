# Eligibility audits

From the top-level supplement use python quota/check.py, python quota/replay.py and python quota/policy.py. The first checks a fixed seed of tiny cases against binary enumeration and a different mathematical formulation via scipy.optimize.milp. The second compares the three training arms on seven archives and tests known-count sensitivity on the 140 two-direction validation comparisons. The third simulates trusted object queries using the two-arm ETH-80 fits.

## Using the exact solver

Use signed integer arrays throughout. x[g,m] is correct weight, n[g] positive total weight, status is -1 for unknown, 0 for reported ineligible, 1 for reported eligible, 2 for trusted ineligible and 3 for trusted eligible. strata are zero-based indices into limits, with lower and upper bounds inclusive. Count groups, not weight. Reports consume a unit of error budget if contradicted. No error model protects against faulty trusted answers. Never derive trusted limits from an unverified detector.

    import numpy as np
    from quota.solver import assess
    x = np.array([[2,0],[0,2],[2,1],[1,2]], dtype=np.int64)
    n = np.array([2,2,2,2])
    s = np.array([3,2,-1,-1])
    g = np.array([0,0,1,1])
    a = assess(x,n,s,g,[(1,1),(1,1)],b=0,p=1,q=100)
    assert a is not None and a['fixed'] and a['winners'].tolist()==[0]

A None result means no nonempty eligible assignment is consistent. Do not certify a model. Otherwise margin gives the worst lead in counts over each rival, winners is the intersection of all feasible winner sets and fixed indicates that the entire set is identical on every completion. The acceptable array lists all models with worst eligible-validation regret at most p/q, including equality. Return any one if the stated tolerance is acceptable. Empty means the evidence is insufficient. This is a validation guarantee under assumptions, with no bound on future performance. The solver explicitly rejects unsafe integer ranges.

## Interpreting the saved records

- neutral.csv contains matched control-arm comparisons. Fold and panel IDs in machine-readable outputs start at 0.
- audit.csv records every cost cap and policy. none ignores counts, loose allows two groups of slack per class, total fixes only the overall count, exact fixes every per-class count. fixed, one and near refer to exact tie-set recovery, a single guaranteed winner and a one-percentage-point tolerance. Reports are truthful in the simulation, with protection against at most b possible errors.
- policy.csv includes query order, realised validation shortfall and guaranteed worst shortfall in correct counts (denominator 672). Order indexes the sorted object IDs of these 64 validation objects within the direction. Costs are simulated. Fits, cost repetitions and audit orders must not be pooled as independent datasets.
- ../risk/risk.csv concerns a different guarantee. The proposed winner is fixed first. The draw order must remain random, shared answers must be exact, and failure to verify means a census. The reference is an offline simulation with a log-scale numerical guard. Use certified arithmetic for binding decisions near the threshold.
