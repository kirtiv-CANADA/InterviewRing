"""Spoken-style interview questions grouped by competency.

Each list runs from easier (index 0, junior) to harder (index 2, senior).
{skill} is replaced with the top skill found for that competency.
"""

TECHNICAL: dict[str, list[str]] = {
    "Programming": [
        "Tell me about a project where you used {skill}. What did you build, and what was your part in it?",
        "What are some common mistakes developers make with {skill}, and how do you avoid them?",
        "How do you keep {skill} code readable and maintainable as a project grows?",
        "Tell me about a bug you found in your own {skill} code and how you fixed it.",
    ],
    "Backend & APIs": [
        "In simple terms, what is a REST API, and how would you design an endpoint to create a new user?",
        "How do you handle errors, validation and authentication in a backend service that uses {skill}?",
        "How would you design a backend service that has to handle ten times more traffic than today?",
        "How would you secure a REST API that handles private user data?",
    ],
    "Databases": [
        "What is the difference between a SQL database and a NoSQL database, and when would you choose each?",
        "How would you find out why a database query using {skill} is slow, and what would you try first?",
        "How would you design the tables for an app with users, orders and payments, and what would you index?",
        "Tell me about a time you had to change a database design. What did you change and why?",
    ],
    "Cloud & DevOps": [
        "What is Docker, and why do teams use containers?",
        "Walk me through how code gets from your laptop to production when {skill} is part of the setup.",
        "How would you monitor a service in production, and how do you decide when something needs urgent attention?",
        "What is the difference between a virtual machine and a container?",
    ],
    "Testing & Quality": [
        "Why do we write automated tests, and what kinds of tests do you usually write?",
        "How do you decide what to test, and what to mock, for a feature that depends on {skill}?",
        "How would you build a testing strategy for a service that many other teams depend on?",
        "What is the difference between a unit test and an integration test? Give an example.",
    ],
    "Frontend Development": [
        "Explain how you would build a simple form with validation using {skill}.",
        "How do you manage state and avoid unnecessary re-renders in a {skill} application?",
        "How would you improve the performance and accessibility of a slow web page?",
        "How would you make a web page work well on both phones and large screens?",
    ],
    "AI & Machine Learning": [
        "In your own words, what is a large language model, and what are its limits?",
        "How would you reduce wrong or made-up answers when building an application with {skill}?",
        "How would you measure whether an AI feature is really working well for users?",
        "What is prompt engineering, and what makes a prompt clear and reliable?",
    ],
}

BEHAVIORAL: dict[str, list[str]] = {
    "Communication & Teamwork": [
        "Tell me about a time you worked with a team to finish something. What was your role?",
        "Tell me about a time you disagreed with a teammate. How did you handle it?",
        "Tell me about a time you had to explain something technical to a non-technical person.",
        "Tell me about a time you received critical feedback. How did you respond?",
    ],
    "Problem Solving": [
        "Tell me about a time you were stuck on a technical problem. How did you get unstuck?",
        "Describe a bug that was hard to find. How did you track it down, and what was the result?",
        "Tell me about a time you had to make a decision without all the information.",
        "Tell me about a time you learned a new technology quickly to finish a task.",
    ],
    "Leadership": [
        "Tell me about a time you helped or mentored someone.",
        "Tell me about a time you took ownership of something that was not clearly assigned to you.",
        "Tell me about a time you had to change the direction of a project.",
        "Tell me about a time you made a mistake and took responsibility for fixing it.",
    ],
    "Agile Delivery": [
        "Tell me about a time a deadline was at risk. What did you do?",
        "Tell me about a time the requirements changed in the middle of a project. What happened?",
        "Tell me about a time you improved how your team works.",
        "Tell me about a time you had to prioritize between several tasks. How did you decide?",
    ],
    "Customer Service": [
        "Tell me about a time you helped someone who was frustrated or upset. What did you do?",
        "Tell me about a time you had to explain something complicated in a simple way.",
        "Tell me about a time a person was rude or angry with you. How did you stay calm?",
        "Tell me about a time you went the extra mile to help someone.",
    ],
}


def is_behavioral(competency: str) -> bool:
    return competency in BEHAVIORAL


def get_question(competency: str, index: int, skill: str = "") -> str | None:
    """Return the question at `index` (wraps around), filling in the skill name."""
    questions = TECHNICAL.get(competency) or BEHAVIORAL.get(competency)
    if not questions:
        return None
    text = questions[index % len(questions)]
    return text.replace("{skill}", skill or "this technology")
