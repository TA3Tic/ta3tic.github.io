"""Crop the Studio chrome off a screen recording and re-encode it small enough
to inline in a web page. Blender ships FFmpeg, so no external tool is needed."""

import bpy, sys, os

argv = sys.argv[sys.argv.index("--") + 1:]
video   = argv[0]
outbase = argv[1]                       # no extension
CUT_R   = int(argv[2]) if len(argv) > 2 else 260   # px off the right (Explorer)
CUT_T   = int(argv[3]) if len(argv) > 3 else 205   # px off the top (ribbon)
PCT     = int(argv[4]) if len(argv) > 4 else 66    # output scale, percent
CRF     = argv[5] if len(argv) > 5 else 'MEDIUM'

scene = bpy.context.scene

clip = bpy.data.movieclips.load(video)
W, H = clip.size
total = clip.frame_duration
print("CLIP %dx%d frames=%d fps=%.2f" % (W, H, total, clip.fps))

cw, ch = W - CUT_R, H - CUT_T

# H.264 refuses odd dimensions, so pick an even output size and scale the strip
# to it rather than leaning on resolution_percentage.
def even(v):
    v = int(round(v))
    return v - (v % 2)

out_w, out_h = even(cw * PCT / 100.0), even(ch * PCT / 100.0)
sx, sy = out_w / float(cw), out_h / float(ch)

scene.render.resolution_x = out_w
scene.render.resolution_y = out_h
scene.render.resolution_percentage = 100
scene.render.fps = int(round(clip.fps))
scene.render.use_sequencer = True
scene.frame_start = 1
scene.frame_end = total

se = scene.sequence_editor_create()
holder = se.strips if hasattr(se, "strips") else se.sequences
strip = holder.new_movie(name="clip", filepath=video, channel=1, frame_start=1)

# Crop keeps the ORIGINAL frame centre, so the kept region has to be nudged
# back into the middle of the new, smaller canvas.
strip.crop.max_x = CUT_R
strip.crop.max_y = CUT_T
strip.transform.scale_x = sx
strip.transform.scale_y = sy
strip.transform.offset_x = (CUT_R / 2.0) * sx
strip.transform.offset_y = (CUT_T / 2.0) * sy

r = scene.render
# Blender 5.x moved video behind a media_type switch; file_format only offers
# still-image formats until media_type is VIDEO.
try:
    r.image_settings.media_type = 'VIDEO'
    print("MEDIA_TYPE set to VIDEO")
except Exception as e:
    print("MEDIA_TYPE unavailable: %s" % e)
    print("formats:", [i.identifier for i in
                       r.image_settings.bl_rna.properties['file_format'].enum_items])
r.image_settings.file_format = 'FFMPEG'
r.ffmpeg.format = 'MPEG4'
r.ffmpeg.codec = 'H264'
r.ffmpeg.constant_rate_factor = CRF
r.ffmpeg.ffmpeg_preset = 'GOOD'
r.ffmpeg.audio_codec = 'NONE'
r.filepath = outbase

bpy.ops.render.render(animation=True)

out = None
for cand in (outbase + "0001-%04d.mp4" % total, outbase + ".mp4", outbase):
    if os.path.exists(cand):
        out = cand
        break
print("TRANSCODE_DONE out=%s crop=%dx%d final=%dx%d" % (out, cw, ch, out_w, out_h))
