# AI 使用记录

## 怎么用的

拿到项目之后我先通读了一遍目录结构和各文件，心里大概有数哪些地方容易出问题：配置文件之间的变量是否对齐、Pydantic 校验有没有漏洞、路由参数边界之类的。排查方向是我自己定的，但逐行比对比较费眼睛，所以把相关代码贴给 AI 让它帮忙做交叉检查，相当于多一双眼睛扫一遍。

AI 返回了几条疑似问题，我逐个核实后决定哪些值得改、哪些不动。下面分别说明。

## 采纳的修改

**Docker Compose 数据库主机名**

我在对比 `docker-compose.yml` 和 `config.py` 时注意到 `DATABASE_HOST` 的默认值写的是 `postgres`，但 Compose 里数据库服务名叫 `db`。AI 也标记了同一个问题，确认不是我看岔了。改成 `db` 即可。

**.env.example 补全 DATABASE_NAME**

对照代码发现 `config.py` 读了 `DATABASE_NAME`，但 `.env.example` 里漏了这个变量。新使用者 copy 模板后会拿到空值，加上保持模板完整性。

**任务标题空白校验**

`min_length=1` 只检查长度，全空格字符串能通过。我本地用 `"   "` 试了一下确实存进去了，不符合业务语义。加了 `field_validator` 先 strip 再判空，改动集中在 schema 层。

**task_id 路由参数约束**

ID 是自增主键，0 和负数没有对应记录，不做限制只会白跑一次数据库。加 `Path(ge=1)` 让 FastAPI 在参数阶段就返回 422，省一次无效查询。

**响应模型转换**

原来用 `task.__dict__` 构造响应，耦合了对象内部属性名。换成 `model_validate` + `from_attributes` 更安全，也和 Pydantic v2 的惯用写法一致。

## 没采纳的建议

AI 还提了补充边界测试（空白标题、非法 ID 等）。我没加——现有测试覆盖了正常路径，新增的边界逻辑我用 curl 手动验过了，这次优先控制改动范围，后续有需要再补自动化用例。

另外 AI 建议引入额外的静态检查工具。当前 FastAPI + Pydantic + pytest 已经够用，没必要为几行修改多加依赖。

## 验证

本地测试用 conda 建了个 Python 3.11 环境（Windows 全局是 3.14，版本不匹配）：

```bash
conda create -n task-service-local python=3.11
conda activate task-service-local
pip install -r requirements.txt
pytest tests
```

10 个测试全部通过。

Docker Compose 在 WSL 里跑的：

```bash
cp .env.example .env
docker compose up --build
```

启动后用 curl 试了几个接口：

- `GET /health` 返回 `{"status":"ok"}`
- `POST /tasks` 能正常创建
- `PATCH /tasks/1/status` 能更新状态
- `POST /tasks` 传 `{"title":"   "}` 返回 422
- `PATCH /tasks/0/status` 返回 422
