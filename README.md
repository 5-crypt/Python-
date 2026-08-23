# Python REST API 自动化测试框架

这是简历中项目描述对应的可运行实体，使用 `pytest + requests`，并提供一个进程内 HTTP 服务作为确定性的示例被测服务，因此无需依赖外部网络。

## 运行

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
pytest -q
```

## 结构

- `api_framework/client.py`：复用 `requests.Session` 的 HTTP Client，统一处理 URL、超时、响应解码、状态与耗时日志；`ApiResponse` 提供链式状态码和 JSON 字段断言。
- `api_framework/config.py`：通过 `API_BASE_URL`、`API_TIMEOUT`、`API_LOG_LEVEL` 环境变量隔离配置。
- `tests/conftest.py`：session 级服务和 client fixture；服务覆盖成功、校验失败和资源不存在场景。
- `tests/test_users_api.py`：正常、异常、边界用例，以及 fixture、参数化、状态码和 JSON 断言示例。

接入真实服务时，只需把 `api_server` fixture 替换为 `ApiClient(settings.base_url)`，业务用例无需改动。

