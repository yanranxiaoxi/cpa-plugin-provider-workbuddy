# WorkBuddy native provider for CPA — 0.2.0-dev

Independent MIT derivative; see NOTICE and LICENSE. Authorized use only. Not a Tencent product. Unpublished service interfaces may change or reject third-party clients. Both login start endpoints returned sign-in URLs; no live account or paid completion was tested.

Copy only `provider-workbuddy.so` into the CPA plugin directory on Linux x86-64 with glibc. Enable `plugins.enabled` and `plugins.configs.provider-workbuddy.enabled`, restart CPA, then select WorkBuddy (China) or WorkBuddy AI (international) in CPAMC OAuth login. Do not run competing providers. Back up the auth directory first. This is not compatible with the prototype API key. No Node, CLI or separate service required.

Model discovery is dynamic. Quota and renewals depend on account permissions. Test with a short message after checking credits. The plugin identifies itself, preserves message text and adds no telemetry. See README.zh-Hans.md for configuration.

Build and test (Go 1.27.1+, CGO, C compiler):

```sh
go vet ./...
go test -race -count=1 ./...
CGO_ENABLED=1 go build -trimpath -ldflags '-s -w' -buildmode=c-shared -o provider-workbuddy.so .
CPA_BIN=/absolute/path/to/cli-proxy-api python3 smoke.py
```

The Python integration test uses a temporary compile-time overlay, a local HTTP fixture and a real CPA host. It requires the first event to arrive before the upstream may produce the second. Python is not used at runtime.
