# Auto-loop

Hệ thống nghiên cứu tự động bằng AI: tìm kiếm thông tin trên web, tổng hợp báo cáo có trích dẫn bằng tiếng Việt, và tự đánh giá lặp lại theo bộ tiêu chí chất lượng trước khi lưu kết quả cuối cùng.

## Cách hoạt động

1. **Tìm kiếm (`web_search`)**: Truy vấn web qua Tavily API (`search_depth="advanced"`, tối đa 5 kết quả mỗi lượt).
2. **Tổng hợp (`synthesize_report`)**: Sử dụng Gemini (`gemini-4-hydrogen`) để viết bản nháp báo cáo súc tích bằng tiếng Việt, gắn kèm URL nguồn gốc dựa trên dữ liệu thu thập được.
3. **Kiểm định (`evaluate_report`)**: Sử dụng Gemini ở chế độ JSON để chấm điểm bản nháp dựa trên `CRITERIA.md`.
   - Nếu `passed` là `true`, báo cáo được lưu vào `reports/report_YYYY-MM-DD_HH-MM.md`.
   - Nếu `passed` là `false`, hệ thống đợi 15 giây rồi tìm kiếm bổ sung bằng `next_query` (tối đa `MAX_RETRIES = 3` vòng).

## Cấu trúc dự án

- `research_loop.py` — Script chính điều phối vòng lặp tìm kiếm, tổng hợp, chấm điểm và lưu báo cáo.
- `CRITERIA.md` — Bộ tiêu chí chấm điểm dùng cho bước kiểm định.
- `requirements.txt` — Danh sách thư viện Python cần thiết.
- `reports/` — Thư mục chứa các file báo cáo Markdown được tạo ra.
- `.github/workflows/daily-research.yml` — Workflow GitHub Actions để chạy tự động hằng ngày hoặc kích hoạt thủ công qua `workflow_dispatch`.

## Cài đặt

### 1. Cài đặt thư viện

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Cấu hình biến môi trường

Tạo file `.env` ở thư mục gốc dự án với các API key của bạn:

```env
GEMINI_API_KEY=your_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key
```

## Cách sử dụng

Chạy với chủ đề mặc định (`"Xu hướng công nghệ AI Agent mới nhất"`):

```bash
python research_loop.py
```

Hoặc truyền chủ đề tùy chỉnh qua tham số dòng lệnh:

```bash
python research_loop.py "Chủ đề nghiên cứu của bạn"
```

## Tự động hóa với GitHub Actions

Workflow trong `.github/workflows/daily-research.yml` hỗ trợ:
- **Chạy định kỳ mỗi 3 giờ** (`cron: '0 */3 * * *'`)
- **Chạy thủ công** qua `workflow_dispatch` với tùy chọn nhập `topic` (mặc định: `"Biến động giá cổ phiếu VinFast (VFS) trên sàn Nasdaq và tin tức mới nhất"`)

Để sử dụng, hãy thêm `GEMINI_API_KEY` và `TAVILY_API_KEY` vào **Settings > Secrets and variables > Actions** của repository. Báo cáo sau khi tạo sẽ được tự động commit và push vào thư mục `reports/`.
