"""本地开发入口：PyCharm 直接运行，或 python main.py。

生产环境请用：uvicorn app.main:app --host 0.0.0.0 --port 8000
"""

import uvicorn

if __name__ == "__main__":
    # access_log 关闭：请求日志由应用中间件以 JSON 输出，避免 uvicorn 明文重复
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True, access_log=False)
