# P2P CHAT APPLICATION - GIẢI THÍCH CỰC CHI TIẾT

---

## 📌 PHẦN 1: CƠ CHẾ XÁC THỰC (AUTHENTICATION)

### 1.1 Khái Niệm Xác Thực

**Xác thực** là quá trình kiểm chứng danh tính của người dùng - xác nhận rằng "người dùng này thực sự là người họ tuyên bố".

```
User Input (Username + Password)
         ↓
System kiểm tra: "Username & Password này có đúng không?"
         ↓
Nếu đúng → Allow access
Nếu sai  → Deny access
```

---

### 1.2 Authentication Flow trong P2P Chat App

#### **Giai đoạn 1: User Nhập Thông Tin**
```
┌─────────────────────────────────────┐
│  Browser - Login Page (login.html)  │
│                                     │
│  Username: [__________]             │
│  Password: [__________]             │
│  [Login Button]                     │
└─────────────────────────────────────┘
         ↓ (Nhấn Login)
    POST /login
    body: username=a&password=123
```

#### **Giai đoạn 2: Server Kiểm Tra Credentials**

**Trong `start_chatapp.py` (dòng 195-215):**
```python
@app.route('/login', methods=['POST'])
def login(headers, body, cookies):
    try:
        # Bước 1: Parse thông tin từ form
        data = parse_form(body)
        username = data.get('username')      # Lấy username
        password = data.get('password')      # Lấy password
        
        # Bước 2: Kiểm tra local test accounts TRƯỚC
        if username in TEST_ACCOUNTS and password == TEST_ACCOUNTS[username]:
            print(f"[Login] User '{username}' logged in with local account")
            tracker_response_login = {'status': 'success', 'message': 'Login successful'}
        else:
            # Bước 3: Nếu không tìm được → query tracker server
            tracker_response_login = do_POST(
                tracker_ip, 
                tracker_port, 
                '/login', 
                {'username': username, 'password': password}
            )
        
        # Bước 4: Kiểm tra kết quả authentication
        if tracker_response_login.get('status') == 'success':
            # ✓ Xác thực thành công
            # ... tiếp tục setup peer info
        else:
            # ✗ Xác thực thất bại
            return {'status_code': 302, 'headers': {'Location': '/chat'}, 'body': ''}
```

**Authentication Sources (2 nguồn):**

| Nguồn | Cách thức | Ưu điểm | Nhược điểm |
|-------|----------|---------|-----------|
| **Local (Hard-coded)** | So sánh username/password với `TEST_ACCOUNTS` dict | Nhanh, không cần network | Chỉ dùng test |
| **Tracker Server** | Gửi POST request tới `/login` endpoint | Flexible, có thể thêm users | Phụ thuộc vào tracker |

---

### 1.3 So Sánh 2 Phương Thức Authentication

#### **Local Authentication**
```python
TEST_ACCOUNTS = {
    'a': '123',
    'b': '123',
    'c': '123',
    'd': '123',
}

# Kiểm tra
if username in TEST_ACCOUNTS and password == TEST_ACCOUNTS[username]:
    → Login Success
```

**Ưu điểm:**
- ✅ Nhanh (không cần network)
- ✅ Offine-friendly

**Nhược điểm:**
- ❌ Password hardcoded (không bảo mật)
- ❌ Không thể thêm user mới

---

#### **Tracker Server Authentication**
```python
# Gửi request tới tracker
tracker_response = do_POST(tracker_ip, tracker_port, '/login', {
    'username': username,
    'password': password
})

# Tracker kiểm tra
if tracker_response['status'] == 'success':
    → Login Success
```

**Ưu điểm:**
- ✅ Tập trung quản lý
- ✅ Có thể cập nhật users

**Nhược điểm:**
- ❌ Phụ thuộc vào tracker server
- ❌ Chậm hơn (cần network)

---

### 1.4 Session Management (Quản lý Phiên)

Sau khi authenticate thành công, peer info được lưu:

```python
if tracker_response_login.get('status') == 'success':
    # Tạo P2P socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(('0.0.0.0', 0))  # Bind random port
    port = sock.getsockname()[1]  # Lấy port được assigned
    
    # Lưu peer info vào peer_main dict (session)
    peer_main['username'] = username      # Username
    peer_main['port'] = port              # P2P Listener Port
    peer_main['ip'] = client_ip           # Client IP
    
    # Đăng ký với tracker
    data_to_send = {
        'username': username,
        'ip': client_ip,
        'port': port
    }
    tracker_response_submit = do_POST(
        tracker_ip, 
        tracker_port, 
        '/submit-info', 
        data_to_send
    )
```

**Luồng dữ liệu:**
```
┌──────────────────────────────────┐
│   peer_main Dictionary           │
├──────────────────────────────────┤
│ username: 'a'                    │
│ ip: '127.0.0.1'                 │
│ port: 52345 (P2P listener port)  │
└──────────────────────────────────┘
         ↓
┌──────────────────────────────────┐
│   Tracker Server                 │
├──────────────────────────────────┤
│ peer_list = {                    │
│   'a': {ip: '127.0.0.1',        │
│          port: 52345}            │
│ }                                │
└──────────────────────────────────┘
```

---

### 1.5 Authentication Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     USER AUTHENTICATION FLOW                │
└─────────────────────────────────────────────────────────────┘

1. BROWSER
   ┌──────────────────────┐
   │  Nhập: a / 123       │
   │  Click: Login        │
   └──────────────────────┘
              ↓
           POST /login

2. CHATAPP PEER
   ┌──────────────────────────────────┐
   │ Parse form body                  │
   │ username = 'a'                   │
   │ password = '123'                 │
   └──────────────────────────────────┘
              ↓
   ┌──────────────────────────────────┐
   │ Check TEST_ACCOUNTS local dict   │
   │ if 'a' in TEST_ACCOUNTS:         │
   │    if TEST_ACCOUNTS['a'] == '123'│
   └──────────────────────────────────┘
              ↓
   ┌──────────────────────────────────┐
   │ YES → Create P2P Socket          │
   │      Assign random port          │
   │      Save to peer_main           │
   │      Submit to Tracker           │
   │      Redirect to /chat           │
   └──────────────────────────────────┘
              ↓
3. TRACKER SERVER
   ┌──────────────────────────────────┐
   │ Receive: /submit-info            │
   │ peer_list['a'] = {               │
   │   ip: '127.0.0.1',               │
   │   port: 52345                    │
   │ }                                │
   └──────────────────────────────────┘
              ↓
4. BROWSER
   ┌──────────────────────────────────┐
   │ Display Chat Page                │
   │ - List of online peers           │
   │ - Channels                       │
   └──────────────────────────────────┘
```

---

## 📌 PHẦN 2: GIAO THỨC ỨNG DỤNG CHAT

### 2.1 Kiến Trúc Hệ Thống Tổng Quan

```
┌────────────────────────────────────────────────────────────┐
│                   P2P HYBRID CHAT SYSTEM                   │
└────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│           CENTRALIZED TRACKER SERVER                    │
│  - Xác thực người dùng (/login)                         │
│  - Lưu danh sách peers (/submit-info, /get-list)        │
│  - Quản lý channels (/add-list, /get-channel-list)      │
│  - HTTP Server (port 8000)                              │
└─────────────────────────────────────────────────────────┘
      ↑                ↑                   ↑
      │ Query          │ Register          │ Update
      │ Peers          │ Info              │ Cache
      │                │                   │
┌─────┴──────────────┬─┴──────────────────┬┴────────────────┐
│                    │                    │                  │
│   PEER A           │    PEER B          │    PEER C       │
│ (HTTP 10001)       │  (HTTP 10002)      │  (HTTP 10003)   │
│ (P2P 52345)        │  (P2P 52346)       │  (P2P 52347)    │
└─────────────────────────────────────────────────────────────┘
     │                    │                    │
     └────────────────────┴────────────────────┘
         Direct P2P TCP Connections
         (No tracker involvement)
```

---

### 2.2 Hai Giai Đoạn Hoạt Động

#### **GIAI ĐOẠN 1: CLIENT-SERVER (Discovery)**

**Mục đích:** Tìm kiếm peers & lấy thông tin để kết nối P2P

```
Peer A                          Tracker Server
   │                                 │
   ├─── POST /login ─────────────────→ Kiểm tra credentials
   │                                 │
   │                                 │
   ├─── POST /submit-info ──────────→ Lưu: A → (127.0.0.1, 52345)
   │                                 │
   │                                 │
   ├─── GET /get-list ──────────────→ Trả lại: {B, C, D info}
   │                                 │
   │                                 │
   ├─── GET /get-channel-list ─────→ Trả lại: channels & members
   │                                 │
```

**HTTP Endpoints:**
| Endpoint | Method | Input | Output |
|----------|--------|-------|--------|
| `/login` | POST | {username, password} | {status, message} |
| `/submit-info` | POST | {username, ip, port} | {status} |
| `/get-list` | GET | - | {peers: {...}} |
| `/get-channel-list` | GET | - | {channel_list: {...}} |
| `/add-list` | POST | {channel_name, peers} | {status, member} |

---

#### **GIAI ĐOẠN 2: PEER-TO-PEER (Messaging)**

**Mục đích:** Gửi nhận tin nhắn trực tiếp giữa peers

```
Peer A                    Peer B
   │                       │
   │ TCP/IP Direct Connection (Socket)
   │  [JSON Message]       │
   ├──────────────────────→│
   │                       │
   │                       ├─ Parse JSON
   │                       ├─ Store in queue
   │                       ├─ Frontend polls
   │                       │
```

**Giao thức P2P:**
- **Loại:** Raw TCP Socket (không HTTP)
- **Dữ liệu:** JSON format
- **Message Format:**
  ```json
  {
    "from": "username",
    "message": "message content"
  }
  ```

**Hoạt động:**
1. Peer A kết nối tới P2P listener của Peer B
2. Gửi tin nhắn JSON
3. Peer B nhận và lưu vào queue
4. Frontend của B polling GET `/get-new-messages`
5. Hiển thị tin nhắn

---

### 2.3 Message Flow - Chi Tiết

#### **Scenario: User A gửi tin nhắn tới User B**

```
┌──────────────────────────────────────────────────────────────┐
│                   MESSAGE FLOW DETAIL                        │
└──────────────────────────────────────────────────────────────┘

STEP 1: Frontend (Browser) gửi message
┌─────────────────────────────────────────────────────┐
│  Người dùng A nhập: "Hello B"                       │
│  Click: Send                                        │
│                                                     │
│  JavaScript gọi:                                    │
│  POST /send-peer                                    │
│  body: {                                            │
│    username: 'b',                                   │
│    message: 'Hello B'                               │
│  }                                                  │
└─────────────────────────────────────────────────────┘

STEP 2: Backend xử lý /send-peer (dòng 299-329)
┌─────────────────────────────────────────────────────┐
│  def send_peer(headers, body, cookies):             │
│    data = json.loads(body)                          │
│    message = 'Hello B'                              │
│    username = 'b'                                   │
│                                                     │
│    # Lấy info B từ cache                            │
│    all_peers = peer_cache.copy()                    │
│    target_info = all_peers['b']                     │
│    target_ip = '127.0.0.1'                          │
│    target_port = 52346  # B's P2P listener port    │
│                                                     │
│    # Tạo P2P connection                             │
│    sock = socket.socket(...)                        │
│    sock.connect(('127.0.0.1', 52346))              │
│                                                     │
│    # Gửi tin nhắn                                   │
│    payload = {                                      │
│      'from': 'a',                                   │
│      'message': 'Hello B'                           │
│    }                                                │
│    sock.sendall(json.dumps(payload))                │
│    sock.close()                                     │
└─────────────────────────────────────────────────────┘

STEP 3: Peer B nhận tin (p2p_listener - dòng 103-127)
┌─────────────────────────────────────────────────────┐
│  p2p_sock.listen(5)                                 │
│  # Chờ kết nối từ A                                 │
│  conn, addr = p2p_sock.accept()  # Nhận từ A       │
│                                                     │
│  # Đọc dữ liệu                                      │
│  data = b''                                         │
│  while True:                                        │
│    chunk = conn.recv(1024)                          │
│    if not chunk: break                              │
│    data += chunk                                    │
│                                                     │
│  # Parse JSON                                       │
│  msg_data = json.loads(data.decode('utf-8'))       │
│  # msg_data = {'from': 'a', 'message': 'Hello B'}   │
│                                                     │
│  # Lưu vào queue                                    │
│  received_messages.append({                         │
│    'from': 'a',                                     │
│    'message': 'Hello B'                             │
│  })                                                 │
└─────────────────────────────────────────────────────┘

STEP 4: Frontend Polling (chat.html)
┌─────────────────────────────────────────────────────┐
│  setInterval(pollForMessages, 2000)                 │
│  # Mỗi 2 giây, gọi:                                 │
│  GET /get-new-messages                              │
│                                                     │
│  # Backend trả lại:                                 │
│  [{                                                 │
│    'from': 'a',                                     │
│    'message': 'Hello B'                             │
│  }]                                                 │
└─────────────────────────────────────────────────────┘

STEP 5: Display Message
┌─────────────────────────────────────────────────────┐
│  if (msg.from === selectedUsername) {               │
│    addMessageToChat(msg.from, msg.message, 'received');│
│  }                                                  │
│                                                     │
│  Browser displays:                                  │
│  "a: Hello B"                                       │
└─────────────────────────────────────────────────────┘
```

---

### 2.4 Channel Broadcasting

```
┌──────────────────────────────────────────────────────────────┐
│            GROUP MESSAGE BROADCASTING FLOW                   │
└──────────────────────────────────────────────────────────────┘

User A gửi tin tới channel "developers"
  │
  ├─ Channel members: [A, B, C]
  │
  └─→ /broadcast-peer
      body: {
        channel_name: 'developers',
        message: 'Hello team!'
      }

Backend /broadcast-peer (dòng 331-383)
  │
  ├─ Lấy members từ cache: [A, B, C]
  │
  └─→ Loop through members:
      for username in [A, B, C]:
        ├─ if username == 'A': skip (chính mình)
        │
        ├─ B:
        │  ├─ socket.connect((127.0.0.1, 52346))
        │  ├─ payload = {from: 'A (developers)', message: 'Hello team!'}
        │  └─ socket.sendall(json.dumps(payload))
        │
        └─ C:
           ├─ socket.connect((127.0.0.1, 52347))
           ├─ payload = {from: 'A (developers)', message: 'Hello team!'}
           └─ socket.sendall(json.dumps(payload))

Result:
  ├─ B nhận được: {from: 'A (developers)', message: 'Hello team!'}
  └─ C nhận được: {from: 'A (developers)', message: 'Hello team!'}
```

---

### 2.5 Giao Thức JSON trong Chat

#### **1-to-1 Message Format**
```json
{
  "from": "username_sender",
  "message": "message content"
}
```

#### **Group Message Format**
```json
{
  "from": "username_sender (channel_name)",
  "message": "message content"
}
```

#### **HTTP Request Format (1-to-1)**
```http
POST /send-peer HTTP/1.1
Host: 127.0.0.1:10001
Content-Type: application/json
Content-Length: 45

{
  "username": "b",
  "message": "Hello B"
}
```

#### **HTTP Request Format (Group)**
```http
POST /broadcast-peer HTTP/1.1
Host: 127.0.0.1:10001
Content-Type: application/json
Content-Length: 58

{
  "channel_name": "developers",
  "message": "Hello team"
}
```

---

## 📌 PHẦN 3: BACKEND SERVER

### 3.1 Kiến Trúc Backend

```
┌────────────────────────────────────────────────────────────┐
│                    BACKEND ARCHITECTURE                    │
└────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│   WeApRous Framework (Lightweight Web Framework)        │
│   - Route decorator (@app.route)                        │
│   - Request/Response handling                           │
│   - Multi-threaded HTTP server                          │
└─────────────────────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────────────────────┐
│         HTTP Server (daemon/backend.py)                 │
│   - Socket binding & listening                          │
│   - Accept connections                                  │
│   - Spawn threads for each client                       │
└─────────────────────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────────────────────┐
│    HTTP Adapter (daemon/httpadapter.py)                 │
│   - Parse HTTP requests                                 │
│   - Route to correct handler                            │
│   - Generate HTTP responses                             │
└─────────────────────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────────────────────┐
│  Route Handlers (@app.route decorated functions)        │
│   - /login, /submit-info, /send-peer, etc               │
│   - Business logic                                      │
│   - Data processing                                     │
└─────────────────────────────────────────────────────────┘
```

---

### 3.2 Backend Components

#### **1. WeApRous Framework (daemon/weaprous.py)**

**Tác dụng:** Router & application container

```python
class WeApRous:
    def __init__(self):
        self.routes = {}      # Lưu route mappings
        self.ip = None
        self.port = None
    
    def route(self, path, methods=['GET']):
        """Decorator để register route handler"""
        def decorator(func):
            for method in methods:
                self.routes[(method.upper(), path)] = func
            return func
        return decorator
    
    def run(self):
        """Khởi động HTTP server"""
        create_backend(self.ip, self.port, self.routes)
```

**Ví dụ sử dụng:**
```python
app = WeApRous()

@app.route('/login', methods=['POST'])
def login(headers, body, cookies):
    # Route handler
    pass

app.prepare_address('127.0.0.1', 10001)
app.run()  # Start server
```

---

#### **2. HTTP Server (daemon/backend.py)**

**Tác dụng:** Socket server để nhận HTTP connections

```python
def run_backend(ip, port, routes):
    """
    Khởi động TCP server
    - Bind tới IP & port
    - Listen for connections
    - Spawn thread cho mỗi client
    """
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        server.bind((ip, port))
        server.listen(50)  # Queue 50 pending connections
        print(f"[Backend] Listening on port {port}")
        
        while True:
            conn, addr = server.accept()  # Chờ client
            
            # Tạo thread mới cho client này
            client_thread = threading.Thread(
                target=handle_client,
                args=(ip, port, conn, addr, routes)
            )
            client_thread.daemon = True
            client_thread.start()  # Xử lý concurrent
            
    except socket.error as e:
        print(f"Socket error: {e}")
```

**Multi-threading Flow:**
```
         Main Thread (Server)
              │
              ├─ accept() ← Client 1
              │    ├─ Create Thread 1
              │    └─ start() → Handle Client 1
              │
              ├─ accept() ← Client 2
              │    ├─ Create Thread 2
              │    └─ start() → Handle Client 2
              │
              └─ accept() ← Client 3
                   ├─ Create Thread 3
                   └─ start() → Handle Client 3
```

---

#### **3. HTTP Adapter (daemon/httpadapter.py)**

**Tác dụng:** Parse HTTP request & route to handler

```python
class HttpAdapter:
    def handle_client(self, conn, addr, routes):
        """
        1. Đọc HTTP request từ client
        2. Parse headers, body
        3. Tìm route handler
        4. Gọi handler
        5. Gửi response
        """
        # Đọc request
        request = conn.recv(4096).decode('utf-8')
        
        # Parse request (method, path, headers, body)
        lines = request.split('\r\n')
        request_line = lines[0]  # "POST /login HTTP/1.1"
        
        # Extract method, path
        method, path = request_line.split()[:2]
        
        # Tìm handler
        handler = routes.get((method, path))
        
        if handler:
            # Gọi handler
            response = handler(headers, body, cookies)
        else:
            # 404
            response = {'status_code': 404}
        
        # Gửi HTTP response
        http_response = self.build_response(response)
        conn.send(http_response.encode('utf-8'))
        conn.close()
```

---

### 3.3 Request-Response Cycle

```
┌────────────────────────────────────────────────────────────┐
│              REQUEST-RESPONSE CYCLE                        │
└────────────────────────────────────────────────────────────┘

CLIENT (Browser)
   │
   ├─ HTTP Request:
   │  POST /login HTTP/1.1
   │  Host: 127.0.0.1:10001
   │  Content-Type: application/x-www-form-urlencoded
   │  Content-Length: 17
   │  
   │  username=a&password=123
   │
   └─→ (Socket send)

SERVER (Backend)
   │
   ├─ Receive & Parse:
   │  Method: POST
   │  Path: /login
   │  Headers: {Host, Content-Type, ...}
   │  Body: username=a&password=123
   │
   ├─ Route Handler:
   │  @app.route('/login', methods=['POST'])
   │  def login(headers, body, cookies):
   │      # Process
   │      return {
   │          'status_code': 302,
   │          'headers': {'Location': '/chat'},
   │          'body': ''
   │      }
   │
   └─ HTTP Response:
      HTTP/1.1 302 Found
      Location: /chat
      Content-Type: application/json
      Content-Length: 0
      
      (empty body)

CLIENT (Browser)
   │
   └─ Receive Response:
      Redirect to /chat
```

---

### 3.4 Route Handlers trong Chat App

#### **Route 1: /login (POST)**
```python
@app.route('/login', methods=['POST'])
def login(headers, body, cookies):
    """
    Xác thực user login
    
    Input: POST body = username=a&password=123
    Process:
      1. Parse form
      2. Check local TEST_ACCOUNTS
      3. If not found → ask tracker
      4. Create P2P socket
      5. Register with tracker
    Output: Redirect to /chat
    """
```

#### **Route 2: /send-peer (POST)**
```python
@app.route('/send-peer', methods=['POST'])
def send_peer(headers, body, cookies):
    """
    Gửi message tới 1 peer
    
    Input: POST body = {username: 'b', message: 'Hi'}
    Process:
      1. Parse JSON
      2. Get peer B info từ cache
      3. Create P2P socket
      4. Connect to B's P2P listener
      5. Send message JSON
    Output: {status: 'sent'}
    """
```

#### **Route 3: /broadcast-peer (POST)**
```python
@app.route('/broadcast-peer', methods=['POST'])
def broadcast_peer(headers, body, cookies):
    """
    Gửi message tới nhóm
    
    Input: POST body = {channel_name: 'dev', message: 'Hi'}
    Process:
      1. Get channel members
      2. For each member:
         - Create P2P socket
         - Send message
    Output: {status: 'success', sent: count}
    """
```

#### **Route 4: /get-new-messages (GET)**
```python
@app.route('/get-new-messages', methods=['GET'])
def get_new_messages(headers, body, cookies):
    """
    Frontend polling để lấy tin mới
    
    Input: GET request
    Process:
      1. Lock received_messages queue
      2. Copy messages
      3. Clear queue
      4. Return messages
    Output: JSON array of messages
    """
```

---

### 3.5 Data Flow trong Backend

```
┌────────────────────────────────────────────────────────────┐
│                   DATA STRUCTURE                           │
└────────────────────────────────────────────────────────────┘

TRACKER SERVER (start_sampleapp.py):
┌──────────────────────────────────┐
│  account = {                     │  ← Credentials
│    'a': '123',                   │
│    'b': '123',                   │
│    ...                           │
│  }                               │
│                                  │
│  peer_list = {                   │  ← Registered peers
│    'a': {ip: '...', port: ...},  │
│    'b': {ip: '...', port: ...},  │
│    ...                           │
│  }                               │
│                                  │
│  channel_list = {                │  ← Channel members
│    'dev': ['a', 'b', 'c'],       │
│    'test': ['b', 'c'],           │
│    ...                           │
│  }                               │
└──────────────────────────────────┘

CHATAPP PEER (start_chatapp.py):
┌──────────────────────────────────┐
│  TEST_ACCOUNTS = {               │  ← Local creds
│    'a': '123',                   │
│    ...                           │
│  }                               │
│                                  │
│  peer_main = {                   │  ← This peer's info
│    'username': 'a',              │
│    'ip': '127.0.0.1',            │
│    'port': 52345                 │
│  }                               │
│                                  │
│  peer_cache = {                  │  ← Cache of all peers
│    'b': {ip: '...', port: ...},  │
│    'c': {ip: '...', port: ...},  │
│    ...                           │
│  }                               │
│                                  │
│  channel_cache = {               │  ← Cache of channels
│    'dev': ['b', 'c'],            │
│    ...                           │
│  }                               │
│                                  │
│  received_messages = [           │  ← Message queue
│    {from: 'b', message: '...'},  │
│    {from: 'c', message: '...'},  │
│    ...                           │
│  ]                               │
└──────────────────────────────────┘
```

---

### 3.6 Concurrency & Threading

```
┌────────────────────────────────────────────────────────────┐
│                   THREADING MODEL                          │
└────────────────────────────────────────────────────────────┘

MAIN APPLICATION:
┌────────────────────────────────────────────┐
│                                            │
│  ┌──────────────────────────────────────┐  │
│  │  Main Thread                         │  │
│  │  - HTTP Server                       │  │
│  │  - Accept connections                │  │
│  │  - Spawn threads for each client     │  │
│  └──────────────────────────────────────┘  │
│                                            │
│  ┌──────────────────────────────────────┐  │
│  │  P2P Listener Thread (Daemon)        │  │
│  │  - Listen on P2P port                │  │
│  │  - Accept P2P connections            │  │
│  │  - Receive messages                  │  │
│  │  - Store in queue                    │  │
│  └──────────────────────────────────────┘  │
│                                            │
│  ┌──────────────────────────────────────┐  │
│  │  Cache Updater Thread (Daemon)       │  │
│  │  - Every 30 seconds:                 │  │
│  │    - Update peer cache               │  │
│  │    - Update channel cache            │  │
│  │  - GET requests to tracker           │  │
│  └──────────────────────────────────────┘  │
│                                            │
│  ┌──────────────────────────────────────┐  │
│  │  Client Handler Threads              │  │
│  │  - One per HTTP request              │  │
│  │  - Temporary, auto-cleanup           │  │
│  │  - Process request & send response   │  │
│  └──────────────────────────────────────┘  │
│                                            │
└────────────────────────────────────────────┘

SYNCHRONIZATION:
cache_lock = threading.Lock()
  ├─ Protects: peer_cache, channel_cache
  ├─ Prevents race conditions
  └─ Ensures thread safety

received_messages_lock = threading.Lock()
  ├─ Protects: received_messages queue
  ├─ Prevents lost messages
  └─ Ensures FIFO order
```

**Code Example - Mutex Usage:**
```python
# Accessing peer_cache safely
with cache_lock:
    all_peers = peer_cache.copy()  # ← Thread-safe read
    
# Receiving message safely
with received_messages_lock:
    received_messages.append({...})  # ← Thread-safe write
```

---

### 3.7 Backend Flow Summary

```
┌────────────────────────────────────────────────────────────┐
│              COMPLETE BACKEND FLOW                         │
└────────────────────────────────────────────────────────────┘

1. STARTUP:
   ├─ Create WeApRous instance
   ├─ Register routes (@app.route decorators)
   ├─ Prepare address (IP, port)
   ├─ Start P2P listener thread
   ├─ Start cache updater thread
   └─ Run HTTP server (blocking)

2. HTTP REQUEST RECEIVED:
   ├─ Accept connection
   ├─ Read HTTP request
   ├─ Parse method, path, headers, body
   ├─ Find route handler
   └─ Spawn new thread to handle it

3. ROUTE HANDLER EXECUTION:
   ├─ Extract parameters
   ├─ Validate input
   ├─ Access protected resources (with locks)
   ├─ Call external services (tracker, peers)
   ├─ Prepare response
   └─ Return to main handler

4. HTTP RESPONSE SENT:
   ├─ Build HTTP response
   ├─ Send via socket
   ├─ Close connection
   └─ Handler thread terminates

5. BACKGROUND TASKS:
   ├─ P2P listener accepts P2P connections
   ├─ Receives messages
   ├─ Stores in queue
   ├─ Cache updater polls tracker
   ├─ Updates local caches
   └─ Ensures fresh data
```

---

## 📊 TÓMLẠI

### **Authentication:**
- ✅ Local test accounts (hard-coded)
- ✅ Tracker server authentication
- ✅ Peer registration & session management

### **Chat Protocol:**
- ✅ Client-Server phase (discovery)
- ✅ Peer-to-Peer phase (messaging)
- ✅ 1-to-1 & group messaging
- ✅ Polling for real-time updates

### **Backend:**
- ✅ Multi-threaded HTTP server
- ✅ Route-based request handling
- ✅ P2P listener & message queue
- ✅ Cache management & synchronization
- ✅ Thread-safe operations
