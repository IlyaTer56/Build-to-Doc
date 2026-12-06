"""Local video -> exact seek timestamps, frames, contact sheet, optional OCR."""
import argparse
import hashlib
import json
import math
import shutil
import subprocess
from pathlib import Path


def extract(source, out, interval=2.0, width=1280, ocr=False, languages='rus+eng', max_frames=120):
    import imageio_ffmpeg
    from PIL import Image, ImageDraw
    if interval <= 0 or width < 160 or max_frames < 1:
        raise ValueError('Invalid extraction limits')
    source, out = Path(source).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    reader = imageio_ffmpeg.read_frames(str(source))
    meta = next(reader)
    reader.close()
    duration = float(meta['duration'])
    count = math.ceil(duration / interval)
    if count > max_frames:
        raise ValueError(f'{count} frames exceed --max-frames={max_frames}; increase interval')
    tesseract = shutil.which('tesseract') if ocr else None
    if ocr and not tesseract: raise RuntimeError('OCR requested but tesseract is not installed')
    rows = []
    for i in range(count):
        seconds = round(i * interval, 6)
        filename = f't{seconds:08.3f}.jpg'
        subprocess.run([ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(seconds),
                        '-i', str(source), '-frames:v', '1', '-vf', f'scale={width}:-2',
                        str(out / filename)], check=True, capture_output=True, timeout=60)
        row = {'timestamp_seconds': seconds, 'file': filename,
               'sha256': hashlib.sha256((out/filename).read_bytes()).hexdigest()}
        if ocr:
            result = subprocess.run([tesseract, str(out/filename), 'stdout', '-l', languages],
                                    capture_output=True, text=True, encoding='utf8', check=True, timeout=60)
            row['ocr_text'] = result.stdout
        rows.append(row)
    tilew, tileh = 400, 250
    contact = Image.new('RGB', (tilew*3, tileh*math.ceil(len(rows)/3)), 'white')
    draw = ImageDraw.Draw(contact)
    for i, row in enumerate(rows):
        with Image.open(out/row['file']) as im:
            im.thumbnail((tilew, 220)); x, y = (i%3)*tilew, (i//3)*tileh
            contact.paste(im, (x,y)); draw.text((x+6,y+225), f"{row['timestamp_seconds']:.3f} s", fill='black')
    contact.save(out/'contact.jpg')
    manifest = {'source': str(source), 'sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                'duration_seconds': duration, 'fps': meta['fps'], 'size': meta['source_size'],
                'timing': 'Requested accurate ffmpeg seek; first decoded frame at/after timestamp',
                'ocr': bool(ocr), 'frames': rows}
    (out/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf8')
    return manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video');p.add_argument('--out',required=True)
    p.add_argument('--interval',type=float,default=2);p.add_argument('--width',type=int,default=1280)
    p.add_argument('--max-frames',type=int,default=120);p.add_argument('--ocr',action='store_true')
    p.add_argument('--languages',default='rus+eng')
    a=p.parse_args();m=extract(a.video,a.out,a.interval,a.width,a.ocr,a.languages,a.max_frames)
    print(json.dumps({'frames':len(m['frames']),'duration':m['duration_seconds'],'ocr':m['ocr']}))

if __name__=='__main__':main()
