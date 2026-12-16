"""Run the locked BM25 Top-100 pipeline or the paired SG-STR experiment."""

import sys

from src.pipeline import run


if __name__ == "__main__":
    if sys.argv[1:2] == ["--sgstr-ablation"]:
        from src.rq_sgstr_pipeline import main

        main(sys.argv[2:])
    else:
        run()

