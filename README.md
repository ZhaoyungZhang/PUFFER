<div align="center">
  <img src="assets/puffer-social-horizontal.svg" alt="PUFFER — Small Data, Big Slowdowns" width="720" />
  <p>
    <a href="https://github.com/ZhaoyungZhang/PUFFER/actions/workflows/ci.yml"><img src="https://github.com/ZhaoyungZhang/PUFFER/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI" /></a>
    <a href="https://github.com/ZhaoyungZhang/PUFFER/releases"><img src="https://img.shields.io/github/v/release/ZhaoyungZhang/PUFFER?label=Release&color=2ea44f&include_prereleases" alt="Release" /></a>
    <a href="LICENSE.md"><img src="https://img.shields.io/badge/License-MIT-346ca9" alt="License: MIT" /></a>
    <a href="https://github.com/sqlancer/sqlancer"><img src="https://img.shields.io/badge/Built_on-SQLancer-203e65" alt="Built on SQLancer" /></a>
    <a href="#1-system-requirements"><img src="https://img.shields.io/badge/Java-11%20%7C%2017%2B-ED8B00?logo=openjdk&logoColor=white" alt="Java 11 | 17+" /></a>
    <a href="#1-system-requirements"><img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white" alt="Python 3.9+" /></a>
    <a href="#4-building-the-wetune-static-rewrite-worker-toolswetune-static-worker"><img src="https://img.shields.io/badge/WeTune_Rules-650_Verified-123b72" alt="WeTune 650 Rules" /></a>
  </p>
  <p>
    <a href="#summary-table"><img src="https://img.shields.io/badge/Target_DBMSs-MySQL%20%7C%20MariaDB%20%7C%20TiDB%20%7C%20CockroachDB%20%7C%20OceanBase-346ca9" alt="Target DBMSs" /></a>
    <a href="#detected-performance-issues-58-bug-catalog"><img src="https://img.shields.io/badge/Issues_Reported-58-123b72" alt="58 Issues Reported" /></a>
    <a href="#detected-performance-issues-58-bug-catalog"><img src="https://img.shields.io/badge/Confirmed_%2F_Fixed-53_(91.4%25)-2ea44f" alt="53 Confirmed or Fixed" /></a>
    <a href="#detected-performance-issues-58-bug-catalog"><img src="https://img.shields.io/badge/Max_Slowdown-43%2C083%C3%97-d9534f" alt="Max Slowdown 43,083x" /></a>
  </p>
  <p>
    <a href="#overview">Overview</a> •
    <a href="#key-contributions--architecture">Architecture</a> •
    <a href="#prerequisites--setup">Setup</a> •
    <a href="#running-puffer">Running PUFFER</a> •
    <a href="#experimental-data-directory-experiments_data">Experiments Data</a> •
    <a href="#detected-performance-issues-58-bug-catalog">Bug Catalog</a>
  </p>
</div>

---

## Overview

**PUFFER** is an automated black-box testing framework built on [SQLancer](https://github.com/sqlancer/sqlancer) for **cost-effective detection of optimizer-induced performance issues** in relational and distributed DBMSs (*Small Data, Big Slowdowns*). It pairs **data-aware test-case generation** with a **two-stage cost–runtime oracle** bridged by a **Parameterized Database Generation Intermediate Representation (PDG-IR)** (`pdg_ir.yaml`).

| Highlight | Result |
| :--- | :--- |
| **Target Systems** | MySQL 9.7.1, MariaDB 12.3.2, TiDB v8.5.0, CockroachDB v26.2.2, OceanBase v4.5.0.0 |
| **Real-World Issues** | **58** reported · **53** confirmed/fixed (**91.4%** confirmation rate: 51 confirmed, 2 fixed; 5 OceanBase submitted/pending, incl. 1 with community fix PR) |
| **Impact & Compactness** | Median **66.9×** slowdown (peak **43,083×**) · Median **6.7K** rows/largest table (**62.1%** ≤ 10K rows/table; median **17,500** total rows across 2–4 tables) |
| **Instant Stage II Dry-Run** | Bundled synthetic quickstart fixtures in [`examples/stage2_quickstart/`](examples/stage2_quickstart/) run L1/L2/L3 out of the box |
| **Artifact & Case Studies** | [`ARTIFACT_EVALUATION.md`](ARTIFACT_EVALUATION.md), [`examples/paper_case_studies/`](examples/paper_case_studies/), & [`docker/`](docker/) quickstart |

---

## Key Contributions & Architecture

### 1. Data-Aware Test-Case Generation (Section 4)

- **Multi-Granularity Database Generation**: Co-designs schemas, indexes, and distributions on compact instances (100–1,000 rows/table at exploration scale $s = 1$) across single-column distributions (`UNIFORM`, `GAUSSIAN`, `ZIPF`, `LOW_NDV`, `MONOTONIC`, `NULL_HEAVY`, `POINT_SPIKE`), intra-table dependencies (`FUNC_MAP`, `RANK_COUPLE`, `COND_PATTERN`), and inter-table relationships (`PARENT_CHILD`, `MANY_TO_MANY`, `PARTIAL_REF`, `SKEWED_FANOUT`, `DISJOINT_RANGE`).
- **PDG-IR & Scaling Policies**: Separates generation semantics (`pdg_ir.yaml`) from materialized rows $D_s = \mathrm{Instantiate}(\mathcal{G}, s)$ to enable deterministic scale-up (`SCALE_FREQ`, `SCALE_DOMAIN`, `SCALE_DEP`, `SCALE_OVERLAP`) from $s = 1$ to $s = 10$.
- **Zero-Query Profiling & Predicate Binding**: Extracts an $O(|D|)$ in-memory profile $\Phi_D$ and binds literal constants via a 2-pass bounded search over cardinality estimates ($p_{\mathrm{bind}} = 0.5$, $N = 64$ base queries/DB).
- **One-Step Equivalent Variants**: Produces up to $M = 16$ equivalent queries per base query via **DBMS-native optimizer hints** (join order, join method, access path) or **one-step WeTune static equivalence rewrites** from **650 SMT-verified rules**.

### 2. Two-Stage Performance Oracle (Section 5)

- **Stage I — Cost–Runtime Screening**: Runs `EXPLAIN` to prune identical normalized plans early; otherwise executes $(Q, Q')$ on compact data (5 s timeout) and maps cost/runtime ratios $(\rho_C, \rho_T)$ onto a $3 \times 3$ grid (`(1.1, 1.3)` bands). Admits **Runtime-Gap** cells (**A, D, G**) when $\rho_T \ge 3$ (without an absolute-time floor) and **Cost-Rescued** cells (**A, B, C**) when $\rho_C \ge 10$; discards **E, F, H, I**.
- **Stage II — L1/L2 Consolidation & L3 Scale-Up**:
  - **L1**: Collapses exact relation-scoped normalized plan-pair differences per Stage I cell.
  - **L2**: Clusters schema-agnostic plan deltas $\Delta(P_{\mathrm{d}}, P')$ via complete-linkage weighted Jaccard ($\tau_{\mathrm{sim}} = 0.70$) and selects top-ranked representatives.
  - **L3**: Runs interleaved `1×` replay (1 warm-up + 5 rounds), then selectively rebuilds $D_{10}$ via PDG-IR ($T_{\max} = 20\;\mathrm{s}$, $\tau_{\mathrm{val}} = 3$, $\gamma = 2$, $\delta_{\min} = 5\;\mathrm{ms}$) to emit validated PPIs (`Amplified`, `Activated`, `Sustained`).

---

## Repository Structure

```text
PUFFER/
├── assets/                                  # Project emblem and README visual assets
├── ARTIFACT_EVALUATION.md                   # Paper Claims-to-Artifacts mapping & offline verification guide
├── CITATION.cff                             # Citation metadata for GitHub's "Cite this repository"
├── docker/                                  # Single-command Docker Compose quickstart (Stage I + Stage II)
├── pom.xml                                  # Maven build configuration (Java 11 core)
├── README.md                                # Project documentation, setup guide, and 58-bug catalog
├── LICENSE.md                               # MIT License
├── configs/                                 # Per-DBMS ablation YAML configs, Stage II connection TOML, & static checks
│   └── puffer-case-investigator-v1.toml     # Stage II / investigator DBMS connection profiles
├── src/sqlancer/                            # Core Java source tree (built upon SQLancer)
│   ├── common/perfhint/                     # [PUFFER Core] Cost-runtime 3x3 classifier, multi-granularity planner,
│   │   │                                    #   data-aware predicate binder, hint/rewrite scheduler, WeTune bridge
│   │   └── pdg/                             # [PUFFER Core] PDG-IR specification, planner, materializer, YAML codec
│   ├── mysql/                               # [PUFFER Target] MySQL PERFORMANCE_HINT oracle & data generator
│   ├── mariadb/                             # [PUFFER Target] MariaDB PERFORMANCE_HINT oracle & data generator
│   ├── tidb/                                # [PUFFER Target] TiDB PERFORMANCE_HINT oracle & data generator
│   ├── cockroachdb/                         # [PUFFER Target] CockroachDB PERFORMANCE_HINT oracle & data generator
│   └── oceanbase/                           # [PUFFER Target] OceanBase PERFORMANCE_HINT oracle & data generator
├── puffer_case_investigator/                # Core Python DBMS adapters, plan parsers & replay utilities for Stage II
├── test/                                    # Java & Python unit tests (PDG-IR, WeTune protocol, Stage II validator)
│   ├── sqlancer/                            # JUnit tests for PDG-IR, predicate binding, and cost-runtime classification
│   ├── pdg_validation/                      # Python unit tests for Stage II L1/L2/L3 & ablation runner
│   └── puffer_case_investigator/            # Python unit tests for Stage II DB adapters, case parser & runtime utils
├── tools/
│   └── wetune-static-worker/                # [PUFFER Rewrite Worker] Java 17 Gradle worker for 650 WeTune static rules
├── third_party/
│   └── wetune/                              # Prebuilt WeTune core JARs (lib/) & static rule bank (rules.txt)
├── scripts/                                 # Campaign runners, ablation drivers, Stage II validator, & paper verification
│   ├── pdg_validation/                      # [PUFFER Stage II] 01_deduplicate.py (L1), 02_cluster.py (L2),
│   │                                        #   03_scale_validate.py (L3), and PDG-IR scale-up engine (_pdg.py)
│   ├── reproduce_paper_claims.py            # Offline verification script checking paper Tables 2–6 & Figures 5–8
│   ├── run_ablation_experiment.py           # End-to-end online + offline (L1/L2/L3) ablation experiment driver
│   ├── perfhint_properties.sh               # Shared properties loader & WeTune worker preflight checker
│   ├── run-perfhint-threshold-campaign.sh   # Master threshold campaign orchestrator
│   └── run_*_sqlancer.sh                    # Per-DBMS campaign wrapper scripts
├── examples/
│   ├── paper_case_studies/                  # 4 self-contained real-world SQL + EXPLAIN case studies (incl. 43,083x & Fixed)
│   └── stage2_quickstart/                   # Self-contained Stage I witness cases for instant Stage II L1/L2/L3 dry-run
└── experiments_data/                        # Final paper datasets (Tables 2–6 & Figures 5–8)
    ├── baseline_comparison/                 # [RQ1: Sec. 6.2] Table 2 & Figure 5 (8-hour comparison vs. 5 SOTA baselines)
    ├── ablation_study/                      # [RQ2 & RQ3: Sec. 6.3–6.4] Tables 3–5 & Figures 6–7 (generation & oracle ablations)
    └── bug_reports/                         # [RQ4: Sec. 6.5] Table 6 & Figure 8 (58 real-world bug catalog & volumes)
```

---

## Prerequisites & Setup

### 1. System Requirements
- **Java 11+** (for building and running the main PUFFER / SQLancer JAR via Maven)
- **Java 17+** (required when enabling the `wetune-static` query rewrite worker)
- **Apache Maven 3.6+**
- **Python 3.11+** (or **Python 3.9+** with `pip install -r scripts/pdg_validation/requirements.txt`, for Stage II offline L1/L2/L3 scripts in `scripts/pdg_validation/`)
- Target DBMS instances: **MySQL 9.7.1**, **MariaDB 12.3.2**, **TiDB v8.5.0**, **CockroachDB v26.2.2**, or **OceanBase v4.5.0.0**
- **Optional (Containerized Quickstart)**: **Docker Engine + Docker Compose v2** if running **Option C** below (bundles JDK 17, Maven/Gradle build, Python Stage II dependencies, and `mysql:9.7.1` with zero host setup)

### 2. Download Prebuilt Release Bundle (Optional, Zero-Build)

If you prefer to skip local Maven and Gradle builds, download the latest `puffer-<tag>-prebuilt.tar.gz` archive from [**GitHub Releases**](https://github.com/ZhaoyungZhang/PUFFER/releases/latest) (also accessible from the repository's **Releases** sidebar) and extract it into the repository root:

```bash
# Example for release v1.0.0 (run inside the PUFFER repository root):
curl -fLO https://github.com/ZhaoyungZhang/PUFFER/releases/download/v1.0.0/puffer-v1.0.0-prebuilt.tar.gz
tar -xzf puffer-v1.0.0-prebuilt.tar.gz
rm puffer-v1.0.0-prebuilt.tar.gz
```

This extracts `target/sqlancer-2.0.0.jar`, `target/lib/`, and the prebuilt `tools/wetune-static-worker/` distribution directly into the expected paths so you can jump straight to [Running PUFFER](#running-puffer). *(Note: `target/sqlancer-2.0.0.jar` loads runtime dependencies from the sibling `target/lib/` directory—keep them together if moving the JAR.)*

### 3. Building the Core PUFFER Engine from Source

From the repository root, compile and package the core JAR and dependencies using Maven:

```bash
mvn clean package -DskipTests
```

This produces `target/sqlancer-2.0.0.jar` and copies runtime dependencies into `target/lib/`.

### 4. Building the WeTune Static Rewrite Worker (`tools/wetune-static-worker`)

Prebuilt WeTune core JARs (`~3.4 MB`) and the 650-rule bank are vendored in [`third_party/wetune/`](third_party/wetune/) for offline builds ([provenance & licenses](third_party/wetune/README.md)). Build and verify the worker (**Java 17+**):

```bash
cd tools/wetune-static-worker
./gradlew --no-daemon installDist

# Smoke test the worker (should output a JSONL "status":"ready" message and exit 0)
./build/install/wetune-static-worker/bin/wetune-static-worker < /dev/null
cd ../..
```

---

## Running PUFFER

### Option A: Using Campaign & Pipeline Scripts (Recommended)

The wrapper scripts under [`scripts/`](scripts/) and YAML configs under [`configs/`](configs/) automatically manage DBMS connection settings, WeTune static-worker preflight checks, and Stage I candidate snapshots (with `DATA_ABLATION_PROFILE=full` enabled by default and QPG disabled):

```bash
# Quick single-seed Stage I smoke test against a running MySQL 9.7.1 instance:
./scripts/run_mysql_9_7_1_sqlancer.sh smoke

# Standard Stage I campaigns (add PERF_QUERY_REWRITE_PROVIDER=wetune-static to enable WeTune rewrites):
PERF_QUERY_REWRITE_PROVIDER=wetune-static ./scripts/run_mysql_9_7_1_sqlancer.sh campaign
PERF_QUERY_REWRITE_PROVIDER=wetune-static ./scripts/run_mariadb_12_3_2_sqlancer.sh campaign
PERF_QUERY_REWRITE_PROVIDER=wetune-static ./scripts/run_tidb_8_5_0_sqlancer.sh campaign
PERF_QUERY_REWRITE_PROVIDER=wetune-static ./scripts/run_cockroachdb_26_2_sqlancer.sh campaign
PERF_QUERY_REWRITE_PROVIDER=wetune-static ./scripts/run_oceanbase_4_5_sqlancer.sh campaign

# End-to-end Stage I + Stage II (L1/L2/L3) evaluation driver (full + wetune-static + PDG-IR scale-up):
python3 scripts/run_ablation_experiment.py --config configs/mysql-data-ablation.yaml
```

### Option B: Direct Java CLI Invocation

Invoke `target/sqlancer-2.0.0.jar` directly using the paper's default Stage I parameters ($100\text{–}1{,}000$ rows/table at $s = 1$, $N = 64$, $p_{\mathrm{bind}} = 0.5$, $\tau_C = 1.1$, $\tau_T = 1.3$, $\theta_T = 3.0$, $\theta_C = 10.0$, 5 s timeout):

```bash
java -jar target/sqlancer-2.0.0.jar \
  --host 127.0.0.1 --port 3306 --username root --password "" \
  --num-threads 4 --num-queries 64 --timeout-seconds 3600 \
  mysql \
  --oracle PERFORMANCE_HINT \
  --perf-data-generator-mode model-v1 \
  --perf-data-ablation-profile full \
  --perf-min-rows-per-table 100 \
  --perf-max-rows-per-table 1000 \
  --perf-initial-scale 1 \
  --perf-query-generator-mode mixed \
  --perf-predicate-binding-probability 0.5 \
  --perf-query-rewrite-provider wetune-static \
  --perf-wetune-static-worker "$(pwd)/tools/wetune-static-worker/build/install/wetune-static-worker/bin/wetune-static-worker" \
  --perf-counterfactual-hint-probability 0.5 \
  --perf-timeout-seconds 5 \
  --perf-taxonomy-cost-ratio-lower-bound 0.9 \
  --perf-taxonomy-cost-ratio-upper-bound 1.1 \
  --perf-taxonomy-runtime-ratio-lower-bound 0.9 \
  --perf-taxonomy-runtime-ratio-upper-bound 1.3 \
  --perf-report-harmful-runtime-ratio 3.0 \
  --perf-report-cost-anomaly-ratio 10.0
```

### Option C: Containerized Quickstart via Docker Compose (No Local Setup Required)

If you do not want to install Java, Maven, Python, or a local DBMS on your host, [`docker/docker-compose.quickstart.yml`](docker/docker-compose.quickstart.yml) orchestrates a `mysql:9.7.1` database container together with a lightweight multi-stage PUFFER runtime container (`eclipse-temurin:17-jre-jammy`, ~807 MB):

```bash
cd docker
docker compose -f docker-compose.quickstart.yml up --build --abort-on-container-exit
```

**What it runs & writes automatically:**
1. Waits for `mysql:9.7.1` healthcheck readiness, verifies `wetune-static-worker` preflight, and runs a 25 s Stage I `campaign` (`DATA_ABLATION_PROFILE=full`, `PERF_QUERY_REWRITE_PROVIDER=wetune-static`, `QPG_ENABLE=0`).
2. Feeds Stage I candidates (or falls back to [`examples/stage2_quickstart/cases`](examples/stage2_quickstart/cases) if the short window yields none) into Stage II **L1 → L2 → L3** live `1x/10x` validation against the containerized MySQL instance.
3. Saves readable host outputs under `evaluation/docker_quickstart/stage1/` and `evaluation/docker_quickstart/stage2/` (e.g., `l3/summary.json`).

**Common configuration overrides** (see [`docker/README.md`](docker/README.md) for more):
- Change campaign duration, workers, or MySQL image:
  ```bash
  DURATION_SECONDS=60 MAX_CAMPAIGN_DURATION_SECONDS=60 WORKERS=4 \
    PUFFER_MYSQL_IMAGE=mysql:9.7.1 \
    docker compose -f docker-compose.quickstart.yml up --build --abort-on-container-exit
  ```
- Behind an HTTP/HTTPS proxy during `docker compose build`: [`docker/Dockerfile`](docker/Dockerfile) automatically honors standard `http_proxy` / `https_proxy` build args for Maven & Gradle without baking proxy settings into the final image (e.g., `docker compose -f docker-compose.quickstart.yml build --build-arg https_proxy=http://127.0.0.1:7890`).
- Clean up containers and the MySQL data volume afterward:
  ```bash
  cd docker && docker compose -f docker-compose.quickstart.yml down -v
  ```

### Stage II: Running Offline L1 Deduplication, L2 Clustering, and L3 PDG-IR Scale-Up Validation

After Stage I outputs candidate cases (each containing `setup.sql`, `pdg_ir.yaml`, `original_query.sql`, `counterfactual_query.sql`, `default_explain.json`/`.txt`, `counterfactual_explain.json`/`.txt`, and `metrics.json`), run the Stage II consolidation and validation pipeline in [`scripts/pdg_validation/`](scripts/pdg_validation/).

You can test the Stage II pipeline immediately without a running DBMS using the bundled synthetic quickstart fixtures in [`examples/stage2_quickstart/cases`](examples/stage2_quickstart/cases) (pass `--dry-run` on Step 3 when no live MySQL instance is attached, or omit `--dry-run` with `PUFFER_MYSQL_PASSWORD` set to execute live 1x/10x validation):

```bash
STAGE1_CASES_DIR="examples/stage2_quickstart/cases"
STAGE2_OUT_DIR="/tmp/puffer_stage2_demo"
rm -rf "$STAGE2_OUT_DIR"

# Step 1 (L1): Relation-scoped directed plan-pair deduplication
python3 scripts/pdg_validation/01_deduplicate.py \
  --input-root "$STAGE1_CASES_DIR" \
  --dbms mysql \
  --output-dir "$STAGE2_OUT_DIR/l1"

# Step 2 (L2): Schema-agnostic plan-delta clustering and representative selection (tau_sim = 0.70)
python3 scripts/pdg_validation/02_cluster.py \
  --input-ir "$STAGE2_OUT_DIR/l1/case_deltas.jsonl" \
  --dbms mysql \
  --output-dir "$STAGE2_OUT_DIR/l2" \
  --threshold 0.70

# Step 3 (L3): Interleaved repeated execution (1x) and PDG-IR scale-up validation (s = 10)
# (Add --dry-run to verify inputs and emit manifest without connecting to a live DBMS)
python3 scripts/pdg_validation/03_scale_validate.py \
  --representatives "$STAGE2_OUT_DIR/l2/family_representatives.tsv" \
  --dbms mysql \
  --output-dir "$STAGE2_OUT_DIR/l3" \
  --config configs/puffer-case-investigator-v1.toml \
  --profile mysql-local \
  --scale 10 \
  --warmups 1 \
  --rounds 5 \
  --query-timeout-s 20 \
  --min-speedup 3.0 \
  --amplification-gap-multiplier 2.0 \
  --scaled-min-gap-ms 5.0 \
  --dry-run
```

---

## Experimental Data Directory (`experiments_data/`)

All final paper tables and plotting datasets corresponding to Section 6 (RQ1–RQ4) are organized under [`experiments_data/`](experiments_data/) and verified automatically by [`scripts/reproduce_paper_claims.py`](scripts/reproduce_paper_claims.py):

1. **[`experiments_data/baseline_comparison/`](experiments_data/baseline_comparison/) (Section 6.2, RQ1 — Table 2 & Figure 5)**:
   Contains the 8-hour end-to-end comparison summary (`TABLE2_BASELINE_COMPARISON.csv`), slowdown-severity and cumulative-discovery timeline (`FIG5AB_DISCOVERY_TIMELINE.csv`), 71-issue cross-tool overlap breakdown (`FIG5C_ISSUE_OVERLAP.csv`), and optimizer/execution code-coverage trajectories (`RQ1_COVERAGE_SUMMARY.csv`, `RQ1_COVERAGE_8H.json`, [`rq1_opt_exec_coverage_8h.png`](experiments_data/baseline_comparison/rq1_opt_exec_coverage_8h.png)) comparing PUFFER against AMOEBA, CERT, PUPPY, HULK, and SCor across MySQL, MariaDB, TiDB, and CockroachDB.
2. **[`experiments_data/ablation_study/`](experiments_data/ablation_study/) (Sections 6.3–6.4, RQ2 & RQ3 — Tables 3–5 & Figures 6–7)**:
   Contains the final datasets for multi-granularity database generation (`TABLE3_DATAGEN_ABLATION.csv`), predicate-binding probability sensitivity $p_{\mathrm{bind}} \in \{0.0, 0.25, 0.5, 0.75, 1.0\}$ (`FIG6_PBIND_ABLATION.csv`), Stage I–II filtering funnel (`SEC64_PIPELINE_FUNNEL.csv`), compact exploration vs. direct `10×` testing and single-signal oracle miss rates (`FIG7AB_ORACLE_BREAKDOWN.csv`), characteristics-preserving `10×` PDG-IR scale-up comparison (`FIG7C_SCALEUP_COMPARISON.csv`), Stage II oracle strategy ablation (`TABLE4_ORACLE_ABLATION.csv`), and Stage II transfer across external baselines (`TABLE5_EXTERNAL_TRANSFER.csv`).
3. **[`experiments_data/bug_reports/`](experiments_data/bug_reports/) (Section 6.5, RQ4 — Table 6 & Figure 8)**:
   Contains the summary tables (`issue_data_volumes.csv`, `issue_component_counts.csv`) and direct links to all **58 public official issue tracker reports** (53 confirmed or fixed, 91.4%) across MySQL, MariaDB, TiDB, CockroachDB, and OceanBase.

---

## Detected Performance Issues (58-Bug Catalog)

PUFFER uncovered **58 optimizer-induced performance issues** across five production DBMSs, of which **53 have been confirmed or fixed (91.4%)** (**51 confirmed, 2 fixed**; plus 5 submitted/pending in OceanBase, 1 with an open community fix PR) by official developers.

### Summary Table

| DBMS | Tested Version | Reported | Confirmed / Fixed | Confirmed | Fixed | Submitted | LO | CE | CM | PO | Median Total Size (Rows) | Median Slowdown |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **MySQL** | 9.7.1 | 15 | 15 | 15 | 0 | 0 | 3 | 3 | 2 | 7 | 3,164 | **82.2×** |
| **MariaDB** | 12.3.2 | 10 | 10 | 10 | 0 | 0 | 3 | 1 | 5 | 1 | 21,450 | **36.1×** |
| **TiDB** | v8.5.0 | 18 | 18 | 16 | 2 | 0 | 8 | 1 | 5 | 4 | 14,570 | **90.7×** |
| **CockroachDB** | v26.2.2 | 7 | 7 | 7 | 0 | 0 | 5 | 1 | 0 | 1 | 18,000 | **67.8×** |
| **OceanBase** | v4.5.0.0 | 8 | 3 | 3 | 0 | 5 | 5 | 1 | 1 | 1 | 20,000 | **63.4×** |
| **Total / Overall** | — | **58** | **53 (91.4%)** | **51** | **2** | **5** | **24** | **7** | **13** | **14** | **17,500** | **66.9×** |

*(Optimizer Components: **LO** = Logical Optimization, **CE** = Cardinality Estimation, **CM** = Cost Modeling, **PO** = Physical Optimization. Median slowdowns are computed over the 56 issues with measured paired execution times, excluding the two pure cardinality/statistics issues MySQL `#120902` and TiDB `#69931`.)*

---

### 1. MySQL (15 Reported, 15 Confirmed)

| # | Bug ID & Link | Title | Variant | Instance Size (Rows) | Slowdown | Status |
| :-: | :--- | :--- | :---: | :---: | :---: | :---: |
| 1 | [MySQL #120772](https://bugs.mysql.com/bug.php?id=120772) | UPDATE HISTOGRAM causes optimizer to use stale cardinalities and miss faster join order | Hint | 338 | **65.9×** | Confirmed |
| 2 | [MySQL #120773](https://bugs.mysql.com/bug.php?id=120773) | Hash join misses DISTINCT ORDER BY LIMIT early termination | Hint | 157 | **537.5×** | Confirmed |
| 3 | [MySQL #120793](https://bugs.mysql.com/bug.php?id=120793) | Default heuristic pruning misses join-connected prefix in 3-table query, causing ~40x slower plan | Hint | 7,648 | **2,907.0×** | Confirmed |
| 4 | [MySQL #120797](https://bugs.mysql.com/bug.php?id=120797) | Poor plan for DISTINCT Cartesian product: hash join materializes full product while NO_BNL is about 50x faster | Hint | 321 | **50.4×** | Confirmed |
| 5 | [MySQL #120809](https://bugs.mysql.com/bug.php?id=120809) | Optimizer misses DISTINCT early-out and chooses 40M-row hash join Cartesian product | Hint | 22,000 | **141.9×** | Confirmed |
| 6 | [MySQL #120830](https://bugs.mysql.com/bug.php?id=120830) | Optimizer chooses 2800x slower join order despite lower-cost JOIN_PREFIX plan | Hint | 7,648 | **2,879.8×** | Confirmed |
| 7 | [MySQL #120850](https://bugs.mysql.com/bug.php?id=120850) | Optimizer misses impossible INNER JOIN condition with IS NULL and normal equality | Hint | 104,000 | **5.8×** | Confirmed |
| 8 | [MySQL #120861](https://bugs.mysql.com/bug.php?id=120861) | SELECT DISTINCT inner join expands duplicate-insensitive fanout instead of using semijoin/existence semantics | Rewrite | 410 | **14.3×** | Confirmed |
| 9 | [MySQL #120868](https://bugs.mysql.com/bug.php?id=120868) | Optimizer misses ORDER BY LIMIT optimization when ordering key is equivalent through join equality | Rewrite | 120,000 | **20.9×** | Confirmed |
| 10 | [MySQL #120869](https://bugs.mysql.com/bug.php?id=120869) | Optimizer chooses 26x slower join order due to fanout misestimation despite histograms | Hint | 1,320,015 | **26.3×** | Confirmed |
| 11 | [MySQL #120870](https://bugs.mysql.com/bug.php?id=120870) | Hypergraph misses BETWEEN equality, causing 100x slowdown | Rewrite | 18,000 | **98.5×** | Confirmed |
| 12 | [MySQL #120902](https://bugs.mysql.com/bug.php?id=120902) | Hash join AccessPath double-applies probe-side condition filtering | Hint | 234 | *Plan/Cost* | Confirmed |
| 13 | [MySQL #121266](https://bugs.mysql.com/bug.php?id=121266) | Optimizer misses cheaper join order when range predicate is only available through join equality | Rewrite | 3,164 | **124.6×** | Confirmed |
| 14 | [MySQL #121271](https://bugs.mysql.com/bug.php?id=121271) | Equivalent range rewrite exposes ORDER BY cost inversion and slower access path | Rewrite | 3,064 | **2.85×** | Confirmed |
| 15 | [MySQL #121401](https://bugs.mysql.com/bug.php?id=121401) | Join-order enumeration and final AccessPath disagree on equality-derived filter cost, causing ~230x slowdown | Hint | 3,000 | **230.0×** | Confirmed |

---

### 2. MariaDB (10 Reported, 10 Confirmed)

| # | Issue ID & Link | Title | Variant | Instance Size (Rows) | Slowdown | Status |
| :-: | :--- | :--- | :---: | :---: | :---: | :---: |
| 1 | [MDEV-40238](https://jira.mariadb.org/browse/MDEV-40238) | SELECT DISTINCT inner join is not optimized as semijoin, causing duplicate-insensitive fanout expansion | Rewrite | 7,640 | **15.0×** | Confirmed |
| 2 | [MDEV-40241](https://jira.mariadb.org/browse/MDEV-40241) | Optimizer misses impossible INNER JOIN condition with IS NULL and normal equality | Hint | 104,000 | **4.3×** | Confirmed |
| 3 | [MDEV-40261](https://jira.mariadb.org/browse/MDEV-40261) | Cost model chooses much slower lower-cost join order over faster higher-cost plans when optimizer_prune_level=0 | Hint | 17,000 | **2,193.0×** | Confirmed |
| 4 | [MDEV-40262](https://jira.mariadb.org/browse/MDEV-40262) | Cost model chooses slower join order for GROUP BY/ORDER BY LIMIT query with highly selective predicate on joined table | Hint | 400,000 | **2.5×** | Confirmed |
| 5 | [MDEV-40263](https://jira.mariadb.org/browse/MDEV-40263) | Default join_cache_level=2 misses ORDER BY LIMIT early-stop plan; range-checked plan does 8800 full scans | Hint | 25,900 | **8,007.1×** | Confirmed |
| 6 | [MDEV-40264](https://jira.mariadb.org/browse/MDEV-40264) | ORDER BY LIMIT cost model misses faster join order when ordering key is equivalent through join equality | Hint | 120,000 | **40.0×** | Confirmed |
| 7 | [MDEV-40269](https://jira.mariadb.org/browse/MDEV-40269) | Optimizer chooses 30x slower join order due to equality-join fanout misestimation | Hint | 1,320,015 | **32.1×** | Confirmed |
| 8 | [MDEV-40273](https://jira.mariadb.org/browse/MDEV-40273) | Optimizer misses equality from x >= y AND x <= y join predicate | Rewrite | 3,000 | **3,642.6×** | Confirmed |
| 9 | [MDEV-40370](https://jira.mariadb.org/browse/MDEV-40370) | optimizer_join_limit_pref_ratio applies shortcut cost to BNL plan that still requires full join and filesort | Hint | 320 | **212.7×** | Confirmed |
| 10 | [MDEV-41159](https://jira.mariadb.org/browse/MDEV-41159) | ORDER BY join-order costing overcosts sort-before-join plan, causing ~8x slowdown | Rewrite | 5,341 | **8.1×** | Confirmed |

---

### 3. TiDB (18 Reported, 16 Confirmed, 2 Fixed)

| # | Issue ID & Link | Title | Variant | Instance Size (Rows) | Slowdown | Status |
| :-: | :--- | :--- | :---: | :---: | :---: | :---: |
| 1 | [TiDB #69556](https://github.com/pingcap/tidb/issues/69556) | planner: HashJoin plan is estimated 325x more costly but runs 3x faster than the chosen MergeJoin under LIMIT | Hint | 512 | **3.0×** | Confirmed |
| 2 | [TiDB #69564](https://github.com/pingcap/tidb/issues/69564) | planner: similar estimated cost but 3x runtime gap for HashJoin join orders under TopN | Hint | 3,430 | **3.4×** | Confirmed |
| 3 | [TiDB #69915](https://github.com/pingcap/tidb/issues/69915) | planner: unreferenced Cartesian inputs prevent DISTINCT ORDER BY LIMIT early termination | Rewrite | 100,020 | **485.7×** | Confirmed |
| 4 | [TiDB #69917](https://github.com/pingcap/tidb/issues/69917) | planner: plain DISTINCT materializes unreferenced Cartesian inputs instead of using existence checks | Rewrite | 321 | **90.7×** | Confirmed |
| 5 | [TiDB #69918](https://github.com/pingcap/tidb/issues/69918) | planner: DISTINCT materializes all predicate matches instead of using per-row semijoin/FirstMatch | Rewrite | 22,000 | **1.6×** | Confirmed |
| 6 | [TiDB #69922](https://github.com/pingcap/tidb/issues/69922) | planner: contradictory IS NULL and derived IS NOT NULL predicates are not folded to TableDual | Rewrite | 1,200,000 | **43,083.0×** | Confirmed |
| 7 | [TiDB #69931](https://github.com/pingcap/tidb/issues/69931) | statistics: ANALYZE shortly after committed bulk INSERT can publish incomplete statistics as healthy | Hint | 1,200,000 | *Stats Bug* | Confirmed |
| 8 | [TiDB #69932](https://github.com/pingcap/tidb/issues/69932) | planner: DISTINCT equality join expands duplicate matches instead of using an available Merge Semi Join | Rewrite | 6,906 | **12.9×** | Confirmed |
| 9 | [TiDB #69933](https://github.com/pingcap/tidb/issues/69933) | planner: NOT (x <> y) is not normalized to an equi-join key, causing a Cartesian join and about 247x slowdown | Rewrite | 18,000 | **301.7×** | **Fixed** |
| 10 | [TiDB #69935](https://github.com/pingcap/tidb/issues/69935) | planner: x BETWEEN y AND y and x >= y AND x <= y cause large performance regression due to missing equi-join extraction | Rewrite | 18,000 | **273.5×** | Confirmed |
| 11 | [TiDB #69950](https://github.com/pingcap/tidb/issues/69950) | planner: ORDER BY on an equivalent join key misses LIMIT early stop and causes a ~120x slowdown | Rewrite | 120,000 | **120.5×** | Confirmed |
| 12 | [TiDB #69963](https://github.com/pingcap/tidb/issues/69963) | planner: LIMIT cost model chooses a 42x slower HashJoin build side for a Cartesian join with a cross-table residual predicate | Hint | 6,741 | **41.9×** | Confirmed |
| 13 | [TiDB #69989](https://github.com/pingcap/tidb/issues/69989) | planner: A MergeJoin estimated 13.7x more expensive runs 20.8x faster for LEFT JOIN with LIMIT 1 | Hint | 8,998 | **20.8×** | Confirmed |
| 14 | [TiDB #71319](https://github.com/pingcap/tidb/issues/71319) | planner: ORDER BY misses pre-join sort with order-preserving IndexJoins, causing ~7.2x slowdown | Rewrite | 5,341 | **7.2×** | Confirmed |
| 15 | [TiDB #73610](https://github.com/pingcap/tidb/issues/73610) | planner: optimizer drops lower-cost ordered join plan under ORDER BY LIMIT | Hint | 6,300 | **95.4×** | Confirmed |
| 16 | [TiDB #73755](https://github.com/pingcap/tidb/issues/73755) | planner: greedy join reorder expands 25.7M rows before a selective join; DP is 225x faster on three small tables | Hint | 26,893 | **314.7×** | **Fixed** |
| 17 | [TiDB #73756](https://github.com/pingcap/tidb/issues/73756) | planner: TopN(1) has zero comparison CPU cost, favoring a 2.6M-row HashJoin over a faster MIN early-stop plan | Hint | 11,140 | **28.1×** | Confirmed |
| 18 | [TiDB #73785](https://github.com/pingcap/tidb/issues/73785) | planner: impossible NULLIF(0, expr) filter is not folded to TableDual, executing a 12.5M-pair join | Rewrite | 20,000 | **1,294.1×** | Confirmed |

---

### 4. CockroachDB (7 Reported, 7 Confirmed)

| # | Issue ID & Link | Title | Variant | Instance Size (Rows) | Slowdown | Status |
| :-: | :--- | :--- | :---: | :---: | :---: | :---: |
| 1 | [CRDB-65623 / #172387](https://github.com/cockroachdb/cockroach/issues/172387) | sql/opt: optimizer misses early-stop plan for DISTINCT ORDER BY LIMIT over CROSS JOIN | Rewrite | 1,600 | **4,359.1×** | Confirmed |
| 2 | [CRDB-65625 / #172389](https://github.com/cockroachdb/cockroach/issues/172389) | sql/opt: optimizer materializes unused CROSS JOIN inputs under DISTINCT instead of using existence checks | Rewrite | 321 | **118.2×** | Confirmed |
| 3 | [CRDB-65632 / #172396](https://github.com/cockroachdb/cockroach/issues/172396) | sql/opt: Optimizer misses impossible condition for NULL-constrained equality join | Rewrite | 104,000 | **67.8×** | Confirmed |
| 4 | [CRDB-65633 / #172397](https://github.com/cockroachdb/cockroach/issues/172397) | opt/sql: DISTINCT inner join misses semi-join reduction when joined table contributes no output columns | Rewrite | 6,700 | **2,541.7×** | Confirmed |
| 5 | [CRDB-65646 / #172410](https://github.com/cockroachdb/cockroach/issues/172410) | sql/opt: Optimizer switches from sort-before-lookup early-stop to full join + top-k at LIMIT 80, causing ~25x slowdown | Hint | 120,000 | **32.5×** | Confirmed |
| 6 | [CRDB-65647 / #172411](https://github.com/cockroachdb/cockroach/issues/172411) | optimizer: equality-equivalent BETWEEN and >=/<= join predicates produce cross joins and ~31x slowdown | Rewrite | 18,000 | **31.5×** | Confirmed |
| 7 | [CRDB-65648 / #172412](https://github.com/cockroachdb/cockroach/issues/172412) | sql/opt: join cardinality overestimation for nearly disjoint skewed keys causes a ~26x slower full-scan hash-join plan | Rewrite | 1,320,015 | **25.7×** | Confirmed |

---

### 5. OceanBase (8 Reported, 3 Confirmed, 5 Submitted)

| # | Issue ID & Link | Title | Variant | Instance Size (Rows) | Slowdown | Status |
| :-: | :--- | :--- | :---: | :---: | :---: | :---: |
| 1 | [OceanBase #2423](https://github.com/oceanbase/oceanbase/issues/2423) | [Performance Bug] DISTINCT prevents LIMIT pushdown to an unreferenced Cartesian input, causing a 381x slowdown | Rewrite | 1,000,100 | **381.2×** | Confirmed |
| 2 | [OceanBase #2424](https://github.com/oceanbase/oceanbase/issues/2424) | [Bug] Performance Bug: DISTINCT join misses correlated EXISTS early-out, causing a 202x slowdown | Rewrite | 22,000 | **202.2×** | Confirmed |
| 3 | [OceanBase #2425](https://github.com/oceanbase/oceanbase/issues/2425) | [Bug] Performance Bug: DISTINCT inner join expands duplicate matches before deduplication, causing a 72x slowdown | Rewrite | 15,567 | **72.0×** | Submitted |
| 4 | [OceanBase #2436](https://github.com/oceanbase/oceanbase/issues/2436) | [Performance Bug] Join cardinality overestimation makes a ~3.3x faster hybrid plan appear ~22x slower | Hint | 350,015 | **3.3×** | Submitted |
| 5 | [OceanBase #2437](https://github.com/oceanbase/oceanbase/issues/2437) | [Performance Bug] Paired `>=` and `<=` join predicates are not recognized as equality, causing a 54.8x slowdown | Rewrite | 18,000 | **54.8×** | Submitted |
| 6 | [OceanBase #2438](https://github.com/oceanbase/oceanbase/issues/2438) | [Performance Bug] `BETWEEN x AND x` join predicates are not recognized as equality, causing a 93.8x slowdown | Rewrite | 18,000 | **93.8×** | Submitted |
| 7 | [OceanBase #2501](https://github.com/oceanbase/oceanbase/issues/2501) | [Performance Bug]: Prefix-sort LIMIT costing uses average group size and underestimates a skewed leading group, choosing a ~17x slower NLJ | Hint | 12,500 | **16.7×** | Submitted ([Community Fix PR #2503](https://github.com/oceanbase/oceanbase/pull/2503)) |
| 8 | [OceanBase #2502](https://github.com/oceanbase/oceanbase/issues/2502) | [Performance Bug]: Normal NLJ candidates are skipped once a hash-join path exists, missing a much cheaper ordered DISTINCT/LIMIT plan | Hint | 60,000 | **6.7×** | Confirmed |

---

## Acknowledgments & License

PUFFER is developed on top of [SQLancer](https://github.com/sqlancer/sqlancer) and incorporates static equivalence rules adapted from [WeTune](https://github.com/WeTune/WeTune-code). This project is released under the [MIT License](LICENSE.md).
