import bpy, json
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'reference/cp21_report'
scene=bpy.context.scene
editor=scene.sequence_editor_create()
movie=editor.strips.new_movie('Evidence',r'C:\Users\USER\AppData\Local\Packages\Microsoft.ScreenSketch_8wekyb3d8bbwe\TempState\Recordings\20261009-0944-03.6332766.mp4',channel=1,frame_start=1)
scene.render.resolution_x=movie.elements[0].orig_width
scene.render.resolution_y=movie.elements[0].orig_height
scene.render.resolution_percentage=60
scene.render.use_sequencer=True
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='Standard'
scene.render.fps=round(movie.fps)
(root/'video_metadata.json').write_text(json.dumps({'frames':movie.frame_duration,'fps':movie.fps,'width':scene.render.resolution_x,'height':scene.render.resolution_y}))
for i in range(12):
    frame=1+int((movie.frame_duration-1)*i/11)
    scene.frame_set(frame)
    scene.render.filepath=str(root/f'video_{i:02d}.png')
    bpy.ops.render.render(write_still=True)
print('VIDEO_EVIDENCE_READY',movie.frame_duration,movie.fps)
