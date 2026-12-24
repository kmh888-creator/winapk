package io.github.kmh888.andvmhelper;

import android.inputmethodservice.InputMethodService;

public class AndVmImeService extends InputMethodService {
    @Override public void onCreate() {
        super.onCreate();
        ImeBridge.attach(this);
    }

    @Override public void onDestroy() {
        ImeBridge.detach(this);
        super.onDestroy();
    }
}
