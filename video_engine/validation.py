"""Streaming validation of raw frame dimensions and frame count."""
def validate_frames(frames, width, height, channels=4, expected_count=None):
    if any(type(v) is not int or v <= 0 for v in (width, height, channels)):
        raise ValueError("Invalid frame dimensions")
    if expected_count is not None and (type(expected_count) is not int or expected_count < 0):
        raise ValueError("Invalid expected count")
    expected_bytes = width * height * channels
    count = 0
    for frame in frames:
        if not isinstance(frame, bytes) or len(frame) != expected_bytes:
            raise ValueError(f"Invalid raw frame at index {count}")
        count += 1
    if expected_count is not None and count != expected_count:
        raise ValueError(f"Expected {expected_count} frames, received {count}")
    return {"frames": count, "bytes_per_frame": expected_bytes}
