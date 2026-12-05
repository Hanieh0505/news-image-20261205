import os
import sys
import shutil

def validate_and_copy(src, dest):
    if not os.path.exists(src):
        print(f"Error: Source file {src} does not exist.")
        sys.exit(1)
    
    size = os.path.getsize(src)
    if size > 1048576:
        print(f"Error: File size {size} exceeds 1MB limit.")
        sys.exit(1)
    
    with open(src, 'rb') as f:
        header = f.read(2)
        f.seek(-2, os.SEEK_END)
        footer = f.read(2)
    
    if header != b'\xff\xd8' or footer != b'\xff\xd9':
        print(f"Error: {src} is not a valid JPEG (header: {header.hex()}, footer: {footer.hex()}).")
        sys.exit(1)
    
    dest_dir = os.path.dirname(dest)
    if dest_dir and not os.path.exists(dest_dir):
        os.makedirs(dest_dir)
    
    shutil.copy2(src, dest)
    os.chmod(dest, 0o644)
    
    # Verification step: Parse JPEG dimensions from SOF marker
    width, height = 0, 0
    with open(dest, 'rb') as f:
        f.seek(2) # Skip SOI
        while True:
            marker_header = f.read(2)
            if not marker_header or marker_header[0] != 0xff:
                break
            marker = marker_header[1]
            if marker == 0xd9: # EOI
                break
            
            # Read segment length
            len_bytes = f.read(2)
            if len(len_bytes) < 2:
                break
            length = int.from_bytes(len_bytes, 'big')
            
            # SOF0 (0xc0) to SOF3 (0xc3) and SOF5 (0xc5) to SOF15 (0xcf) contain dimensions
            # Usually SOF0 (Baseline) or SOF2 (Progressive)
            if marker in (0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf):
                f.read(1) # precision
                height = int.from_bytes(f.read(2), 'big')
                width = int.from_bytes(f.read(2), 'big')
                break
            else:
                f.seek(length - 2, os.SEEK_CUR)

    assert size <= 1048576, f"Byte size {size} exceeds 1 MiB"
    assert width <= 1024, f"Width {width} exceeds 1024px"
    assert height <= 1024, f"Height {height} exceeds 1024px"

    print(f"Output path: {dest}")
    print(f"Byte size: {size}")
    print("Format: JPEG")
    print(f"Dimensions: {width}x{height}")

if __name__ == "__main__":
    BASE = os.path.dirname(os.path.abspath(__file__))
    validate_and_copy(os.path.join(BASE, 'entry.png'), os.path.join(os.environ.get('MAKEFUN_OUTPUT_DIR', '/output'), 'entry.png'))
