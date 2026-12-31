package org.wildera;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Güncellemeden hemen sonra çalışır: uygulamanın tam bir simgesi olduğundan emin olur. */
public class SimgeKoruma extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        if (Intent.ACTION_MY_PACKAGE_REPLACED.equals(i.getAction())) {
            WilderaActivity.onar(c);
        }
    }
}
