# Kimho AI paired-device firewall (fail closed)

## What is enforced by the gateway

- No external listening by default: exact IPv4 loopback bind and peer.
- LAN mode requires an explicit private IPv4 PC interface and one different
  RFC1918 S24 IPv4, plus a TLS server context (TLS 1.2 minimum). Wildcards,
  public addresses, CIDRs, names and IPv6 are rejected. The TCP source is
  checked before the TLS handshake; forwarding headers are not trusted.
- At most eight simultaneous accepted connections by default; connection
  burst 24, refill four connections per second. One fixed bucket; rejected
  source addresses do not create unbounded per-address records. TLS timeout
  five seconds; request socket inactivity and total header/body deadline ten seconds.
- Exact route/method allowlist, bounded request body, duplicate sensitive
  header and ambiguous framing rejection, duplicate JSON keys/non-finite JSON rejection, maximum 32 JSON nesting levels, bounded local video/model response reads.
- TLS private key files are atomically replaced with restrictive POSIX permissions;
  existing key permissions are restricted on POSIX when read. Windows ACLs
  still require a private per-user directory; symlink certificates/keys are rejected. Existing signed P-256 device
  authentication, timestamp, replay nonce and body integrity remain mandatory.
  The existing Android client checks the pinned PC certificate and hostname.
- PC UI shows aggregate recorded rejection counts only; it does not log
  peer IPs, prompts, signatures, or private keys. Counts are session-local.
  Stopping pairing closes the listener; already accepted/running work may finish.

This is defense in depth, not an assertion that intrusion is impossible.
A private IP is not an authentication credential. The filter closes
unauthorized connections after the kernel accepts TCP but before TLS processing.
Network floods can still consume host/network resources. The total request
read deadline does not bound the separate model/render processing stage. The one peer may be temporarily rate
limited or disconnected. A compromised paired device, local malware, OS,
dependency, or stolen signing key is outside the firewall's guarantees.

## Configure the PC and S24

1. Put both devices on trusted private Wi-Fi. Find the PC's Wi-Fi IPv4 and
   the S24's Wi-Fi IPv4 in their network settings. Reserve those addresses
   on the router if available. Never forward the bridge port on the router.
2. In the updated PC app, S24 연결, enter the PC LAN IPv4, the exact phone
   Wi-Fi IPv4 and the S24 public key. Start pairing and use the displayed
   HTTPS URL and certificate pin in the existing Android client.
3. For CLI use the existing bridge parameters and add `--allow-peer PHONE_IP`
   next to `--bind PC_IP`. No LAN peer is enabled without that flag. Do not
   substitute a network range or 0.0.0.0. Local-only mode can omit both.
4. If the phone IPv4 changes, stop pairing, enter the new exact address and
   update the Windows Firewall allowed address. To revoke the device, stop
   pairing and remove/replace its public key.

## Windows Defender Firewall (separate OS layer, administrator setup)

The app does not change the OS firewall or router configuration automatically.
On the actual PC, confirm Windows Defender Firewall is enabled and unsolicited
inbound traffic defaults to block on all profiles. Do not weaken other policy.
Using Windows Defender Firewall with Advanced Security, create or update an
inbound **Custom** rule scoped to the actual trusted Kimho_AI_PC.exe, TCP local
port 8443, local PC IPv4 and remote address equal to the one S24 IPv4; allow
only on the Private profile. Leave Public and Domain unallowed. Check for any
pre-existing broader Kimho/program/port allow rule; narrow only the identified
Kimho rule after verifying its purpose. Do not disable global firewall rules
or unrelated apps. Explicit block/rule policy can override an allow, so if
pairing fails, review the specific rule instead of opening public access.
The app filter is still enforced if a host rule happens to be broader.
For a Python development run, avoid a broad global Python inbound rule;
keep testing loopback unless intentionally configuring the local environment.

References: Microsoft rule behavior and parameter documentation:
https://learn.microsoft.com/windows/security/operating-system-security/network-security/windows-firewall/rules
https://learn.microsoft.com/powershell/module/netsecurity/new-netfirewallrule
NIST defense-in-depth/zero-trust principles:
https://www.nist.gov/publications/zero-trust-architecture

## Verification and limitations

Run both suites from repository root:
```sh
python -m unittest discover -s kimho_android/tests -v
python -m unittest discover -s kimho_pc/tests -v
```
The tests include real local TCP and TLS connections from distinct loopback
source addresses (where supported), registered signing, hostile framing,
replay, rate/capacity limits and successful pairing/chat. They do not scan
external hosts. Physical S24/Windows LAN and administrator firewall rules
must be validated on those devices after updating; local test success is
not evidence that those OS rules or the previously installed app are changed.
GitHub access control and repository visibility are separate from this gateway.

### 2026-12-31 implementation verification

Local Linux workspace: 20 Android bridge/network/firewall Python tests and
6 PC companion Python tests passed (26 total; no skips on this workspace).
Both Python source trees compiled successfully. Real TLS test observed a
different loopback TCP source rejected before TLS; signed peer succeeded;
forged/replayed requests rejected. The Windows workflow now runs the
gateway suite before packaging. Windows firewall rules, physical S24 Wi-Fi,
and a deployed APK/EXE were not changed or verified in this workspace.
