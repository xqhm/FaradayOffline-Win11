# Faraday 离线整合版 (Windows 11 x64)

Faraday 5.25.4 一键离线部署包:双击 `Faraday.exe` 即可运行,无需联网、无需安装任何依赖。

## 内置能力

- **Faraday 5.25.4** 漏洞管理平台(含中文补丁与资产 owner 同步等定制)
- **AI 报告生成**:内置 Ollama + qwen2.5-3b-local 本地大模型(约 2GB),docx_llm 插件离线生成 docx 报告
- **报告导入**:支持 docx / pdf / xlsx 漏洞台账上传,owner 列自动同步资产与漏洞负责人
- **全内置运行时**:Python 3.11 / PostgreSQL 15 / Redis 5 / Ollama,全部离线

## 下载与合并

Release 附件分为 3 个分卷(part00 / part01 / part02),全部下载到**同一目录**后,在 Windows 上执行:

```bat
copy /b FaradayOffline_Win11.zip.part00+FaradayOffline_Win11.zip.part01+FaradayOffline_Win11.zip.part02 FaradayOffline_Win11.zip
```

然后用系统自带解压或 `tar -xf FaradayOffline_Win11.zip` 解压到本地磁盘(如 `C:\FaradayOffline`)。
或直接下载并运行 `merge.cmd`(自动合并)。

## 使用

1. 双击 `Faraday.exe`(不要以管理员身份运行)
2. 首次启动自动初始化数据库并创建管理员,约 1-3 分钟
3. 浏览器自动打开 http://localhost:5985/
4. 默认账号:`faraday / faraday123`(登录后请立即修改)

## 端口(仅监听本机)

| 服务 | 端口 |
|---|---|
| Faraday UI | 5985 |
| PostgreSQL | 15432 |
| Redis | 16379 |
| Ollama | 11434 |

## 数据说明

- 本包为**纯净安装版**:不含任何业务数据,首次启动自动创建空库
- 所有运行期数据保存在 `data\` 目录内,备份该目录即可
- 关闭 Faraday.exe 的控制台窗口 = 停止全部服务(含 AI)
