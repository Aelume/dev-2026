# 修复报告

## 项目概述

这是一个基于 `FastAPI + PostgreSQL` 的任务服务，提供健康检查、任务列表、任务创建和任务状态更新接口。

本次修复重点：

- 修复 Docker Compose 中 API 容器连接数据库的配置问题
- 补全环境变量模板
- 增强任务创建参数校验
- 增强任务状态更新接口的路径参数校验
- 整理路由层响应模型转换方式
- 通过本地测试和 Docker Compose 接口验证

## 配置问题修复

### 数据库主机名不一致

排查 `docker-compose.yml`、`.env.example` 和 `app/config.py` 时发现，数据库服务在 Compose 中的服务名是 `db`，应用默认配置和环境变量模板也使用 `db`，但 API 服务环境变量中原来写的是 `DATABASE_HOST=postgres`。

在 Docker Compose 网络中，容器之间应使用服务名访问。当前 Compose 文件里没有名为 `postgres` 的服务，因此 API 容器可能无法正确连接数据库。

修复文件：

- `docker-compose.yml`

修复后：

```yaml
DATABASE_HOST: ${DATABASE_HOST:-db}
```

这样默认使用 `db`，同时仍允许通过 `.env` 覆盖。

### 环境变量模板不完整

`app/config.py` 和 `docker-compose.yml` 都使用了 `DATABASE_NAME`，但 `.env.example` 原来没有提供该变量。

修复文件：

- `.env.example`

新增：

```env
DATABASE_NAME=task_service
```

## Python 功能修复

### 任务标题和描述校验

修复文件：

- `app/schemas.py`

原来的 `TaskCreate.title` 只检查最小长度，无法拒绝 `"   "` 这种空白标题。

修复后：

- `title` 会先执行 `strip()`
- 空白标题会被转换为空字符串，再由 `min_length=1` 拒绝
- `description` 会先执行 `strip()`
- 空白描述会转为 `None`

这样可以避免创建没有实际标题的任务。

### 任务 ID 参数校验

修复文件：

- `app/api/tasks.py`

原来的 `task_id` 只声明为 `int`，`0` 或负数也会进入业务逻辑。任务 ID 来自数据库自增主键，应该从 `1` 开始。

修复后：

```python
task_id: Annotated[int, Path(ge=1)]
```

非法 ID 会在 FastAPI 参数校验阶段返回 `422`。

### 响应模型转换整理

修复文件：

- `app/schemas.py`
- `app/api/tasks.py`

原路由中通过 `task.__dict__` 构造响应模型。这个写法依赖对象内部结构，可维护性较弱。

修复后在 `TaskRead` 中启用：

```python
model_config = ConfigDict(from_attributes=True)
```

并在路由中统一使用 `_to_task_read()` 转换响应对象。这样 Pydantic 会直接从对象属性解析数据，代码也更集中。

### 状态值传递更明确

修复文件：

- `app/api/tasks.py`

更新任务状态时，路由层显式传递 `payload.status.value` 给 CRUD 层，保证数据库操作接收到的是稳定的字符串值。

## 本地测试验证

本地使用 Windows conda 创建 Python 3.11 环境进行测试。

使用命令：

```bash
conda create -n task-service-local python=3.11
conda activate task-service-local
pip install -r requirements.txt
pytest tests
```

测试结果：

```text
collected 10 items

tests\test_health.py ..      [ 20%]
tests\test_schemas.py ...    [ 50%]
tests\test_tasks.py .....    [100%]

10 passed in 0.05s
```

说明：

Windows 当前全局 Python 是 3.14，和项目要求的 Python 3.11+ 不完全匹配；因此使用 conda 创建了独立的 Python 3.11 测试环境。

## Docker Compose 验证

在 WSL 中使用 Docker Compose 启动服务。

使用命令：

```bash
cp .env.example .env
docker compose up --build
```

启动结果：

- API 镜像构建成功
- PostgreSQL 容器启动成功
- API 容器启动成功
- PostgreSQL 日志显示可以接受连接
- Uvicorn 日志显示 `Application startup complete`
- 服务运行在 `http://0.0.0.0:8000`

## 接口验证

### 健康检查

```bash
curl http://localhost:8000/health
```

结果：

```json
{"status":"ok"}
```

### 查询任务列表

```bash
curl http://localhost:8000/tasks
```

结果：返回 `tasks` 列表，HTTP 状态为 `200 OK`。

### 创建任务

```bash
curl -X POST http://localhost:8000/tasks
```

请求体：

```json
{"title":"Read docs","description":"Start here"}
```

结果：创建成功，HTTP 状态为 `201 Created`，返回任务状态为 `pending`。

### 更新任务状态

```bash
curl -X PATCH http://localhost:8000/tasks/1/status
```

请求体：

```json
{"status":"done"}
```

结果：更新成功，HTTP 状态为 `200 OK`，返回任务状态为 `done`。

### 空白标题校验

```bash
curl -i -X POST http://localhost:8000/tasks
```

请求体：

```json
{"title":"   "}
```

结果：HTTP 状态为 `422 Unprocessable Entity`。

### 非法任务 ID 校验

```bash
curl -i -X PATCH http://localhost:8000/tasks/0/status
```

请求体：

```json
{"status":"done"}
```

结果：HTTP 状态为 `422 Unprocessable Entity`，错误信息提示 `task_id` 需要大于等于 `1`。

## 验证截图

Docker Compose 启动成功截图：

![Docker Compose 启动成功](assets/docker-compose-success.png)

接口调用与边界校验截图：

![接口调用与边界校验成功](assets/api-validation-success.png)

## 总结

本次在现有结构上修正配置和接口边界问题。配置层保证 API 容器能按 Compose 服务名连接 PostgreSQL；Python 层补上了任务标题、任务 ID 和响应转换的细节；最后通过本地 pytest 和 Docker Compose 接口调用完成验证。
