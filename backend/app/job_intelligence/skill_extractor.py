"""Finds technical and soft skills in a job description.

Responsibility: dictionary-based extraction. A word-boundary regex is built per
skill so "Java" does not match "JavaScript" and "C#" / ".NET" work correctly.
It is a heuristic: unusual spellings can be missed, and generic words such as
"react" can occasionally match in normal sentences.
"""
import re

from app.job_intelligence.plan_models import SkillMatch

# (canonical name, category, aliases)
SKILLS: list[tuple[str, str, tuple[str, ...]]] = [
    # languages
    ("Python", "language", ("python",)),
    ("JavaScript", "language", ("javascript",)),
    ("TypeScript", "language", ("typescript",)),
    ("Java", "language", ("java",)),
    ("C#", "language", ("c#", "csharp")),
    ("C++", "language", ("c++",)),
    ("Go", "language", ("golang",)),
    ("PHP", "language", ("php",)),
    ("Ruby", "language", ("ruby",)),
    ("Kotlin", "language", ("kotlin",)),
    ("SQL", "language", ("sql",)),
    # backend
    ("FastAPI", "backend", ("fastapi",)),
    ("Django", "backend", ("django",)),
    ("Flask", "backend", ("flask",)),
    ("ASP.NET", "backend", ("asp.net core", "asp.net")),
    (".NET", "backend", (".net", "dotnet")),
    ("Spring Boot", "backend", ("spring boot",)),
    ("Node.js", "backend", ("node.js", "nodejs")),
    ("Express", "backend", ("express.js", "expressjs")),
    ("REST APIs", "backend", ("rest api", "rest apis", "restful", "restful api", "restful apis", "rest services")),
    ("GraphQL", "backend", ("graphql",)),
    ("Microservices", "backend", ("microservice", "microservices")),
    ("gRPC", "backend", ("grpc",)),
    ("WebSockets", "backend", ("websocket", "websockets", "web socket")),
    ("Kafka", "backend", ("kafka",)),
    ("RabbitMQ", "backend", ("rabbitmq",)),
    # databases
    ("PostgreSQL", "database", ("postgresql", "postgres")),
    ("MySQL", "database", ("mysql",)),
    ("MongoDB", "database", ("mongodb", "mongo")),
    ("Redis", "database", ("redis",)),
    ("SQLite", "database", ("sqlite",)),
    ("SQL Server", "database", ("sql server", "mssql")),
    ("DynamoDB", "database", ("dynamodb",)),
    ("Elasticsearch", "database", ("elasticsearch",)),
    # cloud / devops
    ("AWS", "cloud_devops", ("aws", "amazon web services")),
    ("Azure", "cloud_devops", ("azure",)),
    ("GCP", "cloud_devops", ("gcp", "google cloud")),
    ("Docker", "cloud_devops", ("docker",)),
    ("Kubernetes", "cloud_devops", ("kubernetes", "k8s")),
    ("CI/CD", "cloud_devops", ("ci/cd", "cicd", "continuous integration", "continuous delivery", "continuous deployment")),
    ("Terraform", "cloud_devops", ("terraform",)),
    ("Linux", "cloud_devops", ("linux",)),
    # testing
    ("Unit Testing", "testing", ("unit test", "unit tests", "unit testing", "pytest", "junit", "xunit", "nunit", "jest", "tdd")),
    ("Test Automation", "testing", ("test automation", "qa automation", "selenium", "cypress", "playwright")),
    # frontend
    ("React", "frontend", ("react", "react.js", "reactjs")),
    ("Angular", "frontend", ("angular",)),
    ("Vue", "frontend", ("vue", "vue.js", "vuejs")),
    ("HTML/CSS", "frontend", ("html", "html5", "css", "css3")),
    ("Tailwind", "frontend", ("tailwind", "tailwindcss")),
    # AI / ML
    ("Machine Learning", "ai_ml", ("machine learning", "deep learning", "pytorch", "tensorflow", "scikit-learn")),
    ("LLMs", "ai_ml", ("llm", "llms", "large language model", "large language models", "prompt engineering", "generative ai", "genai")),
    ("RAG", "ai_ml", ("rag", "retrieval-augmented generation", "retrieval augmented generation")),
    ("NLP", "ai_ml", ("nlp", "natural language processing")),
    ("Voice AI", "ai_ml", ("voice ai", "speech recognition", "text-to-speech", "speech-to-text", "tts", "stt", "conversational ai")),
    # tools (recognised but not turned into interview questions)
    ("Git", "tools", ("git", "github", "gitlab", "bitbucket")),
    ("Jira", "tools", ("jira",)),
    # soft skills
    ("Communication", "soft", ("communication", "communicate", "communicator")),
    ("Teamwork", "soft", ("teamwork", "team player", "collaboration", "collaborate", "collaborative", "cross-functional")),
    ("Leadership", "soft", ("leadership", "mentor", "mentoring", "mentorship", "lead a team", "team lead")),
    ("Problem Solving", "soft", ("problem solving", "problem-solving", "troubleshooting", "debugging", "analytical")),
    ("Agile", "soft", ("agile", "scrum", "kanban", "sprint", "sprints")),
]


def _compile(aliases: tuple[str, ...]) -> re.Pattern[str]:
    alternatives = "|".join(re.escape(a) for a in sorted(aliases, key=len, reverse=True))
    return re.compile(
        rf"(?<![A-Za-z0-9+#.])(?:{alternatives})(?![A-Za-z0-9+#])", re.IGNORECASE
    )


_COMPILED = [(name, cat, _compile(aliases)) for name, cat, aliases in SKILLS]


def extract_skills(text: str) -> list[SkillMatch]:
    """Return skills found in the text, most-mentioned first."""
    found: list[SkillMatch] = []
    for name, category, pattern in _COMPILED:
        mentions = len(pattern.findall(text))
        if mentions:
            found.append(SkillMatch(name=name, category=category, mentions=mentions))
    found.sort(key=lambda s: (-s.mentions, s.name))
    return found
