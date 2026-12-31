# Kimho AI PC 0.1.0
Windows 10/11 x64 portable companion to Kimho AI Local 0.2.0 (Galaxy S24).
No paid API; local Qwen3-0.6B Q4_K_M with llama.cpp CPU runtime. First start downloads
~425 MB from the pinned official repositories, validates SHA-256, and runs inference
on 127.0.0.1; allow at least 1 GB disk space. A small model can be inaccurate.
Download the executable from the Windows Actions artifact, extract, and run.
The private test executable is unsigned; verify its source and checksum before running.

## Pairing
1. Start PC AI and wait for Ready. Both devices must be on the same private Wi-Fi.
2. S24 Kimho AI Local > 설정 > 기기 공개키 복사 (PC 등록용).
   Transfer only the public key securely to the PC (not a private key).
3. PC > S24 연결 > select the PC LAN IP, enter the exact S24 Wi-Fi IPv4, and paste the S24 public key; 연결 시작.
4. Copy the displayed HTTPS address and 64-character certificate fingerprint into
   phone settings; save and confirm PC connection. Choose PC AI.
   Windows Firewall should allow TCP 8443 for this executable only on the Private
   profile, scoped to that exact S24 address. Never enable public access or router
   port forwarding. See [firewall deployment and recovery](../docs/firewall.md).
5. S24 PC-mode questions appear in the PC transcript. PC conversation context is
   shared with S24 PC-mode replies. Existing Android 0.2 does not display
   PC-originated messages from the history endpoint as a full transcript.
   Its existing local history remains on the device; existing 0.2 sends recent local
   history to the paired PC along with a PC-mode question (PC uses only latest prompt).
   For best privacy, use local mode for private unsynced questions.
6. Video jobs requested by either device appear on the PC. Use the phone's existing
   video controls to request and download videos; PC UI also supports MP4 export.

PC transcript is memory-only, latest 20 messages, with the most recent exchange as
model context, and up to 1,000 characters per prompt. Closing PC stops pairing and
inference. No GitHub credentials, chat, or key data are sent to GitHub by the app.
The original Android app still supports independent phone inference. The bridge
checks the TCP peer before TLS, bounds simultaneous connections, limits new
connection rate, then requires the original P-256 device signature. No external
connection is enabled until a peer is explicitly registered.
The runtime and model live under %LOCALAPPDATA%/KimhoAI/models, certificate/key
in pairing/, and MP4s in renders/. Windows user access controls protect these files;
the desktop app does not add an independent account login. Only use a trusted PC.

Developer build (Windows): pip install -r kimho_pc/requirements.txt, python -m unittest
discover -s kimho_pc/tests -v, python kimho_pc/desktop.py. See CI build workflow.
Third-party components follow their own licenses; model and runtime are separately
downloaded from their official locations.
