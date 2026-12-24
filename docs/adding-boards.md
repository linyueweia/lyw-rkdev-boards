# 新增板包（批量制板指南）

每块板子对应一个自包含目录 `boards/<板型>/<修订>/`，互不干扰。CI 自动发现所有 `boards/*/v1/board.json`，**不需要改动任何 workflow 或脚本**。

## 1. 一键生成

```sh
python3 scripts/new-board.py --board my-board \
  --name "My Board" --compatible myvendor,my-board \
  --dts /path/to/rk3588-my-board.dts
```

常用参数：

| 参数 | 作用 |
| --- | --- |
| `--board` | 板型目录名，须为小写字母/数字/`-`/`.`，最长 48 字符 |
| `--name` | 人类可读名称，用于恢复界面与 SSID |
| `--compatible` / `--vendor` | 根设备树 compatible，默认 `<vendor>,my-board` |
| `--dts` | 板级 DTS 源码（含 `#include "rk3588.dtsi"`），覆盖模板 |
| `--uboot-overlay` | U-Boot dtsi overlay 目录 |
| `--rootfs-overlay` | 额外恢复层 rootfs 文件，合并到 `rootfs/` |
| `--ddr` / `--ddr-sha256` | DDR blob 的本地路径或 HTTPS 直链 + SHA256 |
| `--bl31` / `--bl31-sha256` | BL31 blob 的本地路径或 HTTPS 直链 + SHA256 |
| `--force` | 覆盖已存在的板包 |

生成后自动调用 `RKdev/tools/rkdev.py lint` 检查契约。

## 2. 板包结构

```
boards/<板型>/v1/
├── board.json                       # 板包清单（schema=1，必填）
├── uboot.config                     # U-Boot defconfig 片段
├── linux.config                     # 恢复内核 defconfig 片段
├── rk3588-<板型>.dts                # 板级 DTS（U-Boot 与 Linux 共用）
├── uboot-overlay/arch/arm/dts/
│   └── rk3588-<板型>-u-boot.dtsi    # U-Boot 专属节点/引脚
└── rootfs/etc/
    ├── inittab
    ├── rkdev-managed-ssh
    ├── rkdev-modules
    ├── rkdev-network.json
    └── rkdev-power-key              # 可选
```

`boards/_template/v1` 是最小模板，本身也通过 lint；不要把它当作实际板型发布。

## 3. 必须按硬件事实替换的部分

模板里的 DTS、U-Boot overlay、rootfs 配置来自 `ctf3588`，**只作为骨架**，每块新板必须核对：

1. **DDR / BL31**：板上实机验证过的版本。闭源件用 `file` 引用外部固件包，或 `url` 直链；`sha256` 必填且必须与实际字节一致。
2. **DTS**：`compatible`、`model`、串口 `stdout-path`、eMMC/SD 总线、电源域、PMIC、MAC/Wi-Fi、按键与 LED。必须能由锁定的 `ophub/linux-6.18.y` 与 `u-boot` 编译通过。
3. **U-Boot overlay**：`u-boot,spl-boot-order`、早期 GPIO/电源/PMIC 的 `bootph-pre-ram` 属性。
4. **恢复层**：`rootfs/etc/rkdev-network.json` 的网口/Wi-Fi 与 `device_path`、`rkdev-modules` 网卡驱动、`rkdev-power-key` 恢复按键设备、`inittab` 串口波特率。
5. **profile 布局**：`capacity`、`recovery`/`system` 分区大小与标签、`recovery_args` 的 `console`/`earlycon`、`key` 触发方式。

## 4. 契约硬约束（RKdev 板包接口 v1）

- 顶层：`schema=1`、`soc="rk3588"`、`board_id`/`revision`（小写标识）、`compatible`、`default_profile`、`firmware.{ddr,bl31}`、`profiles`。
- eMMC：512B 扇区，首尾 GPT 预留（34 + 33 扇区），loader 从 `0x8000` 起 `rockchip-sd`，环境 1~2 份，recovery 为 GPT 分区 1，所有区段 512 对齐且不重叠，`system` 覆盖至备份 GPT 前。
- SPI NOR：loader 格式 `rockchip-spi`，单份环境，需 `erase_size`/`mtd_name`/`load_address`，无 `system`。
- `layout_id` 由布局与板身份哈希生成并注入 `/chosen/rkdev,*`，运行时据此校验镜像与板包匹配。

## 5. 校验与构建

```sh
python3 upstream/RKdev/tools/rkdev.py lint --board boards/my-board/v1 --profile emmc
python3 scripts/board_matrix.py --matrix
```

提交推送后，`lint.yml` 自动覆盖新板；手动触发 `ci.yml` 输入 `my-board` 即可编译并发布。
