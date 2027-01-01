# Steam Deck 工具箱

在游戏模式下用手柄检查 Decky 菜单、恢复加载器、备份和还原插件。也可在 KDE 桌面操作。社区项目，独立于 Valve 和 Decky 官方团队。

**[下载安装包](https://github.com/Johngithubb/SteamDeck-Toolbox/releases/latest/download/DeckToolbox-2.0.0.zip)** · [版本说明与 SHA-256](https://github.com/Johngithubb/SteamDeck-Toolbox/releases) · [反馈问题](https://github.com/Johngithubb/SteamDeck-Toolbox/issues)

![游戏模式下的中文主界面](docs/game-mode.png)

## 安装

适用于 SteamOS x86_64、默认用户 `deck`、系统 Python **3.14**。需要 Zenity、curl 和 sudo。其他 Python 版本暂不支持。请先保存游戏进度并退出游戏。

1. 切到桌面模式，下载并解压 `DeckToolbox-2.0.0.zip` 到掌机本地目录。
2. 在 Dolphin 中右键 `Install.sh`，打开「属性 → 权限」，允许作为程序执行，然后双击运行。也可在解压目录执行 `bash Install.sh`。请使用普通用户。
3. 首次安装会从 GitHub 和 PyPI 下载两个固定版本的组件，并校验 SHA-256。若掌机无法联网，可先在有 Python 3 和 curl 的电脑上运行 `python3 fetch.py`，再将整个解压目录复制到掌机。
4. 在桌面右键「Steam Deck 工具箱」及「Decky 一键恢复」，分别选择「添加到 Steam」。回到游戏模式，从非 Steam 游戏启动。使用游戏手柄布局，关闭强制 Proton 兼容。
5. 首次使用建议先选择「备份插件」。修复服务或安装加载器需要掌机管理密码，可通过内置键盘输入。尚未设置密码时可在 Konsole 中运行 `passwd`。

## 操作

| 按键 | 功能 |
| --- | --- |
| 十字键 / 左摇杆 | 移动选择 |
| A / 触屏 | 确认或点选 |
| B | 取消、返回，主页退出 |
| X | 主页刷新，输入密码时删除字符 |

- **菜单消失**时打开「一键恢复」。工具会检查服务与 Steam 菜单注册情况。根据提示确认修复，必要时重启 Steam，再按「…」查看插头图标。菜单注册成功仍需确认实际显示。
- **还原备份**会替换备份中包含的插件、设置或数据目录。原目录保留在 `~/homebrew/before-*`。只还原自己信任的 ZIP，插件可能以管理员权限运行。备份保存在 `~/DeckyBackups`，未加密，可能含登录信息。请勿公开上传。
- **更新与安装**支持联网安装官方稳定版，或使用首次安装时缓存的 v4.0.0 离线安装。若当前版本较新，选择离线安装会降级。系统或 Steam 更新引起的不兼容可能需要等待上游修复。
- **桌面版**支持另存备份到已挂载的 NAS 或移动硬盘。可选的登录检查只在进入 KDE 桌面后运行。卸载步骤见 [使用说明](toolbox/README.txt)。

## 构建和测试

运行 `python3 build.py` 生成安装 ZIP 和校验清单，输出位于 `dist/`。安装包不含第三方二进制文件。依赖地址及固定摘要见 [fetch.py](toolbox/fetch.py)。

在已安装工具箱的掌机上可运行以下离屏测试，使用临时目录测试备份。

```bash
python3 -I -B tests/controller.py "$HOME/.local/share/deck-toolbox"
```

已在 Steam Deck 上通过离屏渲染和模拟手柄操作测试。尚未完成所有实体按键与系统版本组合的验证。反馈时请注明 SteamOS、Steam 客户端和 Decky 版本，并遮盖日志中的私人信息。

## 来源和许可

本项目以 GPL-2.0 发布，见 [LICENSE](LICENSE)。基于 [Decky Installer](https://github.com/SteamDeckHomebrew/decky-installer/tree/3eeb7595ebd5e04a89361ec221cd206c741bc8c5) 的安装脚本开发，新增中文界面、手柄操作、服务检查及备份还原。保留上游 CLI 和许可证。

- [Decky Loader v4.0.0](https://github.com/SteamDeckHomebrew/decky-loader/tree/v4.0.0) 提供加载器和服务模板，见 [上游许可](toolbox/LICENSE-loader)。
- [pygame-ce 2.5.9](https://github.com/pygame-community/pygame-ce/releases/tag/2.5.9) 提供游戏模式界面运行库，许可及第三方声明随上游 wheel 提供。
