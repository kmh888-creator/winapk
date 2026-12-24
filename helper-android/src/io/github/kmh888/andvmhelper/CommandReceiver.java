package io.github.kmh888.andvmhelper;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Binder;
import android.os.Process;
import android.util.Log;

public class CommandReceiver extends BroadcastReceiver {
    public static final String SET_CLIPBOARD = "andvm.intent.SET_CLIPBOARD";
    public static final String COMMIT_TEXT = "andvm.intent.COMMIT_TEXT";
    public static final String MOCK_LOCATION = "andvm.intent.MOCK_LOCATION";
    public static final String STOP_LOCATION = "andvm.intent.STOP_MOCK_LOCATION";

    @Override public void onReceive(Context context, Intent intent) {
        if (intent == null || intent.getAction() == null) return;
        int uid = Binder.getCallingUid();
        if (uid != Process.ROOT_UID && uid != Process.SYSTEM_UID && uid != Process.SHELL_UID) {
            setResultCode(Activity.RESULT_CANCELED);
            return;
        }
        final PendingResult pending = goAsync();
        final Context ctx = context.getApplicationContext();
        try {
            String action = intent.getAction();
            if (SET_CLIPBOARD.equals(action)) {
                ClipboardController.setText(ctx, intent.getStringExtra("text"));
                ok("clipboard updated");
            } else if (COMMIT_TEXT.equals(action)) {
                String text = intent.getStringExtra("text");
                ClipboardController.setText(ctx, text);
                boolean committed = ImeBridge.commitText(text);
                if (committed) ok("text committed");
                else fail("IME inactive; clipboard updated");
            } else if (MOCK_LOCATION.equals(action)) {
                double lat = intent.getDoubleExtra("lat", Double.NaN);
                double lng = intent.getDoubleExtra("lng", Double.NaN);
                if (Double.isNaN(lat) || Double.isNaN(lng) || lat < -90 || lat > 90 || lng < -180 || lng > 180) {
                    fail("invalid location");
                } else {
                    MockLocationController.apply(ctx, lat, lng);
                    ok("location applied");
                }
            } else if (STOP_LOCATION.equals(action)) {
                MockLocationController.stop(ctx);
                ok("location stopped");
            }
        } catch (Exception e) {
            Log.e("AndVmHelper", "command failed", e);
            fail(e.getClass().getSimpleName() + ": " + e.getMessage());
        } finally {
            pending.finish();
        }
    }

    private void ok(String data) {
        setResultCode(Activity.RESULT_OK);
        setResultData(data);
    }

    private void fail(String data) {
        setResultCode(Activity.RESULT_CANCELED);
        setResultData(data);
    }
}
