# Hubstudio Facebook 状态检查

使用 Hubstudio 已有环境和 Playwright CDP 观察 Facebook 页面登录状态。

使用 Python 3.12 安装 `requirements.txt`。将 `config.example.yaml` 复制为 `config.yaml`，填写本机 Hubstudio API 端口和目标环境 ID，然后运行 `python main.py --config config.yaml`。程序打印页面状态和核验证据。浏览器保留打开。
