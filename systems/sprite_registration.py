"""Register a full transparent canvas against a visible world-space box."""

import pygame


def scale_canvas(image, visible, size):
    """Scale every pixel of the original canvas using its visible bounds."""
    width, height = size
    return pygame.transform.scale(image, (
        max(1, round(image.get_width() * width / visible.width)),
        max(1, round(image.get_height() * height / visible.height)),
    ))


def register_prop(image, size, padding, keep_aspect=False):
    """Return the full scaled canvas and its offset from the gameplay box."""
    width, height = size
    target_width, target_height = width - 2 * padding, height - 2 * padding
    visible = image.get_bounding_rect(min_alpha=25)
    if not visible:
        raise ValueError("Decorative sprite has no visible pixels")
    if keep_aspect:
        scale = min(target_width / visible.width, target_height / visible.height)
        target_width, target_height = round(visible.width * scale), round(visible.height * scale)
    image = scale_canvas(image, visible, (target_width, target_height))
    visible = image.get_bounding_rect(min_alpha=25)
    return image, (width // 2 - visible.centerx, height - padding - visible.bottom)
