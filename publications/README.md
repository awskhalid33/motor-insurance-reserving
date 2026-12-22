# US motor insurance reserving

Independent student study using public Schedule P data. Not affiliated with, commissioned by or reviewed by Hastings Mutual. The reserving committee is hypothetical.

[Committee paper](committee.pdf) · [Technical review](technical.pdf) · [Decision record](technical.pdf#page=10)

## Reading the estimates

After observing subsequent payments, I selected $27.17m as the Hastings Mutual benchmark for remaining payments through development age ten on accident years 1989–97. The posted amount covers a different measurement basis. This review does not recommend a release.

The original test compared paid Chain Ladder and Bornhuetter-Ferguson at Hastings. The retrospective panel favours a trial of reported development. Its 25.64% reduction in total absolute error covers all nine immature years across 63 insurers. The 25.32% advantage of paid CL over original BF refers only to the two youngest years. The denominators and comparisons differ.

The committee paper in this directory supersedes the earlier monitoring-only paper in runs/monitor. The original analysis remains unchanged. See the [protocol](../PROTOCOL.md), [source definitions](../DATA.md) and [comparison methods](../comparison/README.md).

## Reproduction

After rebuilding the baseline, diagnostics, panel, monitoring, audit and comparison, run from the repository root.

    python3 publications/build.py

This checks the original audit, the comparison calculations and the diagnostics manifest. It regenerates the HTML in memory using numerical tables, a monitoring exhibit and study-specific commentary. It refuses to replace differing HTML files. The narrative is written for this dataset and requires review if inputs or conclusions change.

The PDF copies were rendered from the HTML with WeasyPrint. Their stored hashes verify file integrity. Regenerating the same PDF bytes across renderers and fonts is outside this check. HTML copies are self-contained and can be opened offline.

[Committee HTML](committee.html) · [Technical HTML](technical.html) · [Publication checksums](checksums.json)
