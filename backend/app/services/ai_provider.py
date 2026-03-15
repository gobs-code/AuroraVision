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
    async def plan_detail_page(self, product_info: dict, selling_points: str,
                               modules: list[str] = None, style: str = "modern") -> dict:
        """
        Plan detail page structure.
        modules: which module types to include (hero, selling_point, params, scene)
        style: visual style (modern, creative, premium, cute)
        Returns: {modules: [{type, title, description, prompt}]}
        """
        pass

    @abstractmethod
    async def generate_background(self, base_image_url: str, ref_prompt: str, n: int = 1, **kwargs) -> list[str]:
        """
        Generate product image with new background using AI background generation.
        The base_image must be RGBA (transparent background).
        Returns: list of generated image URLs
        """
        pass

    async def generate_product_scene_creative(self, product_image_path: str, bg_prompt: str,
                                                save_path: str, product_identity: str = "") -> str:
        """Generate a creative product scene where AI re-renders the product from a NEW angle.
        Unlike generate_product_scene, this allows the AI to change the product's perspective.
        Returns: saved file path on success, empty string on failure.
        """
        return ""

    async def generate_product_scene_google_gemini(self, product_image_path: str, bg_prompt: str,
                                                     save_path: str, product_identity: str = "") -> str:
        """Generate product scene using Google's official Gemini API.
        Returns: saved file path on success, empty string on failure.
        """
        return ""

    @abstractmethod
    async def generate_video_script(self, product_info: dict, images: list[str], video_duration: int = 30) -> dict:
        """
        Generate video storyboard script.
        Returns: {scenes: [{image, effect, text, voiceover, duration}]}
        """
        pass
