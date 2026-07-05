# 使用说明

## 安装

```bash
uv sync
```

## CLI 参数

| 参数                 | 说明                         | 默认                  |
| -------------------- | ---------------------------- | --------------------- |
| `-v`, `--verbose`    | 开启 DEBUG 级日志            | —                     |
| `--site-config PATH` | 站点配置 JSON 文件路径       | `config/site.json`    |
| `--base-url URL`     | 站点基础 URL（覆盖配置文件） | 从配置文件读取        |
| `--cookies PATH`     | Cookie JSON 文件路径         | `config/cookies.json` |
| `--save-html`        | 保存 HTML 到本地（调试用）   | —                     |
| `--json`             | 以 JSON 格式输出             | —                     |
| `--url URL`          | 完整 URL，含查询参数         | `torrents.php`        |
| `--page-start N`     | 起始页码                     | `0`                   |
| `--page-end N`       | 结束页码（含）               | 同 `--page-start`     |
| `--limit N`          | 最大条目数                   | 不限                  |
| `--download-dir DIR` | 下载 `.torrent` 文件到此目录 | —                     |
| `--max-workers N`    | 下载并发数                   | `4`                   |

## 使用示例

### 基础抓取

```bash
uv run nexusphp-grabber
```

### 指定站点（覆盖配置文件）

```bash
uv run nexusphp-grabber --base-url "https://<Your PT website URL>"
```

### 分类过滤

在网页上选好种类复制网址

```bash
uv run nexusphp-grabber --url "https://<Your PT website URL>/torrents.php?cat420=1&cat421=1&incldead=1"
```

### 浏览多页

```bash
# 第 0~3 页
uv run nexusphp-grabber --url "..." --page-start 0 --page-end 3
```

### 限制数量

```bash
# 只处理前 10 条
uv run nexusphp-grabber --limit 10

# 跨页抓取 + 限 15 条
uv run nexusphp-grabber --url "..." --page-start 0 --page-end 2 --limit 15
```

### 下载种子

```bash
# 抓取并下载全部
uv run nexusphp-grabber --download-dir ./torrents

# 过滤 + 跨页 + 限 20 条 + 下载
uv run nexusphp-grabber --url "https://<Your PT website URL>/torrents.php?cat420=1&incldead=1" \
  --page-start 0 --page-end 1 --limit 20 \
  --download-dir ./torrents_filtered --max-workers 5
```

### JSON 输出

```bash
uv run nexusphp-grabber --json | jq .
```

## 配置

### 站点配置

编辑 `config/site.json`：

```json
{
    "base_url": "https://<Your PT website URL>"
}
```

将 `base_url` 改为目标 NexusPHP 站点的地址即可。也可以通过 CLI 参数 `--base-url` 临时覆盖。

### Cookie 配置

编辑 `config/cookies.json`：

```json
{
    "cf_clearance": "...",
    "nexusphp_uid": "23659",
    "nexusphp_token": "..."
}
```

从浏览器 DevTools → Network → 请求头 `Cookie` 中复制。
