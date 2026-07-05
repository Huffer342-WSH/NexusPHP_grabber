"""NexusPHP 抓取器 — CLI 入口点。"""

import argparse
import json
import logging
import sys

from nexusphp_grabber.config import load_cookies, load_site_config
from nexusphp_grabber.fetcher import (
    download_all,
    fetch_and_parse,
    fetch_and_parse_pages,
)


def setup_logging(debug: bool = False) -> None:
    """配置根日志记录器，使用彩色级别名称。"""
    level = logging.DEBUG if debug else logging.INFO
    fmt = (
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
        if debug
        else "%(levelname)-8s | %(message)s"
    )
    logging.basicConfig(
        level=level,
        format=fmt,
        datefmt="%H:%M:%S",
        stream=sys.stderr,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Grab torrent metadata from a NexusPHP site.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable debug-level logging",
    )
    parser.add_argument(
        "--save-html",
        action="store_true",
        help="Save the fetched HTML to a local file for inspection",
    )
    parser.add_argument(
        "--site-config",
        default=None,
        help="Path to the site config JSON file (default: config/site.json)",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="Site base URL, e.g. 'https://<Your PT website URL>'. Overrides config file.",
    )
    parser.add_argument(
        "--cookies",
        default=None,
        help="Path to the cookies JSON file (default: config/cookies.json)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output parsed entries as JSON (instead of human-readable table)",
    )
    parser.add_argument(
        "--download-dir",
        default=None,
        help="Download all .torrent files to this directory",
    )
    parser.add_argument(
        "--max-workers",
        type=int,
        default=4,
        help="Max parallel downloads (default: 4)",
    )

    # ── Pagination & filtering ────────────────────────────────────────
    parser.add_argument(
        "--url",
        default=None,
        help=(
            "Full URL to torrents.php with query parameters, e.g. "
            "'https://<Your PT website URL>/torrents.php?cat420=1&cat421=1&incldead=1'. "
            "The 'page' parameter is overridden by --page-start/--page-end."
        ),
    )
    parser.add_argument(
        "--page-start",
        type=int,
        default=0,
        help="First page number to fetch (default: 0)",
    )
    parser.add_argument(
        "--page-end",
        type=int,
        default=None,
        help="Last page number to fetch (inclusive). If omitted, only --page-start is fetched.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of torrent entries to collect / download.",
    )
    args = parser.parse_args()

    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    # ── Load site config ──────────────────────────────────────────────
    if args.base_url:
        base_url = args.base_url.rstrip("/")
        logger.info("Using base URL from CLI: %s", base_url)
    else:
        base_url = load_site_config(args.site_config)

    cookies = load_cookies(args.cookies)

    try:
        logger.info("Starting NexusPHP grabber (site: %s) ...", base_url)

        page_end = args.page_end if args.page_end is not None else args.page_start

        if page_end > args.page_start:
            logger.info(
                "Fetching pages %d to %d (limit=%s) ...",
                args.page_start,
                page_end,
                args.limit or "unlimited",
            )
            entries = fetch_and_parse_pages(
                base_url=base_url,
                save_html=args.save_html,
                url=args.url,
                cookies=cookies,
                page_start=args.page_start,
                page_end=page_end,
                limit=args.limit,
            )
        else:
            entries = fetch_and_parse(
                base_url=base_url,
                save_html=args.save_html,
                url=args.url,
                cookies=cookies,
            )
            if args.limit is not None:
                entries = entries[: args.limit]

        logger.info("Fetched and parsed %d torrent entries", len(entries))

        if args.download_dir:
            if args.limit is not None:
                entries = entries[: args.limit]
            saved = download_all(
                entries,
                save_dir=args.download_dir,
                base_url=base_url,
                cookies=cookies,
                max_workers=args.max_workers,
            )
            logger.info("Downloaded %d torrent files", len(saved))
        elif args.json:
            _output_json(entries)
        else:
            _output_table(entries)

    except Exception:
        logger.exception("Failed to fetch torrents page")
        sys.exit(1)


def _output_table(entries: list) -> None:
    """以人类可读的表格形式打印条目。"""
    if not entries:
        print("No entries found.")
        return

    header = f"{'#':>5}  {'标题':<60} {'大小':<10} {'做种':>4} {'下载':>4} {'完成':>4}"
    sep = "─" * len(header)
    print(f"\n{header}\n{sep}")
    for i, e in enumerate(entries, 1):
        title = e.title[:58] + "…" if len(e.title) > 60 else e.title
        print(
            f"{e.torrent_id:>5}  {title:<60} {e.size or '?':<10} "
            f"{e.seeders or 0:>4} {e.leechers or 0:>4} {e.snatches or 0:>4}"
        )
    print(f"{sep}\nTotal: {len(entries)} entries\n")


def _output_json(entries: list) -> None:
    """以 JSON 数组形式打印条目。"""
    data = []
    for e in entries:
        data.append(
            {
                "torrent_id": e.torrent_id,
                "title": e.title,
                "details_url": e.details_url,
                "download_url": e.download_url,
                "category": e.category,
                "cover_image": e.cover_image,
                "properties": e.properties,
                "tags": e.tags,
                "size": e.size,
                "seeders": e.seeders,
                "leechers": e.leechers,
                "snatches": e.snatches,
                "comments": e.comments,
                "upload_time": e.upload_time,
                "time_remaining": e.time_remaining,
                "is_sticky": e.is_sticky,
                "description": e.description,
            }
        )
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
