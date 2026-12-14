# Roadmap

Ordered by how much each step should improve real-world detection.

1. **Scan whole packages.** Accept a PyPI name, wheel or sdist and run the
   dataflow rules across all its files, the unit the evaluation measured.
   Pasted snippets lose cross-file flows.
2. **Hold-out test for v5.** The evasion rules were built on the Datadog
   misses and tuned on the PyPI week; run the live collector to get a real
   held-out number (`backend/eval_pypi/corpus_scan.py` reruns both corpora).
3. **Keep the numbers live.** Run the live PyPI collector weekly and re-report
   precision with confidence intervals, so the README never drifts from reality.
4. **Retrain or retire the AST classifier.** Only worth keeping if it is
   retrained per package on real PyPI benign code plus Datadog malware and
   beats the rules on held-out data. Until then it stays advisory.
5. **npm.** `backend/eval_pypi/npm_scan.py` already ports the dataflow rules;
   wire it into the scanner once it has its own measured week.
