"""Regenerate every synthetic dataset used by the reports.

Usage:  python tools/generate_data.py
The output is deterministic (fixed random seeds), so re-running gives the same files.
"""
import gen_companies
import gen_screening
import gen_sprints

if __name__ == "__main__":
    gen_sprints.main()
    gen_screening.main()
    gen_companies.main()
