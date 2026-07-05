# NexusPHP Grabber

从基于 NexusPHP 的网站抓取数据并下载 `.torrent` 文件的命令行工具

## 快速开始

```bash
# 配置目标站点
# 编辑 config/site.json，设置 "base_url": "https://NexusPHP.com"
# 编辑 config/cookie.json，从浏览器获取（打开网页 → 开发者工具 → Network → Request Headers → Cookie

# 抓取种子列表
uv run nexusphp-grabber --json

# 指定站点（覆盖配置文件）
uv run nexusphp-grabber --base-url "https://NexusPHP.com"

# 自定义分类过滤
uv run nexusphp-grabber --url "https://NexusPHP.com/torrents.php?cat420=1&cat421=1&incldead=1"

# 抓取并下载到指定目录
uv run nexusphp-grabber --download-dir ./torrents

# 跨页抓取 + 限制数量 + 下载
uv run nexusphp-grabber --url "..." --page-start 0 --page-end 2 --limit 20 --download-dir ./torrents
```

> 详细使用文档请参阅 [docs/usage.md](docs/usage.md)。

## 配置

- `config/site.json` — 站点基础 URL（`base_url` 字段）
- `config/cookies.json` — 登录凭证

## 项目说明

- [AGENTS.md](AGENTS.md) — AI 智能体上下文
- [docs/](docs/) — 详细文档
