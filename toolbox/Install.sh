#!/bin/bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
if [[ $(uname -s) != Linux || $(uname -m) != x86_64 || $HOME != /home/deck || $EUID == 0 ]]; then
    echo 'Please run on Steam Deck as deck.'; exit 1
fi
for item in python3 zenity sudo curl; do
    command -v "$item" >/dev/null || { echo "Missing $item"; exit 1; }
done
if ! /usr/bin/python3 -I -c 'import sys;sys.exit(sys.version_info[:2]!=(3,14))'; then
    zenity --error --text='此版界面需要系统 Python 3.14。'; exit 1
fi
umask 077
base="$HOME/.local/share/deck-toolbox"
desktop=$(xdg-user-dir DESKTOP || echo "$HOME/Desktop")
mkdir -p "$base" "$desktop" "$HOME/.local/share/applications"
sha256sum -c SHA256SUMS || { zenity --error --text='安装包不完整，请重新解压。'; exit 1; }
if ! /usr/bin/python3 -I -B "$PWD/fetch.py" 2>download.log | zenity --progress --pulsate --auto-close --no-cancel --text='正在准备并校验 Decky 和手柄组件…'; then
    zenity --error --text='无法准备组件，请检查网络或查看解压目录下的 download.log。'; exit 1
fi
for f in app.py askpass PluginLoader plugin_loader.service install_release.sh README.txt LICENSE LICENSE-loader; do
    install -m 600 "$f" "$base/$f"
done
chmod 700 "$base/askpass"
/usr/bin/python3 -I -B "$PWD/deploy.py" || { zenity --error --text='手柄界面安装失败，请检查系统环境。'; exit 1; }
for kind in menu repair; do
    name='Steam Deck 工具箱'
    [[ $kind != repair ]] || name='Decky 一键恢复'
    target="$desktop/DeckToolbox-$kind.desktop"
    cat > "$target" <<END
[Desktop Entry]
Type=Application
Name=$name
Exec=$base/$kind
Icon=applications-utilities
Terminal=false
Categories=Utility;
END
    chmod 700 "$target"
    install -m 600 "$target" "$HOME/.local/share/applications/DeckToolbox-$kind.desktop"
done
zenity --info --width=440 --text='安装完成。可右键桌面两个快捷方式，选择「添加到 Steam」。首次建议先备份插件。'
exec "$base/start" desktop menu
