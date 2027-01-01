# fast-api

FastAPI 示例项目，uv 管理依赖，内置 GitLab CI/CD（手动确认部署：校验 → 测试 → 构建推送 Nexus → GitOps → ArgoCD）。

## 目录结构

```
app/
├── main.py          # FastAPI 应用工厂
├── api/routes.py    # 路由：health / current-time / current-date（统一 {code, msg, data} 响应）
└── core/config.py   # 配置（pydantic-settings，支持 APP_ 前缀环境变量 / .env）
tests/test_api.py    # 接口测试
main.py              # 本地开发入口（PyCharm 可直接运行）
pyproject.toml       # 项目元数据 + 直接依赖（含 dev 依赖组）+ ruff/pytest 配置
uv.lock              # 完整依赖锁（uv 自动生成，勿手改，须提交）
Dockerfile           # 生产镜像（uv sync --no-dev）
.github/workflows/ci-cd.yml  # GitHub Actions CI/CD
.pre-commit-config.yaml  # Git 钩子规则（随仓库共享）
```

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
