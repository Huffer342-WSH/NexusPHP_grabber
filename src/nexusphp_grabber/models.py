"""KamePT 种子条目数据模型。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TorrentEntry:
    """表示种子列表页面中的单个种子行。"""

    title: str
    """种子的完整标题。"""

    details_url: str
    """种子详情页面的 URL（例如 ``details.php?id=42969``）。"""

    torrent_id: int
    """从详情 URL 中提取的数字种子 ID。"""

    download_url: Optional[str] = None
    """下载 ``.torrent`` 文件的 URL（例如 ``download.php?id=42969``）。"""

    category: Optional[str] = None
    """分类名称，例如 "同人AV"、"中文音声"。"""

    cover_image: Optional[str] = None
    """封面缩略图的 URL。"""

    properties: list[str] = field(default_factory=list)
    """促销属性，例如 ``["免费"]``、``["2x"]`` 等。"""

    tags: list[str] = field(default_factory=list)
    """额外标签，例如 ``["原盘", "自购", "禁转", "脸部无码"]``。"""

    size: Optional[str] = None
    """人类可读的文件大小，例如 ``"3.51 GB"``。"""

    seeders: Optional[int] = None
    """当前做种人数。"""

    leechers: Optional[int] = None
    """当前下载人数。"""

    snatches: Optional[int] = None
    """完成次数（完成数）。"""

    comments: Optional[int] = None
    """评论数量。"""

    upload_time: Optional[str] = None
    """相对上传时间字符串，例如 ``"3时 1分钟"``。"""

    time_remaining: Optional[str] = None
    """免费/折扣促销的剩余时间，例如 ``"14天20时"``。"""

    is_sticky: bool = False
    """该种子是否置顶。"""

    sticky_level: int = 0
    """置顶级别：0 = 普通，1 = 一级置顶，2 = 二级置顶。"""

    description: Optional[str] = None
    """标签后的附加描述文本（例如声优名称、系列名称）。"""

    # ── regular expression helpers ──────────────────────────────────────────

    _PROPERTY_RE = re.compile(
        r"""<font\s+class\s*=\s*&quot;(\w+)&quot;\s*>([^<]+)</font>""",
        re.IGNORECASE,
    )
    _TIME_RE = re.compile(
        r"""剩余时间[：:]\s*&lt;b&gt;&lt;span\s+title\s*=\s*&quot;([^&]+)&quot;\s*&gt;([^<]+)&lt;/span&gt;&lt;/b&gt;""",
        re.IGNORECASE,
    )

    @classmethod
    def parse_properties_from_onmouseover(cls, onmouseover: str) -> list[str]:
        """从 ``onmouseover`` 属性字符串中解析出人类可读的属性名称。

        例如，传入包含 ``'...&lt;font class=&quot;free&quot;&gt;免费&lt;/font&gt;...'``
        的 onmouseover 字符串，返回 ``["免费"]``。
        """
        return [text for _, text in cls._PROPERTY_RE.findall(onmouseover)]

    @classmethod
    def parse_time_remaining_from_onmouseover(cls, onmouseover: str) -> str | None:
        """从 ``onmouseover`` 属性中提取剩余时间字符串。"""
        m = cls._TIME_RE.search(onmouseover)
        return m.group(2) if m else None

    def __str__(self) -> str:
        return (
            f"[#{self.torrent_id}] {self.title}"
            f"  |  {self.size or '?'}  |  "
            f"S:{self.seeders} L:{self.leechers} C:{self.snatches}"
        )
