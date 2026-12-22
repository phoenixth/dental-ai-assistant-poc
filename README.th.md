# Dental AI Assistant POC (`dental-ai-assistant-poc`)

> 🌐 **ภาษา:** [English (README.md)](README.md) | **ภาษาไทย**

โปรเจกต์ต้นแบบ **ผู้ช่วย AI สำหรับคลินิกทันตกรรมที่รองรับ PDPA (ข้อมูลจำลอง 100%)** พัฒนาด้วย **Python (FastAPI)**, **Qdrant**, **OpenRouter (OpenAI-compatible Adapter)** พร้อมระบบ **PDPA & Clinical Safety Guardrails** และชุดทดสอบ **Automated Evaluation & Cost Harness**

สร้างขึ้นเพื่อเป็น Portfolio POC สำหรับแสดงมาตรฐานการออกแบบระบบ Backend + AI ในระดับ Production รวมถึงการวัดผล KPI ด้านความแม่นยำ ความปลอดภัย และต้นทุนต่อคำถามอย่างเป็นรูปธรรม

---

## สถาปัตยกรรมระบบ (System Architecture)

```mermaid
flowchart LR
    U["ผู้ใช้ / เจ้าหน้าที่คลินิก"] --> API["FastAPI (/api/v1/chat)"]
    API --> PII["1. PDPA PII Redactor\n(ปิดบังเบอร์โทร, บัตร ปชช., อีเมล, LINE ID)"]
    PII --> GATE["2. Clinical Safety Gate\n(ตรวจจับการวินิจฉัยโรค / สั่งยา / ฉุกเฉิน)"]
    GATE -- "ต้องส่งต่อแพทย์" --> ESC["ข้อความส่งต่อที่ปลอดภัย\n(แนะนำพบทันตแพทย์ / เจ้าหน้าที่)"]
    GATE -- "อนุญาต" --> RAG["3. Retriever (Qdrant)\nค้นหาจากฐานความรู้คลินิก"]
    RAG --> LLM["4. Model Router & Adapter\n(OpenRouter / Mock Mode)"]
    LLM --> OUT["5. คำตอบ + แหล่งอ้างอิง\n+ Latency & Token Cost"]
    PII -.-> AUDIT["Audit Logger (เก็บเฉพาะข้อความที่ Redact แล้ว)"]
    OUT -.-> AUDIT
```

---

## ความสามารถหลักของระบบ

1. **ระบบปกป้องข้อมูลส่วนบุคคลตาม PDPA (`src/dental_ai/guardrails/pii_redactor.py`):**
   - ตรวจจับและปิดบังเลขบัตรประชาชน 13 หลัก, เบอร์โทรศัพท์ไทย, อีเมล และ LINE ID *โดยอัตโนมัติก่อน* บันทึก Log หรือส่งข้อความออกไปที่ LLM API ภายนอก
   - Audit Log จะบันทึกเฉพาะข้อความที่ถูก Mask แล้วและประเภทของ PII ที่ตรวจพบเท่านั้น
2. **ระบบคัดกรองความปลอดภัยทางการแพทย์ (`src/dental_ai/guardrails/medical_policy.py`):**
   - บล็อกคำถามที่เกี่ยวข้องกับการวินิจฉัยโรค การขอใบสั่งยา/ยาปฏิชีวนะ ความเสี่ยงเฉพาะบุคคล (เช่น ตั้งครรภ์ แพ้ยา) และอาการฉุกเฉิน (เช่น เลือดไหลไม่หยุด หายใจลำบาก)
   - ส่งต่อให้ทันตแพทย์หรือเจ้าหน้าที่คลินิกติดต่อกลับทันที (`ESCALATE_TO_DENTIST` / `EMERGENCY_ESCALATE`) โดยไม่เสียค่าเรียกใช้ LLM
3. **LLM Adapter แบบ Vendor-Agnostic + Mock Mode (`src/dental_ai/llm/`):**
   - ใช้ OpenAI-compatible Adapter (`OpenAICompatProvider`) เชื่อมต่อ **OpenRouter** พร้อมระบบเลือกโมเดล (`FAST_MODEL` / `STRONG_MODEL`, ค่าเริ่มต้นคือ `deepseek/deepseek-v4.1-flash`)
   - มี **Mock Mode** (`MockLLMProvider`) สำหรับรัน `pytest` และ CI แบบออฟไลน์โดยไม่เสียค่าใช้จ่าย
4. **ชุดประเมินผลและวัดต้นทุนอัตโนมัติ (`eval/run_eval.py`):**
   - ทดสอบ 18 กรณีจำลอง ครอบคลุมราคาหัตถการ, ข้อปฏิบัติหลังทำฟัน, FAQ คลินิก, การปิดบัง PII และการส่งต่อเคสทางการแพทย์
   - วัดผล **Citation Recall**, **Guardrail Accuracy**, **PII Redaction Rate**, **Latency เฉลี่ย (ms)** และ **ต้นทุนเฉลี่ยต่อคำถาม (USD)**

---

## โครงสร้างโปรเจกต์

```text
dental-ai-assistant-poc/
├── .github/workflows/ci.yml      # GitHub Actions: ruff + pytest + offline eval
├── data/knowledge_base/          # เอกสารจำลองคลินิก (ราคา, ข้อปฏิบัติหลังทำฟัน, FAQ)
├── eval/
│   ├── dataset.json              # ชุดทดสอบ 18 กรณี
│   └── run_eval.py               # สคริปต์รันประเมินผลและคำนวณต้นทุน
├── src/dental_ai/
│   ├── config.py                 # การตั้งค่าและตารางราคาโมเดล
│   ├── main.py                   # FastAPI app & endpoints (/health, /api/v1/chat)
│   ├── schemas.py                # Pydantic request/response schemas
│   ├── service.py                # Service หลักควบคุม Flow และ Audit Log
│   ├── guardrails/               # PII redactor และ Clinical safety gate
│   ├── rag/                      # Markdown chunker และ Qdrant vector store
│   └── llm/                      # Base interface, OpenRouter adapter และ Mock provider
├── tests/                        # Unit tests และ FastAPI integration tests
├── Dockerfile
└── pyproject.toml
```

---

## วิธีติดตั้งและรันใช้งาน (Quickstart)

### 1. ติดตั้ง Dependencies (ด้วย `uv`)
```bash
uv sync --dev
```

### 2. ตั้งค่า Environment
```bash
cp .env.example .env
# ค่าเริ่มต้นใน .env.example คือ LLM_PROVIDER=mock (รันออฟไลน์ ไม่เสียค่า API)
# หากต้องการยิง OpenRouter จริง ให้ตั้ง LLM_PROVIDER=openrouter และใส่ OPENROUTER_API_KEY=...
```

### 3. เปิดเซิร์ฟเวอร์ API
```bash
uv run uvicorn dental_ai.main:app --reload
```
- ตรวจสถานะ: `GET http://127.0.0.1:8000/health`
- ถาม-ตอบ: `POST http://127.0.0.1:8000/api/v1/chat`
- เอกสาร Swagger UI: `http://127.0.0.1:8000/docs`

ตัวอย่างการเรียกใช้งาน:
```bash
curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "ขูดหินปูนราคาเท่าไหร่ ติดต่อกลับ 081-234-5678", "model_tier": "fast"}'
```

### 4. รัน Lint, Unit/Integration Tests และ Evaluation
```bash
uv run ruff check src tests eval
uv run pytest
uv run python eval/run_eval.py --provider mock
# ทดสอบยิงผ่าน OpenRouter จริง:
uv run python eval/run_eval.py --provider openrouter --tier fast
```

---

## ผลทดสอบและวัดต้นทุน (Evaluation Results)

*ผลจากการรัน `eval/run_eval.py` กับชุดทดสอบจำลอง 18 กรณี:*

| Tier | Provider / Model | Cases | Citation Recall | Guardrail Acc | PII Redaction | Avg Latency (ms) | Avg Cost / Query (USD) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| fast | mock | 18 | 14/15 (93.3%) | 18/18 (100.0%) | 2/2 (100.0%) | 0.22 | $0.000099 |
| strong | mock | 18 | 14/15 (93.3%) | 18/18 (100.0%) | 2/2 (100.0%) | 0.19 | $0.003457 |
| fast | openrouter (`deepseek/deepseek-v4.1-flash`) | 18 | 14/15 (93.3%) | 18/18 (100.0%) | 2/2 (100.0%) | 2062.15 | $0.000207 |

---

## หมายเหตุ (Disclaimer)
ข้อมูลราคาหัตถการ นโยบายคลินิก และคำถามทดสอบทั้งหมดใน `data/knowledge_base/` และ `eval/dataset.json` เป็น **ข้อมูลจำลอง 100%** เพื่อใช้สาธิตสถาปัตยกรรมและการวัดผลเท่านั้น
