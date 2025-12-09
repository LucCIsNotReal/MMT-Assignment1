import socket
import json
import threading
import time
import argparse
from daemon import *

TRACKER_IP = '0.0.0.0'
TRACKER_PORT = 8000
CLIENT_IP = '0.0.0.0'

# Hard-coded test accounts
TEST_ACCOUNTS = {
    'a': '123',
    'b': '123',
    'c': '123',
    'd': '123',
}

peer_main = {
    'username' : None,
    'ip' : None,
    'port' : None
}

peer_cache = {}
channel_cache = {}
cache_lock = threading.Lock()
received_messages_lock = threading.Lock()
received_messages = []

def do_POST(host, port, path, result, timeout=1):
    body = json.dumps(result)
    content_length = len(body.encode('utf-8'))
    req = (
        f"POST {path} HTTP/1.1\r\n"
        f"Host: {host}:{port}\r\n"
        f"Content-Type: application/json\r\n"
        f"Content-Length: {content_length}\r\n"
        f"Connection: close\r\n"
        f"\r\n"
        f"{body}"
    )
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect((host, port))
        sock.sendall(req.encode('utf-8'))
        resp = b''
        while True:
            data = sock.recv(1024)
            if not data:
                break
            resp = resp + data
        sock.close()
        parts = resp.split(b'\r\n\r\n', 1)
        if len(parts) < 2:
            return {'status': 'error', 'message': 'Invalid HTTP response'}
        _, resp_body = parts
        try:
            return json.loads(resp_body.decode('utf-8'))
        except Exception:
            return {'status': 'error', 'message': 'Non-JSON response'}
    except Exception as e:
        print(f'[API POST] Error: {e}')
        return {'status': 'error', 'message': str(e)}

def do_GET(host, port, path, timeout=1):
    req = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {host}:{port}\r\n"
        f"Connection: close\r\n"
        f"\r\n"
    )
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect((host, port))
        sock.sendall(req.encode('utf-8'))
        resp = b""
        while True:
            data = sock.recv(1024)
            if not data:
                break
            resp = resp + data
        sock.close()
        parts = resp.split(b'\r\n\r\n', 1)
        if len(parts) < 2:
            return {'status': 'error', 'message': 'Invalid HTTP response'}
        _, resp_body = parts
        try:
            return json.loads(resp_body.decode('utf-8'))
        except Exception:
            return {'status': 'error', 'message': 'Non-JSON response'}
    except Exception as e:
        print(f'[API GET] Error: {e}')
        return {'status': 'error', 'message': str(e)}

def parse_form(body):
    credentials = {}
    if body:
        for pair in body.split('&'):
            if '=' in pair:
                key, val = pair.split('=', 1)
                credentials[key] = val.replace('+', ' ').replace('%20', ' ')
    return credentials

def p2p_listener(p2p_sock):
    listen_port = p2p_sock.getsockname()[1]
    try:
        p2p_sock.listen(5)
        print(f"[P2P Server] Listening at {listen_port}")
        while True:
            conn, addr = p2p_sock.accept()
            with conn:
                data = b''
                while True:
                    chunk = conn.recv(1024)
                    if not chunk:
                        break
                    data += chunk
                if data:
                    try:
                        msg_data = json.loads(data.decode('utf-8'))
                        sender = msg_data.get('from', 'Unknown')
                        message = msg_data.get('message', '')
                        with received_messages_lock:
                            received_messages.append({'from': sender, 'message': message})
                    except json.JSONDecodeError:
                        print(f"[P2P Server] Error from {addr}")
    except Exception as e:
        print(f"[P2P Server] Error: {e}")
    finally:
        try: p2p_sock.close()
        except: pass

def _update_peer_cache():
    global peer_cache
    try:
        peer_data = do_GET(TRACKER_IP, TRACKER_PORT, '/get-list')
        
        if peer_data.get('status') == 'error':
            print(f"[Cache] Failed to update peer cache: {peer_data.get('message')}")
            return
            
        if peer_data.get('peers') is not None:
            with cache_lock:
                peer_cache.clear()
                peer_cache.update(peer_data.get('peers', {}))
        else:
            print("[Cache] Missing 'peers'")
            
    except Exception as e:
        print(f"[Cache] Error: {e}")

def _update_channel_cache():
    global channel_cache
    try:
        channel_data = do_GET(TRACKER_IP, TRACKER_PORT, '/get-channel-list')
        
        if channel_data.get('status') == 'error':
            print(f"[Cache] Failed to update: {channel_data.get('message')}")
            return
            
        if channel_data.get('channel_list') is not None:
            with cache_lock:
                channel_cache.clear()
                channel_cache.update(channel_data.get('channel_list', {}))
        else:
            print("[Cache] Missing 'channel_list'")
            
    except Exception as e:
        print(f"[Cache] Error {e}")
    
def cache_updater_thread():
    while True:
        if peer_main.get('username'):
            _update_peer_cache()
            time.sleep(1) 
            _update_channel_cache()
        time.sleep(29)


def create_chatapp(tracker_ip, tracker_port, client_ip, ui_port):
    app = WeApRous()

    @app.route('/chat', methods=['GET'])
    def home_or_login(headers, body, cookies):
        try:
            if peer_main.get('username'):
                return {
                    'status_code' : 200,
                    'path' : '/chat.html'
                }
            else:
                return {
                    'status_code' : 200,
                    'path' : '/login.html'
                }
        except Exception as e:
            print(f"ERROR /chat/ (GET): {e}")
            return {'status_code': 500, 'body' : str(e)}

    @app.route('/login', methods=['POST'])
    def login(headers, body, cookies):
        try:
            data = parse_form(body)
            username = data.get('username')
            password = data.get('password')
            
            # Check local test accounts first
            if username in TEST_ACCOUNTS and password == TEST_ACCOUNTS[username]:
                print(f"[Login] User '{username}' logged in with local account")
                tracker_response_login = {'status': 'success', 'message': 'Login successful'}
            else:
                # Fall back to tracker server
                tracker_response_login = do_POST(tracker_ip, tracker_port, '/login', {'username': username, 'password': password})
            
            if tracker_response_login.get('status') == 'success':
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind(('0.0.0.0', 0))
                port = sock.getsockname()[1]
                
                peer_main['username'] = username
                peer_main['port'] = port
                peer_main['ip'] = client_ip
                
                data_to_send_json_submit = {
                    'username': username,
                    'ip': client_ip,
                    'port': port
                }
                tracker_response_submit = do_POST(tracker_ip, tracker_port, '/submit-info', data_to_send_json_submit)
                if tracker_response_submit.get('status') != 'success':
                    raise Exception(f"Submit error: {tracker_response_submit.get('message')}")

                listener_thread = threading.Thread(target=p2p_listener, args=(sock,), daemon=True)
                listener_thread.start()
                
                try:
                    _update_peer_cache()
                    _update_channel_cache()
                except Exception as e:
                    print(f"Error: {e}")
                
                return {
                    'status_code' : 302,
                    'headers': {'Location': '/chat'},
                    'body' : '',
                }
            else:
                message = tracker_response_login.get('message', 'Login failed')
                print(f"[Peer] Login failed: {message}")
                return {
                    'status_code' : 302,
                    'headers': {'Location': '/chat'},
                    'body' : '',
                }
        except Exception as e:
            print(f"Error /login/ (POST): {e}")
            return {
                'status_code' : 302,
                'headers': {'Location': '/chat'},
                'body' : '',
            }

    @app.route('/get-list', methods=['GET'])
    def get_list(headers, body, cookies):
        try:
            current_list = {}
            with cache_lock:
                current_list = peer_cache.copy()
                
            my_username = peer_main.get('username')
            if my_username and my_username in current_list:
                del current_list[my_username]
                
            return {
                'status_code' : 200,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'peers' : current_list})
            }
        except Exception as e:
            print(f"Error /get-list/: {e}")
            return {
                'status_code' : 500,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'status': 'error', 'message': str(e)})
            }
        
    @app.route('/update-cache-now', methods=['GET'])
    def update_cache_now(headers, body, cookies):
        try:
            _update_peer_cache()
            _update_channel_cache()
            return {
                'status_code' : 200,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'status': 'ok', 'message': 'Cache updated'})
            }
        except Exception as e:
            print(f"Error /update-cache-now/: {e}")
            return {
                'status_code' : 500,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'status': 'error', 'message': str(e)})
            }

    @app.route('/send-peer', methods=['POST'])
    def send_peer(headers, body, cookies):
        data = json.loads(body)
        message = data.get('message')
        username = data.get('username')
        
        with cache_lock:
            all_peers = peer_cache.copy()
            
        if username not in all_peers:
            return {
                'status_code': 404, 
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'status': 'error', 'message': f'Peer is not in: {username}'})
            }
            
        target_info = all_peers[username]
        target_ip = target_info.get('ip')
        target_port = int(target_info.get('port'))
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as p2p_client_sock:
                p2p_client_sock.settimeout(3)
                p2p_client_sock.connect((target_ip, target_port))
                msg_payload = {
                    'from': peer_main.get('username'),
                    'message': message
                }
                p2p_client_sock.sendall(json.dumps(msg_payload).encode('utf-8'))
            
            return {
                'status_code' : 200,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'status' : 'sent', 'message' : f'Sent message to {username}'})
            }
        except Exception as e:
            return {
                'status_code' : 500,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'status' : 'error', 'message' : str(e)})
            }
    
    @app.route('/broadcast-peer', methods=['POST'])
    def broadcast_peer(headers, body, cookies):
        data = json.loads(body)
        message = data.get('message')
        channel_name = data.get('channel_name')
        members = []
        with cache_lock:
            members = channel_cache.get(channel_name, [])
        
        if not members:
             return {
                'status_code' : 404,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'status' : 'error', 'message' : f'Channel "{channel_name}" is not found'})
            }
            
        with cache_lock:
            all_peers = peer_cache.copy()
            
        sent_count = 0
        errors = []
        for username in members:
            if username == peer_main.get('username'):
                continue
            if username not in all_peers:
                errors.append(f"Peer is not in: {username}")
                continue
            try:
                target_info = all_peers[username]
                target_ip = target_info.get('ip')
                target_port = int(target_info.get('port'))
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as p2p_client_sock:
                    p2p_client_sock.settimeout(2)
                    p2p_client_sock.connect((target_ip, target_port))
                    msg_payload = {
                        'from': f"{peer_main.get('username')} ({channel_name})",
                        'message': message
                    }
                    p2p_client_sock.sendall(json.dumps(msg_payload).encode('utf-8'))
                sent_count += 1
            except Exception as e:
                errors.append(f"Error send to {username}: {str(e)}")
                
        return {
            'status_code' : 200,
            'headers': {'Content-Type': 'application/json'},
            'body' : json.dumps({
                'status': 'success',
                'message' : f'Broadcasted to channel {channel_name}',
                'sent' : sent_count,
                'errors' : errors
            })
        }
    
    @app.route('/get-channel-list-api', methods=['GET'])
    def get_channel_list_api(headers, body, cookies):
        try:
            with cache_lock:
                channels = channel_cache.copy()
            return {
                'status_code' : 200,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'channels': channels})
            }
        except Exception as e:
            print(f"Error /get-channel-list-api/: {e}")
            return {
                'status_code' : 500,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'status': 'error', 'message': str(e)})
            }
    
    @app.route('/create-channel', methods=['POST'])
    def create_channel(headers, body, cookies):
        try:
            data = json.loads(body)
            channel_name = data.get('channel_name')
            my_username = peer_main.get('username')
            if not my_username:
                raise Exception("User not logged in")
            peers = [my_username]
            
            tracker_response = do_POST(tracker_ip, tracker_port, '/add-list', {'channel_name': channel_name, 'peers': peers})
            
            if tracker_response.get('status') == 'success':
                try: 
                    _update_channel_cache()
                except: pass

            return {
                'status_code' : 200,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps(tracker_response)
            }
        except Exception as e:
            return {
                'status_code': 500,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'status': 'error', 'message': str(e)})
            }

    @app.route('/get-new-messages', methods=['GET'])
    def get_new_messages(headers, body, cookies):
        global received_messages
        messages_to_send = []
        with received_messages_lock:
            if received_messages:
                messages_to_send = received_messages[:]
                received_messages = []
        return {
            'status_code': 200,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps(messages_to_send)
        }

    return app

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='P2P Chat Peer')
    # Hard-coded default values for easier testing
    parser.add_argument('--ui-port', type=int, default=10000, help='Web UI port (default: 10000)')
    parser.add_argument('--tracker-ip', default='127.0.0.1', help='Tracker server IP (default: 127.0.0.1)')
    parser.add_argument('--tracker-port', type=int, default=8000, help='Tracker server port (default: 8000)')
    parser.add_argument('--client-ip', default='127.0.0.1', help='This client IP (default: 127.0.0.1)')
    
    args = parser.parse_args()

    ui_port = args.ui_port
    TRACKER_IP = args.tracker_ip
    TRACKER_PORT = args.tracker_port
    CLIENT_IP = args.client_ip

    app = create_chatapp(TRACKER_IP, TRACKER_PORT, CLIENT_IP, ui_port)
    updater = threading.Thread(target=cache_updater_thread, daemon=True)
    updater.start()
    app.prepare_address('0.0.0.0', ui_port)
    print(f"[Peer] Web Chat: http://0.0.0.0:{ui_port}/chat")
    app.run()