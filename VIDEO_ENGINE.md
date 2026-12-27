# Video engine
Install Python 3.11+, FFmpeg (including libx264), and dependencies:
```
python -m pip install -r requirements-video.txt
python -m unittest discover -s tests -v
python -m examples.image_movie movie.mp4 image1.png image2.png
```
The project pipeline combines camera zoom, crossfade, vignette, color grading, bounded parallel rendering and streaming MP4 encoding. Use images you have permission to use. No paid API is required.
Memory budgets cover raw frame slots, not all intermediate image allocations. The local watcher syncs and tests code; it does not autonomously write new features.
