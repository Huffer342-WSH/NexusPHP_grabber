"""NexusPHP 抓取器配置加载模块。"""

import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Default config directory relative to project root
CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"
COOKIES_FILE = CONFIG_DIR / "cookies.json"
SITE_CONFIG_FILE = CONFIG_DIR / "site.json"


def build_headers(base_url: str) -> dict[str, str]:
    """根据站点 ``base_url`` 构建请求头。

    Args:
        base_url: 站点基础 URL，例如 ``"https://<Your PT website URL>"``。

    Returns:
        包含完整请求头的字典。
    """
    return {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "accept-language": "zh-CN,zh;q=0.9,en;q=0.8,en-US;q=0.7,pt-BR;q=0.6,pt;q=0.5",
        "cache-control": "no-cache",
        "dnt": "1",
        "pragma": "no-cache",
        "priority": "u=0, i",
        "referer": f"{base_url}/torrents.php",
        "sec-ch-ua": '"Microsoft Edge";v="149", "Chromium";v="149", "Not)A;Brand";v="24"',
        "sec-ch-ua-arch": '"x86"',
        "sec-ch-ua-bitness": '"64"',
        "sec-ch-ua-full-version": "149.0.4022.98",
        "sec-ch-ua-full-version-list": '"Microsoft Edge";v="149.0.4022.98", "Chromium";v="149.0.7827.201", "Not)A;Brand";v="24.0.0.0"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-model": '""',
        "sec-ch-ua-platform": '"Windows"',
        "sec-ch-ua-platform-version": '"19.0.0"',
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "same-origin",
        "sec-fetch-user": "?1",
        "upgrade-insecure-requests": "1",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36 Edg/149.0.0.0",
    }


def load_site_config(site_config_path: str | Path | None = None) -> str:
    """从 JSON 配置文件中加载站点基础 URL。

    Args:
        site_config_path: 站点配置 JSON 文件的路径。默认为 ``config/site.json``。

    Returns:
        站点基础 URL 字符串，例如 ``"https://<Your PT website URL>"``。

    Raises:
        FileNotFoundError: 配置文件不存在。
        json.JSONDecodeError: 配置文件不是有效的 JSON 格式。
        KeyError: 配置文件中缺少 ``base_url`` 字段。
    """
    path = Path(site_config_path) if site_config_path else SITE_CONFIG_FILE

    if not path.exists():
        raise FileNotFoundError(f"Site config file not found: {path}")

    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    base_url = data["base_url"]
    # Strip trailing slash for consistency
    base_url = base_url.rstrip("/")

    logger.info("Loaded site config: base_url=%s from %s", base_url, path)
    return base_url


def load_cookies(cookies_path: str | Path | None = None) -> dict[str, str]:
    """从 JSON 配置文件中加载 cookies。

    Args:
        cookies_path: cookies JSON 文件的路径。默认为 ``config/cookies.json``。

    Returns:
        包含 cookie 名称和值的字典。

    Raises:
        FileNotFoundError: cookies 文件不存在。
        json.JSONDecodeError: cookies 文件不是有效的 JSON 格式。
    """
    path = Path(cookies_path) if cookies_path else COOKIES_FILE

    if not path.exists():
        raise FileNotFoundError(f"Cookies file not found: {path}")

    with open(path, encoding="utf-8") as f:
        cookies = json.load(f)

    logger.info("Loaded %d cookies from %s", len(cookies), path)
    logger.debug("Cookie names: %s", list(cookies.keys()))
    return cookies
