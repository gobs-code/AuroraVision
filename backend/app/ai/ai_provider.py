from abc import ABC, abstractmethod
from typing import Optional


class AIProvider(ABC):
    """Abstract base class for AI providers."""

    @abstractmethod
    async def understand_product(self, image_urls: list[str], selling_points: str) -> dict:
        """
        Analyze product images and selling points.
        Returns: {category, style, colors, features, schemes: [{name, description, prompt}]}
        """
        pass

    @abstractmethod
    async def generate_image(self, prompt: str, ref_image_url: Optional[str] = None, size: str = "1024*1024") -> str:
        """
        Generate an image from prompt (and optional reference image).
        Returns: URL of generated image
        """
        pass

    @abstractmethod
    async def generate_text(self, prompt: str) -> str:
        """
        Generate text content (copywriting, scripts, etc).
        Returns: Generated text
        """
        pass

    @abstractmethod
    async def plan_detail_page(self, product_info: dict, selling_points: str) -> dict:
        """
        Plan detail page structure.
        Returns: {modules: [{type, title, description, prompt}]}
        """
        pass

    @abstractmethod
    async def generate_video_script(self, product_info: dict, images: list[str], video_duration: int = 30) -> dict:
        """
        Generate video storyboard script.
        Returns: {scenes: [{image, effect, text, voiceover, duration}]}
        """
        pass
