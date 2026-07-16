# 相机故障处理

| 错误码 | 含义 | 处理 |
|---|---|---|
| `MVS_MISSING` | 未找到 MVS SDK | 安装 MVS，检查 Python 与 MVS 位数 |
| `MVS_DEVICE_NOT_FOUND` | 未枚举目标设备 | 检查供电、网线、网段和防火墙 |
| `MVS_OPEN_FAILED` | 打开失败 | 关闭其他占用相机的软件，核对权限 |
| `MVS_TIMEOUT` | 取帧超时 | 核对触发模式、曝光和链路丢包 |
| `MVS_FRAME_FAILED` | 帧转换失败 | 在 MVS 中核对 Bayer/Mono 像素格式 |
| `MOCK_CORRUPT` | 模拟图片损坏 | 删除或替换提示的文件 |

断线时先停止检测，确认 MVS 重新枚举，再在页面重新选择设备。日志不得包含密码或完整 API Key。
