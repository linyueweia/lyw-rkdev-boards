# 构建板级固件

## GitHub Actions

推送和 PR 触发 **检查全部板包**：先跑 `ci/` 单元测试，再自动发现所有 `boards/*/v1/board.json` 及其全部 profile，逐个用锁定版 RKdev 执行 `lint`。新增板包无需修改 workflow。

要编译固件，打开 [Actions → 按板型构建并发布](https://github.com/linyueweia/lyw-rkdev-boards/actions/workflows/ci.yml)，点击 **Run workflow**，填板型目录名（如 `ai-733`），选择介质：

- `default`：使用板包 `default_profile`
- `spi` / `emmc`：显式指定介质

从 `main` 构建成功后发布到 Releases。版本按 **北京时间日期 + 板型 + 启动介质** 独立计数，例如 `12.24-r1`；发布标签为 `<板型>-<介质>-<年份>-v<版本>`。每个板型的每种介质各保留一份最新发布。产物包括完整镜像 ZIP、配套清单 JSON、独立 U-Boot 与 `SHA256SUMS`，可用 `sha256sum -c SHA256SUMS` 校验。

## 外部固件输入

DDR、BL31 或 Wi-Fi 固件等闭源件在 `board.json` 中可用三种来源（三选一）：

- `url`：HTTPS 直链，构建时下载并按 `sha256` 校验
- `file`：由外部固件 ZIP 提供，ZIP 内路径为 `<板包目录名>/<文件名>`（单板时也可放根目录）
- `path`：板包内相对路径

外部固件 ZIP 通过 workflow 的 `firmware_bundle_url` 指定，或在仓库 Actions secrets 中设置 `RKDEV_FIRMWARE_BUNDLE_URL`。例如 `ai-733` 的实机验证 DDR/BL31 为 `file` 来源，固件包需包含：

```
ai-733/rk3588_ddr_lp4_2112MHz_lp5_2400MHz_v1.18.bin   d89d40a8183b099589bfcffc5cc2ce9d874eb5b1d19b78bdad2cfcf45b9cb68f
ai-733/rk3588_bl31_v1.48.elf                           ff717807d873ce95e5463ac29e0b5f081f8c5956d57f40376a1a3fe0fb93accf
```

## 本地构建

在 Linux 或 WSL 中克隆本仓库（含上游子模块），安装 [RKdev 构建依赖](https://github.com/dqsq2e2/RKdev#用外部板包构建) 后：

```sh
git clone --recursive https://github.com/linyueweia/lyw-rkdev-boards.git
cd lyw-rkdev-boards
sudo env "PATH=$PATH" python3 upstream/RKdev/tools/rkdev.py build --locked \
  --board boards/aiui-3588/v1 --profile emmc --out out/aiui-3588
```

需要外部固件时加 `--firmware-dir /path/to/firmware`（可重复传入）。只做契约检查：

```sh
python3 upstream/RKdev/tools/rkdev.py lint --board boards/ai-733/v1 --profile emmc
python3 scripts/board_matrix.py --matrix
```
