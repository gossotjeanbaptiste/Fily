from PIL import Image


def _depuis_tableau(pixels):
    """Image Pillow d'un tableau numpy décodé (JPEG XL) : première image d'une animation, ramenée à 8 bits."""
    if pixels.ndim == 4 or (pixels.ndim == 3 and pixels.shape[-1] not in (1, 3, 4)):
        pixels = pixels[0]   # animation : sa première image
    if pixels.dtype.kind == "f":
        pixels = (pixels.clip(0, 1) * 255 + 0.5).astype("uint8")
    elif pixels.dtype.itemsize > 1:
        pixels = (pixels >> (8 * pixels.dtype.itemsize - 8)).astype("uint8")
    if pixels.ndim == 3 and pixels.shape[-1] == 1:
        pixels = pixels[..., 0]
    return Image.fromarray(pixels)
