"""Explicit source and function choices shared by the planner and dashboard."""
TARGETS={
    **{"examples/"+f+".py":("main","python argparse") for f in ("sparring","sparring_mp4","demo","action_movie","cinematic_mp4","image_movie")},
    "kimho_android/bridge/server.py":("status","python render queue"),
    "video_engine/camera.py":("camera_view","camera animation"),
    "video_engine/storyboard.py":("shot_at","storyboard"),
    "video_engine/interpolation.py":("interpolate_flow","frame interpolation"),
    "video_engine/quality_gate.py":("inspect_frames","video quality"),
    "scripts/verify_animation.py":("verify","pillow gif verification"),
    "scripts/verify_mp4.py":("verify","ffprobe python"),
}
SECTIONS=("examples","kimho_android","video_engine","scripts")
def resolve(text):
    norm=text.strip().casefold()
    for path in TARGETS:
        if norm.split(maxsplit=1)[:1]==[path]:return path
    if norm.split(maxsplit=1) and ".py" in norm.split(maxsplit=1)[0]:raise ValueError("지원 파일 목록에서 선택하세요.")
    if any(k in norm for k in ("android","안드로이드","s24")):return "kimho_android/bridge/server.py"
    if any(k in norm for k in ("scripts","스크립트")):return "scripts/verify_mp4.py" if "mp4" in norm else "scripts/verify_animation.py"
    if any(k in norm for k in ("examples","예제")):return "examples/sparring_mp4.py" if "mp4" in norm else "examples/sparring.py"
    if any(k in norm for k in ("video_engine","engine","endgine","영상 엔진")) and not any(k in norm for k in ("카메라","스토리","보간","모션","camera","storyboard","motion")):return "video_engine/quality_gate.py"
