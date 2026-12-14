# 第三方许可和待确认材料

| 项目 | 已核对依据 | 发布处理 |
|---|---|---|
| quic-go v0.54.0 | 固定版本 LICENSE 为 MIT | 当前发布仅包含检测复核，不分发适配器、上游源码或二进制 |
| quiche 0.30.1 | 固定版本 COPYING 与本地覆盖文件均有 Cloudflare BSD 两条款和免责声明 | 保留上游声明的义务适用于后续分发覆盖文件时 |
| tQuic | 本地锁定材料及覆盖文件标记 Apache-2.0，完整版本级 NOTICE 未闭合 | 覆盖文件和二进制暂留 |
| XQUIC | 上游主分支有 LICENSE，本次实验具体构建版本未知 | 覆盖文件和二进制暂留 |
| ngtcp2、nghttp3、BoringSSL、libev | 构建依赖与补丁已有版本记录，但本轮未闭合完整许可与 NOTICE 链 | 覆盖文件、源码树和二进制暂留 |
| 旧 native.rs | 单行 BSD-2-Clause 标记，权利人及全文未确认 | 暂留 |
| Python 第三方库 | 仅提供版本化安装清单，未分发库源码或 wheel | 下游按各自依赖许可使用 |

来源：[quic-go 固定版本](https://raw.githubusercontent.com/quic-go/quic-go/v0.54.0/LICENSE)、[quiche 固定版本](https://raw.githubusercontent.com/cloudflare/quiche/0.30.1/COPYING)、[XQUIC 上游](https://github.com/alibaba/xquic/blob/main/LICENSE)及旧候选包的逐文件来源索引。

内部归档、收据、宿主机日志、未完成发布核验的旧模型/样例、审阅手稿与作者资料不复制至桌面发布目录。作者署名、单位、通讯作者、DOI 或归档网址需作者补齐。Apache-2.0 与 CC BY 4.0 依据本轮授权按材料适用，第三方软件不重新许可。
