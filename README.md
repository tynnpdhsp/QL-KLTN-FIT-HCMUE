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

Lệnh dừng lại và không xóa gì khi cơ sở dữ liệu có tài khoản thật, tức là email không có đuôi `@fit.test`. Nếu đó chỉ là tài khoản bạn tạo để thử, hãy xóa cơ sở dữ liệu bằng `docker compose down -v`, bật lại rồi nạp dữ liệu mẫu.

## Cài hệ thống trống

Cách này dùng khi đưa hệ thống vào dùng thật. Cơ sở dữ liệu phải trống, không nạp dữ liệu mẫu.

```
cd backend
python -m app.setup --name "Nguyễn Văn A" --email quantri@truong.edu.vn
```

Lệnh này tạo các bảng, bảy vai trò, ba ngành, bốn bộ môn và một tài khoản Quản trị, rồi in ra đường dẫn đặt mật khẩu. Quản trị đặt mật khẩu, đăng nhập rồi tạo các tài khoản khác ở trang Tài khoản.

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

### Thử ký trên điện thoại

Ô ký trên máy tính có nút Ký trên điện thoại. Mã QR chứa địa chỉ đang mở trên máy tính, nên phải mở giao diện bằng địa chỉ mà điện thoại vào được. Cho điện thoại và máy tính dùng chung một mạng, rồi chạy giao diện bằng lệnh:

```
npm run dev -- --host
```

Trên máy tính, mở địa chỉ ở dòng `Network` mà lệnh này in ra.

## Tài khoản mẫu

Mọi tài khoản có mật khẩu `Kltn@2026`, trừ `sv20@fit.test`.

| Email | Vai trò |
|---|---|
| `quantri@fit.test` | Quản trị |
| `bcnkhoa@fit.test` | BCN Khoa |
| `thukykhoa@fit.test` | Thư ký khoa |
| `hotro@fit.test` | Hỗ trợ kỹ thuật |
| `bm01@fit.test` đến `bm04@fit.test` | GV và Bộ môn |
| `gv01@fit.test` đến `gv06@fit.test` | GV |
| `gv07@fit.test` | GV ngoài trường, không có bộ môn |
| `sv01@fit.test` đến `sv18@fit.test` | SV, mỗi SV đang ở một bước của đợt khóa luận |
| `sv19@fit.test` | SV chưa có trong đợt khóa luận |
| `sv20@fit.test` | SV chưa có trong đợt khóa luận, chưa đặt mật khẩu |
| `sv21@fit.test` | SV có phiếu đăng ký đang chờ `gv07` nhận lời hướng dẫn thứ hai |
| `sv22@fit.test` | SV có phiếu đăng ký đang chờ `gv02`, GV này đã đủ số SV hướng dẫn tối đa |
| `sv23@fit.test` | SV có đề cương chưa thuộc hội đồng nào |
| `sv24@fit.test` | SV có đề cương ở hội đồng sắp họp |
| `sv25@fit.test` | SV phải chỉnh sửa đề cương theo góp ý của hội đồng |
| `sv26@fit.test` | SV được hội đồng cho nộp lại đề cương |
| `sv27@fit.test` | SV đã nộp lại đề cương, hội đồng chưa có lịch họp lại |
| `sv28@fit.test` | SV có phiếu thay đổi đề tài đang chờ `gv06` xác nhận |
| `sv29@fit.test` | SV có khóa luận quét chưa đạt, đơn gia hạn đang chờ `gv04` xác nhận |
| `sv30@fit.test` | SV đã đổi tên đề tài, đơn gia hạn bị `gv04` trả về |

Hai tệp `danh_sach_sv.xlsx`, `danh_sach_gv.xlsx` trong thư mục `backend/sample/files` dùng để thử tải danh sách lên. Mỗi tệp có vài dòng sai để xem hệ thống báo lỗi.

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
database/     cấu trúc cơ sở dữ liệu, các ràng buộc, tên tiếng Việt của bảng và cột
backend/
  app/api/             đường dẫn API
  app/business/        lớp nghiệp vụ
  app/data/            truy cập dữ liệu
  app/infrastructure/  lưu tệp, email, mật khẩu, xuất .docx, đọc .xlsx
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
- **`relation "…" does not exist`**, hoặc lệnh nạp dữ liệu mẫu dừng lại vì gặp bảng có tên tiếng Việt: cơ sở dữ liệu được tạo từ bản cũ. Xóa bằng `docker compose down -v`, bật lại rồi nạp dữ liệu mẫu. Nếu chạy bằng `compose.app.yaml` thì thêm `-f compose.app.yaml` vào lệnh xóa.
- **Không cài được Docker**: cài PostgreSQL 16, tạo một cơ sở dữ liệu trống rồi sửa `DATABASE_URL` trong `.env`. Để trống `SMTP_HOST` thì hệ thống chỉ ghi email vào cơ sở dữ liệu, không gửi đi.
