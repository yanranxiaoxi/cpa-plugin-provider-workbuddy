[English](./README.md) | [简体中文](./README.zh-Hans.md)

# WorkBuddy Provider

[GitHub Releases](https://github.com/yanranxiaoxi/cpa-plugin-provider-workbuddy/releases) · [GitLab Releases](https://gitlab.soraharu.com/XiaoXi/cpa-plugin-provider-workbuddy/-/releases)

通过浏览器授权，将 WorkBuddy 个人或企业账号接入 [CLIProxyAPI](https://github.com/router-for-me/CLIProxyAPI)（CPA）。同一个原生插件支持中国版和国际版，无需桌面客户端、CLI 或 Node.js 服务。

本插件非腾讯官方产品，仅供已获授权的账号和服务使用。插件明确标识为第三方，不重写用户消息，不附加遥测。未公开的服务接口可能变更或拒绝第三方访问。

## 从 1.x 升级

**2.0 起认证文件类型已变更**，插件 ID 仍为 `provider-workbuddy`。请先备份认证目录，停用旧账号并将旧文件移到认证目录外。若 `site`、模型别名、排除规则或路由使用了旧 ID，请按下表调整。重启 CPA 后按区域重新登录，不要直接重命名旧文件或跨区域复制凭据。

| 账号区域 | CPAMC 登录入口 | 2.x Provider ID | 旧登录 ID |
|---|---|---|---|
| 中国版 | WorkBuddy (CN) | `workbuddy-cn` | `workbuddy` |
| 国际版 | WorkBuddy (Global) | `workbuddy-global` | `workbuddy-ai` |

## 快速开始

### 1. 安装

请使用支持原生插件的 CPA v8 和管理面板 CPAMC。先备份配置和认证目录。将以下配置合并到现有 `plugins` 节点，重启 CPA，再到插件商店安装并启用 `provider-workbuddy`。

```yaml
plugins:
  enabled: true
  store-sources:
    - https://cpa.registry.soraharu.com/registry.json
```

同一插件**只选一个来源**。如需切换通道，替换上面的地址即可。

| 通道 | 插件源 | 支持平台 |
|---|---|---|
| 正式版（GitLab） | `https://cpa.registry.soraharu.com/registry.json` | Linux、macOS 12+、Windows，各支持 amd64 和 arm64 |
| GitHub Releases | `https://cpa.registry.soraharu.com/github/registry.json` | 与正式版相同的六个平台 |
| Nightly（GitLab） | `https://cpa.registry.soraharu.com/nightly/registry.json` | 仅 Linux amd64 |

**手动安装**：按 **CPA 服务器**的系统和架构下载 ZIP，用 GitHub 的 `checksums.txt` 或 GitLab 的 `SHA256SUMS` 核对 SHA-256。只将动态库解压到插件目录，例如 `plugins/linux/amd64/provider-workbuddy.so`，保留原文件名。macOS 使用 `.dylib`，Windows 使用 `.dll`；Linux 需要 glibc 2.17 或更高版本，不支持 musl。合并以下配置并重启 CPA。

```yaml
plugins:
  enabled: true
  configs:
    provider-workbuddy:
      enabled: true
      max_concurrency: 3
      exclude_models: []
```

- `max_concurrency`：每个凭据的并发请求上限，默认 3，范围 1–100。
- `exclude_models`：所有账号都不展示的模型 ID 列表。
- `site`：可选，默认 `workbuddy-cn`。仅在登录请求未指定区域时生效，手动选择的 OAuth 入口优先。

### 2. 登录账号

停用旧 SDK 插件和其他注册相同 Provider ID 的插件。在 CPAMC 的 **OAuth 登录**中按上表选择账号所属区域。在浏览器中核对授权站点和账号，五分钟内完成确认，期间保持 CPAMC 打开。旧原型的 API Key 不能替代浏览器登录。

### 3. 验证接入

在**认证文件**中核对区域和身份。个人身份与不同企业身份分别保存。刷新**额度管理**，再从该账号的模型列表选一个模型，发送一条简短消息。真实请求可能消耗积分。

## 模型与积分

- 支持流式和非流式 Chat Completions，Responses 和 Messages 由 CPA 转换。图片输入、思考档位和工具能力取决于模型和区域；不提供仅能通过其他上游协议访问的模型。
- 模型目录按账号缓存十分钟，没有静态兜底列表。目录列出的模型不一定在套餐内。服务端明确拒绝套餐外模型后，该模型可能在对应账号下隐藏十二小时。
- 额度查询只读。账单提供时显示套餐积分、额外积分与重置时间，企业账号按企业用量显示。单次扣费不是余额。可查阅 [WorkBuddy 官方用量说明](https://www.workbuddy.cn/docs/workbuddy/Usage)。

## 排错与安全

| 现象 | 处理方法 |
|---|---|
| 链接过期或 CPA 已重启 | 重新发起授权，不要分享登录链接。 |
| 缺少模型 | 检查区域、套餐权限、排除列表及近期是否被拒绝。 |
| 额度未显示 | 检查当前身份的账单权限；没有数据不代表积分为零。 |
| 服务拒绝访问 | 停止重试，向服务商确认账号授权。 |

两区均支持自动和批量续期。刷新凭据过期或被撤销后须重新登录。CPA 可能把 `refresh` 同步到 `refresh_token`，请限制管理面板、认证目录及备份的访问权限。回退时停用插件，恢复匹配的旧动态库、配置和认证备份。

## 开发与验证范围

需要 Go 1.27.1+、CGO 和 C 编译器。以下为 Linux 示例，只有集成测试需要 Python 3。测试启动临时 CPA 进程和模拟上游，验证续期、落盘及流式传输，包括在第二段发送前收到第一段。

```sh
go vet ./...
go test -race -ldflags=-linkmode=external -count=3 ./...
mkdir -p dist
CGO_ENABLED=1 go build -trimpath -buildmode=c-shared -ldflags '-s -w -X main.pluginVersion=0.0.0-dev' -o dist/provider-workbuddy.so .
export CPA_BIN=/absolute/path/to/cli-proxy-api
python3 smoke.py
TEST_REGION=global python3 smoke.py
```

两个真实站点的授权入口均已返回登录地址，尚未使用真实账号验证登录、续期、积分或推理。模拟测试不代表腾讯服务会接受实际账号请求。

## 许可证

[MIT](LICENSE)。再分发时请保留 [NOTICE](NOTICE)。

## 参考项目与致谢

本插件基于 Nolan Teh 的 [omc-community/omc-workbuddy-oauth v0.1.15](https://github.com/omc-community/omc-workbuddy-oauth/tree/v0.1.15) 改编，遵循 MIT 许可证。详见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。
