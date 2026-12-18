import uvicorn

from .server import app

uvicorn.run(app, host="0.0.0.0", port=8001, access_log=False)
