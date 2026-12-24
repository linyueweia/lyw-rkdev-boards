# lyw-rkdev-boards

RK3588 板包与 U-Boot 引导固件仓库，遵循 [RKdev 板包接口 v1](https://github.com/dqsq2e2/RKdev/blob/main/docs/board-package.md)。

上游**主仓库**是 [dqsq2e2/RKdev](https://github.com/dqsq2e2/RKdev)（锁定 `7be810c`）：主线 U-Boot、恢复网页（Alpine + Go Web UI）、镜像构建器与[板包接口 v1](https://github.com/dqsq2e2/RKdev/blob/main/docs/board-package.md) 都在主仓库维护。

[dqsq2e2/RKdev-boards](https://github.com/dqsq2e2/RKdev-boards)（锁定 `bb3a5bf`）是主仓库 README 指定的**官方板包仓库**，本仓库的通用板包框架与 9 块官方板包来自它。两个上游仓库均为原仓库（非 fork）。本仓库在其基础上完整保留这些板包作为参考与可直接构建的实例，并按同一标准继续扩展自定义板包：`board.json`、U-Boot/Linux 配置与设备树、恢复层 rootfs overlay、外部固件引用。

## 克隆（含上游源码）

```sh
git clone --recursive https://github.com/linyueweia/lyw-rkdev-boards.git
```

`upstream/RKdev` 子模块锁定在上游 CI 使用的同一提交 `7be810c4806a43519cf0a1429d09d7c09fd4a780`。GitHub Actions 通过 `.github/actions/checkout-rkdev` 检出同一提交，保证本地与 CI 一致。

## 板包清单

| 板型 | 修订 | 介质 | 来源 |
| --- | --- | --- | --- |
| ai-733 | v1 | eMMC | 本仓库新增（AI733 RK3588 Board） |
| bdy-g98 | v1 | SPI NOR / eMMC | [上游](https://github.com/dqsq2e2/RKdev-boards) |
| phx-r3588 | v1 | eMMC | [上游](https://github.com/dqsq2e2/RKdev-boards) |
| 9tripod-i3588 | v1 | eMMC | [上游](https://github.com/dqsq2e2/RKdev-boards) |
| aiui-3588 | v1 | eMMC | [上游](https://github.com/dqsq2e2/RKdev-boards) |
| aiot-3588a2 | v1 | eMMC | [上游](https://github.com/dqsq2e2/RKdev-boards) |
| bearkey-bq3588c | v1 | eMMC | [上游](https://github.com/dqsq2e2/RKdev-boards) |
| firefly-itx-3588j | v1 | eMMC | [上游](https://github.com/dqsq2e2/RKdev-boards) |
| seavo-cb-a01-a | v1 | eMMC | [上游](https://github.com/dqsq2e2/RKdev-boards) |
| ctf3588 | v1 | eMMC | [上游](https://github.com/dqsq2e2/RKdev-boards) |

完整清单可随时用 `python3 scripts/board_matrix.py --names` 查看；CI 的 `lint` 矩阵自动发现 `boards/*/v1/board.json`，**新增板包不需要改任何 workflow**。

## 新增一块板

```sh
python3 scripts/new-board.py --board my-board --name "My Board" \
    --compatible myvendor,my-board --dts /path/to/rk3588-my-board.dts
```

脚本从 `boards/_template/v1` 生成 `boards/my-board/v1`，自动替换板型名、DT compatible、分区标签与恢复 Wi-Fi SSID，并调用上游 `rkdev.py lint` 校验。DDR/BL31 等闭源固件可用 `--ddr`/`--bl31` 指定本地文件或 HTTPS 直链（配 `--ddr-sha256`/`--bl31-sha256`），详见[新增板包指南](docs/adding-boards.md)。

## 构建与发布

在 [Actions → 按板型构建并发布](https://github.com/linyueweia/lyw-rkdev-boards/actions/workflows/ci.yml) 点击 **Run workflow**，输入板型目录名（如 `ai-733`）并选择启动介质。从 `main` 构建成功后自动发布 Release（完整镜像 ZIP、独立 U-Boot、`SHA256SUMS`）。本地构建、外部固件包与版本规则见[构建指南](docs/build.md)。
