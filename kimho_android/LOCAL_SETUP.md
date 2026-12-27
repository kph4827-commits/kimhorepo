# Kimho AI Local 0.2.0 (Galaxy S24)

This APK embeds the Google LiteRT-LM Android CPU inference runtime. It does not
embed large model weights and does not require Termux, llama-server or a PC to
chat. Install, authenticate using an enrolled device lock, and tap **AI 모델 받기 · 무료**.
After confirming the initial 614 MB download, the app downloads directly into
its private files directory, verifies the exact published size and SHA-256,
and starts local inference on the next chat. Use Wi-Fi and at least 1 GB of free
storage. If interrupted, the next setup attempt resumes a supported byte-range
download; if a server returns the entire file, it restarts safely. Invalid
files never enter the inference runtime. The model checksum is also verified
before initial engine load.

The model is Qwen3-0.6B (Apache-2.0), LiteRT-LM CPU format, pinned to Hugging Face
revision e6687177e00897731e7716267eebd4eba0dde7c2, SHA256
c5f39b4191926786c3e6668b62af4d6eb15248dfc7a5348252a9b406f33f2108.
See https://huggingface.co/litert-community/Qwen3-0.6B/blob/e6687177e00897731e7716267eebd4eba0dde7c2/Qwen3-0.6B.litertlm
and https://github.com/google-ai-edge/LiteRT-LM. Model download sends no prompts.
After download, local-mode chat runs without Internet. The 0.6B model is a
compact assistant, not equivalent to ChatGPT; complex reasoning may fail.
A short prompt context and CPU execution suit mobile RAM but latency and
physical device thermal behavior require real S24 testing.

PC mode remains optional and is explicitly selected; PC rendering still requires
the previously documented paired bridge because the existing Python/FFmpeg
video engine is not bundled on Android. The new APK application ID is
kr.kimho.ai.local, separate from the 0.1 debug package; it can coexist with the
old APK without deleting its data. The new installation has independent
history and a new pairing key. If using PC mode, register its new public key.

Build with JDK 17, AGP 8.13.2, Kotlin 2.3.0, Gradle 8.13 and Android SDK 35:
`gradle :app:assembleDebug` in this folder. APK only targets ARM64, matching
the S24. GitHub Actions publishes the debug APK. Local build and APK signing
are not the same as a physical S24 test; production release signing is pending.
