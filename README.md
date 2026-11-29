# Auto-loop

Hệ thống nghiên cứu tự động bằng AI: tìm kiếm tin tức tài chính trên web, tổng hợp báo cáo có trích dẫn bằng tiếng Việt, và tự kiểm định lặp lại theo bộ tiêu chí chất lượng trước khi lưu kết quả cuối cùng.

## Cách hoạt động

1. **Tìm kiếm (`web_search`)**: Truy vấn web qua Tavily API (`search_depth="advanced"`, `max_results=5`, ưu tiên `topic="finance"` trong 3 ngày gần nhất).
2. **Tổng hợp (`synthesize_report`)**: Sử dụng Groq API (mặc định `openai/gpt-oss-120b`) trong vai trò **Người viết** để tổng hợp báo cáo súc tích bằng tiếng Việt, gắn kèm URL nguồn gốc trực tiếp sau các số liệu và sự kiện.
3. **Kiểm định (`evaluate_report`)**: Sử dụng Groq API ở chế độ JSON (`response_format={"type": "json_object"}`) trong vai trò **Giám khảo** để chấm điểm bản nháp dựa trên bộ tiêu chí `REPORT_CRITERIA` trong `research_loop.py`:
   - Nếu `passed` là `true`, vòng lặp kết thúc sớm với trạng thái `PASSED ✅`.
   - Nếu `passed` là `false`, hệ thống dùng `next_query` do giám khảo đề xuất để tìm kiếm bổ sung và viết lại (tối đa `MAX_RETRIES = 3` vòng).
4. **Cơ chế dự phòng (`generate_with_fallback`)**: Tự động retry khi gặp lỗi quá tải (`429`/`503`) và chuyển sang danh sách `FALLBACK_MODELS` nếu model chính gặp sự cố.
5. **Lưu báo cáo (`save_report`)**: Xuất báo cáo cuối cùng (kèm thời gian và trạng thái kiểm định) vào `reports/report_YYYY-MM-DD_HH-MM.md`.

## Cấu trúc dự án

- `research_loop.py` — Script chính điều phối vòng lặp tìm kiếm, tổng hợp, chấm điểm (kèm `REPORT_CRITERIA`) và lưu báo cáo.
- `CRITERIA.md` — Tài liệu tham khảo bộ tiêu chí chất lượng báo cáo.
- `requirements.txt` — Danh sách thư viện Python (`groq`, `tavily-python`, `python-dotenv`).
- `reports/` — Thư mục chứa các file báo cáo Markdown được tạo ra.
- `.github/workflows/daily-research.yml` — Workflow GitHub Actions tự động chạy định kỳ hoặc kích hoạt thủ công qua `workflow_dispatch`.

## Cài đặt

### 1. Cài đặt thư viện

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Cấu hình biến môi trường

Tạo file `.env` ở thư mục gốc dự án với các API key bắt buộc:

```env
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
```

Các biến tùy chọn để tùy chỉnh model trên Groq:

```env
MODEL_NAME=openai/gpt-oss-120b
WRITER_MODEL=openai/gpt-oss-120b
JUDGE_MODEL=openai/gpt-oss-120b
FALLBACK_MODELS=llama-3.3-70b-versatile,mixtral-8x7b-32768
```

## Cách sử dụng

Chạy với chủ đề mặc định (`"Cổ phiếu VinFast VFS hôm nay: giá đóng cửa, biến động và tin tức mới nhất"`):

```bash
python research_loop.py
```

Hoặc truyền chủ đề tùy chỉnh qua tham số dòng lệnh:

```bash
python research_loop.py "Chủ đề nghiên cứu của bạn"
```

## Tự động hóa với GitHub Actions

Workflow trong `.github/workflows/daily-research.yml` hỗ trợ:
- **Chạy định kỳ mỗi 3 giờ** (`cron: '0 */3 * * *'`).
- **Chạy thủ công** qua `workflow_dispatch` với tùy chọn nhập `topic` (mặc định: `"Biến động giá cổ phiếu VinFast (VFS) trên sàn Nasdaq và tin tức mới nhất"`).

Để kích hoạt:
1. Thêm `GROQ_API_KEY` và `TAVILY_API_KEY` vào **Settings > Secrets and variables > Actions** của repository.
2. Mỗi lần chạy, workflow sẽ xóa các báo cáo cũ (`reports/*.md`), tạo báo cáo mới nhất rồi tự động commit và push vào thư mục `reports/`.
