package io.github.kmh888.andvmhelper;

import android.Manifest;
import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.os.Bundle;
import android.text.InputType;
import android.text.method.ScrollingMovementMethod;
import android.view.Gravity;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

public class MainActivity extends Activity {

    private static final int REQ_LOCATION = 1001;
    private TextView hardwareView;
    private EditText clipboardInput;
    private EditText latInput;
    private EditText lngInput;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        ScrollView scrollView = new ScrollView(this);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int pad = dp(16);
        root.setPadding(pad, pad, pad, pad);
        scrollView.addView(root);

        TextView title = new TextView(this);
        title.setText("AndVM Helper Tools");
        title.setTextSize(24);
        title.setTextColor(Color.parseColor("#007AFF"));
        title.setPadding(0, 0, 0, dp(8));
        root.addView(title);

        root.addView(section("设备 CPU / GPU 画像"));
        hardwareView = bodyText("正在读取 GPU 信息…");
        root.addView(hardwareView);
        Button refreshHardware = button("重新检测硬件");
        refreshHardware.setOnClickListener(v -> loadHardware());
        root.addView(refreshHardware);

        root.addView(section("剪贴板与 Unicode 输入"));
        clipboardInput = new EditText(this);
        clipboardInput.setHint("输入要同步到客户机剪贴板的文本");
        clipboardInput.setMinLines(2);
        clipboardInput.setGravity(Gravity.TOP);
        root.addView(clipboardInput);
        Button setClipboard = button("写入本机剪贴板");
        setClipboard.setOnClickListener(v -> {
            ClipboardController.setText(this, clipboardInput.getText().toString());
            toast("已写入剪贴板");
        });
        root.addView(setClipboard);

        Button pickIme = button("打开系统输入法选择器");
        pickIme.setOnClickListener(v -> {
            InputMethodManager imm = (InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE);
            if (imm != null) imm.showInputMethodPicker();
        });
        root.addView(pickIme);

        root.addView(section("模拟位置"));
        latInput = new EditText(this);
        latInput.setHint("纬度，例如 23.1291");
        latInput.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL
                | InputType.TYPE_NUMBER_FLAG_SIGNED);
        latInput.setText("23.1291");
        root.addView(latInput);

        lngInput = new EditText(this);
        lngInput.setHint("经度，例如 113.2644");
        lngInput.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL
                | InputType.TYPE_NUMBER_FLAG_SIGNED);
        lngInput.setText("113.2644");
        root.addView(lngInput);

        Button applyLocation = button("应用一次模拟位置");
        applyLocation.setOnClickListener(v -> applyLocationFromUi());
        root.addView(applyLocation);

        Button stopLocation = button("停止模拟位置");
        stopLocation.setOnClickListener(v -> {
            MockLocationController.stop(this);
            toast("已移除 Test Provider");
        });
        root.addView(stopLocation);

        root.addView(section("ADB 桥接命令"));
        TextView commands = bodyText(buildAdbHelp());
        commands.setTextIsSelectable(true);
        commands.setMovementMethod(new ScrollingMovementMethod());
        root.addView(commands);

        Button copyCommands = button("复制 ADB 命令");
        copyCommands.setOnClickListener(v -> {
            ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            if (cm != null) {
                cm.setPrimaryClip(ClipData.newPlainText("adb", buildAdbHelp()));
                toast("已复制");
            }
        });
        root.addView(copyCommands);

        setContentView(scrollView);

        if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)
                != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{
                    Manifest.permission.ACCESS_FINE_LOCATION,
                    Manifest.permission.ACCESS_COARSE_LOCATION
            }, REQ_LOCATION);
        }
        loadHardware();
    }

    private void loadHardware() {
        hardwareView.setText("正在读取 GPU 信息…");
        new Thread(() -> {
            String gpu = HardwareProfile.queryGlRenderer();
            String summary = HardwareProfile.summary(this, gpu);
            runOnUiThread(() -> hardwareView.setText(summary));
        }).start();
    }

    private void applyLocationFromUi() {
        try {
            double lat = Double.parseDouble(latInput.getText().toString().trim());
            double lng = Double.parseDouble(lngInput.getText().toString().trim());
            MockLocationController.apply(this, lat, lng);
            toast("模拟位置已应用；需先在开发者选项选择本应用");
        } catch (NumberFormatException e) {
            toast("请输入有效经纬度");
        } catch (SecurityException e) {
            toast("请先在开发者选项“模拟位置信息应用”中选择 AndVM Helper");
        } catch (Exception e) {
            toast("失败：" + e.getClass().getSimpleName());
        }
    }

    private TextView section(String text) {
        TextView view = new TextView(this);
        view.setText(text);
        view.setTextSize(17);
        view.setTextColor(Color.parseColor("#111111"));
        view.setPadding(0, dp(16), 0, dp(6));
        return view;
    }

    private TextView bodyText(String text) {
        TextView view = new TextView(this);
        view.setText(text);
        view.setTextSize(13);
        view.setTextColor(Color.parseColor("#333333"));
        view.setLineSpacing(dp(2), 1.0f);
        return view;
    }

    private Button button(String text) {
        Button button = new Button(this);
        button.setText(text);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.topMargin = dp(8);
        button.setLayoutParams(lp);
        return button;
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private void toast(String message) {
        Toast.makeText(this, message, Toast.LENGTH_LONG).show();
    }

    private String buildAdbHelp() {
        String pkg = getPackageName();
        return "启用 Unicode 输入法：\n"
                + "adb shell ime enable " + pkg + "/.AndVmImeService\n"
                + "adb shell ime set " + pkg + "/.AndVmImeService\n\n"
                + "写剪贴板：\n"
                + "adb shell am broadcast -a andvm.intent.SET_CLIPBOARD "
                + "-n " + pkg + "/.CommandReceiver --es text \"hello\"\n\n"
                + "通过 IME 直接提交中文：\n"
                + "adb shell am broadcast -a andvm.intent.COMMIT_TEXT "
                + "-n " + pkg + "/.CommandReceiver --es text \"你好\"\n\n"
                + "模拟位置：\n"
                + "adb shell am broadcast -a andvm.intent.MOCK_LOCATION "
                + "-n " + pkg + "/.CommandReceiver --ed lat 23.1291 --ed lng 113.2644\n\n"
                + "停止模拟位置：\n"
                + "adb shell am broadcast -a andvm.intent.STOP_MOCK_LOCATION "
                + "-n " + pkg + "/.CommandReceiver\n\n"
                + "模拟位置前，在 Android 开发者选项中把“选择模拟位置信息应用”设为 AndVM Helper Tools。";
    }
}
