# Kimho AI PC 0.3.1
Windows 10/11 x64 portable companion to Kimho AI Local 0.2.0 (Galaxy S24).
No paid API; local Qwen3-0.6B Q4_K_M with llama.cpp CPU runtime. First start downloads
~425 MB from the pinned official repositories, validates SHA-256, and runs inference
on 127.0.0.1; allow at least 1 GB disk space. A small model can be inaccurate.
Download the portable executable from GitHub Releases (prerelease); no app installation required.
The test executable is unsigned; verify its source and checksum before running.

## Runtime fix and web lookup
- Install or repair the official Microsoft Visual C++ x64 Redistributable if the
  engine reports MSVCP140.dll or VCRUNTIME140.dll missing:
  https://aka.ms/vc14/vc_redist.x64.exe . Restart Kimho AI after installation.
  The app checks System32 before starting the AI and offers the official link.
- Enter a public search term and select **조회** to request Korean or English
  Wikipedia extracts (Internet, HTTPS, only the entered search term is sent).
  Up to three results include article links and CC BY-SA attribution. **AI로 요약**
  uses the local model; the search itself works without starting the model.
  This is encyclopedia lookup, not full web search, live market/news data,
  autonomous model retraining, or automatic background learning. The small
  model can misinterpret sources; verify them independently.

- **답변 정정** pre-fills a note title from the latest question. Enter the
  corrected answer, explicitly save it, then related future PC questions may
  use the correction as reference.
- **자체 개선** runs read-only DLL/SHA-256/storage/SQLite health checks, lets the
  local AI propose improvements based on diagnosis and feedback, and opens the
  GitHub release page for user-controlled upgrades. No self-modifying code,
  unattended agents, model-weight training, or automatic schedule changes.

## 0.1.3 stability and bounded recovery
- While the app is open, if a running AI process exits, the enabled-by-default
  recovery control attempts one offline restart using already hash-verified
  engine/model files. Missing or invalid files require an explicit manual
  start; no automatic Internet downloads, firewall edits or S24 re-pairing.
  The user can turn recovery off in **자체 개선**. First-run provisioning can
  retry one recoverable transfer, and only publishes the port after health.
- **검증된 업데이트 확인** reads the public repository release list and lets
  the user download a newer PC EXE with the SHA-256 published by GitHub.
  It never overwrites the running executable or launches/installs the update.
  Prereleases are unsigned; integrity does not replace publisher code signing.
- Notes with equal normalized titles use the newest correction when retrieved;
  older entries remain available in the note list. Improved Korean particle
  search, a 4096-token context window and up to two bounded recent exchanges.
- **대화 내보내기** saves the current shared transcript as explicitly selected
  plain text. The session itself still stays in memory; no automatic chat
  archive or upload. FFmpeg cache content is verified against the bundled file
  and repaired on app start, including same-size corruption.

## 0.1.4 PC development & conversation workspace
- The bright, original Kimho UI has side navigation, chat-first layout and
  explicit local saved conversations (up to 100 snapshots of the latest
  20 shared messages). Save, restore, delete, new chat and TXT export are
  user-initiated. Restoring can share the loaded session with a paired S24.
  Local storage is not independently encrypted.
- PC development: install a recent Git for Windows supporting SHA-256
  repositories and configure Git author identity and GitHub HTTPS credentials
  before pushing. Select **소스 개발**, then **GitHub 소스 받기** (managed
  bare repository) or an existing trusted kimhorepo checkout. The app fetches
  the known mobile development branch into an isolated worktree and creates
  a unique **kimho-pc-improve/** branch. It never modifies the existing
  checkout, main/default branch, app executable or GitHub Actions credentials.
- Choose an allowed PC Python file and a function or line range (up to 60
  lines). Enter an improvement goal, run the local model to generate a
  replacement, review/edit it, then inspect the exact diff. The program
  checks Python syntax, file scope, base hash, clean worktree and Git diff.
  Only explicit approval commits and pushes the change without force.
  GitHub Actions validates the new branch; review its result before merging.
  The small model can produce invalid or incorrect code. The app does not
  import/execute generated code, merge it automatically, or train weights.
  Git credentials use the existing Git configuration; the app does not ask
  for or store tokens. If push fails, use the retained branch/worktree and
  retry after authentication. No background scheduling is enabled.

## 0.1.5 chat-driven public research and source draft
- From **AI 대화**, type `웹검색: 영상 프레임 보간` or `/웹 video quality`.
  With explicit confirmation, the app queries public Wikipedia and GitHub
  repository search (MIT license filter) and reads at most one matching
  README. The actual source URLs, license identifiers, short excerpts,
  and lookup errors appear in the chat. No AI startup is necessary just for
  this lookup. This is bounded public API browsing, not unrestricted browser
  control, full-Web search, news/stock feed, or authenticated website access.
- Start PC AI, then type `기능개선: 영상 품질 개선` or
  `카메라 기능개선해줘`. The app maps recognized categories to a reviewed
  PC or video-engine source file and a small function, shows the exact
  non-private technical search terms, fetches public research and the current
  kimhorepo source into a new isolated worktree, and uses the local model to
  generate a replacement based on bounded references. The sources and outcome
  appear in chat. No source files, chat history, private notes, or credentials
  are sent to the research services.
- Research excerpts are untrusted data, not instructions. Repositories are
  screened using public license metadata; review their actual licenses before
  reuse. README code blocks are excluded. No third-party code is downloaded
  for execution or installed. If no public results are available or the AI
  produces invalid code, automatic preparation stops or the draft remains
  unapplied. The user can edit it in the development page. Only explicit
  approval commits and pushes to the dedicated branch; GitHub CI tests PC
  and video changes. No automatic merging or background model training.
- A configured recent Git for Windows and GitHub HTTPS credentials are
  needed for synchronization. Public API availability and model quality
  can vary. No paid API or reservation changes.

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


## 0.1.6 chat-first development and GitHub checks
- In chat enter **기능개선: 영상 품질 개선** (or a specific camera, storyboard,
  interpolation, web lookup, conversation, UI, diagnostic or test request).
  After confirmation the PC retrieves public GitHub/Wikipedia results and a
  fixed official technical documentation page, prepares the real latest
  source in an isolated worktree, then generates a local AI draft.
  Progress is visible; invalid syntax or changed function contract triggers
  one bounded retry. The app blocks invalid automatic drafts and requires
  exact diff review before commit/push. Syntax/contract checks do not prove
  correctness or safety; inspect generated code before approving.
- **/github 연결** (or the source developer panel) verifies public source
  access and a non-writing Git push dry-run using your existing credentials.
  A dry-run is not a guarantee of future write permissions. If it fails,
  install current Git for Windows and authorize GitHub in Git Credential
  Manager separately. Configure your own Git name/email. No token collection.
- **/github 상태** shows actual public Actions run statuses for the current
  workspace commit, or the last successful push after restarting the app.
  No runs means unknown, not success. Approved commits only use a dedicated
  improvement branch; failed drafts never modify source automatically.
- Browsing uses supported public sources only, not an unrestricted web
  browser or website control. Research excerpts are untrusted data, not
  commands. No private chat transcript or source is sent to the docs/search
  APIs in development mode. No unattended self-installation, automatic merge,
  model weight training, or scheduling.


## 0.1.7 chat repair
- The chat composer and Send control have fixed grid rows; the transcript
  shrinks instead of hiding the composer on small or scaled desktops.
- First Send prepares the engine automatically, shows the question while
  waiting, and dispatches the actual request when ready. A canceled or failed
  request keeps the input editable and shows the actual error in the chat.
  Progress is determinate for downloads and indeterminate for model start or
  inference. Empty/reasoning-only AI responses retry with bounded context.
- Production EXE contains app-local Microsoft Visual Studio x64 redistributable
  CRT DLLs from the official Redist directory, with per-file SHA-256 checks,
  copied only into Kimho's verified engine folder. No system DLL writes or
  admin install. Standard Windows 10/11 x64 UCRT still required. The official
  Microsoft central installer remains available if needed. App-local runtime
  updates are provided by future Kimho releases.
- The packaged UI test checks the input, progress bar and send control at
  smaller sizes, enters a Tk keystroke and verifies actual first-send Korean
  completion in the transcript using the real local model. Web research and
  GitHub development still use the existing approval-based isolated workflow.


## 0.1.8 integrated local browser workspace
- The EXE opens a new local browser workspace (Edge/Chrome/default browser).
  Its small launcher only reopens/copies the browser address or exits.
  A private session token, exact loopback Host and same-origin POST protect
  local APIs. No public web server, cookies, external UI scripts or cloud API.
- Responsive fixed composer, keyboard input, first-send model preparation,
  source cards, progress and actual errors. Auto mode recognizes the existing
  explicit commands; manual Chat/Web Research/Development modes are available.
  Public searches and initial downloads request consent where needed.
- The same local chat history database, verified models, S24
  pairing and MP4 preview are used. Use the Development page to review/approve
  the exact draft, check GitHub credentials with dry-run, and read Actions
  status. No automatic merge, arbitrary code execution or background schedule.
- Browser-specific integration gate uses the packaged EXE and real Chromium,
  real local Qwen, public research, isolated GitHub source, actual code draft,
  CI status and MP4 preview. No test push to the repository. The previous
  Tk desktop remains available with the explicit --legacy argument.
- When closing the browser, use Program Exit or the small launcher to stop
  the local engine. Close old versions before opening this EXE.

## 0.1.9
Choose 고급 4B in browser chat for Qwen3-4B Q4_K_M (Apache 2.0, 2497280256 bytes, SHA-256 checked). Default remains fast 0.6B. Switching stops active pairing. Browser model choice persists. The context is bounded to six recent exchanges and 8192 tokens, with shorter retry on errors. Choose short/normal/detailed. Follow-up buttons prefill editable questions.
Enter up to five development goals on separate lines, 500 characters total. Every validated change has its own isolated branch and approval. Review one at a time. Unapproved previews live only in this session. Changes do not accumulate across branches until manually merged. No automatic deployment or model training.

## 0.2.0 GitHub and offline work
Use GitHub 로그인 for interactive Git Credential Manager sign-in, or 연결 확인 for noninteractive dry run. Check the read, author and write stages separately. Install Git for Windows with SHA-256 support, sign in with a user with repository write permission and configure your own Git name/email.
Choose 로컬 소스만 사용 with a cached model to skip both remote fetch and research. Use the last managed fetch or the Git snapshot packaged with this build. Review the diff and select 승인 · 로컬에만 저장. Approved files and patches persist in %LOCALAPPDATA%/KimhoAI/outbox, with isolated Git branches in dev-worktrees where supported. Without Git or author information a patch remains until Git is configured. Reopen 업로드 대기, expand an item and approve its upload. No background publication, automatic merge or overwriting remote changes. Keep both directories. Old base commits can require a merge on GitHub. Only approved changes are persisted.

## 0.2.1 Library references
Online development ranks up to two entries from a local API catalog using the goal, imported modules and selected function. Python, NumPy and Pillow official API excerpts and local usage hints go into the local model prompt. No package installation. Only fixed documentation URLs are requested. Failed lookups do not count as references. Local-only mode bypasses web research. Drafts still require review, approval and testing before merging.

## 0.2.2 Missing Git metadata
An interrupted cache is preserved and a separate managed bare repository is initialized on reconnect. If Git cannot initialize the embedded snapshot, plain source extraction and reviewed patch saving still work. Missing worktree metadata on retry triggers reconstruction of the original base plus exact approved diff. Sign-in permits the credential dialog during fetch as well as the push dry run.

## 0.2.3 Local checks and ZIP backup
기능개선 · GitHub → 로컬 저장 점검 checks the outbox with a temporary write and read, the bundled chat source, and the local Git configuration without GitHub access. Open a pending change and choose 소스와 패치 ZIP 저장 to export its edited Python file, change.patch and base.json. Keep the in-app record for retry. A ZIP is a manual backup and does not import automatically.

## 0.2.4 WinError 183
Close older launchers before upgrading. Existing llama-b13638 and llama-b13638.tmp directories are preserved. The verified ZIP and local CRT are checked against extracted files before reuse. An incomplete engine uses a new sibling directory. Concurrent preparation waits up to 180 seconds. No model deletion or administrator installation required.

## 0.2.5 Batch review and chat reliability
Enter up to 10 separate goals (500 characters total) or load the 8 recommended goals. Each edit is independent on the same base commit. Failed items can be loaded back into the goals field. Finish pending reviews before starting a new batch. Local draft records under reviews include goals and proposed replacement code. Recovery checks original content and scope, issues new approval IDs and never publishes without a new approval. Files changed outside the app may need manual review. Chat preserves the end of long messages, retries repeated prose once and offers a manual retry using the same settings with fresh consent. The documentation catalog includes OpenCV 4.13.0 remap and Farneback references.

## 0.2.6 Resumable batches and upload history
Use 현재 항목 후 멈춤 while generating multiple improvements. The current item finishes normally. Remaining goals, failed titles and local-only setting are kept in unfinished.json on this PC. Review generated changes before continuing. Resume prepares a new source snapshot and requests fresh online consent. An interrupted item may be retried. Clearing the list leaves reviews and approved patches intact. Open 최근 업로드 기록 for the latest ten successful commits. 질문 수정 returns a previous question to the composer in chat mode without submitting it.

## 0.2.7 Korean commands
In chat or auto mode, 채팅 기능개선좀 해줘 creates a reviewable quality.py edit using a built-in rule without requiring a model. Online research still requires consent. 이 PC 답변에 적용 enables the same built-in instruction in the live process on the next turn. The toggle persists and can be disabled in 기능개선. No generated code runs locally. Approving a source edit, uploading and rebuilding are separate steps. General immediate requests plan three focused goals, with AI drafts for the remaining tasks. No recurring job is created by these commands.

## 0.2.8 Automatic local development
Enabled by default in the browser interface. For development commands only, the app looks up preset public keywords and library pages, fetches the configured repository and prepares the selected free model when necessary (initial download about 425 MB or 2.53 GB). Local-only development skips web research and uses cached models. Valid source edits are written to a separate Git branch or saved as a patch. A pending identical patch for the same base revision is reused. Built-in chat guidance is activated on a matching rule edit. Generated code is never executed by this process. Check the diff before manually publishing. Uncheck 자동 개발 to restore review-before-save mode. Existing pending reviews are retained.

## 0.2.9 Error journal
Open 기능개선 · GitHub → 오류 기록 · GitHub. The browser version keeps structured error events under %LOCALAPPDATA%/KimhoAI/error-queue. Each holds only a random ID, UTC timestamp, version, area and category. No raw messages or tracebacks are transmitted. Browser runtime errors are rate limited. Native crashes or power loss may prevent logging. Manual sends and optional automatic sync use Git for Windows and existing push permission. Automatic sync is off initially. When enabled, the open desktop launcher attempts to send pending events in batches of up to 100 with a 5-minute cooldown, independently of local-only source research. The separate kimho-pc-logs branch uses logs/pc/<id>.json, verified remote refs and no force push. GitHub may show the pushing account. Public events already sent remain on the remote after disabling. This mechanism does not send code or change schedules.

## 0.3.0 Bulk improvements
대용량 기능개선 시작해줘 runs the 14-target plan. 기능개선 · GitHub supports up to 50 unique objectives across 12,000 characters (500 per task) with UTF-8 TXT import. Enter one per line. The app validates the plan, then handles goals sequentially. Invalid goals are listed by number. Individual changes are independent on the same revision during a single run. The combined ZIP groups pending source files and patches by ID, with index.json; it is not a merged executable. Repeated changes may be deduplicated. Automatic development uses fixed public search keywords and model preparation. GitHub error reporting is separately opt-in.

## 0.3.1 In-chat progress
One inline status line shows the current step and batch item. Download percentages use measured bytes. Long requests and per-goal development details are expandable in the message thread. The short summary and status prompts remain visible. Offline mode skips the web lookup status.

## PC 0.5.1 · GitHub 개발
기능개선에서 지금 동기화를 누르거나 20초 자동 수신을 선택합니다. 앱 실행 중 유휴 상태에서 kimho-pc-sync/live를 확인합니다. 전송과 새 EXE 실행은 별도 설정입니다. 자동 수신을 꺼도 온라인 개발을 시작하면 최신 소스를 요청합니다. 연결 실패 시 로컬 사본의 기준 커밋을 확인하세요.

예제(examples), Android(kimho_android), 영상 엔진(video_engine), 스크립트(scripts)에서 파일 보기로 소스를 확인하고 목표에 추가한 뒤 문구를 편집하세요. 자동 수정은 areas.py에 등록된 Python 대상에 한정됩니다. Android는 브리지의 status 함수가 대상입니다. 최근 커밋은 첫 번째 부모 대비 네 폴더의 변경 파일을 최대 8개 표시합니다. 나머지는 전체 변경 보기에서 확인하세요.

개인 지식 저장 및 검색을 제거했습니다. 기존 knowledge.sqlite3는 열거나 삭제하지 않습니다. 공개 웹 조회와 대화 기록은 유지합니다.

## PC 0.6.0 · 공유 브랜치로 전송
- 기능개선에서 **GitHub 자동 전송**을 켜면 20초 수신도 켜집니다. 온라인 자동 개발은 항목마다 최신 공유 소스를 다시 읽습니다. 변경을 검사하고 저장한 뒤 바로 병합합니다. 공개 브랜치에 파일과 변경 건수를 기록합니다. 프롬프트는 커밋 메시지에 넣지 않습니다.
- **전체 승인·병합**은 현재 앱의 검토 목록과 앱에 저장된 업로드 대기를 합칩니다. 전송할 변경 보기를 확인하세요. 한 번에 최대 50건씩 처리하며 충돌 시 해당 묶음과 나머지는 대기에 남습니다. 임의의 PC 폴더는 스캔하지 않습니다. 오프라인으로 개발한 패치는 이 버튼으로 보냅니다.
- 공유 커밋은 최신 50건을 5건씩 표시합니다. 같은 PC에서 동시 전송은 잠금으로 순서를 정합니다. 다른 PC가 먼저 올리면 원격을 다시 읽어 병합합니다. Git 작성자는 해당 명령에서만 Kimho AI PC로 지정합니다. GitHub 쓰기 권한과 로그인은 별도입니다.
- EXE에 기준 소스가 포함됩니다. 소스가 바뀐 뒤 실행 중인 프로그램을 교체하려면 Windows 검증 후 새 EXE 실행을 따로 켜거나 새 배포본을 실행하세요.
- 4B가 360초 이내에 시작되지 않으면 검증된 0.6B 캐시가 있을 때 이번 세션만 전환합니다. 캐시가 없으면 4B로 문맥 크기를 줄여 한 번 더 시도합니다.

## PC 0.7.0 · 전송 복구와 대형 모델
- 기능개선에서 **전체 승인·병합**을 선택하면 최신 공유 브랜치에 저장된 변경을 대조합니다. 추적 중인 Python을 실행하지 않고 컴파일하고, 명시적인 내부 모듈 가져오기를 검사합니다. 동적 호출이나 실제 동작은 전송 후 GitHub 테스트에서 확인하세요.
- **로컬 AI로 함수 재작성 후 자동 재전송**은 선택 사항입니다. 켜면 충돌 또는 검사 실패 시 저장 패치와 최신 함수만 로컬 모델로 전달합니다. 원본 패치는 그대로 두고 재작성 결과의 함수 계약, 변경 범위, 이전 입력 사용 및 다른 PC에서 추가한 줄을 재검사합니다. 재검사 실패, 원본 변조, 여러 함수에 걸친 충돌은 전송을 보류합니다. GitHub 로그인이나 쓰기 권한 오류는 코드 수정으로 복구되지 않습니다.
- 상태 · 설정에서 RAM과 디스크 여유를 확인하고 AI 대화 메뉴에서 모델을 고르세요. 기본 0.6B와 기존 4B는 유지합니다. Qwen3 8B와 32B Q4_K_M 파일은 선택 후 별도로 받고 SHA-256을 확인합니다. 앱은 파일 크기 외에 각각 3 GiB와 5 GiB의 여유 RAM을 요구합니다. 성능과 실제 메모리 사용량은 기기에 따라 다릅니다.
- 모델 출처 [Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B-GGUF/blob/main/Qwen3-8B-Q4_K_M.gguf) · [Qwen3-32B](https://huggingface.co/Qwen/Qwen3-32B-GGUF/blob/main/Qwen3-32B-Q4_K_M.gguf).
