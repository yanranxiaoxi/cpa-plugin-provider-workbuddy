# WorkBuddy native provider for CPA

Authorized use only. Not a Tencent product. Unpublished service interfaces may change or reject third-party clients. Both login start endpoints returned sign-in URLs; no live account or paid completion was tested.

Download the matching [release](https://gitlab.soraharu.com/XiaoXi/cpa-plugin-provider-workbuddy/-/releases) for Linux (glibc), macOS 12+ or Windows, amd64 or arm64. Copy only the library (`.so`, `.dylib` or `.dll`) into the CPA plugin directory. Enable `plugins.enabled` and `plugins.configs.provider-workbuddy.enabled`, restart CPA, then select WorkBuddy (China) or WorkBuddy (international) in CPAMC OAuth login. Do not run competing providers. Back up the auth directory first. This is not compatible with the prototype API key. No Node, CLI or separate service required.

**Breaking change:** use `workbuddy-cn` or `workbuddy-global` for the provider and optional `site` setting. The plugin ID remains `provider-workbuddy`. Back up and move old credentials outside the auth directory, update routing and aliases, restart CPA and sign in again by region. Personal and enterprise identities have separate filenames.

Model discovery is dynamic. Quota and renewals depend on account permissions. Test with a short message after checking credits. The plugin identifies itself, preserves message text and adds no telemetry. See README.zh-Hans.md for configuration.

Restart CPA after upgrading. Both sites support automatic and bulk renewal. CPA may persist the current `refresh` grant as `refresh_token` as well. Keep the entire file private. Sign in again if the grant expires or is revoked.

Build and test (Go 1.27.1+, CGO, C compiler):

```sh
go vet ./...
go test -race -count=1 ./...
CGO_ENABLED=1 go build -trimpath -ldflags '-s -w' -buildmode=c-shared -o provider-workbuddy.so .
CPA_BIN=/absolute/path/to/cli-proxy-api python3 smoke.py
```

The Python integration test uses a temporary compile-time overlay, a local HTTP fixture and a real CPA host. It requires the first event to arrive before the upstream may produce the second. Python is not used at runtime.

## Acknowledgements

Based on [omc-community/omc-workbuddy-oauth v0.1.15](https://github.com/omc-community/omc-workbuddy-oauth/tree/v0.1.15) by Nolan Teh, used under the MIT license. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
