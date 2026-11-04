"""firm-memory command line."""
import argparse
from pathlib import Path

from .harvest import RateLimitedFetcher, default_user_agent, harvest
from .reader import read_slides


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="firm-memory")
    sub = p.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("harvest", help="download SEC board books (Schedule 13E-3 (c) exhibits)")
    h.add_argument("--years", type=int, nargs="+", default=[2025, 2026])
    r = sub.add_parser("read", help="turn slide images into JSON with headless Claude Haiku")
    r.add_argument("--workers", type=int, default=4)
    for s in (h, r):
        s.add_argument("--deals", type=int, default=None, help="only the newest N filings with board books")
        s.add_argument("--root", type=Path, default=Path("corpus"))
    a = p.parse_args(argv)
    if a.cmd == "harvest":
        n = harvest(a.years, a.deals, a.root, RateLimitedFetcher(default_user_agent()))
        print(f"{n} exhibits downloaded into {a.root / 'edgar'}")
    else:
        ok, failed = read_slides(a.root, a.deals, a.workers)
        print(f"{ok} slides read, {failed} failed")


if __name__ == "__main__":
    main()
