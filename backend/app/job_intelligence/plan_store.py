"""Holds the plan the next phone call will use.

Simple in-memory store: the most recent plan created through the API is used
for incoming calls. Module 6 replaces this with PostgreSQL (plan per user/PIN).
"""
from app.job_intelligence.interview_plan_builder import default_plan
from app.job_intelligence.plan_models import InterviewPlan

_active_plan: InterviewPlan | None = None


def set_active_plan(plan: InterviewPlan) -> None:
    global _active_plan
    _active_plan = plan


def get_active_plan() -> InterviewPlan:
    return _active_plan or default_plan()


def reset_active_plan() -> None:
    global _active_plan
    _active_plan = None
