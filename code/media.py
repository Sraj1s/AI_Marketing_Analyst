"""Measure image and video properties locally. Do not infer products from pixels."""
import hashlib
import subprocess
from PIL import Image, ImageStat, ImageChops


def describe(path):
    video = path.suffix.lower() == ".mp4"
    if video:
        raw = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-i", str(path),
            "-vf", "fps=1,scale=96:96", "-frames:v", "60", "-pix_fmt", "rgb24",
            "-f", "rawvideo", "pipe:1"])
        size = 96*96*3
        frames = [Image.frombytes("RGB", (96,96), raw[i:i+size]) for i in range(0,len(raw),size)]
    else:
        with Image.open(path) as im:
            frames = [im.convert("RGB").resize((96,96))]
    if not frames:
        raise ValueError(f"No frames for {path.name}")
    start = frames[0]
    stats = ImageStat.Stat(start.convert("L"))
    color = start.quantize(6).convert("RGB")
    dominant = max(color.getcolors())[1]
    info = dict(kind="Video" if video else "Image", samples=len(frames),
                dominant="#%02x%02x%02x" % dominant, brightness=round(stats.mean[0]),
                contrast=round(stats.stddev[0]))
    if len(frames)>1:
        delta, second = max((ImageStat.Stat(ImageChops.difference(a,b).convert("L")).mean[0],i)
                            for i,(a,b) in enumerate(zip(frames,frames[1:])))
        info.update(change=round(delta,1), interval=f"{second+.5}–{second+1.5}s")
    return info


def catalog(root):
    cache = {}
    results = {}
    for path in sorted((root/"media").glob("*/*")):
        if path.suffix.lower() not in (".mp4",".jpg",".jpeg",".png"):
            continue
        digest = hashlib.sha256(path.read_bytes()).digest()
        if digest not in cache:
            cache[digest] = describe(path)
        results[path.relative_to(root).as_posix()] = cache[digest]
    return results
