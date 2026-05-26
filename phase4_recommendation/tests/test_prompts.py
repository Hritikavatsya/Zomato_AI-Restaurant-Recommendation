"""Tests for prompt building."""

import json

from phase4_recommendation.prompts import build_messages, build_user_prompt


class TestPrompts:
    def test_user_prompt_contains_context(self, sample_candidates):
        text = build_user_prompt(
            "Bangalore", 800, [c.to_dict() for c in sample_candidates], 10
        )
        data = json.loads(text)
        assert data["user_context"]["city"] == "Bangalore"
        assert len(data["candidates"]) == 3

    def test_messages_have_system_and_user(self, sample_candidates):
        messages = build_messages(
            "Bangalore", 800, [c.to_dict() for c in sample_candidates], 5
        )
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"
        assert "ONLY" in messages[0]["content"]
