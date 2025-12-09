# Assignment 1: HTTP Server and Hybrid Chat Application

Implementation of a simple HTTP server with cookie-based sessions and a hybrid (Client-Server/P2P) chat application for the Computer Networks course (CO3093/CO3094) at Ho Chi Minh City University of Technology (HCMUT).

---

## 🎯 Project Overview

This project aims to apply fundamental concepts of computer networking, including the client-server paradigm, peer-to-peer communication, and TCP/IP socket programming. The implementation consists of two main parts:
1.  An **HTTP server** that handles requests, serves static files, and manages user sessions using cookies.
2.  A **hybrid chat application** that uses a central server for peer discovery and then establishes direct P2P connections for messaging.

---

## ✨ Core Features

### HTTP Server
-   **Multi-process Architecture:** Includes a proxy server for routing/load balancing and multiple backend servers.
-   **Cookie-based Session Management:** Authenticates users via a `/login` endpoint and uses cookies to maintain session state.
-   **Access Control:** Protects resources by verifying the authentication cookie on subsequent requests.

### Hybrid Chat Application (WeApRous)
-   **Client-Server Phase (Initialization):**
    -   Peers register their IP and port with a central tracker server.
    -   Peers can request the list of active peers from the tracker.
-   **Peer-to-Peer Phase (Chatting):**
    -   Peers establish direct TCP connections with each other.
    -   Messages are broadcast directly to all connected peers without passing through the central server.
-   **Channel Management:** UI for listing channels, displaying messages, and submitting new messages.

---

## ⚙️ How to Run the Application
### Note: App được thông dịch (intepreter) bằng Python 2.7.x nên ở đây tôi dùng môi trường ảo Python version 2.7.18
```bash
C:\Python27\python.exe -m virtualenv .venv
```
### Note: Nếu không muốn sử dụng proxy, có thể chạy trên Command Prompt bằng lệnh curl, để tránh lỗi trùng tên dùng câu lệnh sau
```bash
Remove-item alias:curl
```
### 1. Start the Backend Server
The địa chỉ ip cho backend và proxy phù hợp để chạy ở đây ip tôi là 192.168.56.1 `config/proxy.conf`.

```bash
python start_backend.py --server-ip 192.168.56.1 --server-port 9000
```

### 2. Start the Proxy Server
```bash
python start_proxy.py --server-ip 0.0.0.0 --server-port 8080
```

### 3.Khởi động browser và test
```bash
http://192.168.56.1:8080/
```
