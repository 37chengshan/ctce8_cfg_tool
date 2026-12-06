# ctce8_cfg_tool

A tool for packing/unpacking ZTE Optical Modem configuration file

打包/解包中兴电信光猫 CTCE8 格式 cfg 配置文件工具


### 用法:

```PowerShell
.\ctce8_cfg_tool.exe unpack "E:\e8_Config_Backup\ctce8_ZXHN_F450.cfg" ctce8_ZXHN_F450.xml
.\ctce8_cfg_tool.exe pack ctce8_ZXHN_F450.xml ctce8_ZXHN_F450.cfg "ZXHN F450"
```

pack 打包命令的第三个参数是光猫设备名，一般为配置文件名中的字段。如我得到的配置文件名为 ctce8_ZXHN_F450.cfg，那么这个字符串就是 "ZXHN F450"，注意中间是空格。

准确描述见源码 [main.rs#L354](https://github.com/AlfnXd/ctce8_cfg_tool/blob/master/src/main.rs#L354)，Seek 跳过的部分就是这个字符串，可用 16 进制编辑器查看。

### 注意：

- 操作有风险，请做好备份工作之后再继续。
- 只在电信光猫 ZXHN F450 v2.0 上测试过。使用工具解包再打包回 cfg 文件，与光猫生成的 cfg 文件相同，修改后的重新打包的 cfg 文件也可以被光猫正确读取。
- 建议使用此工具解包而不是选择 [offzip](http://aluigi.altervista.org/mytoolz/offzip.zip) 等工具，因为解包代码中有仔细的校验逻辑，不兼容的 cfg 文件会有提示。

### 感谢

- [https://github.com/wx1183618058/ZET-Optical-Network-Terminal-Decoder](https://github.com/wx1183618058/ZET-Optical-Network-Terminal-Decoder)


### F450 LuCI 普通账号登录检测（实验性）

针对 ZXHN F450 V2.0.3P1T5 浏览器观察到的登录协议，新增独立 Python 3 工具，不影响 Rust 的 CFG 打包/解包功能。

仅在自己的局域网设备上使用已有普通账号。请先核对系统路由指向家庭网关；HTTP 登录不加密。密码交互输入，不保存或输出密码及会话 Cookie，不跟随重定向，不修改设备配置。

```bash
python3 tools/luci_check.py --host 192.168.1.1 --username useradmin
python3 -m unittest discover -s tools -v
```

退出码 0 表示观察到预期的 302、同源相对跳转及非空 sysauth Cookie，尚不等于已验证后台权限；1 表示响应不符合预期；2 表示连接或参数错误。测试使用模拟 HTTP 响应。2026-12-06（北京时间），用户在 ZXHN F450 V2.0.3P1T5 真机上运行提交 c5a14ee 的检测脚本，报告 `Expected login response received.`；已验证登录响应，尚未验证登录后授权页面读取、配置导出或桥接操作。工具不导出 CFG；仍需通过设备或运营商提供的授权备份功能取得本地配置文件。


### 普通用户会话验证

```bash
python3 tools/luci_check.py --verify-session
```

仅请求已知的同一光猫普通用户首页，不访问隐藏页面、不保存会话令牌。成功判断基于 HTTP 200、已观察到的标题以及未发现登录密码字段，属于页面级检查，不代表其他管理权限。用户已通过独立临时脚本验证同一设备登录后首页返回 200（2026-12-06）；2026-12-06 用户报告提交 07ad49f 的五项单元测试及 --verify-session 真机检查均通过。新增模拟测试覆盖首页正常响应、登录表单和跳转。


### 普通用户首页审计与本地备份格式检查

```bash
python3 -m unittest discover -s tools -v
python3 tools/luci_check.py --audit
python3 tools/cfg_check.py /path/to/authorized-backup.cfg
```

--audit 只检测已授权首页 HTML 中已知菜单文字，不访问菜单链接、隐藏接口或备份接口，不保存原始 HTML、Cookie 或密码。结果是静态文本线索，可能漏掉动态渲染的菜单，也不能证明某项权限。cfg_check.py 仅检查已取得的本地备份文件是否匹配 Rust 源码定义的 CTCE8 第一段文件头，不解包、不输出配置内容、不证明完整性。取得备份仍需设备提供的授权功能。新增版本尚待本地与真机回归测试。


### F450 USB 备份接收流程

本阶段重点是接收设备通过授权备份功能生成的 CFG，而非猜测管理接口。普通用户首页检查曾成功登录，但四类静态菜单文字均未检测到；不能据此判断备份权限。

在光猫正常导出配置后，安全移除 U 盘并插入 Mac。检查已知历史备份路径 `e8_Config_Backup/ctce8_ZXHN_F450.cfg`：

```bash
python3 -m unittest discover -s tools -v
python3 tools/backup_usb.py --volume /Volumes/DISK_IMG
# 可选：将已存在的备份复制到仓库外的新文件，避免将配置提交到 Git。
umask 077
mkdir -p "$HOME/f450-backups"
python3 tools/backup_usb.py --volume /Volumes/DISK_IMG --copy-to "$HOME/f450-backups/F450.cfg"
```

工具不写入 U 盘，不触发光猫备份，不覆盖已有文件，不输出配置内容。复制文件以 0600 权限创建，并报告 SHA256；仅检查 CTCE8 第一段文件头，不代表完整校验。P1T5 是否支持通过普通用户权限导出仍未验证；若无授权备份入口，请联系电信装维。新增测试待运行。
