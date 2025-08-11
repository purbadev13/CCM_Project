import re
import json
from typing import Any, Tuple
from transformers import pipeline
from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import QuerySet

from .models import Control, ControlAssessment, User, DataSource

# -------------------- Hugging Face pipelines --------------------
GENERATOR_MODEL = getattr(settings, "NL2ORM_MODEL", "google/flan-t5-large")
SUMMARIZER_MODEL = getattr(settings, "SUMMARIZER_MODEL", "facebook/bart-large-cnn")

generator = pipeline("text2text-generation", model=GENERATOR_MODEL)
summarizer = pipeline("summarization", model=SUMMARIZER_MODEL)

# -------------------- Dangerous patterns --------------------
DANGEROUS_PATTERNS = [
    r"\bdelete\b", r"\bupdate\b", r"\braw\b", r"\bexecute\b", r"\bexec\b", r"\beval\b",
    r"\bimport\b", r"\bopen\b", r"\bos\b", r"\bsubprocess\b", r";", r"__", r"pickle", r"socket"
]

# -------------------- Prompt --------------------
DB_SCHEMA = """
Tables and fields (Django models):

User: id, username, full_name, email_id, business_unit, created_at, updated_at
DataSource: id, type, owner_id (FK -> User)
Control: id, control_name, data_source_id (FK -> DataSource), frequency, owner_id (FK -> User), assessor_id (FK -> User), created_at, updated_at
ControlAssessment: id, control_id (FK -> Control), status, created_at, updated_at
"""

PROMPT_TEMPLATE = DB_SCHEMA + """

Instruction:
Given the user's question, produce ONLY a SINGLE valid Django ORM expression in Python.
Rules:
- Start with the model name (Control, ControlAssessment, User, DataSource) followed by `.objects`
- Use ORM methods like filter(), values(), count(), annotate()
- Always return a valid expression that can be directly evaluated in Python without imports.
- Never wrap ORM queries inside Python's built-in count(), len(), or similar — instead use `.count()`.
- Do not add explanations or markdown, only the expression.

Question: "{question}"
"""

# -------------------- Safety helpers --------------------
def contains_dangerous(text: str) -> Tuple[bool, str]:
    lowered = text.lower()
    for pat in DANGEROUS_PATTERNS:
        if re.search(pat, lowered):
            return True, pat
    return False, ""


def sanitize_expression(expr: str) -> str:
    expr = expr.strip().strip("`")  # remove accidental code fencing
    expr = re.sub(r"^python", "", expr, flags=re.I).strip()
    dangerous, pat = contains_dangerous(expr)
    if dangerous:
        raise ValueError(f"Unsafe token detected: {pat}")
    return expr


# -------------------- ORM generation --------------------
def generate_orm_expression(question: str, max_length: int = 128) -> str:
    print("\n[DEBUG] Generating ORM expression for question:", question)
    prompt = PROMPT_TEMPLATE.format(question=question)
    res = generator(prompt, max_length=max_length, do_sample=False)
    text = res[0].get("generated_text", "").strip()

    print("[DEBUG] Raw model output:", text)

    # Clean text
    text = re.sub(r"^```(python)?", "", text, flags=re.I).strip("`")
    text = text.replace("\n", " ").strip()
    text = re.split(r";|\n", text)[0].strip()

    print("[DEBUG] Cleaned expression before validation:", text)

    return sanitize_expression(text)


# -------------------- Auto-fix for broken outputs --------------------
def auto_fix_expression(expr: str) -> str:
    expr = expr.strip()

    if expr.startswith("."):
        print("[AUTO-FIX] Starts with '.', prepending 'Control.objects'")
        expr = "Control.objects" + expr

    if re.match(r"^(Control|ControlAssessment|User|DataSource)(?!\.objects)", expr):
        print("[AUTO-FIX] Missing '.objects' — inserting it")
        expr = re.sub(r"^(Control|ControlAssessment|User|DataSource)", r"\1.objects", expr)

    expr = re.sub(r"\.count\b(?!\()", ".count()", expr)

    print("[DEBUG] Final fixed expression:", expr)
    return expr


# -------------------- ORM execution --------------------
def execute_orm_expression(expr: str) -> Any:
    safe_globals = {
        "Control": Control,
        "ControlAssessment": ControlAssessment,
        "User": User,
        "DataSource": DataSource,
    }
    print("[DEBUG] Evaluating expression:", expr)
    return eval(expr, {}, safe_globals)


# -------------------- Normalization --------------------
def normalize_result(result: Any, max_items: int = 50) -> dict:
    if isinstance(result, QuerySet):
        try:
            data_list = list(result.values())
        except Exception:
            data_list = [str(x) for x in list(result[:max_items])]
        total = len(data_list)
        preview_text = json.dumps(data_list[:5], cls=DjangoJSONEncoder, indent=2)
        summary = summarizer(
            f"Returned {total} rows. Preview: {preview_text}",
            max_length=80, min_length=20, do_sample=False
        )[0]["summary_text"] if total > max_items else preview_text
        return {"type": "queryset", "count": total, "data": data_list, "summary": summary}

    if isinstance(result, (int, float)):
        return {"type": "scalar", "data": result, "summary": f"Answer: {result}"}

    if isinstance(result, (list, dict)):
        text_blob = json.dumps(result[:max_items] if isinstance(result, list) else result,
                               cls=DjangoJSONEncoder, indent=2)
        summary = summarizer(text_blob, max_length=80, min_length=20, do_sample=False)[0]["summary_text"]
        return {"type": "collection", "data": result, "summary": summary}

    s = str(result)
    summary = s if len(s) < 300 else summarizer(s, max_length=80, min_length=20, do_sample=False)[0]["summary_text"]
    return {"type": "text", "data": s, "summary": summary}


# -------------------- Fallback --------------------
def fallback_answer() -> dict:
    total_controls = Control.objects.count()
    return {
        "type": "fallback",
        "data": {"total_controls": total_controls},
        "summary": f"I couldn't understand the exact question, but there are {total_controls} controls."
    }


# -------------------- Main --------------------
def answer_question(question: str) -> dict:
    try:
        expr = generate_orm_expression(question)
        expr = auto_fix_expression(expr)
        raw = execute_orm_expression(expr)
        normalized = normalize_result(raw)
        return {"ok": True, "expr": expr, "result": normalized}
    except SyntaxError as se:
        print("[ERROR] SyntaxError during eval:", se)
        return {"ok": False, "error": f"SyntaxError: {se}", "result": fallback_answer()}
    except Exception as e:
        print("[ERROR] Exception in answer_question:", e)
        return {"ok": False, "error": str(e), "result": fallback_answer()}
