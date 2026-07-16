"""Compatibility import for the v0.3 quality-analysis workspace."""

from ui.ai_analysis_workspace import AIAnalysisWorkspace


class AIAnalysisTab(AIAnalysisWorkspace):
    """Legacy name retained for integrations; the chat-style UI is retired."""

    pass
