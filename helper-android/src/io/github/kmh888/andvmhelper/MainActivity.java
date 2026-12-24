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
    private TextView hardware;
    private EditText clipboard;
    private EditText lat;
    private EditText lng;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        ScrollView sv = new ScrollView(this);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int p = dp(16);
        root.setPadding(p, p, p, p);
        sv.addView(root);

        TextView title = text("AndVM Helper Tools", 24, "#007AFF");
        root.addView(title);
        root.addView(section("CPU / GPU 画像"));
        hardware = body("正在读取 GPU…");
        root.addView(hardware);
        root.addView(button("重新检测", v -> loadHardware()));

        root.addView(section("剪贴板 / Unicode 输入"));
        clipboard = new EditText(this);
        clipboard.setMinLines(2);
        clipboard.setGravity(Gravity.TOP);
        clipboard.setHint("文本");
        root.addView(clipboard);
        root.addView(button("写入剪贴板", v -> {
            ClipboardController.setText(this, clipboard.getText().toString());
            toast("已写入");
        }));
        root.addView(button("打开输入法选择器", v -> {
            InputMethodManager imm = (InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE);
            if (imm != null) imm.showInputMethodPicker();
        }));

        root.addView(section("模拟位置"));
        lat = numberInput("23.1291");
        lng = numberInput("113.2644");
        root.addView(label("纬度"));
        root.addView(lat);
        root.addView(label("经度"));
        root.addView(lng);
        root.addView(button("应用模拟位置", v -> applyLocation()));
        root.addView(button("停止模拟", v -> {
            MockLocationController.stop(this);
            toast("已停止");
        }));

        root.addView(section("ADB 命令"));
        TextView cmds = body(help());
        cmds.setTextIsSelectable(true);
        cmds.setMovementMethod(new ScrollingMovementMethod());
        root.addView(cmds);
        root.addView(button("复制命令", v -> {
            ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            if (cm != null) cm.setPrimaryClip(ClipData.newPlainText("adb", help()));
        }));

        setContentView(sv);
        if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, 1);
        }
        loadHardware();
    }

    private void loadHardware() {
        new Thread(() -> {
            String gpu = HardwareProfile.queryGlRenderer();
            String s = HardwareProfile.summary(this, gpu);
            runOnUiThread(() -> hardware.setText(s));
        }).start();
    }

    private void applyLocation() {
        try {
            double la = Double.parseDouble(lat.getText().toString().trim());
            double ln = Double.parseDouble(lng.getText().toString().trim());
            MockLocationController.apply(this, la, ln);
            toast("已应用；需先选择本应用为模拟位置应用");
        } catch (NumberFormatException e) {
            toast("经纬度格式错误");
        } catch (SecurityException e) {
            toast("请先在开发者选项选择模拟位置应用");
        } catch (Exception e) {
            toast(e.getClass().getSimpleName());
        }
    }

    private String help() {
        String p = getPackageName();
        return "adb shell ime enable " + p + "/.AndVmImeService\n"
                + "adb shell ime set " + p + "/.AndVmImeService\n\n"
                + "adb shell am broadcast -a andvm.intent.SET_CLIPBOARD -n " + p + "/.CommandReceiver --es text \"hello\"\n"
                + "adb shell am broadcast -a andvm.intent.COMMIT_TEXT -n " + p + "/.CommandReceiver --es text \"你好\"\n"
                + "adb shell am broadcast -a andvm.intent.MOCK_LOCATION -n " + p + "/.CommandReceiver --ed lat 23.1291 --ed lng 113.2644\n"
                + "adb shell am broadcast -a andvm.intent.STOP_MOCK_LOCATION -n " + p + "/.CommandReceiver";
    }

    private TextView section(String s) {
        TextView t = text(s, 17, "#111111");
        t.setPadding(0, dp(14), 0, dp(6));
        return t;
    }

    private TextView label(String s) { return text(s, 13, "#333333"); }
    private TextView body(String s) { return text(s, 13, "#333333"); }

    private TextView text(String s, int size, String color) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(size);
        t.setTextColor(Color.parseColor(color));
        return t;
    }

    private EditText numberInput(String value) {
        EditText e = new EditText(this);
        e.setText(value);
        e.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL | InputType.TYPE_NUMBER_FLAG_SIGNED);
        return e;
    }

    private Button button(String s, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(s);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.topMargin = dp(8);
        b.setLayoutParams(lp);
        b.setOnClickListener(l);
        return b;
    }

    private int dp(int v) { return Math.round(v * getResources().getDisplayMetrics().density); }
    private void toast(String s) { Toast.makeText(this, s, Toast.LENGTH_LONG).show(); }
}
