"""NexusPHP 种子页面抓取模块。"""

import logging
import urllib.parse
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup, Tag

from nexusphp_grabber.config import build_headers
from nexusphp_grabber.models import TorrentEntry

logger = logging.getLogger(__name__)


def extract_params_from_url(url: str) -> dict[str, str]:
    """从完整的 ``torrents.php`` URL 中解析查询参数。

    Args:
        url: 完整的 URL，例如 ``"https://<Your PT website URL>/torrents.php?cat420=1&page=0"``。

    Returns:
        查询参数字典（值均为字符串）。
    """
    parsed = urllib.parse.urlparse(url)
    qs = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
    # Flatten single-value lists
    return {k: v[0] if len(v) == 1 else v for k, v in qs.items()}  # type: ignore[return-value]


def fetch_torrents_page(
    base_url: str,
    params: dict[str, str] | None = None,
    save_html: bool = False,
    url: str | None = None,
    cookies: dict[str, str] | None = None,
) -> str:
    """获取种子列表页面的 HTML。

    Args:
        base_url: 站点基础 URL，例如 ``"https://<Your PT website URL>"``。
        params: 可选的查询参数，用于附加到 URL（例如 ``{"cat": "401"}`` 指定分类）。
        save_html: 如果为 ``True``，将原始 HTML 保存到本地文件以便调试。
        url: 可选的完整 URL 覆盖。当提供时，``params`` 会合并到 URL 已有的查询参数之上。
        cookies: 可选的 cookies 字典，随请求发送。
            通过 :func:`~nexusphp_grabber.config.load_cookies` 加载。

    Returns:
        响应的原始 HTML 文本。

    Raises:
        requests.RequestException: HTTP 请求失败。
    """
    cookies = cookies or {}
    headers = build_headers(base_url)
    torrents_url = f"{base_url}/torrents.php"

    # Determine the final URL and params
    if url:
        base_params = extract_params_from_url(url)
    else:
        base_params = {}

    if params:
        # User-supplied params override URL params
        base_params.update(params)

    fetch_url = url if url else torrents_url
    # Strip query string from fetch_url if we use base_params
    if url and base_params:
        fetch_url = urllib.parse.urlunparse(
            urllib.parse.urlparse(url)._replace(query="")
        )

    logger.info("Fetching %s ...", fetch_url)
    if base_params:
        logger.info("With query params: %s", base_params)

    response = requests.get(
        fetch_url,
        headers=headers,
        cookies=cookies,
        params=base_params or None,
        timeout=30,
    )
    response.raise_for_status()

    logger.info(
        "Response status: %s, size: %.1f KB",
        response.status_code,
        len(response.content) / 1024,
    )

    html = response.text

    if save_html:
        output_path = Path("torrents_page.html")
        output_path.write_text(html, encoding="utf-8")
        logger.info("HTML saved to %s", output_path.resolve())

    return html


def fetch_and_parse(
    base_url: str,
    params: dict[str, str] | None = None,
    save_html: bool = False,
    url: str | None = None,
    cookies: dict[str, str] | None = None,
) -> list[TorrentEntry]:
    """便捷函数：一次性获取种子页面并解析。

    Args:
        base_url: 站点基础 URL，例如 ``"https://<Your PT website URL>"``。
        params: 可选的查询参数。
        save_html: 是否将原始 HTML 保存到磁盘。
        url: 可选的完整 URL 覆盖。
        cookies: 可选的 cookies 字典，随请求发送。
            通过 :func:`~nexusphp_grabber.config.load_cookies` 加载。

    Returns:
        :class:`TorrentEntry` 实例的列表。
    """
    html = fetch_torrents_page(
        base_url=base_url,
        params=params,
        save_html=save_html,
        url=url,
        cookies=cookies,
    )
    return parse_torrent_rows(html, base_url=base_url)


def fetch_and_parse_pages(
    base_url: str,
    params: dict[str, str] | None = None,
    save_html: bool = False,
    url: str | None = None,
    cookies: dict[str, str] | None = None,
    page_start: int = 0,
    page_end: int = 0,
    limit: int | None = None,
) -> list[TorrentEntry]:
    """获取并解析多页种子列表。

    遍历 ``page`` 从 ``page_start`` 到 ``page_end``（包含两端），
    累积解析出的条目。达到 ``limit`` 后提前停止。

    Args:
        base_url: 站点基础 URL，例如 ``"https://<Your PT website URL>"``。
        params: 应用于每一页的可选查询参数。
        save_html: 是否保存每页的 HTML（仅最后一页）。
        url: 带有查询参数的可选基础 URL。``page`` 参数会在每次迭代中被覆盖。
        cookies: 可选的 cookies 字典，随请求发送。
            通过 :func:`~nexusphp_grabber.config.load_cookies` 加载。
        page_start: 起始页码（默认 0）。
        page_end: 结束页码（包含）。默认为 ``page_start``。
        limit: 最大收集条目数。``None`` 表示不限制。

    Returns:
        :class:`TorrentEntry` 实例的列表（按页码顺序）。
    """
    all_entries: list[TorrentEntry] = []
    seen_ids: set[int] = set()

    # Build the base query params from the user-supplied URL (if any)
    base_params: dict[str, str] = {}
    base_query_url: str | None = url
    if url:
        base_params = extract_params_from_url(url)
        # Remove page from base_params so we control it
        base_params.pop("page", None)
        # Clean URL for reuse
        base_query_url = urllib.parse.urlunparse(
            urllib.parse.urlparse(url)._replace(query="")
        )

    if params:
        base_params.update(params)

    for page in range(page_start, page_end + 1):
        if limit is not None and len(all_entries) >= limit:
            logger.info("Reached limit of %d entries, stopping", limit)
            break

        page_params = dict(base_params)
        page_params["page"] = str(page)

        logger.info("--- Fetching page %d ---", page)
        try:
            html = fetch_torrents_page(
                base_url=base_url,
                params=page_params,
                save_html=save_html,
                url=base_query_url,
                cookies=cookies,
            )
        except requests.RequestException as exc:
            logger.warning("Failed to fetch page %d: %s", page, exc)
            break

        page_entries = parse_torrent_rows(html, base_url=base_url)

        # Deduplicate across pages
        new_entries = [e for e in page_entries if e.torrent_id not in seen_ids]
        for e in new_entries:
            seen_ids.add(e.torrent_id)

        all_entries.extend(new_entries)
        logger.info(
            "Page %d: %d new entries (total: %d)",
            page,
            len(new_entries),
            len(all_entries),
        )

        # Early stop if we have enough
        if limit is not None and len(all_entries) >= limit:
            all_entries = all_entries[:limit]
            logger.info("Reached limit of %d entries, stopping", limit)
            break

        # If the page returned no entries, assume no more pages
        if not page_entries:
            logger.info("No entries on page %d, assuming end of results", page)
            break

    return all_entries


def parse_torrent_rows(html: str, base_url: str = "") -> list[TorrentEntry]:
    """将种子列表 HTML 解析为结构化的 ``TorrentEntry`` 对象。

    每个种子行位于 ``<table class="torrentname">`` 内部，
    而该表格本身又位于作为种子列表项的 ``<tr>`` 中。

    Args:
        html: ``torrents.php`` 的原始 HTML。
        base_url: 站点基础 URL，用于拼接相对链接。

    Returns:
        :class:`TorrentEntry` 实例的列表。
    """
    soup = BeautifulSoup(html, "lxml")
    entries: list[TorrentEntry] = []
    seen_ids: set[int] = set()

    # Find all torrent-name tables, then walk up to the outer <tr>.
    # This avoids picking up nested <tr> elements inside the name table.
    for name_cell in soup.find_all("table", class_="torrentname"):
        # Walk up to the enclosing <tr> (the torrent list-item row)
        row = name_cell.find_parent("tr")
        if row is None:
            continue

        entry = _parse_single_row(row, name_cell, base_url=base_url)
        if entry is not None:
            # Deduplicate by torrent_id (nested <tr> produce partial dupes)
            if entry.torrent_id not in seen_ids:
                seen_ids.add(entry.torrent_id)
                entries.append(entry)

    logger.info("Parsed %d torrent entries from the page", len(entries))
    return entries


def _parse_single_row(row: Tag, name_cell: Tag, base_url: str = "") -> Optional[TorrentEntry]:
    """将单个种子表格行解析为 ``TorrentEntry``。

    Args:
        row: 外层 ``<tr>`` 元素（包含分类图标、名称表格、
            评论、上传时间、大小、做种数、下载数、完成数列）。
        name_cell: 内层 ``<table class="torrentname">``（包含封面、
            标题、下载链接、标签、描述）。
        base_url: 站点基础 URL，用于拼接相对链接。

    Returns:
        :class:`TorrentEntry` 实例；如果缺少关键数据则返回 ``None``。
    """
    # Get only direct-child <td> elements to avoid nested ones from torrentname
    tds = row.find_all("td", recursive=False)
    # Expected layout:
    #   0: category icon
    #   1: name (torrentname table)
    #   2: comments
    #   3: upload time
    #   4: size
    #   5: seeders
    #   6: leechers
    #   7: snatches

    # ── 1. Title & details link ─────────────────────────────────────────
    title_link = name_cell.find("a", href=lambda h: h and "details.php" in h)
    if not title_link:
        return None

    title = title_link.get("title") or title_link.get_text(strip=True) or ""
    details_href: str = title_link.get("href", "")
    torrent_id = _extract_id(details_href, "id")

    # ── 2. Download link ───────────────────────────────────────────────
    dl_link = name_cell.find("a", href=lambda h: h and "download.php" in h)
    download_url = None
    if dl_link:
        download_url = dl_link["href"]

    # ── 3. Cover image ─────────────────────────────────────────────────
    cover_img = name_cell.select_one("img.nexus-lazy-load")
    cover_url: Optional[str] = None
    if cover_img:
        cover_url = cover_img.get("data-src") or cover_img.get("src")

    # ── 4. Properties from onmouseover / <font> outside ────────────────
    properties: list[str] = []
    time_remaining: Optional[str] = None
    pro_img = name_cell.select_one("img[class*='pro_']")
    if pro_img and pro_img.get("onmouseover"):
        ov = pro_img["onmouseover"]
        properties = TorrentEntry.parse_properties_from_onmouseover(ov)
        time_remaining = TorrentEntry.parse_time_remaining_from_onmouseover(ov)
        if not time_remaining:
            # fallback: look for a <font> sibling after the image
            time_font = pro_img.find_next_sibling("font")
            if time_font and "剩余时间" in time_font.get_text():
                time_span = time_font.find("span", title=True)
                if time_span:
                    time_remaining = time_span.get_text(strip=True)

    # Also read the <font color='#0000FF'> 剩余时间 next to pro img
    if not time_remaining:
        time_font = name_cell.find(
            "font", attrs={"color": "#0000FF"}, string=lambda s: s and "剩余时间" in s
        )
        if time_font:
            time_span = time_font.find("span", title=True)
            if time_span:
                time_remaining = time_span.get_text(strip=True)

    # ── 5. Tags ────────────────────────────────────────────────────────
    tags: list[str] = []
    for span in name_cell.find_all(
        "span", style=lambda s: s and "background-color" in s
    ):
        tag_text = span.get_text(strip=True)
        if tag_text:
            tags.append(tag_text)

    # ── 6. Description (remaining text after title/tags) ───────────────
    desc: Optional[str] = None
    # The text after the <br> in the title cell is the description
    title_br = name_cell.find("br")
    if title_br:
        after_br = title_br.next_sibling
        if after_br:
            desc = after_br.strip() if isinstance(after_br, str) else None

    # ── 7. Sticky level ────────────────────────────────────────────────
    sticky_imgs = name_cell.select("img.sticky")
    sticky_level = len(sticky_imgs)

    # ── 8. Category ────────────────────────────────────────────────────
    category: Optional[str] = None
    if len(tds) > 0:
        cat_link = tds[0].find("a", href=lambda h: h and "?cat=" in h)
        if cat_link:
            cat_img = cat_link.find("img")
            if cat_img:
                category = cat_img.get("alt")

    # ── 9. Comments ────────────────────────────────────────────────────
    comments: Optional[int] = None
    if len(tds) > 2:
        com_link = tds[2].find("a")
        if com_link:
            txt = com_link.get_text(strip=True)
            if txt:
                try:
                    comments = int(txt)
                except ValueError:
                    pass
            else:
                comments = 0

    # ── 10. Size, seeders, leechers, snatches ──────────────────────────
    size = _text_from_td(tds, 4, replace_br=True)
    seeders = _int_from_td_link(tds, 5)
    leechers = _int_from_td_link(tds, 6)
    snatches = _int_from_td_link(tds, 7)

    # ── 11. Upload time ────────────────────────────────────────────────
    upload_time: Optional[str] = None
    time_td = _td_safe(tds, 3)
    if time_td:
        span = time_td.find("span", title=True)
        if span:
            upload_time = span.get("title") or span.get_text(strip=True)
        else:
            upload_time = time_td.get_text(" ", strip=True)

    # ── 12. Build result ───────────────────────────────────────────────
    return TorrentEntry(
        title=title,
        details_url=f"{base_url}/{details_href}",
        torrent_id=torrent_id,
        download_url=f"{base_url}/{download_url}" if download_url else None,
        category=category,
        cover_image=cover_url,
        properties=properties,
        tags=tags,
        size=size,
        seeders=seeders,
        leechers=leechers,
        snatches=snatches,
        comments=comments,
        upload_time=upload_time,
        time_remaining=time_remaining,
        is_sticky=sticky_level > 0,
        sticky_level=sticky_level,
        description=desc,
    )


# ── small helpers ──────────────────────────────────────────────────────────


def _extract_id(href: str, param: str) -> int:
    """从 URL 的查询参数中提取数字 ID。"""
    parsed = urllib.parse.urlparse(href)
    qs = urllib.parse.parse_qs(parsed.query)
    vals = qs.get(param, [])
    try:
        return int(vals[0])
    except (IndexError, ValueError, TypeError):
        return 0


def _text_from_td(
    tds: list[Tag], index: int, replace_br: bool = False
) -> Optional[str]:
    """获取第 ``index`` 个 ``<td>`` 的去除空白文本。"""
    td = _td_safe(tds, index)
    if td is None:
        return None
    if replace_br:
        for br in td.find_all("br"):
            br.replace_with(" ")
    return td.get_text(strip=True) or None


def _int_from_td_link(tds: list[Tag], index: int) -> Optional[int]:
    """从第 ``index`` 个 ``<td>`` 的链接文本中获取整数。"""
    td = _td_safe(tds, index)
    if td is None:
        return None
    a = td.find("a")
    if a:
        try:
            return int(a.get_text(strip=True))
        except ValueError:
            return None
    return None


def _td_safe(tds: list[Tag], index: int) -> Optional[Tag]:
    """返回给定索引处的 ``<td>``，如果不存在则返回 ``None``。"""
    try:
        return tds[index]
    except IndexError:
        return None


def download_torrent(
    entry: TorrentEntry,
    save_dir: str | Path,
    base_url: str = "",
    cookies: dict[str, str] | None = None,
) -> Path:
    """使用 ``download_url`` 下载单个 ``.torrent`` 文件。

    Args:
        entry: 要下载的种子条目。
        save_dir: 保存种子文件的目录。
        base_url: 站点基础 URL，用于构建请求头中的 referer。
        cookies: 可选的 cookies 字典，随请求发送。
            通过 :func:`~nexusphp_grabber.config.load_cookies` 加载。

    Returns:
        已保存的种子文件路径。
    """
    if not entry.download_url:
        raise ValueError(f"Entry #{entry.torrent_id} has no download_url")

    cookies = cookies or {}
    # Use torrent ID as filename for consistency
    filename = f"{entry.torrent_id}.torrent"
    save_path = Path(save_dir) / filename

    # Build headers with proper referer
    headers = build_headers(base_url)

    logger.info("Downloading torrent #%s: %s", entry.torrent_id, entry.download_url)
    resp = requests.get(
        entry.download_url,
        headers=headers,
        cookies=cookies,
        timeout=30,
    )
    resp.raise_for_status()

    save_path.parent.mkdir(parents=True, exist_ok=True)
    save_path.write_bytes(resp.content)
    logger.info(
        "Saved torrent #%s → %s (%d bytes)",
        entry.torrent_id,
        save_path,
        len(resp.content),
    )
    return save_path


def download_all(
    entries: list[TorrentEntry],
    save_dir: str | Path,
    base_url: str = "",
    cookies: dict[str, str] | None = None,
    max_workers: int = 4,
) -> list[Path]:
    """并行下载所有条目的种子文件。

    Args:
        entries: 要下载的种子条目列表。
        save_dir: 保存种子文件的目录。
        base_url: 站点基础 URL，用于构建请求头中的 referer。
        cookies: 可选的 cookies 字典，随请求发送。
            通过 :func:`~nexusphp_grabber.config.load_cookies` 加载。
        max_workers: 最大并行下载线程数。

    Returns:
        已保存的文件路径列表。
    """
    import concurrent.futures
    from functools import partial

    save_dir = Path(save_dir)
    save_dir.mkdir(parents=True, exist_ok=True)

    to_download = [e for e in entries if e.download_url is not None]
    skipped = len(entries) - len(to_download)
    if skipped:
        logger.warning("Skipped %d entries without download_url", skipped)

    if not to_download:
        logger.info("Nothing to download")
        return []

    logger.info(
        "Downloading %d torrents to %s (max_workers=%d) ...",
        len(to_download),
        save_dir,
        max_workers,
    )

    download_one = partial(
        download_torrent, save_dir=save_dir, base_url=base_url, cookies=cookies
    )

    saved: list[Path] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        fut_map = {pool.submit(download_one, e): e for e in to_download}
        for future in concurrent.futures.as_completed(fut_map):
            e = fut_map[future]
            try:
                path = future.result()
                saved.append(path)
            except Exception as exc:
                logger.error(
                    "Failed to download #%s %s: %s",
                    e.torrent_id,
                    e.download_url,
                    exc,
                )

    success = len(saved)
    failed = len(to_download) - success
    logger.info("Download complete: %d succeeded, %d failed", success, failed)
    return saved
