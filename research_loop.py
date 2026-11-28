import os
import sys
import json
import time
from datetime import datetime
from dotenv import load_dotenv
from google import genai
from google.genai import types
from tavily import TavilyClient

# 1. Nạp API Key từ file .env (local) hoặc GitHub Secrets (cloud)
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

if not GEMINI_API_KEY or not TAVILY_API_KEY:
    print("❌ Lỗi: Thiếu GEMINI_API_KEY hoặc TAVILY_API_KEY trong file .env")
    sys.exit(1)

client = genai.Client(api_key=GEMINI_API_KEY)
tavily = TavilyClient(api_key=TAVILY_API_KEY)

MODEL_NAME = "gemini-4-hydrogen"
MAX_RETRIES = 3

def load_criteria() -> str:
    with open("CRITERIA.md", "r", encoding="utf-8") as f:
        return f.read()

def web_search(query: str) -> str:
    """Tìm kiếm web qua Tavily và gom kết quả kèm URL."""
    response = tavily.search(query=query, search_depth="advanced", max_results=5)
    results_text = ""
    for item in response.get("results", []):
        results_text += f"- Tiêu đề: {item['title']}\n  URL: {item['url']}\n  Nội dung: {item['content']}\n\n"
    return results_text

def synthesize_report(topic: str, notes: str) -> str:
    """Vai trò NGƯỜI VIẾT: Tổng hợp dữ liệu thành báo cáo có trích dẫn."""
    prompt = f"""
    Bạn là chuyên gia phân tích thông tin. Dựa CHỈ vào các nguồn dữ liệu dưới đây, hãy viết một báo cáo súc tích bằng tiếng Việt cho chủ đề: "{topic}".
    Bắt buộc gắn URL nguồn gốc ngay sau các số liệu/nhận định quan trọng.

    DỮ LIỆU THU THẬP ĐƯỢC:
    {notes}
    """
    response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
    return response.text

def evaluate_report(topic: str, draft: str, criteria: str) -> dict:
    """Vai trò GIÁM KHẢO: Chấm điểm độc lập và bắt buộc trả về JSON."""
    prompt = f"""
    Bạn là giám khảo kiểm định chất lượng nghiêm khắc. Hãy đối chiếu BẢN NHÁP với TIÊU CHÍ cho chủ đề "{topic}".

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
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json")
    )
    return json.loads(response.text)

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
    criteria = load_criteria()
    current_query = topic
    accumulated_notes = ""
    final_draft = ""

    for attempt in range(1, MAX_RETRIES + 1):
        print(f"\n🔄 [Vòng {attempt}/{MAX_RETRIES}] Đang tìm kiếm: {current_query}")
        search_data = web_search(current_query)
        accumulated_notes += f"\n=== Kết quả vòng {attempt} (Query: {current_query}) ===\n{search_data}"

        print("✍️  Đang tổng hợp bản nháp...")
        final_draft = synthesize_report(topic, accumulated_notes)

        print("⚖️  Giám khảo đang chấm điểm...")
        verdict = evaluate_report(topic, final_draft, criteria)

        if verdict.get("passed"):
            print(f"✅ ĐẠT CHUẨN! Lý do: {verdict.get('reason')}")
            save_report(topic, final_draft, "PASSED")
            return

        print(f"❌ CHƯA ĐẠT: {verdict.get('reason')}")
        if attempt < MAX_RETRIES:
            current_query = verdict.get("next_query", topic)
            print(f"⏳ Nghỉ 15 giây tránh Rate Limit, sau đó tìm tiếp: '{current_query}'...")
            time.sleep(15)

    print("\n⛔ Đã chạm giới hạn MAX_RETRIES nhưng vẫn chưa đạt đủ tiêu chí.")
    warning = f"> **Lưu ý:** Báo cáo dừng sau {MAX_RETRIES} vòng thử. Thiếu sót còn lại: {verdict.get('reason')}\n\n"
    save_report(topic, warning + final_draft, "INCOMPLETE (MAX_RETRIES)")

if __name__ == "__main__":
    topic_input = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Xu hướng công nghệ AI Agent mới nhất"
    run_research_loop(topic_input)