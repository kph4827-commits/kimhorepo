"""Read-only local health checks; repairs and upgrades require user action."""
from __future__ import annotations
import shutil
from contextlib import closing
from pathlib import Path
from kimho_pc.runtime import (
    missing_vc_runtime, valid, sha, ENGINE_SIZE, ENGINE_SHA, MODEL_SIZE, MODEL_SHA
)

def inspect_installation(root, knowledge, *, runtime_check=missing_vc_runtime, verify=valid):
    root = Path(root)
    lines = []
    missing = runtime_check()
    lines.append("Windows C++: " + (", ".join(missing)+" 누락 (공식 런타임 설치 필요)" if missing else "필수 DLL 확인 완료"))
    models = root/"models"
    for label, filename, size, digest in (
        ("실행 엔진", "llama-b13638.zip", ENGINE_SIZE, ENGINE_SHA),
        ("AI 모델", "qwen3-06b-q4km.gguf", MODEL_SIZE, MODEL_SHA),
    ):
        path = models/filename
        try:
            state = "SHA-256 일치" if verify(path, size, digest) else ("파일 손상/불일치" if path.exists() else "최초 다운로드 필요")
        except OSError:
            state = "파일을 읽지 못함"
        lines.append(f"{label}: {state}")
    try:
        import imageio_ffmpeg
        source=Path(imageio_ffmpeg.get_ffmpeg_exe())
        cached=root/"tools"/"ffmpeg.exe"
        ffmpeg_ok=cached.is_file() and not cached.is_symlink() and cached.stat().st_size==source.stat().st_size and sha(cached)==sha(source)
        lines.append("영상 FFmpeg: "+("번들 SHA-256 일치" if ffmpeg_ok else "다음 앱 실행 시 검증된 사본으로 복구"))
    except (ImportError,OSError,RuntimeError):
        lines.append("영상 FFmpeg: 검사 불가")
    lines.append(f"저장 공간: {shutil.disk_usage(root).free/1024**3:.1f} GiB 사용 가능")
    if knowledge is not None:
        with closing(knowledge.connect()) as con:
            check = con.execute("PRAGMA quick_check").fetchone()[0]
            count = con.execute("SELECT count(*) FROM notes").fetchone()[0]
        lines.append(f"개인 지식 DB: {'정상' if check=='ok' else '점검 필요'} · {count}개 저장")
    lines.append("AI 시작 시 검증된 엔진을 다시 압축 해제합니다. 불일치 모델은 공식 경로에서 다시 확인합니다.")
    return "\n".join(lines)
