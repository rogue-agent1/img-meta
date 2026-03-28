#!/usr/bin/env python3
"""img_meta — Extract and display image metadata (dimensions, format, EXIF basics)."""
import sys, os, struct, json, argparse

def read_png_info(path):
    with open(path,'rb') as f:
        sig = f.read(8)
        if sig[:4] != b'\x89PNG': return None
        f.read(4) # length
        chunk = f.read(4)
        if chunk != b'IHDR': return None
        w = struct.unpack('>I', f.read(4))[0]
        h = struct.unpack('>I', f.read(4))[0]
        bd = struct.unpack('B', f.read(1))[0]
        ct = struct.unpack('B', f.read(1))[0]
        return {'format':'PNG','width':w,'height':h,'bit_depth':bd,'color_type':ct}

def read_jpeg_info(path):
    with open(path,'rb') as f:
        if f.read(2) != b'\xff\xd8': return None
        while True:
            marker = f.read(2)
            if len(marker) < 2: break
            if marker[0] != 0xff: break
            if marker[1] in (0xc0, 0xc2):
                f.read(3) # length + precision
                h = struct.unpack('>H', f.read(2))[0]
                w = struct.unpack('>H', f.read(2))[0]
                return {'format':'JPEG','width':w,'height':h}
            else:
                length = struct.unpack('>H', f.read(2))[0]
                f.read(length - 2)
    return None

def read_gif_info(path):
    with open(path,'rb') as f:
        sig = f.read(6)
        if sig[:3] != b'GIF': return None
        w = struct.unpack('<H', f.read(2))[0]
        h = struct.unpack('<H', f.read(2))[0]
        return {'format':'GIF','width':w,'height':h,'version':sig[3:].decode()}

def read_webp_info(path):
    with open(path,'rb') as f:
        if f.read(4) != b'RIFF': return None
        f.read(4)
        if f.read(4) != b'WEBP': return None
        chunk = f.read(4)
        f.read(4) # size
        if chunk == b'VP8 ':
            f.read(6)
            w = struct.unpack('<H', f.read(2))[0] & 0x3fff
            h = struct.unpack('<H', f.read(2))[0] & 0x3fff
            return {'format':'WebP','width':w,'height':h,'lossy':True}
    return None

def get_info(path):
    size = os.path.getsize(path)
    ext = os.path.splitext(path)[1].lower()
    info = None
    for reader in [read_png_info, read_jpeg_info, read_gif_info, read_webp_info]:
        info = reader(path)
        if info: break
    if not info: info = {'format': ext.lstrip('.').upper() or 'unknown'}
    info['file'] = path
    info['size_bytes'] = size
    info['size'] = f'{size/1024:.1f}KB' if size < 1048576 else f'{size/1048576:.1f}MB'
    if 'width' in info and 'height' in info:
        info['megapixels'] = round(info['width'] * info['height'] / 1e6, 2)
        info['aspect'] = f'{info["width"]}:{info["height"]}'
    return info

def cmd_info(a):
    for path in a.files:
        info = get_info(path)
        if a.json: print(json.dumps(info, indent=2))
        else:
            print(f'📷 {path}')
            for k,v in info.items():
                if k != 'file': print(f'  {k}: {v}')
            print()

def main():
    p = argparse.ArgumentParser(description='Image metadata extractor')
    p.add_argument('--json',action='store_true')
    p.add_argument('files',nargs='+')
    p.set_defaults(func=cmd_info)
    a = p.parse_args(); a.func(a)

if __name__=='__main__': main()
