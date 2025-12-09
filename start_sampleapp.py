import json
import socket
import argparse
from daemon import *

PORT = 8000
account = {
    'a' : '123',
    'b' : '123',
    'c' : '123',
    'd' : '123',
}
peer_list = {}
channel_list = {}

app = WeApRous()
    
@app.route('/login', methods=['POST'])
def login(headers, body, cookies):
    try:
        data = json.loads(body)
        username = data.get('username')
        password = data.get('password')
        
        if username in account and password == account.get(username):
            return {
                'status_code' : 200,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'status': 'success', 'message': 'Login successful'})
            }
        else:
            return {
                'status_code' : 401,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'status': 'error', 'message': 'Invalid credentials'})
            }
    except Exception as e:
        print(f"ERROR /login/: {e}")
        return {
            'status_code': 500,
            'headers': {'Content-Type': 'application/json'},
            'body' : json.dumps({'status': 'error', 'message': str(e)})
        }

@app.route('/submit-info', methods=['POST'])
def submit_info(headers, body, cookies):
    try:
        peer = json.loads(body) 
        username = peer.get('username') 
        ip = peer.get('ip')
        port = peer.get('port')
        
        if not username or not ip or not port:
            return {
                'status_code': 400,
                'headers': {'Content-Type': 'application/json'},
                'body' : json.dumps({'status': 'error', 'message': 'Missing username, ip, or port'})
            }
            
        peer_list[username] = {
            'ip' : ip,
            'port' : int(port)
        }        
        return {
            'status_code' : 200,
            'headers': {'Content-Type': 'application/json'},
            'body' : json.dumps({'status': 'success', 'message': 'Submit successful'})
        }
    except Exception as e:
        print(f"ERROR /submit-info/: {e}")
        return {
            'status_code': 500,
            'headers': {'Content-Type': 'application/json'},
            'body' : json.dumps({'status': 'error', 'message': str(e)})
        }

@app.route('/get-list', methods=['GET'])
def get_list(headers, body, cookies):
    try:
        return {
            'status_code' : 200,
            'headers': {'Content-Type': 'application/json'},
            'body' : json.dumps({'peers': peer_list})
        }
    except Exception as e:
        print(f"ERROR /get-list/: {e}")
        return {
            'status_code': 500,
            'headers': {'Content-Type': 'application/json'},
            'body' : json.dumps({'status': 'error', 'message': str(e)})
        }
    
@app.route('/add-list', methods=['POST'])
def add_list(headers, body, cookies):
    try:
        data = json.loads(body)
        channel_name = data.get('channel_name')
        peers = data.get('peers', [])
        if not channel_name:
            return {'status_code': 400, 'message': 'Missing channel_name'}
        if channel_name not in channel_list:
            channel_list[channel_name] = []
        for p in peers:
            if p not in channel_list[channel_name]:
                channel_list[channel_name].append(p)
        return {
            'status_code' : 200,
            'headers': {'Content-Type': 'application/json'},
            'body' : json.dumps({
                'status': 'success',
                'channel_name' : channel_name,
                'member' : channel_list[channel_name]
            })
        }
    except Exception as e:
        print(f"ERROR /add-list/: {e}")
        return {
            'status_code': 500,
            'headers': {'Content-Type': 'application/json'},
            'body' : json.dumps({'status': 'error', 'message': str(e)})
        }
    
@app.route('/get-channel-list', methods=['GET'])
def get_channel(headers, body, cookies):
    try:
        return {
            'status_code' : 200,
            'headers': {'Content-Type': 'application/json'},
            'body' : json.dumps({'channel_list' : channel_list})
        }
    except Exception as e:
        print(f"ERROR /get-channel-list/: {e}")
        return {
            'status_code': 500,
            'headers': {'Content-Type': 'application/json'},
            'body' : json.dumps({'status': 'error', 'message': str(e)})
        }    

if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog='Backend', description='Tracker Server for P2P Chat', epilog='Tracker daemon')
    parser.add_argument('--server-ip', default='127.0.0.1', help='Server IP (default: 127.0.0.1)')
    parser.add_argument('--server-port', type=int, default=PORT, help=f'Server port (default: {PORT})')
 
    args = parser.parse_args()
    ip = args.server_ip
    port = args.server_port

    app.prepare_address(ip, port)
    print(f"[Tracker] Server running at {ip}:{port}")
    app.run()