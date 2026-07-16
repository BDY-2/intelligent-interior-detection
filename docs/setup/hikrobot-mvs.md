# HIKROBOT MVS 安装与网络配置

目标设备为 `MV-CU200-20GC`，GigE，5120×3840。

1. 安装与操作系统位数一致的海康 MVS。
2. 用 MVS 客户端确认型号、序列号、IP 和网卡 IP。
3. 相机与专用网卡设为同一网段，关闭网卡节能；巨帧值以整条链路共同支持为准。
4. 防火墙允许 MVS 和本程序访问相机网段。
5. 执行 `D:\python\python.exe scripts\diagnose_camera.py --list`。
6. 执行 `D:\python\python.exe scripts\diagnose_camera.py --device <序列号或IP> --capture artifacts\camera-first-frame.png --duration 30`。

没有 MVS 时图片和模拟相机仍可使用；选择海康相机时会明确显示 `MVS_MISSING`。
