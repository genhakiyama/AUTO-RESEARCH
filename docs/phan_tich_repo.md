# Phân tích kiến trúc Repository Auto-loop

> **Dự án:** Auto-loop (`genhakiyama/AUTO-RESEARCH`)  
> **Ngày phân tích:** 29/11/2026  
> **Ngôn ngữ / Stack:** Python, Groq API, Tavily Search API, GitHub Actions

---

## 1. Phân tích cấu trúc repo & cách triển khai

### 1.1. Cấu trúc thư mục hiện tại

```text
Auto-loop/
├── research_loop.py                  # Toàn bộ logic: config, prompt, search, LLM, judge, lưu file (223 dòng)
├── CRITERIA.md                       # File tiêu chí (chỉ để tham khảo, code hiện không đọc)
├── requirements.txt                  # 3 package (groq, tavily-python, python-dotenv) chưa pin version
├── reports/                          # Thư mục chứa báo cáo Markdown đầu ra
└── .github/workflows/
    └── daily-research.yml            # Cron mỗi 3 giờ, chạy script rồi push thẳng lên main
```

### 1.2. Cách triển khai (Luồng hoạt động)

Repo đi theo mô hình **Generator–Evaluator Loop** (*Reflection / Self-Critique pattern*) gọn nhẹ, chạy theo lịch bằng GitHub Actions:

```mermaid
flowchart TD
    A["Bắt đầu (topic)"] --> B["web_search (Tavily: finance, 3 ngày)"]
    B --> C["Cộng dồn vào accumulated_notes"]
    C --> D["synthesize_report (Writer - Groq)"]
    D --> E["evaluate_report (Judge - Groq JSON mode)"]
    E -->|"passed = true"| F["save_report (PASSED ✅)"]
    E -->|"passed = false & attempt < 3"| G["Cập nhật current_query = next_query"]
    G --> B
    E -->|"Hết MAX_RETRIES = 3"| H["save_report (FAILED ❌)"]
    F --> I["GitHub Actions: xóa reports/*.md cũ & push lên main"]
    H --> I
```

1. **Tìm kiếm (`web_search`)**: Truy vấn Tavily API (`search_depth="advanced"`, `max_results=5`, ưu tiên `topic="finance"` trong 3 ngày gần nhất).
2. **Tích lũy ngữ cảnh**: Cộng dồn kết quả tìm kiếm qua các vòng vào chuỗi `accumulated_notes`.
3. **Tổng hợp (`synthesize_report`)**: Gọi Groq API (mặc định `openai/gpt-oss-120b`) trong vai trò **Writer** để viết báo cáo tiếng Việt có gắn URL nguồn gốc.
4. **Kiểm định (`evaluate_report`)**: Gọi Groq API ở chế độ JSON (**Judge**) để chấm điểm bản nháp theo `REPORT_CRITERIA`. Nếu `passed=false`, lấy `next_query` chạy lại tối đa `MAX_RETRIES = 3` vòng.
5. **Lưu trữ & Tự động hóa**: Lưu báo cáo vào `reports/report_YYYY-MM-DD_HH-MM.md`. Workflow `daily-research.yml` xóa `reports/*.md` cũ rồi commit và push thẳng vào nhánh `main` mỗi 3 giờ.

---

## 2. Đánh giá Ưu điểm & Nhược điểm

### 2.1. Ưu điểm
- **Gọn nhẹ, zero-infrastructure**: Không cần server, database hay framework cồng kềnh (LangGraph/CrewAI); chỉ dùng 3 thư viện cơ bản và chạy miễn phí trên GitHub Actions.
- **Tư duy agentic đúng hướng**: Đã tách biệt vai trò *Writer* và *Judge* (`WRITER_MODEL`, `JUDGE_MODEL`), dùng JSON mode cho bước chấm điểm, và có `generate_with_fallback` xử lý retry lỗi `429`/`503` kèm chuyển đổi model dự phòng.
- **Giảm ảo giác (hallucination) ở mức cơ bản**: Lọc tin tài chính trong 3 ngày gần nhất và ép gắn URL nguồn gốc trực tiếp sau số liệu, sự kiện.

### 2.2. Nhược điểm & rủi ro kỹ thuật
- **Mất Single Source of Truth**: `CRITERIA.md` và hằng số `REPORT_CRITERIA` trong `research_loop.py` tồn tại song song; sửa `CRITERIA.md` sẽ không ảnh hưởng tới script.
- **Dùng Git nhánh `main` làm nơi lưu output**: Workflow xóa `reports/*.md` rồi commit thẳng lên `main` mỗi 3 giờ → làm bẩn `git log`, dễ gây merge conflict khi dev tạo PR, và mất lịch sử các báo cáo cũ.
- **Vòng lặp chưa khép kín phản hồi (Feedback Loop)**: Khi Judge trả về `reason`, vòng sau chỉ đổi `current_query` mà **không truyền `reason` hay bản nháp cũ về cho Writer**, nên Writer có thể lặp lại lỗi cũ.
- **Ngữ cảnh phình to & trùng lặp**: `accumulated_notes` nối chuỗi liên tục qua từng vòng, không loại trùng URL và không kiểm soát giới hạn token.
- **Thiên vị tự chấm (Self-preference bias)**: `WRITER_MODEL` và `JUDGE_MODEL` mặc định trỏ cùng 1 model (`openai/gpt-oss-120b`), dễ xảy ra tình trạng model tự chấm đạt cho bài mình viết.
- **Không pin phiên bản thư viện**: `requirements.txt` không khóa version cho `groq` và `tavily-python`, dễ gãy bất ngờ khi SDK cập nhật trên GitHub Actions.
- **Thiếu kiểm chứng xác định (Deterministic checks)**: Tin cậy hoàn toàn vào LLM Judge — nếu Writer bịa URL hoặc sai ngày tháng, Judge vẫn có thể chấm `PASSED ✅`.
- **Thiếu observability & cảnh báo**: Khi job lỗi hoặc ra `FAILED ❌` chỉ in log ra console GitHub Actions, không có cảnh báo (Slack/Telegram/Email) và không theo dõi token/chi phí.

---

## 3. So sánh với repo Loop Engineer chuyên nghiệp tại Software Company

| Khía cạnh | Repo hiện tại (Prototype / MVP) | Repo chuyên nghiệp (Production) |
| :--- | :--- | :--- |
| **Cấu trúc code** | 1 file script phẳng chứa cả config, prompt, tool, loop. | Tách module rõ ràng: `src/agents/`, `src/tools/`, `src/prompts/`, `src/schemas/`, `src/pipeline/`, `tests/`. |
| **Quản lý Prompt & Criteria** | Hardcode trong `.py`, gắn cứng chủ đề VinFast (VFS). | Tách ra file YAML/Jinja2 có version, nạp động theo `topic`/profile; một nguồn chân lý duy nhất. |
| **Data Contract & Validation** | `json.loads()` thủ công + `dict.get()`. | Dùng **Pydantic / JSON Schema** validate chặt đầu ra Judge, có cơ chế retry riêng khi parse lỗi. |
| **Kiểm định (Evaluation)** | 100% LLM-as-a-Judge sử dụng chung 1 model. | Kết hợp **Deterministic checks** (check HTTP URL, regex số liệu, timestamp) + **LLM Judge** bằng model độc lập. |
| **Kiểm soát vòng lặp** | `for` loop nối chuỗi string, không truyền `reason` về Writer. | State object tường minh (`LoopState`), dedup nguồn, truyền `critique` về Writer, giới hạn token/budget và dừng sớm. |
| **Lưu trữ Output & CI/CD** | Push output thẳng lên `main`; không có CI test. | **Tách biệt Code và Data** (output lưu lên S3/DB/Notion/Slack/nhánh riêng). CI bắt buộc chạy `pytest`, `ruff`, `mypy` trên PR. |
| **Observability & Evals** | `print()` ra stdout. | Structured logging, tracing (Langfuse / OpenTelemetry: latency, token, cost) và bộ **eval dataset** chấm định lượng. |
| **Dependency & Security** | `requirements.txt` không pin version. | `pyproject.toml` + lockfile (`uv.lock` / `poetry.lock`), timeout rõ ràng cho mọi API/HTTP call. |

---

## 4. Lộ trình 5 nâng cấp ưu tiên (thực tế, không over-engineer)

1. **Tách output khỏi nhánh `main`**: Đẩy báo cáo sang một nhánh riêng (ví dụ `reports` hoặc `gh-pages`), GitHub Release, hoặc gửi trực tiếp về Telegram/Slack/Email thay vì commit vào `main`.
2. **Thống nhất nguồn tiêu chí**: Đọc trực tiếp từ `CRITERIA.md` (hoặc xóa hẳn một bản) để giữ đúng 1 nguồn chân lý.
3. **Khép kín vòng lặp phản hồi**: Truyền `reason` từ Judge (và bản nháp trước) vào `synthesize_report` ở vòng sau, đồng thời lọc trùng URL trong `accumulated_notes`.
4. **Bổ sung Pydantic & Deterministic Checks**: Validate JSON đầu ra của Judge bằng Pydantic và kiểm tra bằng code xem các URL trong bản nháp có thực sự nằm trong `search_data` hay không.
5. **Pin version & thêm Unit Tests cơ bản**: Khóa phiên bản trong `requirements.txt` (hoặc chuyển sang `pyproject.toml` + `uv.lock`) và thêm unit test mock Groq/Tavily để CI tự kiểm tra trước khi merge PR.
