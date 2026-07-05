# NexusPHP Grabber — Project Guidelines

## 项目结构

```
config/
├── site.json            — 站点配置（base_url）
└── cookies.json         — Cookie 凭证（独立管理）
src/nexusphp_grabber/    — 核心代码
├── config.py            — 配置加载（build_headers, load_site_config, load_cookies）
├── fetcher.py           — 抓取、解析、下载
├── models.py            — TorrentEntry 数据模型
└── main.py              — CLI 入口
docs/                    — 详细文档
```

## 关键约定

- **包管理**: `uv sync` / `uv run`
- **CLI 入口**: `nexusphp-grabber`（`main.py:main`）
- **日志**: `logging` 模块，`logger = logging.getLogger(__name__)`
- **站点配置**: 通过 `config/site.json` 或 `--base-url` 参数指定目标站点
- **Cookie**: 独立 JSON 文件，通过 `load_cookies()` 加载
- **类型提示**: 全量类型注解
- **docstring**: 语言中文，风格谷歌

## 使用文档

详见 [docs/usage.md](docs/usage.md)。
