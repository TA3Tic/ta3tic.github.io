"""Pull a few stills out of a video with Blender's sequencer, so the footage
can actually be looked at before it is published."""

import bpy, sys, os

argv = sys.argv[sys.argv.index("--") + 1:]
video = argv[0]
outdir = argv[1]
count = int(argv[2]) if len(argv) > 2 else 4

scene = bpy.context.scene

clip = bpy.data.movieclips.load(video)
w, h = clip.size
total = clip.frame_duration
print("CLIP size=%dx%d frames=%d fps=%.2f" % (w, h, total, clip.fps))

scene.render.resolution_x = w
scene.render.resolution_y = h
scene.render.resolution_percentage = 100
scene.render.use_sequencer = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'

se = scene.sequence_editor_create()
# Blender 5.x renamed sequence_editor.sequences -> .strips
# NB: test for the attribute, don't test the collection — a fresh sequence
# editor is empty, and an empty collection is falsy, so `or` skips right past it
holder = se.strips if hasattr(se, "strips") else se.sequences
newmovie = getattr(holder, "new_movie")
newmovie(name="clip", filepath=video, channel=1, frame_start=1)

for i in range(count):
    f = max(1, int(total * (i + 0.5) / count))
    scene.frame_set(f)
    scene.render.filepath = os.path.join(outdir, "f%02d" % i)
    bpy.ops.render.render(write_still=True)
    print("FRAME %d -> f%02d.png" % (f, i))

print("FRAMES_DONE")
