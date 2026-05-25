from argparse import ArgumentParser
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlmodel import Session

from app.db.session import engine
from app.importing.processed_parquet import import_processed_parquet_sample


def parse_args():
    parser = ArgumentParser(description="Import a processed Parquet sample into the baseline schema.")
    parser.add_argument("--path", default="datasets/processed/nids_processed.parquet")
    parser.add_argument("--limit", type=int, default=10_000)
    parser.add_argument("--mode", choices=("head", "stratified"), default="head")
    parser.add_argument("--chunk-size", type=int, default=1_000)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    with Session(engine) as session:
        with session.begin():
            result = import_processed_parquet_sample(
                session,
                Path(args.path),
                limit=args.limit,
                mode=args.mode,
                chunk_size=args.chunk_size,
            )
        print(
            "import_completed "
            f"batch_id={result.batch_id} "
            f"status={result.status} "
            f"total_rows={result.total_rows} "
            f"imported_rows={result.imported_rows} "
            f"failed_rows={result.failed_rows} "
            f"skipped_rows={result.skipped_rows} "
            f"total_seconds={result.total_seconds:.3f} "
            f"read_sample_seconds={result.read_sample_seconds:.3f} "
            f"insert_seconds={result.insert_seconds:.3f}"
        )


if __name__ == "__main__":
    main()
