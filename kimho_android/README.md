# Current release: [Kimho AI Local 0.2.0](LOCAL_SETUP.md)

The original 0.1 PC bridge instructions follow. Local chat in 0.2 no longer requires llama-server on the phone.

# Kimho AI 0.1.0 — Galaxy S24

Personal Android app source with a distinct native interface. No paid AI API, no telemetry,
no cloud model, no automatic downloads. Intended for Galaxy S24 (8 GB RAM, Android 14+);
the minimum OS is Android 11. It supports two independent modes:

* **Local chat:** phone app calls a separately running OpenAI-compatible llama.cpp
  server on 127.0.0.1 only. A compatible GGUF model and the server must be installed
  by the owner; neither is embedded in the APK.
* **PC chat/video:** a single paired device calls the HTTPS gateway on a private
  network. The gateway relays chat to a local PC llama-server and renders existing
  kimhorepo original duel previews (2, 4 or 8 seconds). No arbitrary command execution.
  The phone can check job status, download and play the MP4 in app-private storage.

## 1. Android installation

1. Open this `kimho_android` directory as an Android Studio project.
2. Install Android SDK 35 and Gradle 8.9; use JDK 17 (or the compatible Android Studio JDK).
   AGP is pinned to 8.7.3. No Gradle wrapper binary or model is checked in.
3. Build > Build APK(s), or run from this directory: `gradle :app:assembleDebug`.
   Output: `app/build/outputs/apk/debug/app-debug.apk`.
4. Transfer APK to S24; allow installation from the selected trusted source
   only for the installation, then disable that permission. Developer options/USB debugging
   are not required for manual APK installation. Keep the signing key consistent for future updates.
   Debug APK is for testing; create a private release signing key for ongoing use.
5. Set a strong phone screen lock. Launch Kimho AI and authenticate with biometrics/device PIN.

The Android build and physical-device behavior must be verified on a machine with
the Android SDK and then on the owner's S24. Do not treat a source ZIP as an APK.

## 2. No-internet chat on the phone

Install a trusted Android build of llama.cpp server or build its server inside
Termux (trusted official distribution). See https://github.com/ggml-org/llama.cpp/blob/master/docs/android.md.
For Termux, install the required native compiler/CMake tools, build llama.cpp with
server support, and place a licensed GGUF model in Termux private storage.
Example invocation from the llama.cpp build directory (binary location depends on build):

```sh
./bin/llama-server -m /path/to/model.gguf --alias local --host 127.0.0.1 --port 8080 -c 2048 -t 4
```

Choose a Korean-capable instruct 1–3B model quantized to Q4 first (for example
a compatible Qwen instruct variant with suitable license). Do not put GGUF weights in Git.
The 8 GB S24 shares RAM with Android; start with a 2K context and four CPU threads,
and lower them if overheating or out-of-memory occurs. Local chat works offline
after installing the model and server; keep Termux/server running while chatting.
The app defaults to http://127.0.0.1:8080, never sends local-mode messages to a PC,
and does not silently fall back to external services. Model quality varies.

## 3. Pair the one S24 to PC

This repository is public. **Never commit private keys, pairing files, GGUF weights,
conversation history, videos, or local PC addresses.** The following paths are ignored.
Go to app Settings > copy device public key. On the trusted PC, from repo root:

```powershell
python -m pip install -r requirements-video.txt -r kimho_android/bridge/requirements.txt
mkdir kimho_android/bridge/private
```

Save the copied public key (one Base64 line) into
`kimho_android/bridge/private/device-public.txt` as UTF-8 without BOM.
Install FFmpeg and make sure `ffmpeg -version` works.
Install OpenSSL and replace the example IP with the PC's real LAN IP:

```powershell
openssl req -x509 -newkey rsa:3072 -sha256 -nodes -days 365 -keyout kimho_android/bridge/private/pc.key -out kimho_android/bridge/private/pc.crt -subj "/CN=192.168.0.10" -addext "subjectAltName=IP:192.168.0.10"
openssl x509 -in kimho_android/bridge/private/pc.crt -noout -fingerprint -sha256
```

Protect the private-key file with local OS account permissions.
Start the PC's llama-server separately on 127.0.0.1:8080 if PC chat is desired.
For video alone, an AI model is not required. Start the bridge from repo root:

```powershell
python -m kimho_android.bridge.server --bind 192.168.0.10 --allow-peer 192.168.0.42 --port 8443 --device-key-file kimho_android/bridge/private/device-public.txt --cert kimho_android/bridge/private/pc.crt --key kimho_android/bridge/private/pc.key
```

Use the actual PC LAN IP and exact S24 Wi-Fi IPv4 (not these examples). LAN binding
without --allow-peer fails closed; public, wildcard and non-IPv4 addresses are
rejected. Scope the Windows private-network firewall to that S24 IPv4 only. Do not
expose the bridge to the public Internet or configure port forwarding. The bridge
defaults to its exact loopback peer if --bind is omitted. See [firewall deployment
and recovery](../docs/firewall.md).

In app Settings enter the PC HTTPS address and the SHA-256 certificate fingerprint
from the PC (colons accepted). Save and tap PC connection check. The certificate
must match the pin **and** the host IP/DNS SAN. Check time on PC and S24 if auth fails.
To rotate or revoke a phone, stop the gateway and replace the authorized public key,
then restart. Reinstallation may generate a new key and requires re-pairing.

## 4. Security and limitations

* The Android app requires the device screen lock, uses Android KeyStore P-256 key
  signing for paired PC calls, and encrypts saved conversation history with
  AES-256-GCM. App backups disabled; screen capture disabled. The bridge accepts
  only one configured public key and rejects stale/replayed/tampered requests.
* In LAN mode, a single exact private IPv4 peer is checked before the TLS
  handshake; other TCP peers are closed. The bounded gateway also rate-limits
  new connections and rejects ambiguous headers and unlisted routes. These
  are application-layer controls, not a replacement for the OS firewall.
* Pinning prevents impersonation of the configured PC. The local model HTTP port
  is loopback only and is not authenticated; other code already on the phone or PC
  might access that local service, so install only trusted software.
* The APK can technically be copied and run on a different device; that device
  cannot call the paired PC without its own enrollment. This is not hardware-locked
  distribution. Local-only functions use that device's own authentication.
* PC-bound conversations are transmitted to the paired PC, not GitHub. No
  prompt/request logs in the bridge. The PC model server may have its own logging.
* Last downloaded preview is app-private; temporary or rendered footage is stored
  on PC in the ignored output folder. The renderer limits duration, output size,
  and simultaneous jobs. Jobs are in-memory and cannot resume after bridge restart;
  the PC output directory may retain old MP4 files. Clean them periodically.
* Only the original existing duel scene is rendered. Free-form text-to-video,
  on-device LLM bundling, automatic self-updating APKs, speech, image generation,
  and unattended development scheduling are future milestones, not claimed complete.
* No GitHub credentials or GitHub API tokens are stored on the phone. Source updates
  are done on the separate development branch and rebuilt on the PC.

## 5. Verification

From repository root:

```sh
python -m unittest discover -s kimho_android/tests -v
```

Bridge tests exercise authentication, clock/nonce rejection, request tampering,
different device keys, chat forwarding contract and job/download flow. Mock
model/render functions are used for unit tests; actual renderer is checked
separately with FFmpeg. Use Android Studio's connected device run for final
Android-specific checks.

When the Android build workflow is available on the development branch, check
GitHub Actions > Kimho AI Android debug APK. A successful job publishes the
`kimho-ai-s24-debug` artifact for seven days. Download and extract it to obtain
the debug APK. If no successful job is present, use the Android Studio build above.
