# 腾讯 WorkBuddy · CPA 原生插件

仅适用于已获授权的账户与服务。本插件非腾讯官方产品。插件明确标识为第三方，不冒充客户端，不重写用户身份文字，不附加遥测。未公开的接口可能变更或拒绝访问，若上游拒绝，请停止使用并向服务商确认授权。

## 升级注意：区域 ID 已变更

中国版 `workbuddy-cn`，国际版 `workbuddy-global`。插件 ID 仍为 `provider-workbuddy`。升级前备份旧凭据，停用旧账号并移出认证目录；重启后按区域重新授权。旧版 `workbuddy`、`workbuddy-ai` 不再作为 CPA Provider ID 注册。若配置过 `site`、模型别名、排除规则或路由，请同步调整旧 ID；默认区域为中国版。个人与不同企业身份分别保存。不要把旧凭据复制到另一区域。

## 安装与验证

1. 从 [Releases](https://gitlab.soraharu.com/XiaoXi/cpa-plugin-provider-workbuddy/-/releases) 下载 Linux（glibc）、macOS 12+ 或 Windows 的 amd64 / arm64 安装包，建议使用 CPA v8.1.29。停用旧的 SDK 版和其他占用同名 provider 的插件，备份认证目录。只把 ZIP 中的动态库（`.so`、`.dylib` 或 `.dll`） 放入 CPA 的插件目录；无需 Node、CLI、桌面应用或辅助进程。合并配置并重启：

```yaml
plugins:
  enabled: true
  configs:
    provider-workbuddy:
      enabled: true
      max_concurrency: 3
      exclude_models: []
```

2. 在 CPAMC 的 OAuth 登录选择 WorkBuddy (CN)或 WorkBuddy (Global)，检查授权页域名和账号，五分钟内在浏览器完成授权。请勿分享链接或认证文件。旧版 API Key 不能替代浏览器登录。登录状态和凭据由 CPA 认证目录保存，请限制访问。每个站点和企业身份独立管理。
3. 查看模型列表，再从额度管理刷新。目录按账号缓存十分钟，无静态名单。账单返回时显示套餐、额外积分与重置时间，企业按企业用量显示。不要把单次扣费当余额。在[官方用量页](https://www.workbuddy.cn/docs/workbuddy/Usage)核对，再用一条简短对话验证；真实请求可能消耗积分。
4. 可用 CPA 的 Chat Completions、Responses、Messages；由宿主做协议转换。模型实际权限、思考档位、图片及工具支持以服务端为准。未支持仅可通过其他上游协议访问的模型。

升级后请重启 CPA。两站均支持自动和批量续期；CPA 保存时可能将 `refresh` 同步到 `refresh_token`，请保护整个认证文件。已过期或被撤销的刷新令牌需要重新登录。

## 测试边界

两个站点均已返回登录地址，尚未完成有效账号登录、续期、积分或推理验证。模拟上游验证不能保证真实服务接受第三方请求。源码构建：Go 1.27.1+、CGO、C 编译器；测试方式见英文说明。回退时停用本插件、移走动态库并恢复备份。

## 参考项目与致谢

本插件基于 Nolan Teh 的 [omc-community/omc-workbuddy-oauth v0.1.15](https://github.com/omc-community/omc-workbuddy-oauth/tree/v0.1.15) 改编，遵循 MIT 许可证。详见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。
