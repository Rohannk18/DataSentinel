from threading import Thread
from waitress import serve
from app import app, watch
Thread(target=watch,daemon=True).start()
serve(app,host="0.0.0.0",port=7843,max_request_body_size=12*1024**2)
