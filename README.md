# Nghiên cứu PostgreSQL cho NIDS dựa trên dữ liệu luồng

## Thông tin đề tài

- Tên đề tài: Tìm hiểu và ứng dụng Cơ sở dữ liệu Quan hệ Hướng đối tượng trong Hệ thống Phát hiện Xâm nhập Mạng dựa trên dữ liệu Flow-based
- Nhóm số: 17
- Thành viên 01: Đoàn Chánh Thống - 240201025
- Thành viên 02: Nguyễn Đức Chính - 240201005

## Mục tiêu

Đề tài sử dụng miền dữ liệu phát hiện xâm nhập mạng dựa trên dữ liệu luồng, tức flow-based Network Intrusion Detection System, làm kịch bản ứng dụng để tìm hiểu PostgreSQL trong môn Cơ sở dữ liệu nâng cao.

Trọng tâm của đề tài không phải là xây dựng hệ thống NIDS thời gian thực, không xử lý trực tiếp gói tin PCAP và không tối ưu độ chính xác của mô hình học máy. Trọng tâm chính là thiết kế, vận hành và đánh giá cơ sở dữ liệu PostgreSQL theo hai hướng:

- Cơ sở dữ liệu quan hệ truyền thống.
- Cơ sở dữ liệu quan hệ hướng đối tượng trong PostgreSQL.

Random Forest chỉ được dùng như thành phần hỗ trợ để mô phỏng dự đoán, sinh dữ liệu cảnh báo và phục vụ luồng demo trên dashboard.

## Miền dữ liệu

Dữ liệu đầu vào là dữ liệu luồng dạng CSV/Parquet theo cấu trúc CICFlowMeter hoặc CIC-IDS2017 đã xử lý.

Trong phạm vi chính, hệ thống không xử lý trực tiếp PCAP và không chạy CICFlowMeter để trích xuất đặc trưng từ gói tin thô.

## Định hướng theo giai đoạn

### Giai đoạn 01 - Cơ sở dữ liệu quan hệ baseline

Giai đoạn 01 thiết lập phiên bản baseline bằng mô hình cơ sở dữ liệu quan hệ truyền thống.

Nội dung chính:

- Thiết kế schema quan hệ trong PostgreSQL.
- Import dữ liệu luồng đã xử lý.
- Xây dựng backend bằng FastAPI.
- Quản lý migration bằng Alembic.
- Mô phỏng dự đoán bằng Random Forest để sinh prediction và alert.
- Xây dựng dashboard demo cho Overview, Flows, Alerts, Imports và Model/Experiment.
- Đánh giá baseline theo ba nhóm bài toán dữ liệu.

Giai đoạn 01 đóng vai trò mốc đối chứng, chưa phải phiên bản tối ưu quan hệ hướng đối tượng.

### Giai đoạn 02 - Cơ sở dữ liệu quan hệ hướng đối tượng

Giai đoạn 02 sẽ thiết lập phiên bản PostgreSQL quan hệ hướng đối tượng/optimized và đánh giá lại trên cùng miền dữ liệu.

Mục tiêu của giai đoạn này là so sánh với baseline ở Giai đoạn 01 theo cùng ba nhóm bài toán dữ liệu:

- cách lấy dữ liệu từ database;
- quản lý kết nối database;
- transaction và truy cập đồng thời.

Các hướng có thể cân nhắc gồm kiểu dữ liệu PostgreSQL phù hợp hơn cho dữ liệu mạng, chiến lược index/query, view/materialized view, quản lý connection pool, một kịch bản transaction/concurrency đại diện và security/access ở mức minh họa nếu được duyệt.

## Phạm vi đánh giá

Đề tài đánh giá cơ sở dữ liệu theo ba nhóm bài toán chính. Ở mỗi nhóm, hệ thống chọn một số kịch bản đại diện để so sánh giữa baseline quan hệ ở Giai đoạn 01 và phiên bản PostgreSQL quan hệ hướng đối tượng/optimized ở Giai đoạn 02.

### 1. Cách lấy dữ liệu từ database

Tập trung vào cách PostgreSQL phục vụ dữ liệu cho API/dashboard thông qua các truy vấn đại diện, bao gồm phân trang, lọc dữ liệu, index, `EXPLAIN ANALYZE` và thời gian phản hồi API.

### 2. Quản lý kết nối database

Tập trung vào cách backend quản lý kết nối đến PostgreSQL, bao gồm shared engine, vòng đời session, connection pool cơ bản và quan sát kết nối khi có nhiều request ở mức demo.

### 3. Transaction và truy cập đồng thời

Tập trung vào tính nhất quán dữ liệu trong các thao tác quan trọng như import dữ liệu, prediction batch, rollback/duplicate prevention và một kịch bản concurrency đại diện nếu được triển khai.

Security/access được xem là phần bổ sung nhỏ, có thể minh họa bằng 3 role như admin, analyst và viewer nếu được duyệt.

## Công nghệ sử dụng

- PostgreSQL
- FastAPI
- SQLModel/SQLAlchemy
- Alembic
- Bootstrap SB Admin
- Random Forest offline
- Python 3.11
- uv

## Cấu trúc repo

```text
app/              FastAPI app, models, services, static dashboard
alembic/          Alembic migration
scripts/          Script import dữ liệu và chạy dự đoán
notebooks/        Notebook hỗ trợ giai đoạn 01
datasets/         Thư mục local cho dữ liệu, không commit
models/           Thư mục local cho model artifacts, không commit
main.py           FastAPI entry point
.env.example      Mẫu cấu hình môi trường
```

## Dữ liệu và model artifacts

Dataset và model artifacts không được commit lên Git.

Tải các file cần thiết từ Google Drive:

```text
https://drive.google.com/drive/folders/16xRN3__vQMpkMczoZpsLDEdFsVy-7MEJ?usp=sharing
```

Đặt file vào các vị trí local:

```text
datasets/raw/*.csv
datasets/processed/nids_processed.parquet
datasets/processed/scaler.pkl
datasets/processed/label_encoder.pkl
models/random_forest_model.pkl
models/feature_names.pkl
models/feature_importance.csv
```

## Chạy Giai đoạn 01

Cài đặt môi trường:

```bash
uv sync
cp .env.example .env
```

Cập nhật `DATABASE_URL` trong `.env`:

```text
DATABASE_URL=postgresql+psycopg://postgres:CHANGE_ME@localhost:5433/nids_oorm
```

Chạy migration:

```bash
uv run alembic upgrade head
```

Import dữ liệu demo:

```bash
uv run python scripts/import_processed_sample.py --mode stratified --limit 10000
```

Chạy mô phỏng dự đoán:

```bash
uv run python scripts/run_prediction_batch.py --import-batch-id 2
```

Chạy dashboard:

```bash
uv run uvicorn main:app --host 127.0.0.1 --port 8000
```

Mở dashboard:

```text
http://127.0.0.1:8000/dashboard/index.html
```

Thông số demo thường dùng:

```text
import_batch_id=2
prediction_batch_id=3
```

## Lưu ý phạm vi

* Giai đoạn 01 là baseline cơ sở dữ liệu quan hệ, chưa phải phiên bản quan hệ hướng đối tượng.
* Giai đoạn 02 là hướng so sánh PostgreSQL object-relational/optimized, chưa thuộc phần đóng Giai đoạn 01.
* Hệ thống không xử lý PCAP trực tiếp.
* Hệ thống không chạy CICFlowMeter trong phạm vi chính.
* Random Forest chỉ hỗ trợ mô phỏng prediction/alert, không phải trọng tâm nghiên cứu.
* TimescaleDB, benchmark tải nặng, full security/access và full SOC workflow chỉ là hướng mở rộng nếu được duyệt.
