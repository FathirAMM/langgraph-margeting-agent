import re
from typing import Dict, List


class ContentValidator:
    """
    Validates content against a set of guardrails.
    """

    FORBIDDEN_WORDS = ["confidential", "internal use only", "secret"]
    MIN_WORD_COUNT = 100
    REQUIRED_HEADERS = ["Introduction", "Conclusion"]

    @staticmethod
    def _has_header(content: str, header: str) -> bool:
        """True if the header appears as a markdown heading (# Intro) or a bold line (**Intro**)."""
        name = re.escape(header)
        heading = rf"^\s*#{{1,6}}\s*{name}\b"
        bold = rf"^\s*\*\*\s*{name}\b[^\n]*\*\*\s*$"
        return bool(re.search(heading, content, re.IGNORECASE | re.MULTILINE)
                    or re.search(bold, content, re.IGNORECASE | re.MULTILINE))

    @staticmethod
    def issues(content: str) -> List[str]:
        found = []
        content_lower = content.lower()
        for word in ContentValidator.FORBIDDEN_WORDS:
            if re.search(rf"\b{re.escape(word)}\b", content_lower):
                found.append(f"Contains forbidden word: '{word}'")

        word_count = len(content.split())
        if word_count < ContentValidator.MIN_WORD_COUNT:
            found.append(
                f"Content too short ({word_count} words). Minimum is {ContentValidator.MIN_WORD_COUNT}."
            )

        for header in ContentValidator.REQUIRED_HEADERS:
            if not ContentValidator._has_header(content, header):
                found.append(f"Missing required section header: '{header}'")
        return found

    @staticmethod
    def validate(content: str) -> Dict[str, object]:
        """
        Runs checks on the content. Returns a dict with status and feedback.
        """
        issues = ContentValidator.issues(content or "")
        if issues:
            return {
                "valid": False,
                "feedback": "Validation FAILED. Issues found:\n- " + "\n- ".join(issues)
                + "\n\nPlease revise the content.",
            }
        return {"valid": True, "feedback": "Validation PASSED. Content meets all guidelines."}
