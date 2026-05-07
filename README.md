# FastAPI + PostgreSQL Task Service

一个基于 FastAPI 和 PostgreSQL 的任务服务，提供任务创建、任务列表查询、任务状态更新和健康检查接口。

## 技术栈

- Python 3.11+
- FastAPI
- PostgreSQL
- psycopg
- Docker
- Docker Compose
- pytest

## 目录结构

```text
.
├── app/
│   ├── api/
│   ├── config.py
│   ├── crud.py
│   ├── db.py
│   ├── main.py
│   ├── models.py
│   └── schemas.py
├── assets/
├── tests/
├── .env.example
├── Dockerfile
├── ai-usage.md
├── docker-compose.yml
├── report.md
└── requirements.txt
```

## 配置

复制环境变量模板：

```bash
cp .env.example .env
```

默认配置适用于 Docker Compose：

```env
APP_HOST=0.0.0.0
APP_PORT=8000
POSTGRES_USER=task_user
POSTGRES_PASSWORD=task_password
DATABASE_HOST=db
DATABASE_PORT=5432
DATABASE_NAME=task_service
```

## Docker Compose 启动

```bash
docker compose up --build
```

服务启动后访问：

- `GET http://localhost:8000/health`
- `GET http://localhost:8000/tasks`

## 本地测试

使用 conda 创建 Python 3.11 测试环境：

```bash
conda create -n task-service-local python=3.11
conda activate task-service-local
pip install -r requirements.txt
pytest tests
```

## API

### Health Check

```http
GET /health
```

响应示例：

```json
{"status":"ok"}
```

### List Tasks

```http
GET /tasks
```

响应示例：

```json
{
  "tasks": []
}
```

### Create Task

```http
POST /tasks
Content-Type: application/json

{
  "title": "Read docs",
  "description": "Start here"
}
```

任务标题会去除首尾空白，空白标题会返回 `422`。

### Update Task Status

```http
PATCH /tasks/{task_id}/status
Content-Type: application/json

{
  "status": "done"
}
```

`task_id` 必须大于等于 `1`。任务状态可选值：

- `pending`
- `in_progress`
- `done`
