# 🗺️ IT3160 - PathFinding Hoàn Kiếm

Ứng dụng tìm đường tối ưu cho khu vực **quận Hoàn Kiếm, Hà Nội** sử dụng thuật toán **A\*** với đồ thị lưu trữ trong bộ nhớ (In-Memory Graph).

## ✨ Tính năng

- **Tìm đường A\*** — Tìm đường đi ngắn nhất giữa 2 điểm trên bản đồ
- **2 chế độ** — Đi bộ (Foot) và Ô tô (Car) với tốc độ riêng
- **Kịch bản giao thông** — Admin có thể tạo kịch bản mưa/tắc đường ảnh hưởng trọng số
- **KD-Tree** — Tìm node gần nhất với độ phức tạp O(log N)
- **JWT Authentication** — Xác thực admin với access/refresh tokens
- **In-Memory Graph** — Đồ thị nạp vào RAM khi khởi động, truy vấn cực nhanh

## 🛠️ Tech Stack

| Layer       | Công nghệ                            |
| ----------- | ------------------------------------ |
| Backend     | FastAPI (Python)                     |
| Database    | SQLite                               |
| Auth        | JWT (python-jose) + pbkdf2_sha256    |
| Pathfinding | A\* Algorithm + KD-Tree (scipy)      |
| Frontend    | HTML / CSS / JavaScript + Leaflet.js |
| Data Source | OpenStreetMap                        |

## 🚀 Cài đặt & Chạy

### 1. Clone repository

```bash
git clone <repo-url>
cd IT3160-Project-GoogleMap
```

### 2. Cài đặt dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 3. Cấu hình

```bash
cp .env.example .env
# Chỉnh sửa .env theo nhu cầu (đặc biệt SECRET_KEY cho production)
```

### 4. Khởi tạo database (lần đầu)

```bash
python scripts/init_db.py
```

### 5. Chạy Backend

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 6. Chạy Frontend

```bash
cd ../frontend
python -m http.server 8080
```

### 7. Truy cập

- **User**: [http://localhost:8080](http://localhost:8080)
- **Admin**: [http://localhost:8080/admin.html](http://localhost:8080/admin.html)
- **API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)

## 📁 Cấu trúc Project

```
├── backend/
│   ├── app/
│   │   ├── api/          # API endpoints (auth, path, scenarios)
│   │   ├── services/     # Business logic (A*, auth, scenario)
│   │   ├── schemas/      # Pydantic models
│   │   ├── dependencies/ # FastAPI dependencies (access control)
│   │   ├── main.py       # FastAPI entry point
│   │   ├── config.py     # App settings
│   │   └── database.py   # SQLite connection
│   ├── scripts/          # DB init, data processing
│   ├── data/             # SQLite database
│   └── requirements.txt
├── frontend/
│   ├── index.html        # User page
│   ├── admin.html        # Admin dashboard
│   ├── css/              # Stylesheets
│   ├── js/               # JavaScript modules
│   └── map/              # Map images
└── map/                  # Original map assets
```

## 👥 Tài khoản mặc định

- **Username**: `admin1`
- **Password**: `admin123`

> ⚠️ **Lưu ý**: Đổi mật khẩu mặc định trước khi deploy production!
