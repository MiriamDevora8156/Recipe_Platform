#עיבוד תמונות
import os
import uuid
import json
from PIL import Image, ImageOps

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UPLOAD_FOLDER = os.path.join(PROJECT_ROOT, 'static', 'uploads')

def apply_sepia(img):
    """מפעילה פילטר ספיה (מראה חום נוסטלגי) על התמונה באמצעות חישוב ערכי RGB."""
    width, height = img.size
    pixels = img.load()
    for x in range(width):
        for y in range(height):
            r, g, b = pixels[x, y]
            tr = int(0.393 * r + 0.769 * g + 0.189 * b)
            tg = int(0.349 * r + 0.686 * g + 0.168 * b)
            tb = int(0.272 * r + 0.534 * g + 0.131 * b)
            pixels[x, y] = (min(tr, 255), min(tg, 255), min(tb, 255))
    return img

def process_and_save_image(image_file, user_id, recipe_id):
    """שומרת תמונה מקורית ומייצרת 3 וריאציות: שחור-לבן, מראה וספיה בתיקייה ייעודית."""
    relative_dir = os.path.join(f'user_{user_id}', f'recipe_{recipe_id}')
    full_recipe_dir = os.path.join(UPLOAD_FOLDER, relative_dir)
    os.makedirs(full_recipe_dir, exist_ok=True)

    unique_base = str(uuid.uuid4())
    ext = image_file.filename.split('.')[-1].lower()
    if ext not in ['jpg', 'jpeg', 'png']: ext = 'png'

    img = Image.open(image_file).convert("RGB")
    orig_name = f"{unique_base}_original.{ext}"
    img.save(os.path.join(full_recipe_dir, orig_name))

    variation_paths = []
    def get_url(fname): return os.path.join('uploads', relative_dir, fname).replace("\\", "/")

    # וריאציות
    bw_img = img.convert("L")
    bw_name = f"{unique_base}_bw.{ext}"
    bw_img.save(os.path.join(full_recipe_dir, bw_name))
    variation_paths.append(get_url(bw_name))

    mirror_name = f"{unique_base}_mirror.{ext}"
    ImageOps.mirror(img).save(os.path.join(full_recipe_dir, mirror_name))
    variation_paths.append(get_url(mirror_name))

    sepia_img = apply_sepia(img.copy())
    sepia_name = f"{unique_base}_sepia.{ext}"
    sepia_img.save(os.path.join(full_recipe_dir, sepia_name))
    variation_paths.append(get_url(sepia_name))

    return get_url(orig_name), json.dumps(variation_paths)