# OpenFic MCP / OpenFic MCP 服务

[中文](#中文) · [English](#english)

OpenFic MCP is a standalone [Model Context Protocol](https://modelcontextprotocol.io/) (MCP) server for OpenFic. It talks only to OpenFic's public HTTP API; it never reads the database or imports OpenFic backend code.

> **Recommended setup:** run this MCP locally with Codex or Claude Desktop, and point it at your OpenFic Docker or desktop backend. The MCP is normally a `stdio` child process, not a public web service.

## English

### 1. What you need

- An accessible OpenFic 0.9.2 backend. Docker, a NAS-hosted instance, and the OpenFic desktop application's backend are all supported.
- Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).
- An MCP client such as Codex or Claude Desktop.

The MCP and OpenFic do not need to be installed in the same folder or container. They only need HTTP connectivity.

### 2. Quick start (Windows + Codex)

```powershell
cd D:\program\openfic-mcp
Copy-Item .env.example .env
uv sync --extra dev
```

Edit `.env` and set the OpenFic address. For a local OpenFic installation, keep the defaults. For a NAS Docker installation published as `10086:8000`, use:

```dotenv
OPENFIC_BASE_URL=http://192.168.31.30:10086
OPENFIC_API_PREFIX=/api/v1
OPENFIC_ALLOW_NON_LOOPBACK=true
```

Add this server to `C:\Users\<your-user>\.codex\config.toml` (replace the `uv.exe` path if yours differs):

```toml
[mcp_servers.openfic]
type = "stdio"
command = "C:\\ProgramData\\miniconda3\\Scripts\\uv.exe"
args = ["run", "--directory", "D:\\program\\openfic-mcp", "openfic-mcp"]
```

Restart Codex. Ask it to call `openfic_health`; a healthy OpenFic 0.9.2 instance is ready to use.

For Claude Desktop or other stdio clients, see [docs/client-config.md](docs/client-config.md).

### 3. Read-only, write, and delete safety

The default `.env` is read-only:

```dotenv
OPENFIC_MCP_READ_ONLY=true
OPENFIC_MCP_WRITE_SCOPES=
```

To enable selected write categories, change it as follows and restart the MCP client:

```dotenv
OPENFIC_MCP_READ_ONLY=false
OPENFIC_MCP_WRITE_SCOPES=chapters,characters,notes,volumes,projects,worldbooks
```

Allowed scopes are `projects`, `volumes`, `chapters`, `characters`, `notes`, and `worldbooks`. Only tools in enabled scopes are registered.

Deletion tools exist for chapters, characters, notes, note categories, and individual worldbook entries. They require both their matching write scope **and** `confirm=true` in every call. Project, volume, and whole-worldbook deletion tools are intentionally unavailable.

### 4. Reading a project's worldbook without an ID

OpenFic's upstream project-worldbook lookup can create an empty worldbook as a side effect. This MCP avoids that API. Configure known project-to-worldbook relationships locally instead:

```dotenv
OPENFIC_PROJECT_WORLDBOOKS={"your-project-id":"your-world-info-id"}
```

Restart the MCP client, then use `read_project_worldbook(project_id)`. It returns the configured worldbook and full entry bodies without supplying a `world_info_id` and without creating data.

### 5. All MCP tools

| Area | Tools (English name → purpose) |
| --- | --- |
| System | `openfic_health` → check API availability and version |
| Projects | `list_projects` → list projects; `get_project` → project details; `get_project_summary` → compact statistics; `create_project` → create; `update_project` → update title/description |
| Volumes | `list_volumes` → list volumes; `get_volume` → volume details; `create_volume` → create; `update_volume` → update title/description |
| Chapters | `list_chapters` → outline; `get_chapter` → chapter body; `search_chapters` → search body text; `create_chapter` → create; `update_chapter` → update; `move_chapter` → move within project; `delete_chapter` → delete one chapter (`confirm=true`) |
| Summaries | `list_chapter_summaries` → generated chapter summaries; `list_long_term_summaries` → generated interval summaries |
| Characters | `list_characters` → list; `get_character` → details; `search_characters` → search; `create_character` → create; `update_character` → update; `delete_character` → delete one (`confirm=true`) |
| Notes | `list_notes` → note/category tree; `get_note` → body; `search_notes` → search; `create_note` → create; `update_note` → update; `create_note_category` → create category; `update_note_category` → rename category; `delete_note` → delete note (`confirm=true`); `delete_note_category` → delete category (`confirm=true`) |
| Worldbooks | `get_worldbook` → metadata by ID; `read_project_worldbook` → configured project worldbook with full entries; `list_worldbook_entries` → entry list; `get_worldbook_entry` → entry body; `search_worldbook_entries` → search; `create_worldbook_entry` → create; `update_worldbook_entry` → update; `delete_worldbook_entry` → delete one entry (`confirm=true`) |

### 6. Docker and desktop application

For OpenFic in Docker, configure `OPENFIC_BASE_URL` to the published host address, for example `http://192.168.31.30:10086`. The supplied [compose.mcp.yml](compose.mcp.yml) builds a **stdio** MCP container; it is meant to be launched by an MCP-capable host, not left running with a public port.

For the desktop app, point this MCP at the same backend URL used by the desktop app. If the desktop app launches a local backend, its port can change on each launch; update `OPENFIC_BASE_URL` and restart the MCP client. Using the same NAS/Docker backend for both the desktop app and MCP is more stable and ensures they edit the same data.

Do not publish this MCP's optional HTTP transport to a LAN or the internet: it has no authentication. `stdio` is the secure default.

### 7. Verify and troubleshoot

```powershell
cd D:\program\openfic-mcp
.\scripts\check-openfic.ps1
uv run ruff check .
uv run mypy src
uv run pytest
```

| Problem | Fix |
| --- | --- |
| `openfic_health` cannot connect | Check OpenFic is running and `OPENFIC_BASE_URL`/port are correct. For a LAN address set `OPENFIC_ALLOW_NON_LOOPBACK=true`. |
| Tools do not appear | Check the MCP configuration points to this directory and restart the client. |
| Write tools do not appear | Set `OPENFIC_MCP_READ_ONLY=false`, include the needed scope, then restart the client. |
| Delete is rejected | Use the exact ID and pass `confirm=true`. |
| A chapter update conflicts | Read the chapter again and pass its latest `updated_at` as `expected_updated_at`. |
| Worldbook cannot be read by project | Add `OPENFIC_PROJECT_WORLDBOOKS` mapping and restart the client. |

Never commit `.env`; it may contain private LAN addresses and local choices. Use `.env.example` as the shareable template.

---

## 中文

### 1. 这是什么

OpenFic MCP 是连接 OpenFic 的 MCP 服务。它只调用 OpenFic 的公开 HTTP API，不读取数据库、不导入 OpenFic 后端代码。

推荐让 Codex 或 Claude Desktop 在本机通过 `stdio` 启动 MCP，再连接 Docker、飞牛 NAS 或桌面版 OpenFic 的后端。MCP 默认不是对外提供网页服务的常驻容器。

### 2. 最简安装（Windows + Codex）

需要：OpenFic 0.9.2、Python 3.12+、[uv](https://docs.astral.sh/uv/) 和 Codex/Claude Desktop 等 MCP 客户端。

```powershell
cd D:\program\openfic-mcp
Copy-Item .env.example .env
uv sync --extra dev
```

编辑 `.env`：本机 OpenFic 可保持默认值；飞牛 Docker 将 OpenFic 映射为 `10086:8000` 时，填写：

```dotenv
OPENFIC_BASE_URL=http://192.168.31.30:10086
OPENFIC_API_PREFIX=/api/v1
OPENFIC_ALLOW_NON_LOOPBACK=true
```

在 `C:\Users\你的用户名\.codex\config.toml` 加入（`uv.exe` 路径按实际安装位置修改）：

```toml
[mcp_servers.openfic]
type = "stdio"
command = "C:\\ProgramData\\miniconda3\\Scripts\\uv.exe"
args = ["run", "--directory", "D:\\program\\openfic-mcp", "openfic-mcp"]
```

保存后重启 Codex，并让 AI 调用 `openfic_health`。若显示 OpenFic 0.9.2 且状态正常，即连接成功。

### 3. 只读、写入与删除

默认是只读模式：

```dotenv
OPENFIC_MCP_READ_ONLY=true
OPENFIC_MCP_WRITE_SCOPES=
```

需要开放某些写入工具时，修改 `.env` 后重启 Codex。例如开放全部现有写入类别：

```dotenv
OPENFIC_MCP_READ_ONLY=false
OPENFIC_MCP_WRITE_SCOPES=chapters,characters,notes,volumes,projects,worldbooks
```

可选类别为：`projects`（项目）、`volumes`（卷）、`chapters`（章节）、`characters`（角色）、`notes`（笔记）、`worldbooks`（世界书）。只有已开放类别的写入工具才会出现。

可删除：章节、角色、笔记、笔记分类、单个世界书条目。每次删除都必须传入 `confirm=true`。不能删除项目、卷，也不能删除整本世界书。

### 4. 让 AI 直接读取项目世界书

为避免 OpenFic 上游接口在缺失时自动创建空世界书，请在 `.env` 显式登记项目和现有世界书的对应关系：

```dotenv
OPENFIC_PROJECT_WORLDBOOKS={"项目ID":"world_info_id"}
```

重启 Codex 后，AI 可直接调用 `read_project_worldbook(project_id)`，不需要提供 `world_info_id`，并会读取世界书与全部条目正文。

### 5. 全部工具（英文名 / 中文用途）

| 分类 | 工具 |
| --- | --- |
| 系统 | `openfic_health` / 检查 OpenFic 状态与版本 |
| 项目 | `list_projects` / 列出项目；`get_project` / 项目详情；`get_project_summary` / 项目统计；`create_project` / 创建；`update_project` / 修改 |
| 卷 | `list_volumes` / 列出卷；`get_volume` / 卷详情；`create_volume` / 创建；`update_volume` / 修改 |
| 章节 | `list_chapters` / 目录；`get_chapter` / 正文；`search_chapters` / 搜索；`create_chapter` / 创建；`update_chapter` / 修改；`move_chapter` / 移动；`delete_chapter` / 删除（需 `confirm=true`） |
| 摘要 | `list_chapter_summaries` / 章节摘要；`list_long_term_summaries` / 区间摘要 |
| 角色 | `list_characters` / 列表；`get_character` / 详情；`search_characters` / 搜索；`create_character` / 创建；`update_character` / 修改；`delete_character` / 删除（需 `confirm=true`） |
| 笔记 | `list_notes` / 笔记分类树；`get_note` / 正文；`search_notes` / 搜索；`create_note` / 创建；`update_note` / 修改；`create_note_category` / 创建分类；`update_note_category` / 重命名分类；`delete_note` / 删除笔记（需 `confirm=true`）；`delete_note_category` / 删除分类（需 `confirm=true`） |
| 世界书 | `get_worldbook` / 按 ID 读取信息；`read_project_worldbook` / 按项目读取完整世界书；`list_worldbook_entries` / 条目列表；`get_worldbook_entry` / 条目正文；`search_worldbook_entries` / 搜索；`create_worldbook_entry` / 创建；`update_worldbook_entry` / 修改；`delete_worldbook_entry` / 删除单条（需 `confirm=true`） |

### 6. Docker 与桌面版 OpenFic

Docker/飞牛部署时，`OPENFIC_BASE_URL` 填写已映射的 OpenFic 地址，例如 `http://192.168.31.30:10086`。仓库内的 [compose.mcp.yml](compose.mcp.yml) 用于构建 **stdio** MCP 容器，适合由支持 MCP 的宿主启动；它不是需要暴露端口的常驻服务。

桌面版 OpenFic 可以使用：MCP 与桌面端只要连接同一个后端即可编辑同一份数据。桌面端若启动本机后端，端口可能每次变化，需要更新 `OPENFIC_BASE_URL` 并重启 Codex；桌面端和 MCP 共用 NAS/Docker 后端更稳定。

不要把可选 HTTP MCP 传输暴露到局域网或公网，它没有认证机制；请优先使用默认 `stdio`。

### 7. 检查与排错

```powershell
cd D:\program\openfic-mcp
.\scripts\check-openfic.ps1
uv run ruff check .
uv run mypy src
uv run pytest
```

| 问题 | 处理方式 |
| --- | --- |
| `openfic_health` 无法连接 | 检查 OpenFic 是否启动、地址和端口是否正确；访问局域网 IP 时设为 `OPENFIC_ALLOW_NON_LOOPBACK=true`。 |
| 客户端没有工具 | 检查 Codex 配置路径，然后重启客户端。 |
| 没有写入工具 | 设置 `OPENFIC_MCP_READ_ONLY=false`，加入所需 scope，重启客户端。 |
| 删除被拒绝 | 使用正确 ID，并传入 `confirm=true`。 |
| 更新章节冲突 | 先重新读取章节，再将最新 `updated_at` 作为 `expected_updated_at` 传入。 |
| AI 不能按项目读取世界书 | 设置 `OPENFIC_PROJECT_WORLDBOOKS` 映射并重启客户端。 |

请勿提交 `.env`；它可能包含局域网地址和你的本地权限选择。可提交的配置模板是 `.env.example`。
