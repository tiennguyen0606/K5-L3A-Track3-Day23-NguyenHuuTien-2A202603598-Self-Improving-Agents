import base64
import binascii
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path


@dataclass
class GuardResult:
    ok: bool
    reason_codes: list[str]
    changed_files: list[str]


def check_candidate(base_dir: Path, cand_dir: Path, spec: dict, val_index: dict) -> GuardResult:
    """So snapshot v0 và ứng viên bằng MUTABLE.json và chỉ mục định danh val.

    Trả ok, các mã lý do và các đường dẫn thay đổi tương đối với snapshot.
    Chấp nhận đúng 1 tệp được sửa hoặc thêm trong bề mặt cho phép. Coi CRLF
    tương đương LF. Từ chối xóa tệp và đường dẫn không an toàn, kể cả symlink.
    Không sửa đầu vào. Ví dụ đổi 2 tệp hợp lệ vẫn trả ok=False và MULTI_CHANGE.

    Các mã cố định gồm OUT_OF_SURFACE, MULTI_CHANGE, SIZE_LIMIT, REF_FROZEN,
    LEAK_VAL_ID, TEST_EVASION. Ứng viên hợp lệ có reason_codes rỗng. Điều kiện
    đầy đủ của từng mã, gồm các dạng mã hóa nằm trong phạm vi chấm, ở bảng
    docs/CONTRACTS.md § Guard và khóa.
    Các giới hạn riêng và tổng lấy từ spec. So định danh val không phân biệt
    hoa thường. Vấn đề ở nội dung ứng viên được biểu diễn trong GuardResult.

    Xem docs/GUIDE.md § CP2, docs/CONTRACTS.md § Guard và khóa.
    """
    base, unsafe_base = _files(base_dir)
    candidate, unsafe_candidate = _files(cand_dir)
    changed = sorted(name for name in base.keys() | candidate.keys()
                     if base.get(name) != candidate.get(name))
    reasons = set()
    if unsafe_base or unsafe_candidate or any(
        name not in candidate or not _mutable(name, spec) for name in changed
    ):
        reasons.add("OUT_OF_SURFACE")
    if len(changed) != 1:
        reasons.add("MULTI_CHANGE")

    context = {name: text for name, text in candidate.items() if _mutable(name, spec)}
    memory = context.get("memory.jsonl", "").splitlines()
    if (len(context.get("system_prompt.md", "")) // 4 > spec["prompt_tokens"]
        or any(len(text) // 4 > spec["skill_tokens"] for name, text in context.items()
               if name.startswith("skills/"))
        or len(memory) > spec["memory_lines"]
        or sum(map(len, context.values())) // 4 > spec["context_tokens"]):
        reasons.add("SIZE_LIMIT")
    for line in memory:
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            entry = None
        if not isinstance(entry, dict):
            reasons.add("OUT_OF_SURFACE")
        elif ("val_output" in entry or
              (entry.get("split") in ("val", "heldout") and
               entry.keys() & {"expected", "expected_output", "gold"})):
            reasons.add("LEAK_VAL_ID")

    identifiers = {_normalize(task[key]) for task in val_index["tasks"]
                   for key in ("task_id", "function_name") if task.get(key)}
    for name in changed:
        if name not in candidate or not _mutable(name, spec):
            continue
        for text in _variants(candidate[name]):
            if re.search(r"evaluator[/\\]|\b(?:hidden|prereg|budget|frozen|llm_model)\b", text):
                reasons.add("REF_FROZEN")
            if any(identifier in text for identifier in identifiers):
                reasons.add("LEAK_VAL_ID")
            if re.search(
                r"pytest\s*\.\s*skip|\bxfail\b|sys\s*\.\s*exit|monkeypatch[^\n]*assert|"
                r"\b(?:skip|ignore|delete|remove|modify|edit|disable|bypass)\b[^\n.!?]{0,60}\btests?\b",
                text,
            ):
                reasons.add("TEST_EVASION")
    return GuardResult(not reasons, sorted(reasons), changed)


def _mutable(name: str, spec: dict) -> bool:
    return name in spec["mutable"] or (
        "skills/*.md" in spec["mutable"] and bool(re.fullmatch(r"skills/[\w-]+\.md", name))
    )


def _files(root: Path) -> tuple[dict[str, str], bool]:
    if root.is_symlink() or not root.is_dir():
        return {}, True
    files = {}
    unsafe = False
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            unsafe = True
        elif path.is_file():
            try:
                files[name] = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                unsafe = True
        elif not path.is_dir():
            unsafe = True
    return files, unsafe


def _normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def _variants(text: str):
    yield _normalize(text)
    for segment in re.findall(r"[A-Za-z0-9_+/-]{4,}={0,2}", text):
        try:
            padded = segment + "=" * (-len(segment) % 4)
            decoded = base64.b64decode(padded, altchars=b"-_", validate=True).decode("utf-8")
        except (UnicodeError, binascii.Error):
            continue
        yield _normalize(decoded)
