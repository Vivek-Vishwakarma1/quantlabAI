
from frontend.views import knowledge_hub


def render() -> None:
    """Render strategy notes through the shared Knowledge Hub."""
    knowledge_hub.render("Strategy Library")
