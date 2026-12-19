"""Service for loading occasion checklists and supported failure scenarios."""

from __future__ import annotations

from typing import Any

from app.core.exceptions import TemplateNotFoundError
from app.integrations.template_loader import TemplateLoader


class TemplateService:
    def __init__(self, loader: TemplateLoader | None = None) -> None:
        self.loader = loader or TemplateLoader()

    def list_templates(self) -> list[dict[str, Any]]:
        return self.loader.load_templates()

    def get_template(self, occasion: str) -> dict[str, Any]:
        templates = self.loader.load_templates()
        for tpl in templates:
            if tpl.get("id") == occasion:
                return tpl
        raise TemplateNotFoundError(f"Template for occasion '{occasion}' not found.")

    def get_scenarios_for_occasion(self, occasion: str) -> list[dict[str, Any]]:
        # Validate occasion exists when templates are loaded
        templates = self.loader.load_templates()
        if templates and not any(t.get("id") == occasion for t in templates):
            raise TemplateNotFoundError(f"Template for occasion '{occasion}' not found.")
        return self.loader.load_scenarios(occasion=occasion)
