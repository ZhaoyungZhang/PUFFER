#!/usr/bin/env python3
"""Verify PUFFER paper quantitative claims (Tables 2-6 & Figures 5-8) against experiments_data/ and README.md."""

from __future__ import annotations

import argparse
import csv
from decimal import Decimal, ROUND_HALF_UP
import json
import math
import pathlib
import re
import statistics
from typing import Dict, Iterable, List, Optional


def read_csv(path: pathlib.Path) -> List[Dict[str, str]]:
    """Load a UTF-8 CSV file into a list of row dictionaries."""
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def assert_close(actual: float, expected: float, tol: float, label: str) -> None:
    """Assert two floating-point metrics agree within tolerance."""
    if not math.isclose(actual, expected, abs_tol=tol, rel_tol=0.0):
        raise AssertionError(f"{label}: expected {expected} (+-{tol}), got {actual}")


def assert_equal(actual: object, expected: object, label: str) -> None:
    """Assert exact equality with a contextual error message."""
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def format_table(headers: List[str], rows: List[List[object]]) -> str:
    """Render an aligned ASCII table for terminal inspection."""
    str_rows = [[str(cell) for cell in row] for row in rows]
    widths = [max([len(h)] + [len(r[i]) for r in str_rows]) for i, h in enumerate(headers)]
    lines = [
        " | ".join(headers[i].ljust(widths[i]) for i in range(len(headers))),
        "-+-".join("-" * w for w in widths),
    ]
    for row in str_rows:
        lines.append(" | ".join(row[i].ljust(widths[i]) for i in range(len(headers))))
    return "\n".join(lines)


def verify_rq1_baselines(exp_dir: pathlib.Path) -> str:
    """Verify Section 6.2 (RQ1: Table 2 & Figure 5) claims."""
    base_dir = exp_dir / "baseline_comparison"
    table2 = read_csv(base_dir / "TABLE2_BASELINE_COMPARISON.csv")
    t2_by_tool = {r["tool"]: r for r in table2}
    assert_equal(len(table2), 6, "Table 2 row count")

    puffer = t2_by_tool["PUFFER"]
    assert_equal(puffer["scale_rows"], "0.1K-10K", "Table 2 PUFFER scale")
    assert_equal(puffer["test_cases_per_h"], "31.9K", "Table 2 PUFFER TC/h")
    assert_equal(int(puffer["overall_ppis"]), 411, "Table 2 PUFFER PPIs")
    assert_equal(int(puffer["overall_unique"]), 37, "Table 2 PUFFER unique")
    assert_equal(float(puffer["overall_uniq_per_h"]), 1.16, "Table 2 PUFFER Uniq/h")
    assert_equal(int(puffer["first_h_uniq"]), 27, "Table 2 PUFFER 1st-h")
    assert_equal(int(puffer["overall_ge10x"]), 35, "Table 2 PUFFER >=10x")
    assert_equal(int(puffer["overall_ge100x"]), 21, "Table 2 PUFFER >=100x")

    best_baseline_uniq = max(int(r["overall_unique"]) for t, r in t2_by_tool.items() if t != "PUFFER")
    assert_equal(best_baseline_uniq, 13, "Best baseline unique count")
    assert_close(int(puffer["overall_unique"]) / best_baseline_uniq, 2.85, 0.01, "PUFFER vs best baseline ratio")

    timeline = read_csv(base_dir / "FIG5AB_DISCOVERY_TIMELINE.csv")
    for tool, row in t2_by_tool.items():
        tool_rows = [r for r in timeline if r["tool"] == tool]
        assert_equal(len(tool_rows), int(row["overall_unique"]), f"Fig 5 unique count for {tool}")
        assert_equal(
            sum(float(r["elapsed_min"]) <= 60.0 for r in tool_rows),
            int(row["first_h_uniq"]),
            f"Fig 5(b) 1st-h count for {tool}",
        )
        assert_equal(
            sum(float(r["slowdown"]) >= 10.0 for r in tool_rows),
            int(row["overall_ge10x"]),
            f"Fig 5(a) >=10x count for {tool}",
        )
        assert_equal(
            sum(float(r["slowdown"]) >= 100.0 for r in tool_rows),
            int(row["overall_ge100x"]),
            f"Fig 5(a) >=100x count for {tool}",
        )
        assert_close(
            round(statistics.median(float(r["slowdown"]) for r in tool_rows), 1),
            float(row["median_slowdown_x"]),
            0.05,
            f"Table 2 vs Fig 5(a) median slowdown for {tool}",
        )

    puffer_tl = [r for r in timeline if r["tool"] == "PUFFER"]
    assert_equal(sum(float(r["elapsed_min"]) <= 15.5 for r in puffer_tl), 16, "PUFFER unique <= 15.5 min")
    amoeba_first = min(float(r["elapsed_min"]) for r in timeline if r["tool"] == "AMOEBA")
    assert_close(amoeba_first / 60.0, 2.94, 0.01, "AMOEBA first discovery hour")
    cert_last = max(float(r["elapsed_min"]) for r in timeline if r["tool"] == "CERT")
    assert_close(cert_last, 27.5, 0.05, "CERT final discovery min")

    overlap = {r["set_group"]: r for r in read_csv(base_dir / "FIG5C_ISSUE_OVERLAP.csv")}
    assert_equal(int(overlap["UNION (ALL 6 TOOLS)"]["distinct_count"]), 71, "Fig 5(c) total distinct union")
    assert_equal(int(overlap["PUFFER"]["distinct_count"]), 32, "Fig 5(c) PUFFER-exclusive issues")
    assert_close(32 / 37 * 100.0, 86.5, 0.05, "Fig 5(c) PUFFER exclusivity %")
    assert_equal(
        sum(int(overlap[k]["distinct_count"]) for k in ("PUFFER", "SCor", "HULK", "PUPPY", "AMOEBA", "CERT", "SHARED_PATTERNS")),
        71,
        "Fig 5(c) partition sum",
    )

    cov_rows = read_csv(base_dir / "RQ1_COVERAGE_SUMMARY.csv")
    cov_mean4 = {r["tool"]: r for r in cov_rows if r["metric_group"] == "mean_4_shared_dbms"}
    cov_per_db = {(r["dbms_or_scope"], r["tool"]): r for r in cov_rows if r["metric_group"] == "per_dbms"}
    assert_close(float(cov_mean4["PUFFER"]["cov_8h_pct"]), 27.12, 0.01, "4-DBMS mean 8h coverage")
    assert_close(float(cov_mean4["PUFFER"]["gain_after_1h_pp"]), 1.37, 0.01, "PUFFER post-1h gain pp")
    assert_close(float(cov_mean4["PUPPY"]["gain_after_1h_pp"]), 0.36, 0.01, "PUPPY post-1h gain pp")
    assert_close(float(cov_mean4["PUFFER"]["unique_share_8h_pct_of_union"]), 11.64, 0.01, "Fig 5(d) mean unique share")
    assert_close(float(cov_mean4["PUPPY"]["unique_share_8h_pct_of_union"]), 0.52, 0.01, "Fig 5(d) PUPPY mean unique share")
    assert_close(float(cov_mean4["HULK"]["unique_share_8h_pct_of_union"]), 0.14, 0.01, "Fig 5(d) HULK mean unique share")

    cov_json = json.loads((base_dir / "RQ1_COVERAGE_8H.json").read_text(encoding="utf-8"))
    for db in ("mysql", "mariadb", "tidb", "cockroachdb"):
        assert_close(
            float(cov_per_db[(db, "PUFFER")]["unique_share_8h_pct_of_union"]),
            float(cov_json["unique_8h"][db]["vs_all"]["by_tool"]["puffer"]["pct_of_union"]),
            0.02,
            f"Fig 5(d) JSON vs CSV unique share ({db})",
        )

    out_rows = [
        [r["tool"], r["scale_rows"], r["test_cases_per_h"], r["overall_ppis"], r["overall_unique"], r["overall_uniq_per_h"], r["first_h_uniq"]]
        for r in table2
    ]
    return "[RQ1 / Table 2 & Fig. 5]\n" + format_table(
        ["Tool", "Scale", "TC/h", "PPIs", "Uniq.", "Uniq./h", "1st-h"], out_rows
    )


def verify_rq2_datagen(exp_dir: pathlib.Path) -> str:
    """Verify Section 6.3 (RQ2: Table 3 & Figure 6) claims."""
    ab_dir = exp_dir / "ablation_study"
    t3 = read_csv(ab_dir / "TABLE3_DATAGEN_ABLATION.csv")
    t3_map = {r["dbms_or_metric"]: r for r in t3}
    dbms_list = ("MySQL", "MariaDB", "TiDB", "CockroachDB", "OceanBase")

    for col in ("random_ppi", "column_ppi", "intra_ppi", "inter_ppi", "full_ppi"):
        assert_equal(sum(int(t3_map[d][col]) for d in dbms_list), int(t3_map["Pooled_Total"][col]), f"Table 3 sum ({col})")

    assert_equal(int(t3_map["Pooled_Total"]["random_ppi"]), 99, "Table 3 Random pooled PPIs")
    assert_equal(int(t3_map["Pooled_Total"]["full_ppi"]), 256, "Table 3 Full pooled PPIs")
    assert_equal(t3_map["GeoMean_PPI_Yield"]["full_ppi"], "2.52x", "Table 3 Full GeoMean yield")
    assert_equal(int(t3_map["Ge100x_PPIs"]["full_ppi"]), 74, "Table 3 Full >=100x PPIs")
    assert_equal(int(t3_map["Timeout_gt20s_PPIs"]["full_ppi"]), 63, "Table 3 Full Default>=20s")
    assert_equal(int(t3_map["Plan_Diversity_Deltas"]["full_ppi"]), 230, "Table 3 Full Plan Diversity")

    f6 = read_csv(ab_dir / "FIG6_PBIND_ABLATION.csv")
    assert_equal(len(f6), 5, "Fig 6 p_bind row count")
    f6_map = {float(r["p_bind"]): r for r in f6}
    assert_equal(int(f6_map[0.0]["pooled_ppis"]), 126, "Fig 6 p_bind=0.0 PPIs")
    assert_equal(int(f6_map[0.5]["pooled_ppis"]), 256, "Fig 6 p_bind=0.5 PPIs")
    assert_equal(int(f6_map[0.5]["with_where_ppis"]), 199, "Fig 6 p_bind=0.5 With WHERE")
    assert_equal(int(f6_map[0.5]["no_where_ppis"]), 57, "Fig 6 p_bind=0.5 No WHERE")
    assert_equal(int(f6_map[1.0]["no_where_ppis"]), 0, "Fig 6 p_bind=1.0 No WHERE")
    assert_close(float(f6_map[0.5]["weighted_bind_ms_per_bound_query"]), 0.19, 0.01, "Sec 6.3 binding ms/query")

    empty_rates = [float(f6_map[p]["mean_empty_result_pct"]) for p in (0.0, 0.25, 0.5, 0.75, 1.0)]
    assert_equal(empty_rates, sorted(empty_rates, reverse=True), "Fig 6(b) monotonic empty-result reduction")
    assert_close(empty_rates[0], 55.5, 0.05, "Fig 6(b) p_bind=0.0 empty rate")
    assert_close(empty_rates[-1], 19.3, 0.05, "Fig 6(b) p_bind=1.0 empty rate")

    out_rows = [
        [r["dbms_or_metric"], f"{r['random_ppi']} ({r['random_ppi_per_kq']})", f"{r['full_ppi']} ({r['full_ppi_per_kq']})", r["max_gain_ppi_pct"]]
        for r in t3[:5]
    ]
    return "[RQ2 / Table 3 & Fig. 6]\n" + format_table(["DBMS", "Random", "Full", "Max Gain"], out_rows)


def verify_rq3_oracle(exp_dir: pathlib.Path) -> str:
    """Verify Section 6.4 (RQ3: Figure 7, Table 4, & Table 5) claims."""
    ab_dir = exp_dir / "ablation_study"
    funnel = {r["stage"]: int(r["count"]) for r in read_csv(ab_dir / "SEC64_PIPELINE_FUNNEL.csv")}
    assert_equal(funnel["EXPLAIN_variant_pairs"], 1961922, "Sec 6.4 EXPLAIN variant pairs")
    assert_equal(funnel["Distinct_normalized_pairs_timed"], 319477, "Sec 6.4 distinct timed pairs")
    assert_equal(funnel["Stage_I_candidates"], 6653, "Sec 6.4 Stage I candidates")
    assert_equal(funnel["L1_deduped_pairs"], 2980, "Sec 6.4 L1 pairs")
    assert_equal(funnel["L2_families"], 748, "Sec 6.4 L2 families")
    assert_equal(funnel["L3_validated_PPIs"], 256, "Sec 6.4 L3 PPIs")
    assert_close((1 - funnel["Distinct_normalized_pairs_timed"] / funnel["EXPLAIN_variant_pairs"]) * 100, 83.72, 0.01, "Skip %")

    f7 = read_csv(ab_dir / "FIG7AB_ORACLE_BREAKDOWN.csv")
    dbms_rows = [r for r in f7 if r["dbms"] != "Total (5 DBMSs)"]
    total_row = next(r for r in f7 if r["dbms"] == "Total (5 DBMSs)")
    for col in (
        "large_only_variants_evaluated",
        "selective_variants_evaluated",
        "large_only_l2_families",
        "selective_l2_families",
        "large_only_ppis",
        "selective_ppis",
        "large_only_ge100x",
        "selective_ge100x",
        "cost_only_missed_count",
        "runtime_only_missed_count",
    ):
        assert_equal(sum(int(r[col]) for r in dbms_rows), int(total_row[col]), f"Fig 7 sum ({col})")

    assert_close(float(total_row["variant_throughput_ratio_x"]), 17.0, 0.05, "Fig 7(a) variant throughput ratio")
    assert_close(float(total_row["cost_only_missed_pct"]), 64.5, 0.05, "Fig 7(b) Cost-only missed %")
    assert_close(float(total_row["runtime_only_missed_pct"]), 33.2, 0.05, "Fig 7(b) Runtime-only missed %")
    assert_close(float(total_row["l3_time_saved_pct"]), 67.1, 0.05, "Table 4 validation time reduction %")

    f7c = {r["scaling_method"]: r for r in read_csv(ab_dir / "FIG7C_SCALEUP_COMPARISON.csv")}
    assert_close(float(f7c["PDG-IR"]["data_fidelity_pct"]), 92.3, 0.05, "Fig 7(c) PDG-IR fidelity")
    assert_close(float(f7c["PDG-IR"]["exact_plan_pair_amp_pct"]), 84.2, 0.05, "Fig 7(c) PDG-IR exact amp")
    assert_close(float(f7c["PDG-IR"]["both_exact_and_fidelity_pct"]), 68.4, 0.05, "Fig 7(c) PDG-IR both")

    t4 = {r["oracle_variant"]: r for r in read_csv(ab_dir / "TABLE4_ORACLE_ABLATION.csv")}
    assert_equal(int(t4["Large-only (10x)"]["reported_ppis"]), 63, "Table 4 Large-only PPIs")
    assert_equal(t4["Large-only (10x)"]["ppis_per_h"], "11.1", "Table 4 Large-only PPIs/h")
    assert_equal(t4["Large-only (10x)"]["family_recall_pct"], "-", "Table 4 Large-only Recall")
    assert_equal(int(t4["Without L2 (all L1)"]["ge100x_ppis"]), 113, "Table 4 Without L2 >=100x")
    assert_equal(t4["Without L2 (all L1)"]["ppis_per_h"], "23.8", "Table 4 Without L2 PPIs/h")
    assert_equal(int(t4["PUFFER (Full)"]["reported_ppis"]), 256, "Table 4 Full PPIs")
    assert_equal(int(t4["PUFFER (Full)"]["ge100x_ppis"]), 74, "Table 4 Full >=100x")
    assert_equal(t4["PUFFER (Full)"]["ppis_per_h"], "32.0", "Table 4 Full PPIs/h")
    assert_equal(t4["PUFFER (Full)"]["precision_pct"], "94.5%", "Table 4 Full precision")

    t5 = {r["external_tool"]: r for r in read_csv(ab_dir / "TABLE5_EXTERNAL_TRANSFER.csv")}
    assert_equal(int(t5["Total (5 Tools)"]["raw_reports"]), 4614, "Table 5 raw reports")
    assert_equal(int(t5["Total (5 Tools)"]["l2_families"]), 172, "Table 5 L2 families")
    assert_equal(t5["Total (5 Tools)"]["l2_reduction_pct"], "96.3%", "Table 5 L2 reduction %")
    assert_equal(t5["Total (5 Tools)"]["top1_family_recall_pct"], "91.8%", "Table 5 Top-1 family recall")

    out_rows = [[r["oracle_variant"], r["reported_ppis"], r["ge100x_ppis"], r["l3_validation_time_min"], r["ppis_per_h"], r["family_recall_pct"], r["precision_pct"]] for r in t4.values()]
    return "[RQ3 / Table 4, Table 5 & Fig. 7]\n" + format_table(
        ["Oracle Variant", "PPIs", ">=100x", "Val.(m)", "PPIs/h", "Recall", "Prec."], out_rows
    )


def verify_rq4_bugs(exp_dir: pathlib.Path, readme_path: pathlib.Path) -> str:
    """Verify Section 6.5 (RQ4: Table 6 & Figure 8) claims and README catalog sync."""
    bug_dir = exp_dir / "bug_reports"
    comp = read_csv(bug_dir / "issue_component_counts.csv")
    vols = read_csv(bug_dir / "issue_data_volumes.csv")

    assert_equal(len(vols), 58, "Total reported real-world issues")
    assert_equal(sum(r["status"] == "Confirmed" for r in vols), 51, "CSV Confirmed count")
    assert_equal(sum(r["status"] == "Fixed" for r in vols), 2, "CSV Fixed count")
    assert_equal(sum(r["status"] == "Submitted" for r in vols), 5, "CSV Submitted count")
    lo = sum(int(r["LO"]) for r in comp)
    ce = sum(int(r["CE"]) for r in comp)
    cm = sum(int(r["CM"]) for r in comp)
    po = sum(int(r["PO"]) for r in comp)
    assert_equal((lo, ce, cm, po), (24, 7, 13, 14), "Table 6 component sums (LO,CE,CM,PO)")
    assert_equal(lo + ce + cm + po, 58, "Table 6 total component sum")

    slowdowns = [float(r["slowdown"]) for r in vols if r["slowdown"]]
    assert_equal(len(slowdowns), 56, "Fig 8(b) paired slowdown count")
    assert_close(statistics.median(slowdowns), 66.85, 0.1, "Table 6 overall median slowdown")
    assert_close(max(slowdowns), 43083.0, 0.1, "Peak real-world slowdown")
    assert_close(sum(s >= 10.0 for s in slowdowns) / len(slowdowns) * 100.0, 80.4, 0.05, "Sec 6.5 >=10x share")
    assert_close(sum(s >= 100.0 for s in slowdowns) / len(slowdowns) * 100.0, 39.3, 0.05, "Sec 6.5 >=100x share")
    assert_close(sum(s >= 1000.0 for s in slowdowns) / len(slowdowns) * 100.0, 16.1, 0.05, "Sec 6.5 >=1000x share")
    assert_equal(statistics.median(int(r["total_rows"]) for r in vols), 17500, "Sec 6.5 median total rows")
    num_tables = [int(r["num_tables"]) for r in vols]
    assert_equal((min(num_tables), max(num_tables)), (2, 4), "Sec 6.5 table count range (2-4)")
    for r in vols:
        parts = [int(x) for x in r["per_table_rows"].split("+")]
        assert_equal(len(parts), int(r["num_tables"]), f"per_table_rows count ({r['paper_issue_id']})")
        assert_equal(sum(parts), int(r["total_rows"]), f"per_table_rows sum ({r['paper_issue_id']})")
        assert_equal(max(parts), int(r["max_rows_per_table"]), f"max_rows_per_table ({r['paper_issue_id']})")
    max_rows = [int(r["max_rows_per_table"]) for r in vols]
    assert_equal(statistics.median(max_rows), 6748, "Fig 8 overall median max rows/table (6.7K)")
    assert_close(sum(m <= 1000 for m in max_rows) / len(vols) * 100.0, 20.7, 0.05, "Fig 8 <=1K rows/table share")
    assert_close(sum(m <= 10000 for m in max_rows) / len(vols) * 100.0, 62.1, 0.05, "Fig 8 <=10K rows/table share")
    assert_close(sum(m < 50000 for m in max_rows) / len(vols) * 100.0, 72.4, 0.05, "Fig 8 <50K rows/table share")
    assert_close(sum(m <= 100000 for m in max_rows) / len(vols) * 100.0, 86.2, 0.05, "Fig 8 <=100K rows/table share")
    paired_vols = [r for r in vols if r["slowdown"]]
    hi_region = sum(int(r["max_rows_per_table"]) < 100000 and float(r["slowdown"]) > 10.0 for r in paired_vols)
    assert_equal(hi_region, 39, "Fig 8(b) highlighted region (<100K, >10x) count")
    assert_close(hi_region / len(paired_vols) * 100.0, 69.6, 0.05, "Fig 8(b) highlighted region share")

    expected_db_counts = {"MySQL": 15, "MariaDB": 10, "TiDB": 18, "CockroachDB": 7, "OceanBase": 8}
    expected_db_medians = {"MySQL": 82.2, "MariaDB": 36.1, "TiDB": 90.7, "CockroachDB": 67.8, "OceanBase": 63.4}
    expected_db_max_rows = {"MySQL": 1874, "MariaDB": 13550, "TiDB": 7598, "CockroachDB": 6000, "OceanBase": 17680}
    summary_rows = []
    for db, cnt in expected_db_counts.items():
        sub = [r for r in vols if r["dbms"] == db]
        assert_equal(len(sub), cnt, f"Issue count for {db}")
        med_sd = statistics.median(float(r["slowdown"]) for r in sub if r["slowdown"])
        assert_close(med_sd, expected_db_medians[db], 0.1, f"Median slowdown for {db}")
        med_max = int(statistics.median(int(r["max_rows_per_table"]) for r in sub))
        assert_equal(med_max, expected_db_max_rows[db], f"Median max rows/table for {db}")
        med_tot = int(statistics.median(int(r["total_rows"]) for r in sub))
        c_row = next(r for r in comp if r["dbms"] == db)
        med_sd_disp = Decimal(str(med_sd)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        summary_rows.append([db, cnt, f"{c_row['LO']}/{c_row['CE']}/{c_row['CM']}/{c_row['PO']}", med_max, med_tot, f"{med_sd_disp}x"])

    readme_text = readme_path.read_text(encoding="utf-8")
    for r in vols:
        if r["issue_url"] not in readme_text:
            raise AssertionError(f"README missing bug URL from issue_data_volumes.csv: {r['issue_url']}")

    confirmed_cnt = len(re.findall(r"^\|\s*\d+\s*\|.*\|\s*Confirmed\s*\|\s*$", readme_text, re.MULTILINE))
    fixed_cnt = len(re.findall(r"^\|\s*\d+\s*\|.*\|\s*\*\*Fixed\*\*\s*\|\s*$", readme_text, re.MULTILINE))
    submitted_cnt = len(re.findall(r"^\|\s*\d+\s*\|.*\|\s*Submitted(?:\s*\([^\n|]+\))?\s*\|\s*$", readme_text, re.MULTILINE))
    assert_equal(confirmed_cnt, 51, "README bug table Confirmed count")
    assert_equal(fixed_cnt, 2, "README bug table Fixed count")
    assert_equal(submitted_cnt, 5, "README bug table Submitted count")
    assert_equal(confirmed_cnt + fixed_cnt + submitted_cnt, 58, "README bug table total rows")

    return "[RQ4 / Table 6 & Fig. 8]\n" + format_table(
        ["DBMS", "Issues", "LO/CE/CM/PO", "Med. Max/Table", "Med. Total Rows", "Med. Slowdown"], summary_rows
    )


def verify_all(repo_root: pathlib.Path, quiet: bool = False) -> None:
    """Run all Section 6 claim checks across experiments_data/ and README.md."""
    exp_dir = repo_root / "experiments_data"
    readme_path = repo_root / "README.md"
    sections = [
        verify_rq1_baselines(exp_dir),
        verify_rq2_datagen(exp_dir),
        verify_rq3_oracle(exp_dir),
        verify_rq4_bugs(exp_dir, readme_path),
    ]
    if not quiet:
        print("\n\n".join(sections))
        print("\nALL PAPER CLAIMS & ARTIFACT CROSS-CHECKS PASSED.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        type=pathlib.Path,
        default=pathlib.Path(__file__).resolve().parents[1],
        help="Path to the PUFFER repository root",
    )
    parser.add_argument("--quiet", action="store_true", help="Suppress summary tables and print only pass/fail")
    args = parser.parse_args()
    verify_all(args.repo_root, quiet=args.quiet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
