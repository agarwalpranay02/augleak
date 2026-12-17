# Selection sensitivity

The CSV files provide the numerical results. Positive cost is lower test accuracy for the choice made with validation copies. Each panel contributes two paired directions. The 512 random orders per panel do not represent independent datasets.

For a fresh computation from the research directory, first generate the per-fit predictions in results/crossover, transfer/results, transfer/patch, large/runs and large/street using the corresponding training protocols. The public repository stores summaries for those older studies. The architecture comparison includes all of its logits. Use a working copy.

    python sensitivity/recheck.py . sensitivity
    python sensitivity/enumerate_flips.py . sensitivity
    python sensitivity/bounded.py . sensitivity
    python sensitivity/regret.py . sensitivity
    python sensitivity/radius.py . sensitivity finalstudy
    python sensitivity/plantdoc.py . sensitivity

The error budget applies to individual membership answers. Requiring every tied winner to remain identical is stricter than finding one model guaranteed to remain a winner. None of these guarantees predicts test accuracy.
