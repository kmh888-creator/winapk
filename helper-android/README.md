# AndVM Helper Tools

AndVM Windows 社区版的客户机辅助 APK，提供剪贴板、Unicode 输入和模拟位置入口。

## ADB 命令

```bash
adb install -r AndVM-Helper.apk
adb shell ime enable io.github.kmh888.andvmhelper/.AndVmImeService
adb shell ime set io.github.kmh888.andvmhelper/.AndVmImeService

adb shell am broadcast -a andvm.intent.SET_CLIPBOARD -n io.github.kmh888.andvmhelper/.CommandReceiver --es text "hello"
adb shell am broadcast -a andvm.intent.COMMIT_TEXT -n io.github.kmh888.andvmhelper/.CommandReceiver --es text "你好"
adb shell am broadcast -a andvm.intent.MOCK_LOCATION -n io.github.kmh888.andvmhelper/.CommandReceiver --ed lat 23.1291 --ed lng 113.2644
adb shell am broadcast -a andvm.intent.STOP_MOCK_LOCATION -n io.github.kmh888.andvmhelper/.CommandReceiver
```

模拟位置前，在开发者选项中把“选择模拟位置信息应用”设为 AndVM Helper Tools。

Helper 没有系统签名或 HAL 权限，不能伪造传感器、虚拟 SIM/电话、摄像头硬件，也不能修改 CPU/GPU 功耗墙。

## 构建

需要 JDK 17、Android SDK Platform 33 和 Build Tools 33.0.2：

```bash
export ANDROID_HOME="$HOME/android-sdk"
./build.sh
```
