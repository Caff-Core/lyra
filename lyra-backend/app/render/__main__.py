"""Render worker: `python -m app.render <job_dir>`.

Exit 0 = output.mp4 written and verified. Otherwise error.json holds a
user-safe {code, message}. Started in its own process group by the job
manager, which kills the whole group (worker + ffmpeg) on cancel.
"""

import logging
import sys
from pathlib import Path

from app.services.renderer import ERROR_FILE, SPEC_FILE, RenderFailure, RenderSpec, render, write_json_atomic


def main(argv: list[str]) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if len(argv) != 2:
        print("usage: python -m app.render <job_dir>", file=sys.stderr)
        return 2
    job_dir = Path(argv[1])
    try:
        spec = RenderSpec.model_validate_json((job_dir / SPEC_FILE).read_text(encoding="utf-8"))
        render(spec, job_dir)
        return 0
    except RenderFailure as failure:
        write_json_atomic(job_dir / ERROR_FILE, {"code": failure.code, "message": failure.message})
        return 1
    except Exception:
        logging.exception("Render worker crashed")
        write_json_atomic(
            job_dir / ERROR_FILE,
            {"code": "internal_error", "message": "The render failed unexpectedly."},
        )
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
