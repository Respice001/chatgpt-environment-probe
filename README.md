# ChatGPT environment probe

[日本語](README.ja.md)

Can ChatGPT run R and Bioconductor? I wanted to use edgeR and limma for RNA-seq analysis, but R seemed to be available in some chats and not in others. I wrote a small Python script to check the execution environment and share the results so others can check their own setup.

## Results (20 December 2026)

| Item | Sol Instant | Sol Medium | Astra Lite |
|---|---|---|---|
| Debian | 13.3 | 13.7 | 13.7 |
| Python | 3.13.5 | 3.12.16 | 3.12.16 |
| Visible CPU count | 5 | 9 | 9 |
| Reported RAM (GiB) | 5.81 | 9.73 | 9.73 |
| R | Not found | 4.5.3 | 4.5.3 |
| edgeR / limma-voom | Not tested | Both ran | Both ran |
| DESeq2 | Not tested | Import failed | Import failed |
| statsmodels / PyTorch | Both imported | Neither imported | Neither imported |

These are observations from one Plus account, not guaranteed product features. Model labels were supplied by the user, not independently authenticated.

## How to check your environment

Attach [the script](scripts/environment_probe_v1.2.py) to a new chat and ask ChatGPT to execute it unchanged, without installing packages, and return the JSON file. For example:

```bash
python environment_probe_v1.2.py report.json --model "Sol Medium" --trial 1 --session-type new_chat
```

Use your actual selected model label. The script checks Linux system information, Python imports, R executables, R packages and DNS resolution. It searches accessible directories from `/`, excluding `/proc`, `/sys` and `/dev`, without following directory symlinks. It runs discovered Rscript executables; use it only in an environment you control and trust. Review the output before sharing it, as it contains local paths and system information.

## What happened

The first version tested here (v1.1) searched PATH and `/usr`, `/opt`, `/home`, `/mnt`. None of the eight recovered reports detected R. One Instant report was missing. Version 1.2 expanded the search and recorded traversal errors. One additional new-chat test per model found R in Medium and Lite, at the same path under a previously built workspace environment. Instant still did not find R. The origin and lifetime of that R installation are unknown.

R tests used 1,000 genes, two groups of five samples, negative-binomial counts (mean 100, size 10, seed 42), with no simulated treatment effect. edgeR quasi-likelihood and limma-voom each returned 1,000 rows. This tests execution, not statistical accuracy. WGCNA and tximport also loaded. DESeq2 did not load. DNS lookup failed for three tested domains in all three v1.2 runs.

## What this means

If R is not on PATH, it may still be available. Check the environment before choosing an analysis method. In these tests, Medium was sufficient for edgeR and limma; Instant had useful Python packages. The results do not establish that model choice itself causes the differences, that the R installation is standard, or that it will persist or be available to other users.

## Data and next steps

[Summary CSV](results/2026-12-20/summary.csv) and [redacted JSON reports](results/2026-12-20/raw/) are included. All 11 recorded script hashes match the corresponding supplied scripts. Workspace identifiers were consistently replaced with placeholders; the JSON files are redacted copies, not byte-identical originals. The original typo `Sol mediam` is retained inside the reports but normalized in filenames and the summary.

Next steps: repeat on different days and accounts, compare execution tools and same-chat model switching, and test numerical agreement with a local R installation. Independent reports are welcome; please remove private paths before sharing.
