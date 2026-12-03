# PUFFER Artifact Evaluation Guide

This document provides a structured guide and **Claim-to-Artifact Mapping** for reproducing PUFFER's workflow, unit tests, Stage II consolidation pipeline, and experimental datasets reported in the paper.

---

## 1. Artifact Scope & Verification Paths

| Track | Time Required | DBMS Required? | Command / Path |
| :--- | :---: | :---: | :--- |
| **Offline Unit Tests & Stage II Dry-Run** | ~1 min | No | `mvn test` (PUFFER suite), `pytest test/pdg_validation test/puffer_case_investigator`, `examples/stage2_quickstart/` |
| **Docker Single-Command Quickstart** | ~2–3 min | Bundled in Compose | `cd docker && docker compose -f docker-compose.quickstart.yml up --build` |
| **Prebuilt Release Smoke Test (Live MySQL)** | ~2 min | Live MySQL | Download `v1.0.0` bundle from [Releases](https://github.com/ZhaoyungZhang/PUFFER/releases/latest) + `./scripts/run_mysql_9_7_1_sqlancer.sh smoke` |
| **Full Stage I + Stage II Pipeline** | Minutes–Hours | Target DBMS | `python3 scripts/run_ablation_experiment.py --config configs/mysql-data-ablation.yaml` |

---

## 2. Paper Claims-to-Artifacts Mapping

### Methodology & Implementation (Sections 4–5)

| Paper Component | Implementation Files | Verification / Tests |
| :--- | :--- | :--- |
| **Multi-Granularity Data Generator & PDG-IR (Sec. 4.1, Table 1, Fig. 4)** | [`src/sqlancer/common/perfhint/`](src/sqlancer/common/perfhint/), [`src/sqlancer/common/perfhint/pdg/`](src/sqlancer/common/perfhint/pdg/), per-DBMS `gen/datagen/` | `TestPerformanceHintDataAblation`, `TestPdgIr`, per-DBMS `Test*PerformanceDataGenerator*` |
| **PDG-IR Scale-Up Instantiation Engine (Sec. 4.1.2, 5.2.2)** | [`src/sqlancer/common/perfhint/pdg/`](src/sqlancer/common/perfhint/pdg/), [`scripts/pdg_validation/_pdg.py`](scripts/pdg_validation/_pdg.py) | `TestPdgIr`, `pytest test/pdg_validation` |
| **Data-Aware Predicate Binding & Profiler $\Phi_D$ (Sec. 4.2.1)** | [`src/sqlancer/common/perfhint/`](src/sqlancer/common/perfhint/), per-DBMS `oracle/*ExpandedQueryGenerator*` | `TestPerformanceQueryGeneration`, `Test*ExpandedQueryGenerator*` |
| **650-Rule WeTune Static Rewrite Bridge (Sec. 4.2.2)** | [`tools/wetune-static-worker/`](tools/wetune-static-worker/), [`third_party/wetune/`](third_party/wetune/) | `./gradlew --no-daemon test`, `Test*WeTuneStaticRewriteProvider*` |
| **Stage I $3 \times 3$ Cost–Runtime Classifier (Sec. 5.1, Fig. 3)** | [`src/sqlancer/common/perfhint/`](src/sqlancer/common/perfhint/) | `TestPerformanceNineCellClassifier`, `TestPerformanceNineCellReportPolicy` |
| **Stage II L1 / L2 / L3 Pipeline (Sec. 5.2)** | [`01_deduplicate.py`](scripts/pdg_validation/01_deduplicate.py), [`02_cluster.py`](scripts/pdg_validation/02_cluster.py), [`03_scale_validate.py`](scripts/pdg_validation/03_scale_validate.py), [`puffer_case_investigator/`](puffer_case_investigator/) | [`examples/stage2_quickstart/`](examples/stage2_quickstart/), `pytest test/pdg_validation test/puffer_case_investigator` |

### Experimental Results & Real-World Issues (Section 6)

| Paper Table / Figure | Artifact Data & Reproduction Entry | Key Metrics Archived |
| :--- | :--- | :--- |
| **Table 2 & Fig. 5 (RQ1, Sec. 6.2: Baselines)** | [`experiments_data/baseline_comparison/`](experiments_data/baseline_comparison/) (`TABLE2_BASELINE_COMPARISON.csv`, `FIG5AB_DISCOVERY_TIMELINE.csv`, `FIG5C_ISSUE_OVERLAP.csv`, `RQ1_COVERAGE_SUMMARY.csv`, `RQ1_COVERAGE_8H.json`) | 8 h comparison across PUFFER and 5 baselines (`AMOEBA`, `CERT`, `PUPPY`, `HULK`, `SCor`): `37` unique issues (`2.85×`), `94.4%` precision, `27.1%` coverage (`11.6%` exclusive) |
| **Table 3 & Fig. 6 (RQ2, Sec. 6.3: Data-Aware Gen.)** | [`experiments_data/ablation_study/`](experiments_data/ablation_study/) (`TABLE3_DATAGEN_ABLATION.csv`, `FIG6_PBIND_ABLATION.csv`); driver: [`scripts/run_ablation_experiment.py`](scripts/run_ablation_experiment.py) | `Random`, `Column`, `+Intra`, `+Inter`, `Full` (`2.52×` yield) & $p_{\mathrm{bind}} \in \{0.0, 0.25, 0.5, 0.75, 1.0\}$ sweeps (`55.5%` → `19.3%` empty-result rate) |
| **Fig. 7 & Tables 4–5 (RQ3, Sec. 6.4: Two-Stage Oracle)** | [`experiments_data/ablation_study/`](experiments_data/ablation_study/) (`FIG7AB_ORACLE_BREAKDOWN.csv`, `FIG7C_SCALEUP_COMPARISON.csv`, `SEC64_PIPELINE_FUNNEL.csv`, `TABLE4_ORACLE_ABLATION.csv`, `TABLE5_EXTERNAL_TRANSFER.csv`) | `Large-only (10×)`, `Without L2`, `Without L3`, `PUFFER (Full)` (`67.1%` val. time reduction, `94.5%` precision), `PDG-IR` `10×` scaling, & Stage II transfer (`96.3%` reduction, `91.8%` recall) |
| **Table 6 & Fig. 8 (RQ4, Sec. 6.5: 58 Real-World Issues)** | [`experiments_data/bug_reports/`](experiments_data/bug_reports/) ([`issue_data_volumes.csv`](experiments_data/bug_reports/issue_data_volumes.csv), [`issue_component_counts.csv`](experiments_data/bug_reports/issue_component_counts.csv)), [`examples/paper_case_studies/`](examples/paper_case_studies/) | `58` reported, `53` confirmed/fixed (`91.4%`: `51` confirmed, `2` fixed), `LO=24/CE=7/CM=13/PO=14`, median `66.9×` slowdown (`43,083×` peak), median `6.7K` max rows/table (`62.1%` ≤ 10K; `17,500` total) |

Verify all tables and figures programmatically against the paper claims via:

```bash
python3 scripts/reproduce_paper_claims.py
```

---

## 3. Minimal Offline Verification Checklist (No DBMS Needed)

```bash
# 1. Java unit tests (~5s)
mvn -B -Djacoco.skip=true test \
  -Dtest='sqlancer.common.perfhint.**,*Performance*,*WeTune*,*ExpandedQueryGenerator*,!TestCockroachDBPerformanceHint,!TestMySQLPerformanceHint' \
  -DfailIfNoTests=true

# 2. WeTune static worker tests & readiness check
(cd tools/wetune-static-worker && ./gradlew --no-daemon test installDist && \
 ./build/install/wetune-static-worker/bin/wetune-static-worker </dev/null)

# 3. Python Stage II & investigator tests (138 tests, ~1s)
pytest -q test/pdg_validation test/puffer_case_investigator

# 4. Stage II L1/L2/L3 dry-run (~1s; see examples/stage2_quickstart/README.md for details)
rm -rf /tmp/puffer_stage2_ae
python3 scripts/pdg_validation/01_deduplicate.py --input-root examples/stage2_quickstart/cases --dbms mysql --output-dir /tmp/puffer_stage2_ae/l1
python3 scripts/pdg_validation/02_cluster.py --input-ir /tmp/puffer_stage2_ae/l1/case_deltas.jsonl --dbms mysql --output-dir /tmp/puffer_stage2_ae/l2 --threshold 0.70
python3 scripts/pdg_validation/03_scale_validate.py --representatives /tmp/puffer_stage2_ae/l2/family_representatives.tsv --dbms mysql --output-dir /tmp/puffer_stage2_ae/l3 --config configs/puffer-case-investigator-v1.toml --profile mysql-local --scale 10 --dry-run
```
