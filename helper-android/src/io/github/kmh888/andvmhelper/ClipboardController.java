package io.github.kmh888.andvmhelper;

import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;

public final class ClipboardController {
    private ClipboardController() {}

    public static String setText(Context context, String text) {
        ClipboardManager cm = (ClipboardManager) context.getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm == null) throw new IllegalStateException("ClipboardManager unavailable");
        String value = text == null ? "" : text;
        cm.setPrimaryClip(ClipData.newPlainText("AndVM", value));
        return value;
    }
}
