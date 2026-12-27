# Local 0.2 Verification checkpoint

- 11 JDK checks for file size/SHA-256, HTTPS host allowlist, and resume range.
- Four Java files parsed with Java 17 source syntax.
- Android XML parsed.
- Model metadata checked against the model repository public file hash/size.
- LiteRT-LM native Android integration is built by the GitHub Actions workflow;
  the model is obtained only on user request, directly on the device.
- Actual inference and downloaded model initialization on a physical Galaxy S24
  require the owner's device. No claim of device performance or ChatGPT parity.
