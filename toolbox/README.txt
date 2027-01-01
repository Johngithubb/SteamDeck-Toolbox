Steam Deck 工具箱 2.0 | 系统 Python 3.14， SteamOS x86_64，默认 deck 账户
安装前先退出游戏。首次安装需连接 GitHub 和 PyPI，也可提前在其他电脑上运行 python3 fetch.py 后将整个目录复制到掌机。解压到掌机本地，在 Dolphin 右键 Install.sh → 属性 → 权限 → 允许作为程序执行，然后双击执行。也可以在解压目录打开 Konsole，输入 bash Install.sh。
右键桌面「Steam Deck 工具箱」「Decky 一键恢复」添加到 Steam。不要启用 Proton。Steam 中使用游戏手柄布局。方向键或左摇杆移动，A 确定，B 返回或退出，X 刷新。可触屏操作，授权时使用内置键盘。桌面直接打开快捷方式可使用完整文件选择和 NAS 导出。管理密码用 passwd 设置，工具不存密码。
建议首次备份。备份目录 ~/DeckyBackups，包含现有 ~/homebrew/plugins、settings、data。请先结束游戏，避免同时更新或改设置。遇到软链接、不可读文件会中止。ZIP 未加密，可能含登录信息，请保存在私人位置。可另存至已挂载的 NAS。若使用 Dolphin 的 smb:// 连接，打开备份目录并复制到自己的共享文件夹，恢复前复制回来。只导入可信的本工具备份。恢复会替换压缩包内对应的整组目录，旧目录保存在 ~/homebrew/before-时间。恢复到 deck 用户权限，保留可执行标记，不还原 ACL 或原所有者。
一键恢复会检查 Steam 界面里的 Decky 菜单注册情况。如果旧版无法注册，可确认升级到已校验的 v4.0.0。离线安装保留旧文件在 /var/lib/deck-toolbox/，不会清除插件和设置。若原版本更新，手动安装离线版会降级。检测通过后仍应在游戏模式按 … 确认插头。
可选桌面登录检查只在进入 KDE 桌面 20 秒后运行，异常时询问。不会安装免密规则。日志 ~/.local/share/deck-toolbox/last.log 会追加记录。
移除工具箱时先关闭桌面登录检查，再删除 Steam 快捷方式、桌面及 ~/.local/share/applications/ 中的 DeckToolbox-*.desktop 和 ~/.local/share/deck-toolbox。备份和 Decky 独立保留。
基于 https://github.com/SteamDeckHomebrew/decky-installer/tree/3eeb7595ebd5e04a89361ec221cd206c741bc8c5 的衍生项目。新增中文工具、备份和离线安装，保留官方 CLI。GPL-2.0，见 LICENSE 和 LICENSE-loader。
Decky 官方二进制及服务来源 https://github.com/SteamDeckHomebrew/decky-loader/releases/tag/v4.0.0
对应源代码 https://github.com/SteamDeckHomebrew/decky-loader/tree/v4.0.0

手柄界面使用 pygame-ce 2.5.9，安装时获取 Linux x86_64 CPython 3.14 wheel，授权文本见 runtime.whl 内 licenses 目录。https://github.com/pygame-community/pygame-ce/releases/tag/2.5.9
