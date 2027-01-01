# fast-api

FastAPI 示例项目，uv 管理依赖，GitHub Actions CI/CD（手动审批部署：校验 → 测试 → 构建推送 GHCR → SSH 更新 k3s）。

## 目录结构（full-stack-fastapi-template 风格分层）

```
app/
├── main.py              # 应用工厂：注册路由（中间件/异常处理在此扩展）
├── api/
│   ├── deps.py          # 公共依赖注入（DB session、当前用户等）
│   └── v1/
│       ├── router.py    # v1 路由汇总
│       ├── health.py    # /health
│       └── time.py      # /current-time、/current-date
├── core/config.py       # 配置（pydantic-settings，APP_ 前缀环境变量 / .env）
├── schemas/             # 接口契约：Response[T] 统一响应、ItemCreate/Update/Out
├── services/            # 业务逻辑（time_service）
├── models/item.py       # ORM 模型（SQLAlchemy 2.0）
├── crud/item.py         # 数据访问层
├── db/session.py        # engine / SessionLocal / Base
└── utils/               # 通用工具
alembic/                 # 数据库迁移（versions/ 内为迁移脚本）
tests/                   # conftest（SQLite 内存库）+ 按模块拆分
main.py                  # 本地开发入口（PyCharm 可直接运行）
pyproject.toml           # 项目元数据 + 直接依赖（含 dev 依赖组）+ ruff/pytest 配置
uv.lock                  # 完整依赖锁（uv 自动生成，勿手改，须提交）
deploy/k8s/fast-api.yaml # k3s 部署清单
Dockerfile               # 生产镜像（uv sync --no-dev）
.github/workflows/ci-cd.yml  # GitHub Actions CI/CD
.pre-commit-config.yaml  # Git 钩子规则（随仓库共享）
```

请求流向：`api（薄路由）→ services（业务）→ crud/models/db（存储，待接入）`，
`schemas` 定义进出契约。新增业务模块：`api/v1/xxx.py` + `schemas/xxx.py` + `services/xxx_service.py`，
并在 `api/v1/router.py` 注册。

## 本地开发

```bash
# 安装 uv（macOS）：brew install uv
uv sync                        # 按 uv.lock 精确同步 .venv（含 dev 依赖）

# 启用 Git 钩子（提交时自动修复+格式化，提交/推送前跑测试，与 CI 一致）
uv run pre-commit install -t pre-commit -t pre-push

uv run python main.py          # 开发模式（热重载），或：
uv run uvicorn app.main:app --reload
```

- API 文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/api/v1/health

```bash
uv run ruff check .            # 代码检查
uv run ruff format .           # 格式化
uv run pytest --cov=app        # 测试 + 覆盖率
uv run pre-commit run --all-files   # 手动跑一遍全部钩子
```

Git 钩子由 pre-commit 框架管理（配置在 `.pre-commit-config.yaml`，随仓库共享）：
commit 时自动 `ruff check --fix` + `ruff format` 暂存文件并跑测试；
push 前再跑一次测试。跳过钩子：`git commit --no-verify` / `git push --no-verify`。

## 依赖管理（uv，完整锁定）

直接依赖声明在 `pyproject.toml`（运行时 `dependencies`，开发 `[dependency-groups].dev`），
`uv.lock` 锁定全部直接+间接依赖，跨平台通用；CI 与 Docker 用 `uv sync --frozen` 安装，100% 复现。

```bash
uv add fastapi==0.171.0        # 加/升级依赖：自动改 pyproject + 更新锁 + 装好
uv add --dev pytest-xdist      # 加开发依赖
uv remove httpx                # 删依赖
uv lock --upgrade-package fastapi   # 只升级某个包的锁定版本
uv sync                        # 本地环境与锁精确同步（多余的包会被移除）
uv run pytest                  # 验证后提交 pyproject.toml + uv.lock
```

## 数据库（MySQL + SQLAlchemy 2.0 + Alembic）

- 库：服务器 MySQL 8.4 的 `fast_api`，专用账号 `fast_api`（仅该库权限）
- 连接：k3s Pod 走 `172.18.0.1:8306`（密码在 k8s Secret `fast-api-db`）；
  本地开发走 SSH 隧道 `127.0.0.1:13306`，配置在本机 `.env`（已 gitignore）
- 测试用 SQLite 内存库（conftest 覆盖 `get_db`），不碰真实库

```bash
# 本地开发先开隧道（保持运行）
ssh -N -L 13306:127.0.0.1:8306 -p 8022 -i ~/.ssh/fast-api-deploy root@47.76.76.98

# 改 models 后生成迁移并应用
uv run alembic revision --autogenerate -m "描述"
uv run alembic upgrade head
uv run alembic current          # 查看当前版本
uv run alembic downgrade -1     # 回滚一步
```

items CRUD 接口：`GET/POST /api/v1/items`、`GET/PATCH/DELETE /api/v1/items/{id}`。
users CRUD 接口：`GET/POST /api/v1/users`、`GET/PATCH/DELETE /api/v1/users/{id}`
（改密/禁用/删除；不能删除当前登录账号；响应不含密码字段）。

**统一分页**（items / users 列表及后续所有列表接口复用）：
- 查询参数：`?page=1&size=10`（page≥1，size 1-100，默认 1/10）
- 响应 data：`{items: [...], total, page, size, pages}`
- 复用组件：`schemas/page.py`（PageParams + Page[T] 泛型）、`crud/base.py paginate()`，
  新列表接口三步接入：crud 调 paginate → 路由 `params: PageParams = Depends()` → `Page.create(...)`

**统一响应格式**：正常与异常一律 `{code, msg, data}`（全局异常处理器 `core/exceptions.py`），
**字段统一驼峰**（schemas 基类 `CamelModel`，如 `createdAt/createdBy`；入参驼峰/下划线都接受）：

**API 入参统一驼峰**：
- 路径参数：`/items/{itemId}`、`/users/{userId}`
- Query 参数：模型别名生效，多词字段用驼峰（如 `pageSize`；现有 `page/size` 单词无差异）
- JSON body：驼峰为准（`isActive` 等），兼容下划线
- 成功：`{code: 200, msg: "Success", data: ...}`
- 业务/HTTP 错误：`{code: <状态码>, msg: <错误信息>, data: null}`（保留 401 的 WWW-Authenticate 头）
- 参数校验失败：`{code: 422, msg: "参数校验失败", data: [校验明细]}`
- 未处理异常：`{code: 500, msg: "服务器内部错误"}`，细节只进日志

## 日志

- **JSON 结构化**输出到 stdout（k3s/Docker 收集），级别 `APP_LOG_LEVEL`（默认 INFO）
- 请求日志字段：`ts / level / logger / msg / rid / method / path / status / durationMs`
  （uvicorn 自带明文 access log 已关闭，避免重复）
- 每个响应带 `X-Request-ID` 头：客户端传入则透传（链路追踪），否则自动生成
- 未处理异常堆栈进日志 `exc` 字段（`app.core.exceptions`），不外泄给调用方
- 后续需要持久化检索时，可上 Loki+Promtail 或阿里云 SLS 采集 stdout，应用无需改动

## 缓存（cashews + Redis）

- 注解式缓存（类 Java `@Cacheable`）：统一注解 `@cached(key=...)`（`core/cache.py`），
  **默认全局前缀 + 全局 TTL**，注解显式传 `prefix=`/`ttl=` 可覆盖
- 写后失效：`await invalidate("items:*")`，自动拼全局前缀
- **key 含用户维度**，防跨用户数据串读；TTL 由 `APP_CACHE_TTL_SECONDS` 控制（默认 60）
- **项目前缀**（多项目共用 Redis 隔离）：`APP_CACHE_PREFIX`，规范 `项目名:环境`，
  本地默认 `fast-api:dev`，k8s 注入 `fast-api:prod`。**所有 key 项目前缀在最前**：
  - 缓存：`fast-api:prod:CACHE:v1:items:list:1:10`（`v1` 为缓存版本段）
  - 限流：`fast-api:prod:LIMITS:LIMITER/<IP或user>/...`
  - 查看本项目：`redis-cli --scan --pattern 'fast-api:prod:*'`
- **缓存版本 bump**：响应结构变更时改 k8s 清单 `APP_CACHE_VERSION`（v1→v2）并 apply，
  旧版本缓存自然全部失效（TTL 兜底），无需改代码重新构建
- **写后失效**：POST/PATCH/DELETE 内 `await cache.delete_match("items:*")` / `"users:*"`
- cashews 装饰器仅支持 async 端点；同步 CRUD 经 `anyio.to_thread.run_sync` 执行
- Redis：服务器本机 `127.0.0.1:6379` + docker 网关 `172.18.0.1:6379`（k3s 用），**不暴露公网**；
  本地开发走 SSH 隧道 `-L 6379:127.0.0.1:6379`，密码在 `.env` / k8s Secret `fast-api-redis`
- `APP_CACHE_ENABLED=false` 或测试环境自动退化为进程内存缓存

```bash
# 本地开发隧道（MySQL + Redis）
ssh -N -L 3306:127.0.0.1:3306 -L 6379:127.0.0.1:6379 -p 8022 -i ~/.ssh/fast-api-deploy root@47.76.76.98
```

## 跨域（CORS）

- 应用层 `CORSMiddleware`，**最外层中间件**（预检先于认证/限流，错误响应也带 CORS 头）
- 白名单配置 `APP_CORS_ORIGINS`（JSON 数组）：本地默认放行 `localhost:5173/3000`，
  线上 k8s 注入前端正式域名；**不使用 `*` 通配**（JWT 场景安全要求）
- 允许头：Authorization / Content-Type / X-Request-ID；暴露头：X-Request-ID / Retry-After；预检缓存 600s
- 前端与 API 同域（都走 fast-api.batx.asia）时无需 CORS；跨域才需要把前端域名加白名单

## 接口限流（slowapi + Redis）

| 接口 | 限额 | 维度 |
| --- | --- | --- |
| POST /auth/login | 5 次/分钟 | IP（防暴力破解） |
| 写接口 POST/PATCH/DELETE | 30 次/分钟 | 用户 |
| 读接口 GET | 120 次/分钟 | 用户 |
| 全局兜底（SlowAPIMiddleware） | 60 次/分钟 | IP |

- 超限返回 **429 统一格式** `{code:429, msg:"请求过于频繁...", data:{retryAfter:60}}` + `Retry-After` 头
- 真实 IP 取 `X-Forwarded-For` 第一跳（流量经 OpenResty 反代）
- 计数 key 走项目前缀：`fast-api:环境:ratelimit:...`；Redis 故障时 fail-open 不影响业务
- 开关 `APP_RATE_LIMIT_ENABLED`（默认开）；注解：`@limiter.limit("5/minute", key_func=...)`

## 审计字段规范（所有表强制）

- 新模型**必须**继承 `AuditMixin`（`app/models/base.py`）：
  `class Xxx(AuditMixin, Base)` 即获得 `created_at/updated_at/created_by/updated_by`
- 时间字段数据库自动维护；操作人由 SQLAlchemy `before_flush` 事件**自动填充**
  （`app/db/audit.py`），来源为认证后写入请求上下文的用户 ID，CRUD 无需手工传参
- 脚本/后台任务等无登录上下文的写入，操作人为 NULL
- 表结构变更走 Alembic：`uv run alembic revision --autogenerate -m "..."` + `upgrade head`

## 认证（JWT）

- 除 `/health` 和 `/auth/login` 外，所有接口需 `Authorization: Bearer <token>`
- `POST /api/v1/auth/login`（JSON：`{username, password}`）→ 统一包装返回
  `{code, msg, data: {accessToken, tokenType}}`，token 有效期 30 分钟（HS256）
- 密码哈希 Argon2（pwdlib）；密钥 `APP_SECRET_KEY`（本地 .env / k8s Secret `fast-api-auth`）
- 审计字段 `created_by/updated_by` 由 `get_current_user_id` 解析 JWT 自动填充
- **免参取当前用户**：路由级守卫认证后写入请求上下文，业务代码任意位置
  `from app.core.context import current_user_id` 直接调用（类 Java SecurityContextHolder），
  端点无需声明用户参数；审计填充、限流按用户计数同用此上下文
- 无注册接口，用户用管理脚本创建：

```bash
uv run python -m scripts.create_user <username> <password>
# 初始管理员 admin，密码见本机 .env 注释（首次登录后请修改）
```

Swagger 调试：/docs → 调 login 拿到 `data.accessToken` → 右上 **Authorize** 粘贴 token → 之后请求自动带 Bearer 头。
所有接口（含登录）统一 `{code, msg, data}` 包装 + 驼峰字段，无例外。

## GitHub Actions CI/CD

工作流 `.github/workflows/ci-cd.yml`，三个作业：**check → build → deploy**

| 作业 | 内容 | 说明 |
| --- | --- | --- |
| check | uv sync + ruff 校验 + pytest 覆盖率 | 每次 push / 手动触发 |
| build | 构建 Docker 镜像推送 GHCR（ghcr.io） | main / tag，使用内置 GITHUB_TOKEN，无需配置凭据 |
| deploy | SSH 到服务器：kubectl 更新 k3s 镜像 → 滚动发布 → 健康检查 | `environment: production` 审批闸门 |

### 启用手动审批

仓库 **Settings → Environments → New environment** 创建 `production`，
勾选 **Required reviewers** 添加审批人。此后 deploy 作业自动暂停，
在 Actions 运行页面点 **Review deployments** 批准后才执行。

### 部署配置（Settings → Secrets and variables → Actions → Secrets）

| Secret | 说明 |
| --- | --- |
| `SSH_HOST` | 服务器公网 IP / 域名 |
| `SSH_USER` | SSH 用户名 |
| `SSH_PRIVATE_KEY` | 部署私钥（对应公钥放服务器 `~/.ssh/authorized_keys`） |
| `SSH_PORT` | 可选，默认 22 |

运行时为 k3s `deployment/fast-api`（NodePort 31883，清单在 `deploy/k8s/fast-api.yaml`），
域名 `fast-api.batx.asia` 经 OpenResty 反代到 31883。GHCR 镜像为 public，k3s 直接拉取。
部署失败（滚动发布超时或健康检查不过）作业标红并打印 Pod 日志；
回滚：`kubectl rollout undo deployment/fast-api`，或对旧提交 Re-run 部署作业。

### 本地验证 Docker 镜像

```bash
docker build -t fast-api .
docker run --rm -p 8000:8000 fast-api
curl http://127.0.0.1:8000/api/v1/health
```
