# Rebuild the transfer results

With Python 3.12, run python check_transfer.py summary to verify the aggregate calculations without extra libraries. To rebuild from the saved predictions in an extracted copy, install NumPy and SciPy and run the following in this directory.

    python analyze_transfer.py fashion digit svhn path flowers cifar euro --out rebuilt
    python check_transfer.py rebuilt
    python certificate.py
    python stress.py
    python transfer_tables.py summary tables

The last two experiments regenerate summary/certificate.csv and summary/stress.csv. Keep the original ZIP unchanged. Compare rebuilt/counts.csv against summary/counts.csv. The summary audit is a record of each run. The compact archive is sufficient for all saved checks and fresh experiments. To rerun CIFAR-10 and EuroSAT from images, use the full supplement and its src directory as documented in README.md.
