"""Astral Age — make.fun entry program.

Copies the entry's keyframes sheet (keyframes.jpg, the 8-still sheet of
video.mp4 made with the competition's own ffmpeg commands) to the output
path make.fun expects, and prints that path. Standard library only.
"""
import os
import shutil

out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyframes.jpg")
shutil.copyfile(src, out)
print(out)
