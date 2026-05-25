from argparse import ArgumentParser
from pathlib import Path
import sys
from time import perf_counter


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.db.session import engine
from app.prediction.batch import run_prediction_batch


def parse_args():
    parser = ArgumentParser(description="Run a baseline prediction batch for imported flows.")
    parser.add_argument("--import-batch-id", type=int, required=True)
    parser.add_argument("--chunk-size", type=int, default=1_000)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    start = perf_counter()
    result = run_prediction_batch(
        engine,
        import_batch_id=args.import_batch_id,
        chunk_size=args.chunk_size,
    )
    total_seconds = perf_counter() - start
    print(
        "prediction_batch_completed "
        f"prediction_batch_id={result.prediction_batch_id} "
        f"import_batch_id={result.import_batch_id} "
        f"model_version_id={result.model_version_id} "
        f"status={result.status} "
        f"total_flows={result.total_flows} "
        f"predicted_flows={result.predicted_flows} "
        f"failed_flows={result.failed_flows} "
        f"alerts_created={result.alerts_created} "
        f"total_seconds={total_seconds:.3f}"
    )


if __name__ == "__main__":
    main()
