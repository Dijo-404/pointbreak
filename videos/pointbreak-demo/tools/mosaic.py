import glob
from PIL import Image

files = sorted(glob.glob("../../web/public/benchmark/*.png"))
sheet = Image.new("RGB", (2560, 1536), (8, 9, 10))
for i, path in enumerate(files[:60]):
    tile = Image.open(path).convert("RGB")
    tile.thumbnail((240, 240), Image.LANCZOS)
    sheet.paste(tile, (8 + (i % 10) * 256 + (240 - tile.width) // 2, 8 + (i // 10) * 256 + (240 - tile.height) // 2))
sheet.save("assets/img/mosaic.png")
