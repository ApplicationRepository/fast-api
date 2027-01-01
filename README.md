# fast-api

FastAPI 示例项目，内置 GitLab CI/CD 流水线（lint → test → build → deploy）。

## 目录结构

```
app/
├── main.py          # FastAPI 应用工厂
├── api/routes.py    # 路由：健康检查 + items 示例 CRUD（内存存储）
└── core/config.py   # 配置（pydantic-settings，支持 APP_ 前缀环境变量 / .env）
tests/test_api.py    # 接口测试
main.py              # 本地开发入口（PyCharm 可直接运行）
Dockerfile           # 生产镜像
.gitlab-ci.yml       # CI/CD 流水线
```

## 本地开发

```bash
.venv/bin/pip install -r requirements-dev.txt

# 启用 Git 钩子（提交时自动修复+格式化，提交/推送前跑测试，与 CI 一致）
.venv/bin/pre-commit install -t pre-commit -t pre-push

python main.py                 # 开发模式（热重载），或：
.venv/bin/uvicorn app.main:app --reload
```

- API 文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/api/v1/health

```bash
.venv/bin/ruff check .         # 代码检查
.venv/bin/ruff format .        # 格式化
.venv/bin/pytest --cov=app     # 测试 + 覆盖率
.venv/bin/pre-commit run --all-files   # 手动跑一遍全部钩子
```

Git 钩子由 pre-commit 框架管理（配置在 `.pre-commit-config.yaml`，随仓库共享）：
commit 时自动 `ruff check --fix` + `ruff format` 暂存文件并跑测试；
push 前再跑一次测试。跳过钩子：`git commit --no-verify` / `git push --no-verify`。

## 依赖管理（完整锁定）

直接依赖写在 `requirements.in` / `requirements-dev.in`（`==` 固定版本），
用 pip-tools 编译出含**全部间接依赖**的锁文件 `requirements.txt` / `requirements-dev.txt`，
Docker 构建与 CI 直接安装锁文件，任何环境 100% 复现。

```bash
# 升级依赖：改 .in 里的版本号，然后重新编译两个锁文件
.venv/bin/pip-compile requirements.in -o requirements.txt --strip-extras --no-header --no-annotate --no-emit-index-url
.venv/bin/pip-compile requirements-dev.in -o requirements-dev.txt --strip-extras --no-header --no-annotate --no-emit-index-url
.venv/bin/pip install -r requirements-dev.txt   # 同步本地环境
.venv/bin/pytest                                # 验证后提交 .in 与锁文件
```

## GitLab CI/CD

### 流水线阶段

| 阶段 | 内容 | 触发条件 |
| --- | --- | --- |
| lint | ruff 检查 + 格式校验 | 每次 push |
| test | pytest + 覆盖率（GitLab MR 内显示） | 每次 push |
| build | 构建 Docker 镜像，推送到 GitLab Container Registry | main 分支 / tag |
| deploy | SSH 到目标服务器拉镜像并重启容器 | main 分支，**手动触发** |

### 接入步骤

1. 在 GitLab 上新建空项目，把本仓库推上去：

   ```bash
   git remote add origin git@gitlab.com:<你的命名空间>/fast-api.git
   git push -u origin main
   ```

2. lint / test / build 使用 gitlab.com 共享 Runner 即可直接跑通；
   自建 GitLab 需确保有带 `docker` 标签能力的 Runner（build 阶段用 dind）。
3. 镜像推送到项目自带的 Container Registry（`Settings → Packages & Registries` 确认已启用），
   无需额外配置凭据，CI 内置 `CI_REGISTRY_*` 变量。
4. **部署阶段**需要在 `Settings → CI/CD → Variables` 配置：

   | 变量 | 说明 |
   | --- | --- |
   | `SSH_PRIVATE_KEY` | 部署私钥（勾选 Protected / Masked） |
   | `DEPLOY_HOST` | 目标服务器地址 |
   | `DEPLOY_USER` | SSH 用户名 |

   目标服务器需已安装 Docker。不用 SSH 部署的话，改写 deploy 阶段即可
   （如 K8s `kubectl set image`、云厂商 CLI 等）。

### 本地验证 Docker 镜像

```bash
docker build -t fast-api .
docker run --rm -p 8000:8000 fast-api
curl http://127.0.0.1:8000/api/v1/health
```
