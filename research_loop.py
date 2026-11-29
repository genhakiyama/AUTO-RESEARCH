import os
import sys
import json
import time
from datetime import datetime
from dotenv import load_dotenv
from groq import Groq, APIStatusError
from tavily import TavilyClient

# 1. Nạp API Key từ file .env (local) hoặc GitHub Secrets (cloud)
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

if not GROQ_API_KEY or not TAVILY_API_KEY:
    print("❌ Lỗi: Thiếu GROQ_API_KEY hoặc TAVILY_API_KEY trong file .env")
    sys.exit(1)

client = Groq(api_key=GROQ_API_KEY)
tavily = TavilyClient(api_key=TAVILY_API_KEY)

DEFAULT_MODEL = os.getenv("MODEL_NAME", "openai/gpt-oss-120b")
WRITER_MODEL = os.getenv("WRITER_MODEL", DEFAULT_MODEL)
JUDGE_MODEL = os.getenv("JUDGE_MODEL", DEFAULT_MODEL)

FALLBACK_MODELS = [
    m.strip()
    for m in os.getenv("FALLBACK_MODELS", "").split(",")
    if m.strip()
]
MAX_RETRIES = 3

REPORT_CRITERIA = """
# TIÊU CHÍ CHẤM ĐIỂM BÁO CÁO CỔ PHIẾU VINFAST (VFS)

Một bản nháp chỉ được đánh giá là **PASSED (true)** khi đáp ứng ĐỒNG THỜI tất cả các yêu cầu sau:
1. **Độ mới (Bắt buộc):** Có dữ liệu giá cổ phiếu VFS (giá đóng cửa hoặc giá giao dịch gần nhất, biên độ tăng/giảm %) trong vòng 24–72 giờ gần nhất.
2. **Độ đầy đủ:** Bao gồm ít nhất 3 mục rõ ràng (dạng gạch đầu dòng hoặc bảng):
   - Diễn biến giá & thanh khoản gần nhất trên sàn Nasdaq.
   - Tin tức/sự kiện chính tác động đến giá (doanh số giao xe, báo cáo tài chính, mở rộng thị trường, chính sách xe điện).
   - Nhận định hoặc xu hướng ngắn hạn từ các nguồn tài chính.
3. **Độ tin cậy & Trích dẫn:** Mọi con số về giá, % biến động và sự kiện BẮT BUỘC có URL nguồn gốc đi kèm (ưu tiên Reuters, Bloomberg, Yahoo Finance, CNBC, MarketWatch, CafeF, VnExpress).

Đánh giá **FAILED (false)** nếu:
- Chỉ có tin cũ (trên 1 tuần) mà không có mức giá giao dịch gần nhất.
- Thiếu số liệu giá cụ thể hoặc thiếu link trích dẫn nguồn.
""".strip()

DEFAULT_TOPIC = "Cổ phiếu VinFast VFS hôm nay: giá đóng cửa, biến động và tin tức mới nhất"


def generate_with_fallback(prompt: str, primary_model: str, json_mode: bool = False, max_attempts: int = 3) -> str:
    """Gọi Groq với model chính (có retry khi 429/503); tự chuyển sang FALLBACK_MODELS nếu vẫn lỗi."""
    models_to_try = [primary_model] + [m for m in FALLBACK_MODELS if m != primary_model]
    last_error = None

    for model in models_to_try:
        for i in range(max_attempts):
            try:
                kwargs = {
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                }
                if json_mode:
                    kwargs["response_format"] = {"type": "json_object"}
                response = client.chat.completions.create(**kwargs)
                text = response.choices[0].message.content
                if not text:
                    raise ValueError("Response rỗng hoặc bị chặn")
                return text
            except APIStatusError as e:
                last_error = e
                if e.status_code in (429, 503) and i < max_attempts - 1:
                    wait_time = 20 * (i + 1)
                    print(f"⚠️ Model '{model}' quá tải ({e.status_code}), đợi {wait_time}s rồi thử lại...")
                    time.sleep(wait_time)
                else:
                    print(f"⚠️ Model '{model}' gặp lỗi ({e}), đang thử model dự phòng...")
                    break
            except Exception as e:
                last_error = e
                print(f"⚠️ Model '{model}' gặp lỗi ({e}), đang thử model dự phòng...")
                break

    raise last_error


def web_search(query: str) -> str:
    """Tìm kiếm web qua Tavily (ưu tiên tin tài chính 3 ngày gần nhất) và gom kết quả kèm URL."""
    try:
        try:
            response = tavily.search(
                query=query,
                search_depth="advanced",
                max_results=5,
                topic="finance",
                days=3,
            )
        except TypeError:
            # SDK cũ không nhận tham số topic/days -> tìm kiếm thường
            response = tavily.search(query=query, search_depth="advanced", max_results=5)
    except Exception as e:
        print(f"⚠️ Tavily lỗi: {e}")
        return ""

    results_text = ""
    for item in response.get("results", []):
        published = item.get("published_date", "")
        results_text += (
            f"- Tiêu đề: {item.get('title', '')}\n"
            f"  URL: {item.get('url', '')}\n"
            f"  Ngày đăng: {published or 'không rõ'}\n"
            f"  Nội dung: {item.get('content', '')}\n\n"
        )
    return results_text


def synthesize_report(topic: str, notes: str, criteria: str) -> str:
    """Vai trò NGƯỜI VIẾT: Tổng hợp dữ liệu bám sát bộ tiêu chí và có trích dẫn."""
    today = datetime.now().strftime("%Y-%m-%d")
    prompt = f"""
    Bạn là chuyên gia phân tích tài chính. Hôm nay là ngày {today}.
    Dựa CHỈ vào các nguồn dữ liệu dưới đây, hãy viết một báo cáo súc tích bằng tiếng Việt cho chủ đề: "{topic}".

    BẮT BUỘC tuân thủ đầy đủ các tiêu chí sau khi viết:
    {criteria}

    Lưu ý quan trọng:
    - Không tự bịa số liệu giá hoặc URL nếu dữ liệu thu thập không có.
    - Gắn trực tiếp URL nguồn gốc ngay sau các con số giá, % biến động và sự kiện quan trọng.

    DỮ LIỆU THU THẬP ĐƯỢC:
    {notes}
    """
    return generate_with_fallback(prompt, WRITER_MODEL)


def evaluate_report(topic: str, draft: str, criteria: str) -> dict:
    """Vai trò GIÁM KHẢO: Chấm điểm độc lập và bắt buộc trả về JSON."""
    today = datetime.now().strftime("%Y-%m-%d")
    prompt = f"""
    Bạn là giám khảo kiểm định chất lượng nghiêm khắc. Hôm nay là ngày {today}.
    Hãy đối chiếu BẢN NHÁP với TIÊU CHÍ cho chủ đề "{topic}".

    TIÊU CHÍ:
    {criteria}

    BẢN NHÁP:
    {draft}

    Trả về ĐÚNG định dạng JSON sau (không thêm văn bản ngoài JSON):
    {{
        "passed": true hoặc false,
        "reason": "Giải thích ngắn gọn lý do đạt hoặc chưa đạt",
        "next_query": "Từ khóa tìm kiếm cụ thể để bổ sung phần còn thiếu (để trống nếu passed=true)"
    }}
    """
    text = generate_with_fallback(
        prompt,
        JUDGE_MODEL,
        json_mode=True,
    )
    # Gỡ rào markdown nếu model lỡ bọc ```json ... ```
    text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    data = json.loads(text)
    if isinstance(data, list) and data:
        data = data[0]
    if not isinstance(data, dict):
        raise ValueError("JSON của giám khảo không phải object")
    return data


def save_report(topic: str, content: str, status: str):
    """Lưu báo cáo ra file Markdown trong thư mục reports/."""
    os.makedirs("reports", exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d_%H-%M")
    filename = f"reports/report_{date_str}.md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"# Báo cáo: {topic}\n")
        f.write(f"- **Thời gian:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"- **Trạng thái kiểm định:** {status}\n\n---\n\n")
        f.write(content)
    print(f"💾 Đã lưu báo cáo tại: {filename}")


def run_research_loop(topic: str):
    criteria = REPORT_CRITERIA
    current_query = topic
    accumulated_notes = ""
    final_draft = ""
    status = "FAILED ❌"

    for attempt in range(1, MAX_RETRIES + 1):
        print(f"\n🔄 [Vòng {attempt}/{MAX_RETRIES}] Đang tìm kiếm: {current_query}")
        search_data = web_search(current_query)
        accumulated_notes += f"\n=== Kết quả vòng {attempt} (Query: {current_query}) ===\n{search_data}"

        print("✍️  Đang tổng hợp bản nháp...")
        final_draft = synthesize_report(topic, accumulated_notes, criteria)

        print("⚖️  Giám khảo đang chấm điểm...")
        try:
            verdict = evaluate_report(topic, final_draft, criteria)
        except (json.JSONDecodeError, ValueError, TypeError) as e:
            print(f"⚠️ Giám khảo trả JSON lỗi ({e}), coi như chưa đạt.")
            verdict = {"passed": False, "reason": "Giám khảo trả JSON không hợp lệ", "next_query": ""}

        if verdict.get("passed") is True:
            print("✅ Bản nháp đạt tiêu chí!")
            status = "PASSED ✅"
            break

        reason = verdict.get("reason", "Không rõ lý do")
        print(f"❌ Chưa đạt: {reason}")
        status = f"FAILED ❌ - {reason}"
        current_query = verdict.get("next_query") or topic

    save_report(topic, final_draft, status)


if __name__ == "__main__":
    topic_input = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else DEFAULT_TOPIC
    run_research_loop(topic_input)