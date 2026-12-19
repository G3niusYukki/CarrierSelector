# CarrierSelector 7.0.1 中文汉化版（含 iOS Beta 签名验签修复）

**免越狱管理 iPhone 苹果原厂运营商配置文件（IPCC）的桌面工具**

iOS 18.0+ · macOS (Apple Silicon / Intel) · Windows · Linux

> **致谢与开源声明（Credits）**
>
> 本仓库基于上游开源项目 **[carrierselector/CarrierSelector](https://github.com/carrierselector/CarrierSelector)**（`v7.0.1`）Fork 并进行社区简体中文汉化与 iOS Beta 验签修复。
>
> - 原项目主页：[github.com/carrierselector/CarrierSelector](https://github.com/carrierselector/CarrierSelector)
> - 原项目讨论帖：[4PDA 主题帖](https://4pda.to/forum/index.php?showtopic=1055886&view=findpost&p=145976834)
> - 原版俄文说明：[README-ru.md](README-ru.md)
> - 原项目协议：[ORIGINAL-LICENSE](ORIGINAL-LICENSE)（MIT License）· [ORIGINAL-THIRD_PARTY_NOTICES.md](ORIGINAL-THIRD_PARTY_NOTICES.md)
>
> 本项目的核心机制、动态目录引擎、安全校验框架与全部原创设计均归属于 **CarrierSelector contributors**。

---

## 本 Fork 相对上游 `v7.0.1` 的改动

### 1. 完整简体中文汉化
- 全面汉化主界面全部 8 个功能页面（**运营商包、重置绑定、下载配置包、缓存管理、APN 与 MMS、操作日志、设置、关于**）、实时事件日志、确认弹窗与错误提示。
- 保持原有底层通信、缓存结构、签名校验与回滚逻辑不变，与原版共用本地缓存和设备锁。

### 2. 修复早期 iOS 测试版 `Apple signature validation failed`（[上游 Issue #3](https://github.com/carrierselector/CarrierSelector/issues/3)）
- **原因**：Apple 对早期 Developer Beta（如 iOS 27.3 Beta 1 `24C5037i`、iOS 27.4 Beta 1 `24D5036h` 中版本号为 `.5.x` / `.7.x` 的测试版运营商配置）使用官方 **Apple Development P-384 公钥** 签署 `CBSignature3`，而上游 `v7.0.1` 仅内置了正式版生产公钥（`APPLE_PRODUCTION_P384`）。
- **修复**（见 [`tools/build_selector_ipcc.py`](tools/build_selector_ipcc.py)）：
  - 新增 Apple 官方测试版 P-384 公钥（`APPLE_DEVELOPMENT_P384`，对应 `/usr/lib/CarrierBundleUtilities.dylib` 中的 `PublicKeys::pkcs1_sha2_384_development_publickey`）。
  - **严格维持整包单密钥验签**：同一个 `.bundle` 的 `common` 及所有 `overrides_*` 签名组必须全部由同一把官方公钥通过 ECDSA P-384 / SHA-384 校验，绝不跳过验签，也不允许生产/测试密钥混签或任何篡改文件通过。

---

## 主要功能

- **无需越狱**：通过 USB 使用苹果原生机制，为单张实体 SIM 或 eSIM 独立绑定苹果原厂签名的运营商配置包（`.ipcc`），不篡改签名文件。
- **动态官方目录**：根据连接的 iPhone 机型、主板代号、iOS 版本与 Build 号，从 Apple 官方固件 CDN 按需提取对应运营商包（无需下载完整 IPSW）。
- **支持设备**：iPhone 12 ～ iPhone 18 系列、iPhone SE（第 3 代）、iPhone Air、iPhone Duo（`iPhone19,4` / `V68AP`）。
- **安全可逆**：内置 **更新绑定**、**回滚更新** 与 **重置绑定（RESET）**，随时一键恢复 iOS 内置原厂配置，**不重置手机、不删除 eSIM**。

---

## 典型场景参考：CMHK 内地漫游开启 5G SA

> 以下仅作技术交流参考，修改运营商配置属于实验性操作，风险自担。

1. 用数据线将 iPhone 连接至电脑，解锁并点击「信任此电脑」，打开 **CarrierSelector 汉化版**。
2. 在左侧 **「运营商包」** 中：
   - 确认顶部 **CMHK（MCC `454` / MNC `12`）** 对应的卡槽（`SIM 1` 或 `SIM 2`）；
   - 切换为 **「全部配置」**，搜索 **`CMCC`**，选择当前系统版本对应的 **`CMCC_cn`（中国移动）**；
   - 点击 **「为 SIM X 选择配置包」**，确认安装计划中**仅改动 CMHK 对应卡槽、另一张卡为「保持不变」**，点击 **「绑定所选配置包」** 并等待自动重启完成（期间勿拔线）。
3. 重启后，将本仓库提供的 [`examples/CMHK_APN.mobileconfig`](examples/CMHK_APN.mobileconfig) 发送到 iPhone（如通过隔空投送 AirDrop），在「设置 → 通用 → VPN与设备管理」中完成安装，将 APN 覆写回 `cmhk`。
4. 在「设置 → 蜂窝网络 → CMHK」中确认开启 **数据漫游**，将「语音与数据」设为 **启用 5G**，并建议关闭 **允许切换蜂窝数据**（双卡状态下若副卡为联通/电信，全局 `cmhk` APN 会导致通话切数据时断网）。
5. 开关一次飞行模式（等待 10～15 秒），拨号 `*3001#12345#*` 查看 CMHK 线路的 `Network Capabilities` 是否为 **`SA`**。
6. **无损还原**：在手机「VPN与设备管理」删除 `CMHK 漫游 APN` 描述文件，再连接电脑打开本工具，进入左侧 **「重置绑定」**，勾选 CMHK 卡槽并执行重置即可恢复原厂配置。

---

## 从源码运行与本地打包

需要 Python 3.14 及支持 Tcl/Tk 9.0 Aqua 的运行环境（详见 [`README-BUILD.md`](README-BUILD.md)）：

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-build.txt
.venv/bin/python gui_app.py
```

运行加密验签测试：

```bash
.venv/bin/python -m unittest test_legacy_crypto tests.test_d5_crypto_fixtures -v
```

---

## 免责声明与开源许可

- **实验性工具**：更改运营商配置可能影响移动数据、通话、热点、SMS/MMS 或双卡行为，请操作前做好备份并自担风险。
- 本仓库源码遵循原项目的 **MIT License**（见 [ORIGINAL-LICENSE](ORIGINAL-LICENSE)）。
- 嵌入或下载的 Apple 运营商配置包版权归 Apple Inc. 所有，不受 MIT 协议覆盖。
- 第三方依赖库保持其原有许可证（例如 `pymobiledevice3` 为 GPL-3.0-or-later，`cryptography` 为 Apache-2.0 / BSD-3-Clause，详见 [ORIGINAL-THIRD_PARTY_NOTICES.md](ORIGINAL-THIRD_PARTY_NOTICES.md)）。
