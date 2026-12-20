"""Dictionary-based skill extraction.

Each canonical skill maps to the aliases that may appear in text. Matching is
case-insensitive and respects token boundaries so that, e.g., "java" does not
match inside "javascript" and "sql" does not match inside "postgresql".
"""

import re
from functools import lru_cache

SKILL_ALIASES: dict[str, list[str]] = {
    # Programming languages
    "python": ["python"],
    "java": ["java"],
    "javascript": ["javascript", "js", "ecmascript", "es6"],
    "typescript": ["typescript", "ts"],
    "c++": ["c++", "cpp"],
    "c#": ["c#", "csharp"],
    "go": ["golang", "go lang"],
    "rust": ["rust"],
    "ruby": ["ruby"],
    "php": ["php"],
    "kotlin": ["kotlin"],
    "swift": ["swift"],
    "scala": ["scala"],
    "r": ["r programming", "rstudio"],
    "matlab": ["matlab"],
    "bash": ["bash", "shell scripting"],
    "sql": ["sql"],
    # Frontend
    "react": ["react", "react.js", "reactjs"],
    "angular": ["angular", "angularjs"],
    "vue": ["vue", "vue.js", "vuejs"],
    "next.js": ["next.js", "nextjs"],
    "html": ["html", "html5"],
    "css": ["css", "css3"],
    "tailwind css": ["tailwind", "tailwindcss", "tailwind css"],
    "redux": ["redux"],
    # Backend
    "node.js": ["node.js", "nodejs", "node"],
    "express": ["express.js", "expressjs"],
    "django": ["django"],
    "flask": ["flask"],
    "fastapi": ["fastapi"],
    "spring boot": ["spring boot", "springboot", "spring framework"],
    ".net": [".net", "dotnet", "asp.net"],
    "graphql": ["graphql"],
    "rest api": ["rest api", "rest apis", "restful"],
    "microservices": ["microservices", "microservice"],
    # Data
    "postgresql": ["postgresql", "postgres"],
    "mysql": ["mysql"],
    "mongodb": ["mongodb", "mongo"],
    "redis": ["redis"],
    "elasticsearch": ["elasticsearch", "elastic search"],
    "kafka": ["kafka"],
    "spark": ["spark", "pyspark", "apache spark"],
    "hadoop": ["hadoop"],
    "airflow": ["airflow"],
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "excel": ["excel"],
    "tableau": ["tableau"],
    "power bi": ["power bi", "powerbi"],
    # ML / AI
    "machine learning": ["machine learning", "ml"],
    "deep learning": ["deep learning"],
    "nlp": ["nlp", "natural language processing"],
    "computer vision": ["computer vision", "opencv"],
    "tensorflow": ["tensorflow"],
    "pytorch": ["pytorch"],
    "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "llm": ["llm", "llms", "large language models", "generative ai", "genai"],
    "data analysis": ["data analysis", "data analytics"],
    "statistics": ["statistics", "statistical analysis"],
    # Cloud / DevOps
    "aws": ["aws", "amazon web services"],
    "azure": ["azure"],
    "gcp": ["gcp", "google cloud"],
    "docker": ["docker"],
    "kubernetes": ["kubernetes", "k8s"],
    "terraform": ["terraform"],
    "ci/cd": ["ci/cd", "cicd", "continuous integration", "github actions", "jenkins"],
    "linux": ["linux", "unix"],
    "git": ["git", "github", "gitlab"],
    # Practices
    "agile": ["agile", "scrum", "kanban"],
    "testing": ["unit testing", "pytest", "jest", "test automation", "tdd"],
    "system design": ["system design", "distributed systems"],
    # Soft skills
    "communication": ["communication"],
    "leadership": ["leadership", "team lead", "mentoring"],
    "problem solving": ["problem solving", "problem-solving"],
    "project management": ["project management"],
}

# A preceding "." is excluded too, so "js" in "Node.js" is not read as JavaScript.
_BOUNDARY_BEFORE = r"(?<![A-Za-z0-9_+#.])"
_BOUNDARY_AFTER = r"(?![A-Za-z0-9_+#])"


@lru_cache
def _compiled_patterns() -> list[tuple[str, re.Pattern[str]]]:
    patterns = []
    for canonical, aliases in SKILL_ALIASES.items():
        # Longest aliases first so the alternation prefers the most specific form.
        alternation = "|".join(
            re.escape(a) for a in sorted(set(aliases), key=len, reverse=True)
        )
        patterns.append(
            (
                canonical,
                re.compile(_BOUNDARY_BEFORE + f"(?:{alternation})" + _BOUNDARY_AFTER, re.I),
            )
        )
    return patterns


def normalize_skill(skill: str) -> str:
    """Map a free-text skill to its canonical name when known."""
    cleaned = skill.strip().lower()
    for canonical, aliases in SKILL_ALIASES.items():
        if cleaned == canonical or cleaned in aliases:
            return canonical
    return cleaned


def extract_skills(text: str) -> list[str]:
    """Return canonical skills found in text, in taxonomy order."""
    if not text:
        return []
    return [canonical for canonical, pattern in _compiled_patterns() if pattern.search(text)]


def skill_in_text(skill: str, text: str) -> bool:
    """Whether a (possibly non-taxonomy) skill appears in text."""
    canonical = normalize_skill(skill)
    aliases = SKILL_ALIASES.get(canonical, [canonical])
    alternation = "|".join(re.escape(a) for a in sorted(set(aliases), key=len, reverse=True))
    return bool(
        re.search(_BOUNDARY_BEFORE + f"(?:{alternation})" + _BOUNDARY_AFTER, text, re.I)
    )
