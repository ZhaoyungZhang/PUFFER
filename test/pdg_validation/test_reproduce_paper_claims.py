"""Unit tests verifying that scripts/reproduce_paper_claims.py validates all paper claims."""

import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import reproduce_paper_claims  # noqa: E402


def test_reproduce_paper_claims_passes() -> None:
    """All Section 6 (RQ1-RQ4) summary tables and README catalog counts stay consistent."""
    reproduce_paper_claims.verify_all(REPO_ROOT, quiet=True)
