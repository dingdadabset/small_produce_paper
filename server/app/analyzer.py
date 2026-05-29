"""Thesis analysis engine using LLM API."""

import json
import urllib.request

from .config import config


class ThesisAnalyzer:
    """Analyzes thesis content against standards using an LLM API."""

    CATEGORIES = ["format", "structure", "content", "citation", "language"]
    SEVERITIES = ["low", "medium", "high"]

    def __init__(self, api_url=None, api_key=None, model=None, threshold=None):
        self.api_url = api_url or config.LLM_API_URL
        self.api_key = api_key or config.LLM_API_KEY
        self.model = model or config.LLM_MODEL
        self.threshold = threshold if threshold is not None else config.PASS_THRESHOLD

    def analyze(self, standard_text, thesis_pages):
        """Analyze thesis against standards.

        Args:
            standard_text: The standard/requirements text.
            thesis_pages: List of {page_num: int, text: str}.

        Returns:
            dict with keys:
                - issues: list of issue dicts
                - summary: str
                - passed: bool
        """
        prompt = self._build_prompt(standard_text, thesis_pages)

        try:
            result = self._call_llm(prompt)
            return self._parse_result(result)
        except Exception as e:
            return {
                "issues": [],
                "summary": f"Analysis failed: {str(e)}",
                "passed": False,
            }

    def _build_prompt(self, standard_text, thesis_pages):
        """Build the LLM prompt for thesis review.

        Applies token-estimation-based truncation to avoid exceeding
        typical LLM context windows. Estimates ~1.5 tokens per Chinese
        character, ~0.75 tokens per English word (approx 4 chars per token).
        """
        # Estimate max characters to stay within context limits.
        # Reserve ~2000 tokens for system prompt + response.
        # Target max ~60000 characters (~30000 tokens for 128k models,
        # conservative for 8k models).
        max_chars = 60000
        system_overhead = 500  # chars for system prompt

        thesis_content = "\n\n".join(
            f"--- Page {p['page_num']} ---\n{p['text']}" for p in thesis_pages
        )

        # Truncate standard and thesis if combined length exceeds limit
        available = max_chars - system_overhead
        std_budget = available // 3  # 1/3 for standard
        thesis_budget = available - std_budget  # 2/3 for thesis

        if len(standard_text) > std_budget:
            standard_text = standard_text[:std_budget] + "\n... [truncated]"
        if len(thesis_content) > thesis_budget:
            thesis_content = thesis_content[:thesis_budget] + "\n... [truncated]"

        system_prompt = (
            "You are an expert thesis reviewer for a master's program. "
            "Your job is to compare a student's thesis against the provided standards/requirements "
            "and identify specific issues. For each issue found, provide:\n"
            "- page: the page number where the issue occurs\n"
            "- category: one of 'format', 'structure', 'content', 'citation', 'language'\n"
            "- description: clear description of the problem\n"
            "- suggestion: how to fix it\n"
            "- severity: one of 'low', 'medium', 'high'\n\n"
            "Return your response as JSON with keys: issues (array), summary (string)."
        )

        user_prompt = (
            f"## Standards/Requirements:\n{standard_text}\n\n"
            f"## Thesis Content:\n{thesis_content}\n\n"
            "Please analyze the thesis against the standards and return JSON."
        )

        return {"system": system_prompt, "user": user_prompt}

    def _call_llm(self, prompt):
        """Call the LLM API."""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": prompt["user"]},
            ],
            "temperature": 0.3,
        }

        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.api_url, data=data, headers=headers, method="POST"
        )

        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))

        content = result["choices"][0]["message"]["content"]

        # Try to parse JSON from the response
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code block
            import re

            json_match = re.search(r"```(?:json)?\s*(.*?)```", content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
            raise

    def _parse_result(self, result):
        """Parse LLM result into standardized format."""
        issues = result.get("issues", [])
        summary = result.get("summary", "Analysis complete.")

        # Validate and normalize issues
        validated_issues = []
        for issue in issues:
            validated = {
                "page": int(issue.get("page", 1)),
                "category": issue.get("category", "content"),
                "description": issue.get("description", ""),
                "suggestion": issue.get("suggestion", ""),
                "severity": issue.get("severity", "medium"),
            }
            if validated["category"] not in self.CATEGORIES:
                validated["category"] = "content"
            if validated["severity"] not in self.SEVERITIES:
                validated["severity"] = "medium"
            validated_issues.append(validated)

        passed = len(validated_issues) < self.threshold
        return {
            "issues": validated_issues,
            "summary": summary,
            "passed": passed,
        }


class MockAnalyzer:
    """Mock analyzer that returns realistic sample issues for testing."""

    def __init__(self, threshold=None):
        self.threshold = threshold if threshold is not None else config.PASS_THRESHOLD

    def analyze(self, standard_text, thesis_pages):
        """Return mock analysis results.

        Args:
            standard_text: The standard/requirements text (used to vary output).
            thesis_pages: List of {page_num: int, text: str}.

        Returns:
            dict with issues, summary, and passed flag.
        """
        issues = [
            {
                "page": 1,
                "category": "format",
                "description": "Title page missing required university logo placement",
                "suggestion": "Add the university logo in the top-right corner of the title page per section 2.1 of the standards",
                "severity": "medium",
            },
            {
                "page": 3,
                "category": "structure",
                "description": "Abstract exceeds the maximum word count of 300 words",
                "suggestion": "Reduce the abstract to 300 words or fewer, focusing on key contributions",
                "severity": "high",
            },
            {
                "page": 5,
                "category": "citation",
                "description": "References in section 2 do not follow GB/T 7714 format",
                "suggestion": "Reformat all citations to follow GB/T 7714-2015 standard",
                "severity": "high",
            },
            {
                "page": 8,
                "category": "content",
                "description": "Literature review lacks recent publications (past 3 years)",
                "suggestion": "Add at least 5 references from 2021-2024 to demonstrate awareness of current research",
                "severity": "medium",
            },
            {
                "page": 12,
                "category": "language",
                "description": "Multiple grammatical errors in the methodology section",
                "suggestion": "Review sentences for subject-verb agreement and proper use of technical terminology",
                "severity": "low",
            },
        ]

        # Adjust issues based on thesis content length
        if thesis_pages and len(thesis_pages) < 3:
            issues = issues[:2]

        passed = len(issues) < self.threshold
        summary = (
            f"Found {len(issues)} issues in the thesis. "
            f"{'Thesis meets minimum requirements.' if passed else 'Revisions required before approval.'}"
        )

        return {
            "issues": issues,
            "summary": summary,
            "passed": passed,
        }
