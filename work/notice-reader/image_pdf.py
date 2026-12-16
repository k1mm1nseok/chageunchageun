"""Normalize a local uploaded image to a PDF without uploading it anywhere."""
import sys,warnings
from PIL import Image,ImageOps
Image.MAX_IMAGE_PIXELS=40_000_000
with warnings.catch_warnings():
    warnings.simplefilter('error',Image.DecompressionBombWarning)
    with Image.open(sys.argv[1]) as image:
        if image.format not in ('JPEG','PNG'):raise ValueError('Unsupported image')
        normalized=ImageOps.exif_transpose(image)
        if normalized.mode in ('RGBA','LA') or 'transparency' in normalized.info:
            rgba=normalized.convert('RGBA');base=Image.new('RGB',rgba.size,'white');base.paste(rgba,mask=rgba.getchannel('A'));normalized=base
        else:normalized=normalized.convert('RGB')
        normalized.save(sys.argv[2],'PDF',resolution=150,quality=95)
