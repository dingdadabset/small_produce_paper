"""Tests for the thesis analyzer module."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))

from app.analyzer import MockAnalyzer, ThesisAnalyzer


class TestMockAnalyzer:
    def test_returns_expected_structure(self, mock_analyzer):
        standard_text = "Thesis must follow GB/T 7714 citation format."
        thesis_pages = [
            {"page_num": 1, "text": "Title page content"},
            {"page_num": 2, "text": "Abstract content here"},
            {"page_num": 3, "text": "Introduction text"},
            {"page_num": 4, "text": "Methods section"},
            {"page_num": 5, "text": "Results and discussion"},
        ]

        result = mock_analyzer.analyze(standard_text, thesis_pages)

        assert "issues" in result
        assert "summary" in result
        assert "passed" in result
        assert isinstance(result["issues"], list)
        assert isinstance(result["summary"], str)
        assert isinstance(result["passed"], bool)

    def test_issues_have_required_fields(self, mock_analyzer):
        result = mock_analyzer.analyze("standards", [
            {"page_num": 1, "text": "content"},
            {"page_num": 2, "text": "more content"},
            {"page_num": 3, "text": "even more"},
            {"page_num": 4, "text": "still going"},
        ])

        for issue in result["issues"]:
            assert "page" in issue
            assert "category" in issue
            assert "description" in issue
            assert "suggestion" in issue
            assert "severity" in issue

    def test_categories_are_valid(self, mock_analyzer):
        valid_categories = ["format", "structure", "content", "citation", "language"]
        result = mock_analyzer.analyze("standards", [
            {"page_num": 1, "text": "content"},
            {"page_num": 2, "text": "more"},
            {"page_num": 3, "text": "text"},
            {"page_num": 4, "text": "here"},
        ])

        for issue in result["issues"]:
            assert issue["category"] in valid_categories

    def test_severity_values(self, mock_analyzer):
        valid_severities = ["low", "medium", "high"]
        result = mock_analyzer.analyze("standards", [
            {"page_num": 1, "text": "content"},
            {"page_num": 2, "text": "more"},
            {"page_num": 3, "text": "text"},
            {"page_num": 4, "text": "here"},
        ])

        for issue in result["issues"]:
            assert issue["severity"] in valid_severities

    def test_short_thesis_fewer_issues(self, mock_analyzer):
        # Short thesis (fewer than 3 pages) should get fewer issues
        result = mock_analyzer.analyze("standards", [
            {"page_num": 1, "text": "short content"},
        ])
        assert len(result["issues"]) <= 2

    def test_threshold_determines_pass(self):
        # With high threshold, should pass
        analyzer = MockAnalyzer(threshold=10)
        result = analyzer.analyze("standards", [
            {"page_num": 1, "text": "content"},
            {"page_num": 2, "text": "more"},
            {"page_num": 3, "text": "text"},
            {"page_num": 4, "text": "here"},
        ])
        assert result["passed"] is True

        # With low threshold, should fail
        analyzer = MockAnalyzer(threshold=1)
        result = analyzer.analyze("standards", [
            {"page_num": 1, "text": "content"},
            {"page_num": 2, "text": "more"},
            {"page_num": 3, "text": "text"},
            {"page_num": 4, "text": "here"},
        ])
        assert result["passed"] is False


class TestThesisAnalyzer:
    def test_prompt_construction(self):
        analyzer = ThesisAnalyzer(api_key="test-key")
        prompt = analyzer._build_prompt(
            "Must use APA format",
            [{"page_num": 1, "text": "My thesis"}]
        )

        assert "system" in prompt
        assert "user" in prompt
        assert "thesis reviewer" in prompt["system"]
        assert "APA format" in prompt["user"]
        assert "My thesis" in prompt["user"]

    def test_parse_result(self):
        analyzer = ThesisAnalyzer()
        raw_result = {
            "issues": [
                {
                    "page": 1,
                    "category": "format",
                    "description": "Wrong margin",
                    "suggestion": "Use 2.5cm margins",
                    "severity": "medium",
                }
            ],
            "summary": "One issue found.",
        }

        result = analyzer._parse_result(raw_result)
        assert len(result["issues"]) == 1
        assert result["issues"][0]["page"] == 1
        assert result["issues"][0]["category"] == "format"
        assert result["passed"] is True  # 1 issue < default threshold of 3

    def test_parse_result_invalid_category_normalized(self):
        analyzer = ThesisAnalyzer()
        raw_result = {
            "issues": [
                {
                    "page": 2,
                    "category": "invalid_category",
                    "description": "Test",
                    "suggestion": "Fix it",
                    "severity": "invalid_severity",
                }
            ],
            "summary": "Test",
        }

        result = analyzer._parse_result(raw_result)
        assert result["issues"][0]["category"] == "content"
        assert result["issues"][0]["severity"] == "medium"

    def test_analyze_without_api_key_fails_gracefully(self):
        analyzer = ThesisAnalyzer(api_url="http://invalid.local/v1/chat", api_key="")
        result = analyzer.analyze("standards", [{"page_num": 1, "text": "content"}])

        # Should not crash, returns failure result
        assert "issues" in result
        assert "summary" in result
        assert "failed" in result["summary"].lower() or result["issues"] == []
