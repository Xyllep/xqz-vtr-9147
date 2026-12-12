package com.zid.nullkb;

import android.inputmethodservice.InputMethodService;

public class NullIME extends InputMethodService {
    @Override
    public boolean onShowInputRequested(int flags, boolean configChange) {
        return false;
    }
    @Override
    public boolean onEvaluateInputViewShown() {
        return false;
    }
}
