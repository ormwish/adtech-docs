#!/usr/bin/env python3
"""
D2 diagram builder for MkDocs integration.
Converts .d2 files to SVG and integrates them into documentation.
"""

import os
import subprocess
import sys
from pathlib import Path
import argparse


def find_d2_files(docs_dir: Path) -> list[Path]:
    """Find all .d2 files in the docs directory."""
    return list(docs_dir.rglob("*.d2"))


def convert_d2_to_svg(d2_file: Path, output_dir: Path) -> Path:
    """Convert a D2 file to SVG using WSL."""
    svg_file = output_dir / f"{d2_file.stem}.svg"
    svg_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Convert Windows paths to WSL paths
    d2_wsl_path = str(d2_file).replace("\\", "/").replace("d:", "/mnt/d")
    svg_wsl_path = str(svg_file).replace("\\", "/").replace("d:", "/mnt/d")
    
    # Use WSL to run d2 conversion
    cmd = [
        "wsl", "bash", "-c", 
        f"~/.local/bin/d2 '{d2_wsl_path}' '{svg_wsl_path}'"
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"✓ Converted {d2_file.name} → {svg_file.name}")
        return svg_file
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to convert {d2_file.name}: {e.stderr}")
        raise


def create_d2_include(d2_file: Path, svg_file: Path) -> str:
    """Create a markdown snippet to include the D2 diagram."""
    rel_svg_path = svg_file.relative_to(Path("docs"))
    return f"""
<!-- Generated from {d2_file.name} -->
<div class="d2-diagram">
  <img src="{rel_svg_path}" alt="{d2_file.stem} diagram" />
</div>
"""


def build_d2_diagrams(docs_dir: Path, output_dir: Path | None = None):
    """Build all D2 diagrams in the docs directory."""
    if output_dir is None:
        output_dir = docs_dir / "generated" / "d2"
    
    d2_files = find_d2_files(docs_dir)
    
    if not d2_files:
        print("No .d2 files found in docs directory")
        return
    
    print(f"Found {len(d2_files)} D2 files to process")
    
    for d2_file in d2_files:
        try:
            svg_file = convert_d2_to_svg(d2_file, output_dir)
            
            # Create a markdown include file
            include_content = create_d2_include(d2_file, svg_file)
            include_file = d2_file.parent / f"{d2_file.stem}_d2.md"
            include_file.write_text(include_content)
            print(f"✓ Created include file: {include_file.name}")
            
        except Exception as e:
            print(f"✗ Error processing {d2_file.name}: {e}")
            continue


def main():
    parser = argparse.ArgumentParser(description="Build D2 diagrams for MkDocs")
    parser.add_argument("--docs-dir", type=Path, default=Path("docs"),
                        help="Documentation directory (default: docs)")
    parser.add_argument("--output-dir", type=Path,
                        help="Output directory for SVG files (default: docs/generated/d2)")
    parser.add_argument("--watch", action="store_true",
                        help="Watch for changes and rebuild automatically")
    
    args = parser.parse_args()
    
    if not args.docs_dir.exists():
        print(f"Error: Documentation directory {args.docs_dir} not found")
        sys.exit(1)
    
    if args.watch:
        try:
            import time
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler
            
            class D2Handler(FileSystemEventHandler):
                def on_modified(self, event):
                    if str(event.src_path).endswith('.d2'):
                        print(f"D2 file changed: {event.src_path}")
                        build_d2_diagrams(args.docs_dir, args.output_dir)
            
            observer = Observer()
            observer.schedule(D2Handler(), str(args.docs_dir), recursive=True)
            observer.start()
            
            print(f"Watching {args.docs_dir} for D2 file changes...")
            print("Press Ctrl+C to stop")
            
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                observer.stop()
            observer.join()
            
        except ImportError:
            print("Watch mode requires 'watchdog' package. Install with: pip install watchdog")
            sys.exit(1)
    else:
        build_d2_diagrams(args.docs_dir, args.output_dir)


if __name__ == "__main__":
    main()
