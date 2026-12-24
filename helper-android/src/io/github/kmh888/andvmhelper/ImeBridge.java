package io.github.kmh888.andvmhelper;

import android.view.inputmethod.InputConnection;

public final class ImeBridge {
    private static volatile AndVmImeService service;
    private ImeBridge() {}

    static void attach(AndVmImeService ime) { service = ime; }
    static void detach(AndVmImeService ime) { if (service == ime) service = null; }

    public static boolean commitText(String text) {
        AndVmImeService ime = service;
        if (ime == null) return false;
        InputConnection ic = ime.getCurrentInputConnection();
        return ic != null && ic.commitText(text == null ? "" : text, 1);
    }
}
