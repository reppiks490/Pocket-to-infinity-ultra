import socket,threading
s=socket.socket();s.bind(('127.0.0.1',0));s.listen(1);print('port',s.getsockname()[1],flush=True)
import urllib.request
# self connect
c=socket.create_connection(('127.0.0.1',s.getsockname()[1]),timeout=5);print('loopback ok')
