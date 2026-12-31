# 发布、自动更新和启动

改 `tools/ship.py`、`tools/release.py`、`tools/runtime.py`、`tools/boot.py`、`tools/macapp.py`、`tools/macboot.py`、`TavernCompass.pyw`、`update.py`、`follow.py` 之前读。

## 一条命令做完

往外送东西的命令都一样：先查完所有该查的，再用不可拆的一步生效，最后看一眼送到的对不对。失败了什么都没变，原样再跑一次就行。加新的也照这样写。

| 命令 | 先查 | 生效的那一步 |
| --- | --- | --- |
| `tools/ship.py public "英文摘要"` | 都提交了；没有私密词；没有冲掉别人合并的改动；`tools/check.sh` 过了 | 一次推送，公开的 `main` 多一个提交 |
| `tools/ship.py release "英文摘要"` | 同上；六个包能装、签名对 | 同上，再把草稿发布转成正式的：包都传完了别人才看得见 |
| `tools/ship.py net 文件夹 仓库 版本` | 文件齐；没有私密词；这个版本号没用过 | Hugging Face（发布模型的网站）上的一次提交，再打标签 |
| `tools/remote/deploy.sh --restart` | 没有在打对局；包完整到了旁边的文件夹 | 改名换上，中途失败就改回去 |

`tools/ship.py --dry-run ...` 只查，不送。**私密词**（机器名、内网地址、代理、邮箱、家目录）从 `~/.ssh/config`、Git 设置和 `AGENTS.local.md` 现读，仓库里不存清单。

## 打包

- `tools/release.py` 用已提交的文件打包并签名（私钥不进仓库，公钥在 `update.RELEASE_KEYS`），出六个包：只有程序的更新包；出牌网络（`-net-<指纹>.zip`）；给新玩家的完整包，两样都有，再加 Windows Python `runtime/<编号>/` 和 `酒馆罗盘.exe`；社区站的程序（`-node.zip`）；Mac 的更新包和完整包（见下）。发布的 exe 旁边放 `NOTICE.txt`（MIT 许可要求）。
- **网络单独一个包**：它约 35 MB，程序约 3 MB。清单写着网络的指纹（`net.holds`），浮窗手里的不是这一个才去下，下不到就这一版也不换；和程序一起换、一起退回，因为网络和 `bgsim` 的输入由同一份代码定。发布时没有 `ai/advisor.safetensors`，已装的浮窗保留原来的。
- `酒馆罗盘.exe` 是运行环境里 Python 官方签名的 `pythonw.exe` 的副本，不要换成自己编译的：没签名会被 SmartScreen（Windows 的下载拦截）拦。
- 部署的副本（`tools/remote/deploy.sh`）写入当时的 `BUILD` 并清掉 `.update`，不动 `runtime/`：和玩家一样从发布页取运行环境。

## Mac 版

在 Linux 上一起打包（`tools/macapp.py`）：Rust 自带的链接器交叉编译 `bgsim`，`rcodesign`（开源的苹果签名工具）签名。要 `uv` 能找到 Python 3.14（用来编译 `.pyc`）。

- **`.app` 装好就不再变**，变了签名就坏：里面是 Python 和一份初始程序。真正跑的程序在 `~/Library/Application Support/TavernCompass/program`，由 `tools/macboot.py` 放过去；更新、试用、回退和 Windows 走同一套。下载了更新的 `.app`，里面的程序也当一次更新装。
- **清单里是单独的 `mac` 一项**，不往 Windows 的更新包里加东西（下一节第一条）。Python 不随更新换：要换时把清单的 `python` 提上去，Mac 用户要重新下载。
- **只有临时签名**（ad-hoc，不花钱的那种）：苹果的证书要年费。所以第一次要用户在系统设置里点“仍要打开”。没拖进“应用程序”就打开时，macOS 运行的是一份临时副本，登录启动会指向一个很快消失的路径，所以只提示、不启动。
- **浮窗要用 `open -n` 起**，不能由等待进程直接起：作为子进程，系统让它的定时器迟到（50 毫秒变成约 90），每个窗口第一次显示要卡半秒；从 ssh 起的还会连同 `bgsim` 一起放到慢核上，在那里量速度不准。
- **试一试**：`tools/macapp.py 输出目录` 用工作区打一个包，`tar` 过去打开。改界面先看 `taverncompass/mac.py` 开头和 `docs/overlay.md` 的“Mac”。

## 为已装的浮窗保留

项目不向前兼容，这里是唯一的例外，不要当兼容代码删：

- 更新包只能有旧版 `update.TOP` 认的顶层项。
- 清单的 `python` 留在 3.12：自己装 Python 的旧浮窗靠它升级，再自己取运行环境。
- 社区站在 `/release/` 下镜像发布（`update.MIRROR`），这个地址不再改。20261227.1138 及以前的浮窗和社区站只认得 `/api/v2/release/`，所以社区站两个地址都答。公共节点的 `python -m compassnode versions` 连续 14 天没有这些版本来查，就把旧地址删掉；到那时还没更新的，仍能从 GitHub 更新。
- 20261225.0858 及以前的浮窗把对局日志存成 `.log.gz`，`share.unshared_traces` 照样读，好用现在的方法重新提取轨迹。2027-01-23 以后这些日志都超过了上传的 28 天，把那里的 `*.log.?z` 改回 `*.log.xz`。
- 替换、换运行环境、回滚都由 `TavernCompass.pyw` 在导入本包之前做，所以它只用标准库，不导入本包。

## 社区站的自动更新

浮窗和社区站用同一次发布，版本总是对得上，所以改了 `node/` 也要发布。社区站怎么换、怎么退回见 `node/run.py`，给站长看的说明在 [node/README.md](../node/README.md)。

- `run.py` 在镜像里，自己不会更新：它只用标准库，只靠这几样东西认程序：`BUILD`、`compassnode.app:app`、`taverncompass.commons.store.FORMAT`、`/healthz`。这几样要一直在。
- **换数据库格式（`store.FORMAT`）的那次发布**，要带 `python -m compassnode convert 旧文件 新文件`，只管从上一个格式转过来（上次的写法在 Git 历史里：`git log -- node/compassnode/convert.py`）。没有它，所有社区站都会退回旧版。发布前拿公共社区站的数据库副本试转一次；所有站都换过去以后就删掉。
- 镜像的 `BUILD` 是构建时刻，所以从 `main` 构建的镜像比之前的发布新，不会被换回旧的。

## 随炉石开关

用户要求：双击和开机启动的都是等待进程（`TavernCompass.pyw` 的 `Waiter`），炉石出现时它拉起浮窗，炉石消失 20 秒后浮窗退出（`follow.py`）。所以 `watch.sh` 里浮窗进程跟着炉石起停是正常的。

开机启动项（`HKCU\...\Run` 的 `TavernCompass`，Mac 上是 `~/Library/LaunchAgents` 里的一个文件）是本程序在自己的两个目录和炉石日志设置之外唯一写的地方。
