# Hệ thống quản lý khóa luận tốt nghiệp

Hệ thống hỗ trợ Khoa Công nghệ Thông tin, Trường Đại học Sư phạm Thành phố Hồ Chí Minh quản lý một đợt khóa luận, từ lúc mở đợt tới lúc thống kê thù lao.

## Chạy nhanh bằng Docker

Cách này dùng để xem thử hệ thống, chỉ cần [Docker Desktop](https://docs.docker.com/desktop/) chạy sẵn. Vào thư mục gốc của mã nguồn rồi gõ:

```
docker compose -f compose.app.yaml up -d --build
```

Lần đầu mất vài phút để tải và dựng. Hệ thống tự nạp dữ liệu mẫu.

| Địa chỉ | Nội dung |
|---|---|
| http://localhost:8080 | Giao diện |
| http://localhost:8081 | Email hệ thống đã gửi |

Đăng nhập bằng một tài khoản ở mục [Tài khoản mẫu](#tài-khoản-mẫu). Dừng hệ thống bằng `docker compose -f compose.app.yaml down`, dữ liệu vẫn được giữ. Thêm `-v` vào cuối lệnh dừng để xóa dữ liệu, lần chạy sau hệ thống nạp lại dữ liệu mẫu.

Các mục dưới đây dành cho người viết code.

## Cần có

- [Git](https://git-scm.com/downloads)
- [Docker Desktop](https://docs.docker.com/desktop/), chạy sẵn trước khi gõ lệnh
- [Miniconda](https://docs.anaconda.com/miniconda/)
- [Node.js](https://nodejs.org/) 24 trở lên

## Cài đặt

Các lệnh dùng chung cho Windows, macOS và Linux. Trên Windows, mở Anaconda PowerShell Prompt.

Tải mã nguồn về rồi vào thư mục gốc của repo. Tạo tệp `.env` bằng cách chép `.env.example`:

```
cp .env.example .env
```

Bật cơ sở dữ liệu và hộp thư thử:

```
docker compose up -d
```

Tạo môi trường Python và cài thư viện:

```
conda create -y -n kltn python=3.12
conda env config vars set -n kltn PYTHONUTF8=1 PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
conda activate kltn
pip install -r backend/requirements-dev.txt
```

Cài thư viện của giao diện:

```
cd frontend
npm ci
cd ..
```

Nạp dữ liệu mẫu:

```
cd backend
python -m sample
```

Lệnh này xóa cơ sở dữ liệu trên máy, cài lại rồi nạp dữ liệu. Chạy lại khi cần dữ liệu sạch.

## Chạy

Mở hai cửa sổ dòng lệnh. Cửa sổ thứ nhất chạy backend:

```
conda activate kltn
cd backend
uvicorn app.main:app --reload
```

Cửa sổ thứ hai chạy giao diện:

```
cd frontend
npm run dev
```

| Địa chỉ | Nội dung |
|---|---|
| http://localhost:5173 | Giao diện |
| http://localhost:8000/docs | Trang thử API |
| http://localhost:8025 | Email hệ thống đã gửi |

Dừng cơ sở dữ liệu và hộp thư bằng `docker compose stop`. Dữ liệu vẫn được giữ.

## Tài khoản mẫu

Mọi tài khoản có mật khẩu `Kltn@2026`.

| Email | Vai trò |
|---|---|
| `quantri@fit.test` | Quản trị |
| `bcnkhoa@fit.test` | BCN Khoa |
| `thukykhoa@fit.test` | Thư ký khoa |
| `hotro@fit.test` | Hỗ trợ kỹ thuật |
| `bm01@fit.test` đến `bm04@fit.test` | GV và Bộ môn |
| `gv01@fit.test` đến `gv06@fit.test` | GV |
| `sv01@fit.test` đến `sv18@fit.test` | SV, mỗi SV đang ở một bước của đợt khóa luận |

## Kiểm tra

Trong thư mục `backend`:

```
ruff check .
ruff format --check .
pytest
```

Trong thư mục `frontend`:

```
npm run build
```

`pytest` tự tạo cơ sở dữ liệu `kltn_test`, không đụng tới dữ liệu đang dùng.

## Cấu trúc

```
database/     cấu trúc cơ sở dữ liệu và các ràng buộc
backend/
  app/api/             đường dẫn API
  app/business/        lớp nghiệp vụ
  app/data/            truy cập dữ liệu
  app/infrastructure/  lưu tệp, email, mật khẩu, xuất .docx
  app/templates/       biểu mẫu của khoa
  sample/              dữ liệu mẫu
  tests/               kiểm thử
frontend/src/
  pages/               mỗi trang một tệp
  components/          thành phần dùng chung
```

## Khi gặp lỗi

- **Cổng 8080 hoặc 8081 đang bận**: tắt chương trình đang dùng cổng đó, hoặc đổi số cổng trong `compose.app.yaml`.
- **`Cannot connect to the Docker daemon`**: mở Docker Desktop, chờ chạy xong rồi gõ lại lệnh.
- **`connection refused` ở cổng 5434**: cơ sở dữ liệu chưa bật. Chạy `docker compose up -d`.
- **Cổng 5173 hoặc 8000 đang bận**: tắt chương trình đang dùng cổng đó.
- **Không cài được Docker**: cài PostgreSQL 16, tạo một cơ sở dữ liệu trống rồi sửa `DATABASE_URL` trong `.env`. Để trống `SMTP_HOST` thì hệ thống chỉ ghi email vào cơ sở dữ liệu, không gửi đi.
