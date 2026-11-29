# VPN 流量监督

三台 GCP VPN 节点的月出站流量看板，GitHub Pages 托管。

- 网址：`https://morangse.github.io/google-vps-traffic/`
- 数据：`data/traffic.json`（本月快照，每天自动更新）
- 数据来源：GCP Cloud Monitoring `compute.googleapis.com/instance/network/sent_bytes_count`（官方口径）
- 免费额度：每月 200 GiB，三台共享

## 公开内容说明

这个仓库是公开的，但里面只有流量数字（每台每月用了多少 GiB），没有 IP、密钥、账号信息。

## 自动更新怎么跑的

台湾那台主力机（vpn-tw）上每 10 分钟跑 `scripts/update-traffic.py`：

1. 跑 `scripts/vpn-traffic-official.py`，用本机服务账号 token 查 Cloud Monitoring 的官方月累计出站
2. 把当天的数写进 `data/traffic.json`
3. 有变化就 commit 并 push 到这个仓库，GitHub Pages 自动重新发布

## 部署步骤（已完成的可打勾）

- [ ] 在 GitHub 新建公开仓库 `google-vps-traffic`
- [ ] 首次推送本站文件（`index.html`、`data/`、`scripts/`）
- [ ] Settings → Pages → Deploy from a branch → main + /(root)
- [ ] 在 vpn-tw 上生成 deploy key，加到仓库 Settings → Deploy keys（勾选 Allow write access）
- [ ] 在 vpn-tw 上 clone 本仓库到 `~/google-vps-traffic`，配好 `~/.ssh/config` 让 github.com 走 deploy key
- [ ] 加 cron 每 10 分钟跑一次：`*/10 * * * * /usr/bin/python3 ~/google-vps-traffic/scripts/update-traffic.py >> ~/vpn-traffic-update.log 2>&1`
