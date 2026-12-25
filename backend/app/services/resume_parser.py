import io
import re
from typing import Iterable, List, Tuple

from pypdf import PdfReader

SKILL_ALIASES = {
    "python": ["python", "py"],
    "java": ["java", "spring boot", "springboot"],
    "javascript": ["javascript", "js", "es6"],
    "typescript": ["typescript", "ts"],
    "react": ["react", "reactjs", "react.js", "next.js", "nextjs"],
    "fastapi": ["fastapi"],
    "django": ["django"],
    "flask": ["flask"],
    "node": ["node.js", "nodejs", "express"],
    "sql": ["sql", "postgresql", "postgres", "mysql", "sqlite"],
    "mongodb": ["mongodb", "mongo"],
    "docker": ["docker", "containerization"],
    "kubernetes": ["kubernetes", "k8s"],
    "git": ["git", "github", "gitlab"],
    "graphql": ["graphql"],
    "machine learning": ["machine learning", "ml", "scikit-learn", "xgboost"],
    "deep learning": ["deep learning", "tensorflow", "pytorch", "cnn"],
    "nlp": ["nlp", "transformers", "llm", "rag"],
    "aws": ["aws", "ec2", "s3"],
    "linux": ["linux", "ubuntu", "bash"],
    "dsa": ["dsa", "data structures", "algorithms", "leetcode"],
}


def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages).strip()


def normalize_skill(raw: str) -> str:
    cleaned = re.sub(r"\s+", " ", raw.strip().lower())
    for canonical, aliases in SKILL_ALIASES.items():
        if cleaned == canonical or cleaned in aliases:
            return canonical
    return cleaned


def extract_skills_from_text(text: str) -> List[str]:
    lowered = f" {re.sub(r'[^a-z0-9.+#\s]', ' ', text.lower())} "
    found = set()
    for canonical, aliases in SKILL_ALIASES.items():
        for term in [canonical, *aliases]:
            pattern = rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])"
            if re.search(pattern, lowered):
                found.add(canonical)
                break
    return sorted(found)


def compute_skill_gap(
    candidate_skills: Iterable[str],
    required_skills: Iterable[str],
) -> Tuple[float, List[str], List[str]]:
    candidate_set = {normalize_skill(s) for s in candidate_skills if s}
    required_list = sorted({normalize_skill(s) for s in required_skills if s})

    if not required_list:
        return 100.0, sorted(candidate_set), []

    matched = [s for s in required_list if s in candidate_set]
    missing = [s for s in required_list if s not in candidate_set]
    score = round((len(matched) / len(required_list)) * 100.0, 1)
    return score, matched, missing