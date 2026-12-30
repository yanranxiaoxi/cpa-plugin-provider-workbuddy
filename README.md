[English](./README.md) | [简体中文](./README.zh-Hans.md)

# WorkBuddy Provider

[GitHub Releases](https://github.com/yanranxiaoxi/cpa-plugin-provider-workbuddy/releases) · [GitLab Releases](https://gitlab.soraharu.com/XiaoXi/cpa-plugin-provider-workbuddy/-/releases)

Connect personal and enterprise WorkBuddy accounts to [CLIProxyAPI](https://github.com/router-for-me/CLIProxyAPI) (CPA) using browser sign-in. One native plugin supports both regions; no desktop client, CLI or Node.js service is needed.

This is an independent plugin, not a Tencent product. Use it only with permission. The service may change its private APIs or deny third-party access. The plugin identifies itself as a third party, preserves user messages and adds no telemetry.

## Upgrading from 1.x

**Version 2 changes the credential types.** The plugin ID stays `provider-workbuddy`. Back up your auth directory, disable the old accounts and move their files outside that directory. Update `site`, aliases, model exclusions and routing rules that use the previous provider IDs. Restart CPA and sign in again using the correct region. Do not rename an old file or copy credentials between regions.

| Account | CPAMC OAuth entry | Provider ID in 2.x | Previous login ID |
|---|---|---|---|
| China | WorkBuddy (CN) | `workbuddy-cn` | `workbuddy` |
| International | WorkBuddy (Global) | `workbuddy-global` | `workbuddy-ai` |

## Quick start

### 1. Install

Use a plugin-enabled build of CPA v8 and its management panel (CPAMC). Back up your config and auth directory first.
Merge the following into your existing `plugins` section, restart CPA, then install and enable `provider-workbuddy` in the plugin store.

```yaml
plugins:
  enabled: true
  store-sources:
    - https://cpa.registry.soraharu.com/registry.json
```

Choose **one** source for this plugin. To use another channel, replace the URL above.

| Channel | Source | Platforms |
|---|---|---|
| Stable (GitLab) | `https://cpa.registry.soraharu.com/registry.json` | Linux, macOS 12+, Windows; amd64 and arm64 |
| GitHub Releases | `https://cpa.registry.soraharu.com/github/registry.json` | Same six platforms as Stable |
| Nightly (GitLab) | `https://cpa.registry.soraharu.com/nightly/registry.json` | Linux amd64 only |

**Manual installation:** Choose the ZIP matching the OS and architecture of the **CPA server**. Compare its SHA-256 with
`checksums.txt` (GitHub) or `SHA256SUMS` (GitLab). Extract just the library into CPA's plugin directory, for example
`plugins/linux/amd64/provider-workbuddy.so`. Keep the filename (`.dylib` on macOS, `.dll` on Windows).
Linux requires glibc 2.17 or newer; musl builds are not supported. Merge the settings below and restart CPA.

```yaml
plugins:
  enabled: true
  configs:
    provider-workbuddy:
      enabled: true
      max_concurrency: 3
      exclude_models: []
```

- `max_concurrency` limits simultaneous requests **per credential** (default 3, range 1–100).
- `exclude_models` is a list of model IDs to hide for all accounts.
- `site` is optional. It defaults to `workbuddy-cn` and applies only when a login request does not name a region. Choosing an OAuth entry takes precedence.

### 2. Sign in

Disable any older SDK plugin or other plugin that registers the same provider IDs. In CPAMC open **OAuth Login** and choose the entry for your account from the table above. Verify the sign-in site and account in the browser. Complete authorization within five minutes and keep CPAMC open. A prototype API key cannot replace browser sign-in.

### 3. Verify the account

Check **Auth Files** for the expected region and identity. Personal and enterprise identities are saved separately. Refresh **Quota Management**, then send a short message to a model listed for that account. Live requests may consume credits.

## Models and quota

- CPA translates Responses and Messages to Chat Completions. Streaming and non-streaming requests are supported. Image input, reasoning levels and tools depend on the model and region. Models requiring other upstream protocols are unavailable.
- The model list is cached per account for ten minutes. There is no fixed fallback list. A model in the product catalog may still be outside your plan. An explicit plan denial can hide that model for this account for twelve hours.
- Quota is read-only. The panel shows plan credits, extra credits and reset times when available; team accounts use enterprise usage. A per-request charge is not your balance. See the [WorkBuddy usage guide](https://www.workbuddy.cn/docs/workbuddy/Usage).

## Troubleshooting and security

| Symptom | Action |
|---|---|
| Login expired or CPA restarted | Start a new browser login. Never share the sign-in link. |
| Missing models | Check the selected region, plan, exclusion list and recent model denials. |
| No quota data | Check billing permissions for the selected identity. Missing data does not mean zero credits. |
| Access denied | Stop retrying and confirm authorization with the service provider. |

Both regions support automatic and bulk renewal. If the refresh grant expires or is revoked, sign in again. CPA may mirror `refresh` as `refresh_token`. Restrict access to the management panel, auth directory and backups. To roll back, stop the plugin and restore the matching library, configuration and credential backup.

## Development and test scope

Use Go 1.27.1+, CGO and a C compiler. On Linux, Python 3 is needed only for the integration tests. The tests launch a disposable CPA host with a mock upstream and check refresh, persistence and streaming, including delivery of the first event before the second is sent.

```sh
go vet ./...
go test -race -ldflags=-linkmode=external -count=3 ./...
mkdir -p dist
CGO_ENABLED=1 go build -trimpath -buildmode=c-shared -ldflags '-s -w -X main.pluginVersion=0.0.0-dev' -o dist/provider-workbuddy.so .
export CPA_BIN=/absolute/path/to/cli-proxy-api
python3 smoke.py
TEST_REGION=global python3 smoke.py
```

Both live sign-in endpoints returned URLs. Account login, renewals, billing and inference were not verified with real credentials. Mock results do not establish that Tencent will allow an account to connect.

## License

[MIT](LICENSE). Keep [NOTICE](NOTICE) when redistributing the plugin.

## Acknowledgements

Based on [omc-community/omc-workbuddy-oauth v0.1.15](https://github.com/omc-community/omc-workbuddy-oauth/tree/v0.1.15) by Nolan Teh, used under the MIT license. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
